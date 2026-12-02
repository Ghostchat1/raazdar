# Calls: "Calling…" until the other phone rings, then "Ringing…"; camera/microphone asked on the call screen,
# a clear help box (over the call screen) when they're refused, Try again works, video without camera -> voice.
# Needs turnserver on 127.0.0.1:3478 (secret "testsecret") and the server with TURN_SECRET/TURN_HOST.
import asyncio
from playwright.async_api import async_playwright
L="http://localhost:3999"; P="river lamp mango seven"
CONSENT="if(location.pathname==='/signin'){location.replace('/app?c=2026-11.'+Date.now()+location.hash)}"
R=[]
def rep(ok,t,ev=""): R.append(bool(ok)); print(("PASS" if ok else "FAIL"),t,ev)
async def until(pg,expr,t=20000):
    for _ in range(t//250):
        try:
            if await pg.evaluate(expr): return True
        except Exception: pass
        await pg.wait_for_timeout(250)
    return False
async def person(b,name,perms):
    c=await b.new_context(viewport={"width":420,"height":860},permissions=perms); await c.add_init_script(CONSENT); pg=await c.new_page(); pg.errs=[]; pg.on("pageerror",lambda e: pg.errs.append(str(e))); pg.ctx=c
    await pg.goto(L+"/app"); await pg.wait_for_selector("#onboard:not(.hidden)"); await pg.fill("#ob-name",name); await pg.fill("#ob-pass",P); await pg.fill("#ob-pass2",P); await pg.click("#ob-create")
    await pg.wait_for_selector(".idbox",timeout=90000); await pg.evaluate("closeModal()"); pg.id=await pg.evaluate("S.me.id"); return pg
async def main():
  async with async_playwright() as p:
    args=["--no-sandbox","--no-proxy-server","--use-fake-device-for-media-stream","--autoplay-policy=no-user-gesture-required"]
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=args)
    A=await person(b,"Caller",["microphone","camera"]); B=await person(b,"NoPerms",[])
    await A.evaluate(f"addContact('{B.id}')"); await B.evaluate(f"addContact('{A.id}')")
    await A.evaluate(f"openChat('{B.id}')")
    await A.evaluate("(()=>{startCall(false);return 0})()")
    ok=await until(B,"call && !call.out && document.getElementById('call').classList.contains('ringing')",30000); rep(ok,"Other phone rings")
    ok=await until(A,"document.getElementById('call-status').textContent.trim()==='Ringing…'",15000); rep(ok,"Caller switches to 'Ringing…' once it rings",await A.inner_text("#call-status"))
    # --- B accepts without microphone permission
    await B.click("#cb-accept"); await B.wait_for_timeout(2500)
    vis=await B.evaluate("!document.getElementById('modal').classList.contains('hidden') && document.getElementById('modal').classList.contains('over-call') && getComputedStyle(document.getElementById('modal')).zIndex>getComputedStyle(document.getElementById('call')).zIndex")
    rep(vis,"Refused microphone: a help box appears ON TOP of the call screen")
    t=await B.inner_text("#modal")
    rep("Allow the microphone" in t and "Try again" in t,"Help says what to allow and offers 'Try again'",t[:60].replace("\n"," "))
    rep(await B.evaluate("call && !call.t0 && !document.getElementById('call-btns-in').classList.contains('hidden')"),"Call keeps waiting with Accept still on screen (not declined)")
    rep("Allow the microphone" in await B.inner_text("#call-status"),"Call screen says 'Allow the microphone, then tap Accept'")
    rep(await A.evaluate("call && !call.t0"),"Caller is still ringing (not told 'declined')")
    await B.ctx.grant_permissions(["microphone"],origin=L)
    await B.click("#modal button:has-text('Try again')")
    ok=await until(A,"call&&call.pc&&call.pc.connectionState==='connected'",40000) and await until(B,"call&&call.pc&&call.pc.connectionState==='connected'",20000)
    rep(ok,"After allowing, 'Try again' connects the call")
    await A.evaluate("hangUp()"); await A.wait_for_timeout(2000)
    # --- video call, B has the microphone but not the camera -> voice
    await A.evaluate("(()=>{startCall(true);return 0})()")
    await until(B,"call && !call.out && document.getElementById('call').classList.contains('ringing')",30000); await B.click("#cb-accept")
    ok=await until(B,"call&&call.pc&&call.pc.connectionState==='connected'",40000)
    rep(ok,"Video call with the camera refused still connects")
    rep(await B.evaluate("call && call.video===false && call.stream.getVideoTracks().length===0"),"…as a voice call on that phone")
    rep("voice call" in (await B.evaluate("document.getElementById('toast').textContent")),"…and says why")
    await A.evaluate("hangUp()"); await A.wait_for_timeout(1000)
    # --- other phone offline: stays "Calling…"
    await B.ctx.set_offline(True); await B.wait_for_timeout(1500)
    await A.evaluate("(()=>{startCall(false);return 0})()")
    await until(A,"call&&call.id",15000); await A.wait_for_timeout(5000)
    rep((await A.inner_text("#call-status")).strip()=="Calling…","Other phone offline: caller sees 'Calling…' (not 'Ringing…')",await A.inner_text("#call-status"))
    await A.evaluate("hangUp()")
    rep(not A.errs and not B.errs,"No errors",(A.errs+B.errs)[:2])
    await b.close()
  print(f"{sum(R)}/{len(R)} passed")
asyncio.run(main())
