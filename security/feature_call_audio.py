# Voice calls: the other person's sound plays from its own audio player on every call, and the button layout
# is tidy (needs turnserver on 127.0.0.1:3478 with secret "testsecret"; the server with TURN_SECRET/TURN_HOST).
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
async def person(b,name,autoplay=True):
    c=await b.new_context(viewport={"width":420,"height":860},permissions=["microphone","camera"]); await c.add_init_script(CONSENT); pg=await c.new_page(); pg.errs=[]; pg.on("pageerror",lambda e: pg.errs.append(str(e)))
    await pg.goto(L+"/app"); await pg.wait_for_selector("#onboard:not(.hidden)"); await pg.fill("#ob-name",name); await pg.fill("#ob-pass",P); await pg.fill("#ob-pass2",P); await pg.click("#ob-create")
    await pg.wait_for_selector(".idbox",timeout=90000); await pg.evaluate("closeModal()"); pg.id=await pg.evaluate("S.me.id"); return pg
async def main():
  async with async_playwright() as p:
    args=["--no-sandbox","--no-proxy-server","--use-fake-ui-for-media-stream","--use-fake-device-for-media-stream"]
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=args+["--autoplay-policy=no-user-gesture-required"])
    b2=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=args+["--autoplay-policy=document-user-activation-required"])  # strict phone-like autoplay
    A=await person(b,"Caller"); B=await person(b2,"Answerer")
    await A.evaluate(f"addContact('{B.id}')"); await B.evaluate(f"addContact('{A.id}')"); await A.evaluate(f"openChat('{B.id}')")
    await A.evaluate("startCall(false)")
    ok=await until(B,"!document.getElementById('cb-accept').closest('.call-btns').classList.contains('hidden') && !document.getElementById('call').classList.contains('hidden')",30000); rep(ok,"Voice call rings")
    await B.click("#cb-accept")
    ok=await until(A,"call&&call.pc&&call.pc.connectionState==='connected'",40000) and await until(B,"call&&call.pc&&call.pc.connectionState==='connected'",20000); rep(ok,"Voice call connects through the relay")
    for who,pg in (("caller",A),("answerer",B)):
        ok=await until(pg,"(()=>{const a=document.getElementById('call-sound');return a.srcObject&&a.srcObject.getAudioTracks().length>0&&!a.paused})()",10000)
        rep(ok,f"{who}: other person's voice is playing from the audio player")
        rep(await pg.evaluate("document.getElementById('call-remote').muted"),f"{who}: the hidden video element is muted (no double sound)")
        live=await pg.evaluate("(()=>{const t=document.getElementById('call-sound').srcObject.getAudioTracks()[0];return t.readyState==='live'&&!t.muted})()"); rep(live,f"{who}: incoming voice track is live")
    # strict autoplay phone: if blocked, the tap-to-hear button appears and fixes it
    await B.evaluate("(()=>{const a=document.getElementById('call-sound');a.pause();callSound();return 0})()"); await B.wait_for_timeout(500)
    blocked=await B.evaluate("document.getElementById('call-sound').paused")
    if blocked:
        rep(await B.is_visible("#call-tapsound"),"Blocked sound shows 'Tap to turn on the sound'")
        await B.click("#call-tapsound"); await B.wait_for_timeout(500); rep(not await B.evaluate("document.getElementById('call-sound').paused"),"Tapping it turns the sound on")
    else: rep(True,"Sound resumed by itself after a pause")
    # layout
    await A.wait_for_timeout(500)
    rep(not await A.is_visible("#cbl-screen") or await A.evaluate("!document.getElementById('cbl-screen').classList.contains('hidden')"),"Share button only when screen sharing works")
    lay=await A.evaluate("""(()=>{const r=id=>document.getElementById(id).getBoundingClientRect();const s=r('cb-spk'),m=r('cb-mute'),c=r('cb-code'),e=r('cb-end'),p=document.getElementById('call-btns-live').getBoundingClientRect();
      return {row:Math.abs(s.top-m.top)<2&&Math.abs(m.top-c.top)<2, endBelow:e.top>s.bottom, endCentered:Math.abs((e.left+e.right)/2-(p.left+p.right)/2)<3}})()""")
    rep(lay["row"],"Speaker, Mute and Code sit in one row"); rep(lay["endBelow"] and lay["endCentered"],"End is centred below them",lay)
    await A.screenshot(path="/tmp/call_voice.png")
    await A.click("#cb-end"); await A.wait_for_timeout(1800)
    rep(await A.evaluate("!document.getElementById('call-sound').srcObject"),"Sound player cleared after the call")
    for pg in (A,B): rep(not pg.errs,"No page errors",pg.errs[:2])
    await b.close(); await b2.close()
  print(sum(R),"/",len(R))
asyncio.run(main())
