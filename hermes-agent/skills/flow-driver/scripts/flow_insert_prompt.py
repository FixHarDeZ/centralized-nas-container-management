#!/usr/bin/env python3
"""Insert a shot prompt into the live Flow editor and verify it (chips must survive).

Usage (run with uv, not plain python3):
  uv run -q --no-project --with websocket-client python -I flow_insert_prompt.py <workdir>/shotK.txt

Precondition: exactly one /project/ tab (no /edit/) on :9222, the editor EMPTY (prompt length 1),
chips already attached. Clearing the editor wipes the chips, so never clear to retype.
Prints: equal=<normalised text match> plus the chip alts left in the live box. Non-equal = do not reserve.
"""
import json, re, sys, urllib.request
from websocket import create_connection

text = open(sys.argv[1], encoding='utf-8').read()
tabs = json.load(urllib.request.urlopen('http://127.0.0.1:9222/json/list'))
pages = [t for t in tabs if t.get('type') == 'page' and '/project/' in t['url'] and '/edit/' not in t['url']]
if len(pages) != 1:
    sys.exit(f'need exactly one project tab, found {len(pages)}')
ws = create_connection(pages[0]['webSocketDebuggerUrl'], suppress_origin=True)
_id = [0]

def call(method, params=None):
    _id[0] += 1
    mine = _id[0]
    ws.send(json.dumps({'id': mine, 'method': method, 'params': params or {}}))
    while True:
        m = json.loads(ws.recv())
        if m.get('id') == mine:
            return m.get('result', {})

LIVE = "[...document.querySelectorAll('div.ProseMirror')].find(p=>p.getBoundingClientRect().width>0)"
call('Runtime.evaluate', {'expression': f"{LIVE}.focus()"})
call('Input.insertText', {'text': text})
res = call('Runtime.evaluate', {'expression': f"(()=>{{const pm={LIVE}; const box=pm.closest('[class*=prompt-box]'); return JSON.stringify({{text: pm.innerText, chips: [...box.querySelectorAll('img')].map(i=>i.alt)}})}})()", 'returnByValue': True})
d = json.loads(res['result']['value'])
norm = lambda s: re.sub(r'\s+', ' ', s).strip()
print('equal=', norm(d['text']) == norm(text), 'file_len=', len(norm(text)), 'page_len=', len(norm(d['text'])), 'chips=', d['chips'])
