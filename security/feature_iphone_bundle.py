# iPhone app check: builds the bundle the way ios/package.json "www" does, runs it from its own origin
# (like capacitor://localhost) against a test server, and checks sign-up, messaging both ways, the
# iPhone unlock note, erase-after-move and panic wipe stay inside the app, and no missing files.
# Setup: cp -r public /tmp/iost/www; rm /tmp/iost/www/sw.js; cp ios/native-ios.js /tmp/iost/www/; insert
#   <script src="/native-ios.js"></script> before pq.js in /tmp/iost/www/index.html; serve it with
#   python3 -m http.server 4000; run a test copy of server.js on :3999 with "http://localhost:4000" added to APP_ORIGINS.
import asyncio
from playwright.async_api import async_playwright
P="river lamp mango seven"; R=[]
def rep(ok,t,ev=""): R.append(bool(ok)); print(("PASS" if ok else "FAIL"),t,ev)
CONSENT="if(location.pathname==='/signin'){location.replace('/app?c=2026-11.'+Date.now()+location.hash)}"
IPH="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148"
async def until(pg,expr,t=20000):
    for _ in range(t//250):
        try:
            if await pg.evaluate(expr): return True
        except Exception: pass
        await pg.wait_for_timeout(250)
    return False
async def onboard(pg,name):
    await pg.wait_for_selector("#onboard:not(.hidden)",timeout=30000); await pg.fill("#ob-name",name); await pg.fill("#ob-pass",P); await pg.fill("#ob-pass2",P)
    await pg.evaluate("(()=>{const w=document.querySelector('#ob-consent-wrap'),e=document.querySelector('#ob-consent'); if(w&&!w.classList.contains('hidden')){for(const id of ['#ob-consent','#ob-adult']){const x=document.querySelector(id); if(x&&!x.checked) x.click();}} return 0})()")
    await pg.click("#ob-create"); await pg.wait_for_selector(".idbox",timeout=90000); await pg.evaluate("closeModal()"); return await pg.evaluate("S.me.id")
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    ci=await b.new_context(viewport={"width":390,"height":844},user_agent=IPH,device_scale_factor=3,is_mobile=True,has_touch=True)
    await ci.add_init_script("try{localStorage.setItem('rz_server','http://localhost:3999')}catch(e){}")
    I=await ci.new_page(); I.errs=[]; I.on("pageerror",lambda e: I.errs.append(str(e)))
    bad=[]; I.on("response",lambda r: bad.append(r.url) if r.status>=400 else None)
    await I.goto("http://localhost:4000/index.html")
    rep(await I.evaluate("IOS_APP===true && typeof NATIVE.panic==='function'"),"iPhone bridge loads before the app")
    rep(await I.evaluate("location.pathname")=="/index.html","No web consent redirect inside the iPhone app")
    iid=await onboard(I,"iPhone user"); rep(len(iid)>10,"Account created in the iPhone app",iid)
    rep(await until(I,"inbox&&inbox.readyState===1",20000),"iPhone app connects to the server (websocket)")
    cw=await b.new_context(viewport={"width":412,"height":900}); await cw.add_init_script(CONSENT); A=await cw.new_page(); A.errs=[]; A.on("pageerror",lambda e:A.errs.append(str(e)))
    await A.goto("http://localhost:3999/app"); aid=await onboard(A,"Android user")
    await I.evaluate(f"addContact('{aid}')"); await A.evaluate(f"addContact('{iid}')")
    await I.evaluate(f"openChat('{aid}')"); await I.fill("#msg-input","hello from iPhone"); await I.click("#composer .send")
    ok=await until(A,f"(msgs('{iid}')||[]).some(m=>m.text==='hello from iPhone')",30000); rep(ok,"Message iPhone -> other phone")
    await A.evaluate(f"openChat('{iid}')"); await A.fill("#msg-input","reply to iPhone"); await A.click("#composer .send")
    ok=await until(I,f"(msgs('{aid}')||[]).some(m=>m.text==='reply to iPhone')",30000); rep(ok,"Message other phone -> iPhone")
    await I.evaluate("(()=>{unlockDialog();return 0})()"); await I.wait_for_timeout(400)
    txt=await I.evaluate("document.querySelector('.modal')?document.querySelector('.modal').innerText:''")
    rep("Face ID unlock is coming" in txt and "Settings → Security" not in txt,"Unlock screen shows the iPhone note, not Android steps")
    await I.evaluate("closeModal()")
    # erase after moving to a new phone -> fresh start screen, not a missing page
    await I.evaluate("(()=>{eraseAfterMove();return 0})()"); await I.wait_for_timeout(300)
    await I.click(".modal button:has-text('Erase this device')"); await I.wait_for_timeout(2500)
    rep(await I.evaluate("location.pathname")=="/index.html","Erase-after-move stays inside the iPhone app")
    ok=await until(I,"!document.getElementById('onboard').classList.contains('hidden')",15000); vis=await I.evaluate("[...document.querySelectorAll('body > *')].filter(e=>e.id&&!e.classList.contains('hidden')&&e.offsetParent!==null).map(e=>e.id).join(',')"); rep(ok,"Fresh start screen after erase",vis+" errs:"+str(I.errs[:2]))
    # panic
    iid2=await onboard(I,"iPhone again")
    await I.evaluate("(()=>{panicWipe();return 0})()"); await I.wait_for_timeout(3500)
    rep(await until(I,"!document.getElementById('onboard').classList.contains('hidden')",15000),"Panic wipe returns to start screen on iPhone")
    rep(await I.evaluate("Object.keys(localStorage).every(k=>k==='rz_server')"),"Panic clears stored data")
    page_bad=[u for u in bad if "localhost:4000" in u and not u.endswith("favicon.ico")]
    rep(not page_bad,"No missing files inside the iPhone bundle",page_bad[:5])
    rep(not I.errs,"No errors in the iPhone app",I.errs[:3]); rep(not A.errs,"No errors on the other phone",A.errs[:3])
    await b.close()
  print(f"{sum(R)}/{len(R)} passed")
asyncio.run(main())
