# Same setup as feature_iphone_bundle.py (bundle served on :4000, test server on :3999).
# Face ID / Touch ID unlock in the iPhone app. The native keychain plugin (RaazdarBio.swift) is replaced by a stand-in
# that behaves the same way (stores the passcode, answers status/enroll/unlock/off), so every path in the app is exercised.
import asyncio, json
from playwright.async_api import async_playwright
P="river lamp mango seven"; R=[]
def rep(ok,t,ev=""): R.append(bool(ok)); print(("PASS" if ok else "FAIL"),t,ev)
IPH="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148"
STUB="""
try{localStorage.setItem('rz_server','http://localhost:3999')}catch(e){}
(function(){
  function st(){ try{return JSON.parse(sessionStorage.getItem('kc')||'{}')}catch(e){return {}} }
  function save(o){ sessionStorage.setItem('kc',JSON.stringify(o)); }
  window.Capacitor={ nativePromise:function(plugin,method,o){
    var cl=JSON.parse(sessionStorage.getItem('calls')||'[]'); cl.push(method); sessionStorage.setItem('calls',JSON.stringify(cl)); var k=st(); var mode=sessionStorage.getItem('mode')||'ok', kind=sessionStorage.getItem('kind')||'face';
    if(plugin!=='RaazdarBio') return Promise.reject('no');
    if(method==='status') return Promise.resolve({avail:true,kind:kind,on:!!k.pass&&mode!=='changed',changed:false});
    if(method==='enroll'){ if(mode==='cancel') return Promise.resolve({kind:'cancel'}); k.pass=o.pass; save(k); return Promise.resolve({kind:'enrolled'}); }
    if(method==='unlock'){ if(!k.pass) return Promise.resolve({kind:'off'}); if(mode==='cancel') return Promise.resolve({kind:'cancel'});
      if(mode==='changed'){ save({}); return Promise.resolve({kind:'changed'}); } return Promise.resolve({kind:'pass',pass:k.pass}); }
    if(method==='off'){ save({}); return Promise.resolve({kind:'off'}); }
    return Promise.reject('bad');
  }};
})();
"""
async def until(pg,expr,t=20000):
    for _ in range(t//250):
        try:
            if await pg.evaluate(expr): return True
        except Exception: pass
        await pg.wait_for_timeout(250)
    return False
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    c=await b.new_context(viewport={"width":390,"height":844},user_agent=IPH,is_mobile=True,has_touch=True); await c.add_init_script(STUB)
    I=await c.new_page(); I.errs=[]; I.on("pageerror",lambda e: I.errs.append(str(e)))
    await I.goto("http://localhost:4000/index.html"); await I.wait_for_selector("#onboard:not(.hidden)")
    await I.fill("#ob-name","Face"); await I.fill("#ob-pass",P); await I.fill("#ob-pass2",P)
    await I.evaluate("(()=>{for(const id of ['#ob-consent','#ob-adult']){const x=document.querySelector(id); if(x&&!x.checked) x.click();} return 0})()")
    await I.click("#ob-create"); await I.wait_for_selector(".idbox",timeout=90000); await I.evaluate("closeModal()")
    rep(await I.evaluate("NATIVE.bioAvail()===true && bioName()==='Face ID'"),"iPhone reports Face ID is available")
    await I.evaluate("(()=>{unlockDialog();return 0})()"); await I.wait_for_timeout(300)
    txt=await I.inner_text(".modal")
    rep("Face ID unlock" in txt and "secure keychain" in txt and "fingerprint instead" not in txt,"Settings explain Face ID unlock in iPhone words")
    rep(await I.locator(".modal button:has-text('Turn on Face ID unlock')").count()==1,"Button says 'Turn on Face ID unlock'")
    await I.fill("#bio-pass","wrong passcode here"); await I.click(".modal button:has-text('Turn on Face ID unlock')"); await I.wait_for_timeout(1500)
    rep("not the passcode" in await I.inner_text("#bio-err"),"Wrong passcode is refused before anything is saved")
    rep(await I.evaluate("!JSON.parse(sessionStorage.getItem('kc')||'{}').pass"),"Nothing stored after a wrong passcode")
    await I.fill("#bio-pass",P); await I.click(".modal button:has-text('Turn on Face ID unlock')")
    rep(await until(I,"JSON.parse(sessionStorage.getItem('kc')||'{}').pass===%s"%json.dumps(P),15000),"Turning it on stores the passcode in the keychain")
    rep(await until(I,"NATIVE.bioOn()===true",5000),"App knows Face ID unlock is on")
    await I.evaluate("closeModal()")
    # lock and reopen: Face ID is offered automatically and unlocks
    await I.evaluate("(()=>{lockNow();return 0})()"); await I.wait_for_timeout(1500)
    ok=await until(I,"!document.getElementById('main').classList.contains('hidden')",20000)
    rep(ok,"After locking, Face ID opens the app automatically")
    rep(await until(I,"JSON.parse(sessionStorage.getItem('calls')||'[]').includes('unlock')",3000),"Unlock went through Face ID (not a saved passcode)")
    # cancel: stays on lock screen, button there, no scary error
    await I.evaluate("sessionStorage.setItem('mode','cancel')"); await I.evaluate("(()=>{lockNow();return 0})()"); await I.wait_for_timeout(1500)
    await until(I,"!document.getElementById('lock').classList.contains('hidden')",15000); await I.wait_for_timeout(1500)
    rep(await I.evaluate("!document.getElementById('lock').classList.contains('hidden') && !document.getElementById('unlock-bio').classList.contains('hidden')"),"Cancel leaves the lock screen with a 'Use Face ID' button")
    rep((await I.inner_text("#unlock-bio")).strip().endswith("Use Face ID"),"Button is labelled 'Use Face ID'",await I.inner_text("#unlock-bio"))
    rep((await I.inner_text("#unlock-err")).strip()=="","No error shown after cancel")
    await I.evaluate("sessionStorage.setItem('mode','ok')"); await I.click("#unlock-bio")
    rep(await until(I,"!document.getElementById('main').classList.contains('hidden')",15000),"Tapping 'Use Face ID' unlocks")
    # a new face/finger was added on the phone
    await I.evaluate("sessionStorage.setItem('mode','changed')"); await I.evaluate("(()=>{lockNow();return 0})()"); await I.wait_for_timeout(1500)
    await until(I,"!document.getElementById('lock').classList.contains('hidden')",15000); await I.wait_for_timeout(800)
    await I.evaluate("(()=>{bioAsked=false; NATIVE.bioOn=()=>true; bioOffer(false); return 0})()"); await I.wait_for_timeout(1200)
    e=await I.inner_text("#unlock-err")
    rep("Face ID on this iPhone changed" in e,"New face or finger added: Face ID unlock turns itself off and says why",e[:80])
    rep(await I.evaluate("!JSON.parse(sessionStorage.getItem('kc')||'{}').pass"),"Saved passcode is gone after the change")
    await I.evaluate("sessionStorage.setItem('mode','ok')")
    await I.fill("#unlock-pass",P); await I.evaluate("document.getElementById('unlock-form').requestSubmit()")
    rep(await until(I,"!document.getElementById('main').classList.contains('hidden')",20000),"Passcode still opens the app")
    await I.reload(); await until(I,"!document.getElementById('lock').classList.contains('hidden')",15000); await I.wait_for_timeout(800)
    await I.fill("#unlock-pass",P); await I.evaluate("document.getElementById('unlock-form').requestSubmit()")
    await until(I,"!document.getElementById('main').classList.contains('hidden')",20000)
    # turn on again then off from settings
    await I.evaluate("(()=>{unlockDialog();return 0})()"); await I.fill("#bio-pass",P); await I.click(".modal button:has-text('Turn on Face ID unlock')")
    await until(I,"NATIVE.bioOn()===true",10000); await I.evaluate("closeModal()")
    await I.evaluate("(()=>{unlockDialog();return 0})()"); await I.wait_for_timeout(300)
    await I.click(".modal button:has-text('Turn off Face ID unlock')"); await I.wait_for_timeout(500)
    rep(await I.evaluate("!JSON.parse(sessionStorage.getItem('kc')||'{}').pass && NATIVE.bioOn()===false"),"Turning it off deletes the saved passcode")
    # panic deletes it too
    await I.evaluate("(()=>{unlockDialog();return 0})()"); await I.fill("#bio-pass",P); await I.click(".modal button:has-text('Turn on Face ID unlock')")
    await until(I,"NATIVE.bioOn()===true",10000); await I.evaluate("closeModal()")
    await I.evaluate("(()=>{panicWipe();return 0})()"); await I.wait_for_timeout(4000)
    rep(await I.evaluate("!JSON.parse(sessionStorage.getItem('kc')||'{}').pass"),"Panic wipe deletes the saved passcode from the keychain")
    rep(await until(I,"!document.getElementById('onboard').classList.contains('hidden')",15000),"Panic returns to the start screen")
    # Touch ID phone wording
    c2=await b.new_context(viewport={"width":375,"height":667},user_agent=IPH,is_mobile=True); await c2.add_init_script(STUB+"sessionStorage.setItem('kind','touch');")
    T=await c2.new_page(); await T.goto("http://localhost:4000/index.html"); await T.wait_for_selector("#onboard:not(.hidden)"); await T.wait_for_timeout(500)
    rep(await T.evaluate("bioName()")=="Touch ID","Older iPhones with a home button say Touch ID")
    rep(not I.errs,"No errors in the app",I.errs[:3])
    await b.close()
  print(f"{sum(R)}/{len(R)} passed")
asyncio.run(main())
