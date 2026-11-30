# Fingerprint unlock (with a stand-in for the Android secure-chip part) and the auto-lock choice
import asyncio
from playwright.async_api import async_playwright
L="http://localhost:3999"; P="river lamp mango seven"
CONSENT="if(location.pathname==='/signin'){location.replace('/app?c=2026-11.'+Date.now())}"
# Stand-in for Bio.kt: keeps the passcode in sessionStorage only for this test. In the real app it is encrypted
# by a hardware key that needs a fingerprint.
NATIVE="""(()=>{ if(!localStorage.getItem('t-native')&&!sessionStorage.getItem('t-native')) return;
 const ss=sessionStorage, cb=(o)=>setTimeout(()=>window.onBio&&onBio(o),60);
 const impl={ server:()=>location.origin, bioAvail:()=>true, bioOn:()=>!!ss.getItem('bio'),
  bioEnroll:(p)=>{ if(ss.getItem('t-cancel')) return cb({kind:'cancel'}); ss.setItem('bio',p); ss.setItem('bioN',(+ss.getItem('bioN')||0)+1); cb({kind:'enrolled'}); },
  bioUnlock:()=>{ ss.setItem('prompts',(+ss.getItem('prompts')||0)+1); const p=ss.getItem('bio'); cb(p?{kind:'pass',pass:p}:{kind:'off'}); },
  bioOff:()=>{ ss.removeItem('bio'); ss.setItem('offs',(+ss.getItem('offs')||0)+1); }, store:()=>false, torGet:()=>'{}' };
 window.GhostNative=new Proxy(impl,{get:(t,k)=>k in t?t[k]:()=>''}); })();"""
R=[]
def rep(ok,t,ev=""): R.append(bool(ok)); print(("PASS" if ok else "FAIL"),t,ev)
async def until(pg,expr,t=20000):
    for _ in range(t//250):
        try:
            if await pg.evaluate(expr): return True
        except Exception: pass
        await pg.wait_for_timeout(250)
    return False
async def menu_item(pg, text):
    await pg.evaluate("mainMenu()"); await pg.wait_for_timeout(300)
    await pg.locator("#modal-actions button", has_text=text).first.click(); await pg.wait_for_timeout(400)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    # --- browser: auto-lock choice, no fingerprint offered ---
    c=await b.new_context(viewport={"width":390,"height":844}); await c.add_init_script(CONSENT); await c.add_init_script(NATIVE); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e: errs.append(str(e)))
    await pg.goto(L+"/app"); await pg.wait_for_selector("#onboard:not(.hidden)")
    await pg.fill("#ob-name","sam"); await pg.fill("#ob-pass",P); await pg.fill("#ob-pass2",P); await pg.click("#ob-create"); await pg.wait_for_selector(".idbox",timeout=90000)
    await pg.evaluate("closeModal()"); await menu_item(pg,"Unlock & auto-lock")
    body=await pg.inner_text("#modal-body"); rep("Lock Raazdar after" in body and "Android app" in body,"Browser: auto-lock choice shown, fingerprint pointed to the Android app")
    rep(await pg.evaluate("autoLockMs()")==180000,"Default auto-lock is 3 minutes")
    await pg.select_option("#al-sel","15"); await pg.wait_for_timeout(300); rep(await pg.evaluate("autoLockMs()")==900000,"Choosing 15 minutes takes effect")
    await pg.select_option("#al-sel","0"); await pg.wait_for_timeout(300); rep(await pg.evaluate("autoLockMs()===Infinity"),"'Only when I close Raazdar' works")
    await pg.evaluate("closeModal()"); await pg.evaluate("lockNow()"); await pg.wait_for_selector("#lock:not(.hidden)")
    await pg.fill("#unlock-pass",P); await pg.click("#unlock-btn"); await until(pg,"!document.getElementById('main').classList.contains('hidden')")
    rep(await pg.evaluate("S.settings.autolock")==0,"Auto-lock choice survives locking (stored inside the encrypted vault)")
    rep(await pg.evaluate("document.getElementById('unlock-bio').classList.contains('hidden')"),"Browser: no fingerprint button on the lock screen")
    # --- Android app (stand-in) ---
    await pg.evaluate("sessionStorage.setItem('t-native','1')"); await pg.reload(); await pg.wait_for_selector("#lock:not(.hidden)")
    await pg.fill("#unlock-pass",P); await pg.click("#unlock-btn"); await until(pg,"!document.getElementById('main').classList.contains('hidden')")
    await menu_item(pg,"Unlock & auto-lock"); rep("Fingerprint or face unlock" in await pg.inner_text("#modal-body"),"App: fingerprint option offered")
    await pg.fill("#bio-pass","wrong passcode here"); await pg.locator("#modal-actions button",has_text="Turn on").click(); await pg.wait_for_timeout(2500)
    rep("not the passcode" in await pg.inner_text("#bio-err") and not await pg.evaluate("sessionStorage.getItem('bio')"),"Wrong passcode can't be stored")
    await pg.evaluate("sessionStorage.setItem('t-cancel','1')"); await pg.fill("#bio-pass",P); await pg.locator("#modal-actions button",has_text="Turn on").click(); await pg.wait_for_timeout(3000)
    rep("Cancelled" in await pg.inner_text("#bio-err") and not await pg.evaluate("sessionStorage.getItem('bio')"),"Cancelling the fingerprint saves nothing")
    await pg.evaluate("sessionStorage.removeItem('t-cancel')"); await pg.fill("#bio-pass",P); await pg.locator("#modal-actions button",has_text="Turn on").click(); await pg.wait_for_timeout(3000)
    rep(await pg.evaluate("sessionStorage.getItem('bio')")==P and await pg.evaluate("document.getElementById('modal').classList.contains('hidden')"),"Fingerprint unlock turned on")
    rep(not await pg.evaluate("Object.values(localStorage).some(v=>v.includes('river lamp'))"),"Passcode is never written to the app's own storage")
    await pg.evaluate("lockNow()"); await until(pg,"!document.getElementById('main').classList.contains('hidden')",15000)
    rep(await pg.evaluate("!document.getElementById('main').classList.contains('hidden')") and await pg.evaluate("+sessionStorage.getItem('prompts')")==1,"Locked app opens with one fingerprint touch")
    rep(await pg.evaluate("+localStorage.getItem('fails')||0")==0,"No wrong-attempt counted")
    # stale stored passcode (e.g. changed elsewhere): turned off, not counted as a wrong attempt
    await pg.evaluate("sessionStorage.setItem('bio','an old passcode 123')"); await pg.evaluate("lockNow()"); await pg.wait_for_timeout(5000)
    rep("out of date" in await pg.inner_text("#unlock-err") and not await pg.evaluate("sessionStorage.getItem('bio')") and (await pg.evaluate("+localStorage.getItem('fails')||0"))==0,"Out-of-date fingerprint passcode: switched off, no wrong attempt counted")
    await pg.fill("#unlock-pass",P); await pg.click("#unlock-btn"); await until(pg,"!document.getElementById('main').classList.contains('hidden')")
    # passcode change turns it off
    await pg.evaluate("sessionStorage.setItem('bio',%r)"%P); await menu_item(pg,"Change passcode")
    P2="north window cedar twelve"; await pg.fill("#np1",P2); await pg.fill("#np2",P2); await pg.locator("#modal-actions button",has_text="Change").click(); await pg.wait_for_timeout(6000)
    rep(not await pg.evaluate("sessionStorage.getItem('bio')"),"Changing the passcode turns fingerprint unlock off")
    # duress passcode can't be stored: only a passcode that opens the vault is accepted (checked above); erase deletes it
    await pg.evaluate("window.__off=0; GhostNative.bioOff=()=>{window.__off++}")
    await pg.evaluate("localErase()"); rep(await pg.evaluate("window.__off")>=1,"Erase / panic deletes the fingerprint key")
    rep(not errs,"No page errors",errs)
    await b.close()
  print(sum(R),"/",len(R))
asyncio.run(main())
