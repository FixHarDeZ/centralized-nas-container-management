import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app
from app.db import get_db, close_db


@pytest.fixture(autouse=True)
def database(tmp_path, monkeypatch):
    monkeypatch.setenv('DB_PATH', str(tmp_path / 'dashboard.db'))


HEADERS = {'Origin': 'http://test', 'X-Ops-Settings': '1'}


@pytest.mark.asyncio
async def test_settings_persist_reset_and_reject_invalid_writes():
    async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as client:
        response = await client.post('/dashboard/settings', json={'model': 'mimo-test'}, headers=HEADERS)
        assert response.status_code == 200
        await close_db()
        page = await client.get('/dashboard/settings')
        assert 'mimo-test' in page.text
        bad = await client.post('/dashboard/settings', json={'model': '<script>bad</script>'}, headers=HEADERS)
        assert bad.status_code == 422
        assert (await client.post('/dashboard/settings', json={'model': 'bad'})).status_code == 403
        assert (await client.post('/dashboard/settings', json={'model': 'bad'}, headers={**HEADERS, 'Origin': 'https://evil.test'})).status_code == 403
        reset = await client.post('/dashboard/settings', json={'model': None}, headers=HEADERS)
        assert reset.status_code == 200
        assert reset.json()['model'] == 'mimo-v2.5-pro'
        assert reset.json()['source'] == 'environment'


@pytest.mark.asyncio
async def test_history_filters_pagination_and_escaped_content():
    db = await get_db()
    for number in range(26):
        cursor = await db.execute('INSERT INTO incidents (service_name, status) VALUES (?, ?)', (f'worker-{number:02}', 'down'))
        await db.execute('INSERT INTO analyses (incident_id, severity, root_cause) VALUES (?, ?, ?)', (cursor.lastrowid, 'critical' if number == 0 else 'info', '<script>alert(1)</script>'))
    await db.commit()
    async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as client:
        page = await client.get('/dashboard?q=worker-00&severity=critical')
        assert page.status_code == 200
        assert 'worker-00' in page.text
        assert 'worker-01' not in page.text
        assert '<script>alert(1)</script>' not in page.text
        assert '&lt;script&gt;' in page.text
        page2 = await client.get('/dashboard?page=2')
        assert 'worker-00' in page2.text
        assert 'worker-25' not in page2.text
        assert (await client.get('/dashboard/incident/999')).status_code == 404


@pytest.mark.asyncio
async def test_legacy_and_corrupt_reports_render_safely():
    db = await get_db()
    await db.execute("INSERT INTO incidents (id, service_name, status) VALUES (1, 'legacy', 'down')")
    await db.execute("INSERT INTO analyses (incident_id, root_cause, severity, report_json, fix_commands) VALUES (1, 'old cause', 'warning', 'broken{', 'broken[')")
    await db.commit()
    async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as client:
        response = await client.get('/dashboard/incident/1')
        assert response.status_code == 200
        assert 'old cause' in response.text


@pytest.mark.asyncio
async def test_model_discovery_sanitizes_failure_and_lists_provider_ids(monkeypatch):
    from unittest.mock import AsyncMock, MagicMock, patch
    monkeypatch.setenv('MIMO_API_KEY', 'test-only-key')
    provider = AsyncMock()
    provider.models.list.return_value = MagicMock(data=[MagicMock(id='mimo-z'), MagicMock(id='mimo-a'), MagicMock(id='mimo-z'), MagicMock(id='<bad>')])
    with patch('app.dashboard.AsyncOpenAI') as factory:
        factory.return_value.__aenter__.return_value = provider
        async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as client:
            result = await client.get('/dashboard/api/models')
            assert result.status_code == 200
            assert result.json()['models'] == ['mimo-a', 'mimo-z']
            provider.models.list.side_effect = RuntimeError('secret-provider-details')
            result = await client.get('/dashboard/api/models')
            assert result.status_code == 502
            assert 'secret-provider-details' not in result.text


@pytest.mark.asyncio
async def test_settings_validation_never_changes_saved_model():
    async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as client:
        await client.post('/dashboard/settings', json={'model': 'mimo-saved'}, headers=HEADERS)
        for payload in ({}, {'model': ''}, {'model': 'x' * 129}, {'model': 'with space'}, {'model': 123}, {'model': 'valid', 'api_key': 'no'}):
            result = await client.post('/dashboard/settings', json=payload, headers=HEADERS)
            assert result.status_code == 422
        assert 'mimo-saved' in (await client.get('/dashboard/settings')).text


@pytest.mark.asyncio
async def test_latest_report_and_query_bounds():
    db = await get_db()
    await db.execute("INSERT INTO incidents (id, service_name, status) VALUES (1, 'unique-service', 'down')")
    await db.execute("INSERT INTO analyses (incident_id, root_cause, severity) VALUES (1, 'old', 'critical')")
    await db.execute("INSERT INTO analyses (incident_id, root_cause, severity) VALUES (1, 'new-result', 'info')")
    await db.commit()
    async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as client:
        page = await client.get('/dashboard?severity=critical')
        assert 'unique-service' not in page.text
        page = await client.get('/dashboard?page=999')
        assert page.text.count('class="service-link"') == 1
        assert 'new-result' in page.text
        for path in ('/dashboard?page=0', '/dashboard?severity=unknown'):
            assert (await client.get(path)).status_code == 422


@pytest.mark.asyncio
async def test_times_show_in_bangkok_and_recent_counts_a_full_day():
    db = await get_db()
    await db.execute("INSERT INTO incidents (id, service_name, status, created_at) VALUES (1, 'fixed', 'down', '2026-12-29 18:13:53')")
    await db.execute("INSERT INTO diagnostics (incident_id, step_name, created_at) VALUES (1, 'step', '2026-12-29 18:14:00')")
    await db.execute("INSERT INTO actions (incident_id, action_type, executed_at) VALUES (1, 'router_restart', '2026-12-29 18:15:00')")
    await db.execute("INSERT INTO incidents (service_name, status, created_at) VALUES ('a', 'down', datetime('now', '-23 hours'))")
    await db.execute("INSERT INTO incidents (service_name, status, created_at) VALUES ('b', 'down', datetime('now', '-25 hours'))")
    await db.commit()
    from app.dashboard import bangkok
    assert bangkok(0) == '1970-01-01 07:00:00'
    assert bangkok(None) == '—'
    async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as client:
        await db.execute("UPDATE incidents SET created_at = '2020-01-01 18:13:53' WHERE id = 1")
        await db.commit()
        assert '<strong>1</strong><small>เหตุการณ์ที่เข้ามาล่าสุด' in (await client.get('/dashboard')).text
        await db.execute("UPDATE incidents SET created_at = '2026-12-29 18:13:53' WHERE id = 1")
        await db.commit()
        page = await client.get('/dashboard?q=fixed')
        assert '2026-12-30 01:13:53' in page.text
        detail = (await client.get('/dashboard/incident/1')).text
        for shown in ('2026-12-30 01:13:53', '2026-12-30 01:14:00', '2026-12-30 01:15:00', 'รอผล'):
            assert shown in detail


@pytest.mark.asyncio
async def test_mesh_panel_and_heal_endpoint(tmp_path, monkeypatch):
    from unittest.mock import AsyncMock, patch
    from app import mesh_heal
    async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as client:
        url = '/dashboard/api/mesh/heal'
        assert 'mesh-panel' not in (await client.get('/dashboard')).text
        assert (await client.post(url, json={}, headers=HEADERS)).status_code == 404
        import app.config as config
        monkeypatch.setenv('MESH_NODE_HOST', '10.0.0.172')
        monkeypatch.setenv('ROUTER_SSH_HOST', '10.0.0.1')
        monkeypatch.setenv('MESH_STATE_FILE', str(tmp_path / 'mesh.json'))
        monkeypatch.setattr(config, '_config', None)
        monkeypatch.setattr(mesh_heal, '_state_cache', None)
        monkeypatch.setattr(mesh_heal, '_manual', None)
        assert 'id="mesh-heal"' in (await client.get('/dashboard')).text
        assert (await client.get('/dashboard/api/mesh')).json()['state'] == 'ok'
        with patch('app.mesh_heal.manual_heal', AsyncMock(return_value='started')) as heal:
            assert (await client.post(url, json={})).status_code == 403
            assert (await client.post(url, json={}, headers={**HEADERS, 'Origin': 'https://evil.test'})).status_code == 403
            heal.assert_not_called()
            assert (await client.post(url, json={}, headers=HEADERS)).status_code == 202
            for refusal in ('busy', 'up'):
                heal.return_value = refusal
                assert (await client.post(url, json={}, headers=HEADERS)).status_code == 409
