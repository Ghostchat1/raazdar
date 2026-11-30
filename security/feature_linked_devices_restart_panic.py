import asyncio, json
from playwright.async_api import async_playwright
L="http://localhost:3999"; P="river lamp mango seven"
CONSENT="if(location.pathname==='/signin'){location.replace('/app?c=2026-11.'+Date.now()+(location.search?'&'+location.search.slice(1):'')+location.hash)}"
R=[]
def rep(ok,t,ev=""): R.append(bool(ok)); print(("PASS" if ok else "FAIL"),t,ev)
async def onboard(pg,n):
    await pg.goto(L+"/app"); await pg.wait_for_selector("#onboard:not(.hidden)")
    await pg.fill("#ob-name",n); await pg.fill("#ob-pass",P); await pg.fill("#ob-pass2",P); await pg.click("#ob-create"); await pg.wait_for_selector(".idbox",timeout=90000)
    i=(await pg.inner_text(".idbox")).strip(); await pg.click("#modal-actions button:has-text('Close')"); return i
async def addc(pg,i):
    await pg.click("#fab"); await pg.click("[data-nc=contact]"); await pg.fill("#add-id",i); await pg.click("#modal-actions button:has-text('Start chat')"); await pg.wait_for_timeout(1200)
async def send(pg,cid,text):
    await pg.evaluate("id=>openChat(id)",cid); await pg.fill("#msg-input",text); await pg.click("#composer .send")
async def texts(pg,cid): return await pg.evaluate("id=>(S.msgs[id]||[]).filter(m=>!m.sys).map(m=>(m.me?'me:':'them:')+(m.text||m.kind))",cid)
async def until(pg,expr,arg=None,t=20000):
    for _ in range(t//250):
        try:
            if await pg.evaluate(expr,arg): return True
        except Exception: pass
        await pg.wait_for_timeout(250)
    return False
async def link(A,A2,name):
    await A.evaluate("ACTIONS.devices()"); await A.fill("#dv-name",name)
    await A.click("#modal-actions button:has-text('Link a new device')"); await A.wait_for_selector("#dv-link",timeout=20000)
    link=await A.input_value("#dv-link"); await A.evaluate("closeModal()")
    await A2.goto(link); await A2.wait_for_selector("#rp",timeout=20000); await A2.fill("#rp",P); await A2.click("#modal-actions button:has-text('Restore')")
    await until(A2,"()=>typeof S!=='undefined' && !!S && !!S.me && ready && dropReady",None,90000)
import subprocess, os, signal
def restart():
    subprocess.run("pkill -f 'node server.js'",shell=True); import time; time.sleep(1)
    subprocess.Popen("cd /home/claude/ghostchat && TURN_SECRET=testsecret TURN_HOST=127.0.0.1 PORT=3999 exec node server.js > /home/claude/test/server.log 2>&1",shell=True); time.sleep(2)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    errs=[]
    async def mk():
        c=await b.new_context(viewport={"width":1200,"height":850}); await c.add_init_script(CONSENT); pg=await c.new_page(); pg.on("pageerror",lambda e: errs.append(str(e))); return pg
    A=await mk(); B=await mk(); A2=await mk()
    a=await onboard(A,"Asha"); bb=await onboard(B,"Bilal")
    await addc(A,bb); await send(A,bb,"hello"); await until(B,"id=>(S.msgs[id]||[]).length>0",a)
    await link(A,A2,"Tablet")
    rep(await until(B,"id=>Object.keys((S.contacts[id]||{}).devs||{}).length==1",a,25000),"Linked")
    # RAM-only server restarts: both devices come back, list restored
    restart()
    rep(await until(A2,"()=>ready&&dropReady",None,40000) and await until(A,"()=>ready&&dropReady",None,40000),"Both devices reconnect after a server restart")
    await A.wait_for_timeout(3000)
    keys=json.loads(await B.evaluate("id=>fetch(BASE()+'/api/keys/'+id).then(r=>r.text())",a))
    rep(keys.get("spk") and len(keys.get("devs",{}))==1,"Server has the main phone AND the linked device again",str([bool(keys.get('spk')),list(keys.get('devs',{}))]))
    await B.evaluate("id=>{S.contacts[id].spkAt=0}",a)
    await send(B,a,"after restart")
    rep(await until(A2,"id=>(S.msgs[id]||[]).some(m=>m.text==='after restart')",bb,25000),"Messages reach the linked device after the restart")
    # main phone panics: the linked device erases too and can't bring the ID back
    await A.evaluate("panicWipe('/app')")
    rep(await until(A2,"()=>!S",None,25000),"Panic on the main phone erases the linked device")
    r=await B.evaluate("id=>fetch(BASE()+'/api/keys/'+id).then(r=>r.status)",a)
    rep(r==404,"ID is gone from the server",str(r))
    rep(not errs,"No page errors",str(errs[:3]))
    print(f"{sum(R)}/{len(R)} passed"); await b.close()
asyncio.run(main())
