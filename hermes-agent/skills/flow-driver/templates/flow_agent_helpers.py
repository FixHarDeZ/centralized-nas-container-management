"""Attach, type and start helpers for one Flow shot (desktop layout, ~1280 px).

Copy to <browser_exec workspace>/agent_helpers.py: every later browser_exec call imports it by itself.
Per shot, on the project page (never /edit/), after flow_settings.py --seconds N and the upload:
    pick('<slug>_ref1.jpg', 'Uploads'); pick('<character>', 'Characters'); type_prompt('<workdir>/shotK.txt')
    -> terminal: chip_read.py --out chipsK.json, clipjob.py reserve ... --chips chipsK.json (exit 0)
    start('<workdir>/shotK.txt', N)     -> terminal: clipjob.py submitted
pick() may print `active False` while the chip count went up: the card click attached it directly. The chip list is the verdict.
"""
import json
import re
import time

from browser_harness.helpers import cdp, click_at_xy, js

PM = "[...document.querySelectorAll('div.ProseMirror')].find(p=>p.getBoundingClientRect().width>0)"
CHIPS = ("(()=>{let b=" + PM + ";while(b&&b.tagName!=='FLOW-PROMPT-BOX'&&!/base-prompt-box/.test(b.className))b=b.parentElement;"
         "return JSON.stringify([...(b||document.createElement('i')).querySelectorAll('img')].map(i=>i.alt))})()")


def ov():
    return js("(document.querySelector('.cdk-overlay-container')||{innerText:''}).innerText")


def norm(s):
    return re.sub(r'\s+', ' ', s).strip()


def esc():
    for t in ('rawKeyDown', 'keyUp'):
        cdp('Input.dispatchKeyEvent', type=t, key='Escape', code='Escape', windowsVirtualKeyCode=27, nativeVirtualKeyCode=27)
    time.sleep(1.2)


def open_picker(category=None):
    if 'Generating will use' in ov():          # the settings panel is open: its own trigger closes it
        js("document.querySelector('button[aria-label=\"Settings trigger\"]').click()")
        time.sleep(1.5)
    for _ in range(3):
        if len(ov()) > 100:
            break
        r = json.loads(js("(()=>{const r=document.querySelector('button[aria-label=\"Add ingredients to the prompt box\"]').getBoundingClientRect();"
                          "return JSON.stringify([r.x+r.width/2,r.y+r.height/2])})()"))
        click_at_xy(*r)
        time.sleep(2.5)
    if category:
        js("(()=>{const e=[...document.querySelectorAll('.cdk-overlay-container *')].find(e=>e.childElementCount===0&&e.textContent.trim()==="
           + json.dumps(category) + ");if(e)e.click()})()")
        time.sleep(2)
    return len(ov()) > 100


def pick(name, category):
    open_picker(category)
    q = ("(()=>{const c=[...document.querySelectorAll('.cdk-overlay-container button.asset-item')].find(c=>c.innerText.includes(" + json.dumps(name)
         + "));if(!c)return 'none';c.scrollIntoView({block:'center'});c.click();return c.innerText})()")
    for _ in range(16):                        # the list is a window: scroll until the card is there
        if js(q) != 'none':
            break
        js("[...document.querySelectorAll('.cdk-overlay-container *')].filter(e=>e.scrollHeight>e.clientHeight+20).forEach(e=>e.scrollTop+=250)")
        time.sleep(.8)
    time.sleep(1.2)
    act = js("[...document.querySelectorAll('.cdk-overlay-container button.asset-item-active')].map(c=>c.innerText).join('|')") or ''
    if name in act:                            # never add while another card is the active one
        js("(()=>{const b=[...document.querySelectorAll('.cdk-overlay-container button')].find(b=>/Add to prompt/.test(b.innerText));if(b)b.click()})()")
        time.sleep(2)
    if len(ov()) > 0:
        esc()
    print(name, 'active', name in act, 'chips', js(CHIPS), 'overlay', len(ov()))


def type_prompt(path):
    text = open(path, encoding='utf-8').read()
    print('length before (1 = empty)', js(PM + ".innerText.length"))
    js("(()=>{" + PM + ".focus()})()")
    cdp('Input.insertText', text=text)
    time.sleep(2)
    print('equal', norm(js(PM + ".innerText")) == norm(text), js(CHIPS))


def start(path, seconds):
    """Clicks Start once, only when prompt, 360p, length, page and hit-test are all right."""
    text = open(path, encoding='utf-8').read()
    s = json.loads(js("(()=>{const b=document.querySelector('button[aria-label=\"Start generation\"]');const r=b.getBoundingClientRect();"
                      "const x=r.x+r.width/2,y=r.y+r.height/2;return JSON.stringify({x,y,hit:b.contains(document.elementFromPoint(x,y)),off:b.disabled,"
                      "trig:document.querySelector('button[aria-label=\"Settings trigger\"]').innerText,url:location.href})})()"))
    ok = norm(js(PM + ".innerText")) == norm(text) and s['hit'] and not s['off'] and f'360p · {seconds}s' in s['trig'] and '/edit/' not in s['url']
    print('ok', ok, s)
    if ok:
        click_at_xy(s['x'], s['y'])
        time.sleep(5)
        print('box (1 = submitted)', js(PM + ".innerText.length"), js("(document.body.innerText.match(/unusual activity|Failed/g)||[]).join()"))


def open_newest(vo_phrase):
    """Project page -> the newest clip's /edit/ page. The spoken line is only readable there: the grid shows the prompt's first line."""
    r = json.loads(js("(()=>{const i=[...document.querySelectorAll('img')].find(i=>/video thumbnail/i.test(i.alt));i.scrollIntoView({block:'center'});"
                      "const r=i.getBoundingClientRect();return JSON.stringify([r.x+r.width/2,r.y+r.height/2])})()"))
    click_at_xy(*r)
    time.sleep(7)
    print(js("location.href"), 'own phrase', vo_phrase in js("document.body.innerText"),
          js("[...document.querySelectorAll('video')].map(v=>v.duration+' s '+v.videoWidth).join()"))
