# Calls on iPhone: voice calls play the other person's voice from the audio player (not a hidden video with a
# blank picture, which iPhone never starts), video calls keep sound with the picture, and real sound flows.
# Needs turnserver on 127.0.0.1:3478 (secret "testsecret") and the server with TURN_SECRET/TURN_HOST.
import asyncio
from playwright.async_api import async_playwright
L="http://localhost:3999"; P="river lamp mango seven"
CONSENT="if(location.pathname==='/signin'){location.replace('/app?c=2026-11.'+Date.now()+location.hash)}"
IPH="Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1"
AND="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36"
R=[]
def rep(ok,t,ev=""): R.append(bool(ok)); print(("PASS" if ok else "FAIL"),t,ev)
async def until(pg,expr,t=20000):
    for _ in range(t//250):
        try:
            if await pg.evaluate(expr): return True
        except Exception: pass
        await pg.wait_for_timeout(250)
    return False
async def person(b,name,ua,perms=["microphone","camera"]):
    c=await b.new_context(viewport={"width":390,"height":844},user_agent=ua,permissions=perms); await c.add_init_script(CONSENT); pg=await c.new_page(); pg.errs=[]; pg.on("pageerror",lambda e: pg.errs.append(str(e)))
    await pg.goto(L+"/app"); await pg.wait_for_selector("#onboard:not(.hidden)"); await pg.fill("#ob-name",name); await pg.fill("#ob-pass",P); await pg.fill("#ob-pass2",P); await pg.click("#ob-create")
    await pg.wait_for_selector(".idbox",timeout=90000); await pg.evaluate("closeModal()"); pg.id=await pg.evaluate("S.me.id"); return pg
# Is real sound arriving in the stream the given player is playing? (measures the level of the incoming voice)
LEVEL="""(async(sel)=>{const el=document.querySelector(sel); if(!el||!el.srcObject) return -1; const tr=el.srcObject.getAudioTracks()[0]; if(!tr) return -2;
 const ac=new AudioContext(); const src=ac.createMediaStreamSource(new MediaStream([tr])); const an=ac.createAnalyser(); an.fftSize=2048; src.connect(an);
 const buf=new Float32Array(an.fftSize); let peak=0; for(let i=0;i<20;i++){ await new Promise(r=>setTimeout(r,50)); an.getFloatTimeDomainData(buf); for(const x of buf) peak=Math.max(peak,Math.abs(x)); }
 ac.close(); return peak; })"""
async def call(A,B,video,label,expectBvideo=True):
    await A.evaluate(f"openChat('{B.id}')"); await A.evaluate(f"(()=>{{startCall({str(video).lower()});return 0}})()")
    ok=await until(B,"call && !call.out && document.getElementById('call').classList.contains('ringing')",30000)
    await B.click("#cb-accept")
    ok=await until(A,"call&&call.pc&&call.pc.connectionState==='connected'",40000) and await until(B,"call&&call.pc&&call.pc.connectionState==='connected'",20000)
    rep(ok,f"{label}: call connects"); await A.wait_for_timeout(2500)
    return ok
async def check_side(pg,who,expect_el):
    el="#call-sound" if expect_el=="audio" else "#call-remote"; other="#call-remote" if expect_el=="audio" else "#call-sound"
    st=await pg.evaluate(f"(()=>{{const e=document.querySelector('{el}'),o=document.querySelector('{other}');return {{has:!!(e.srcObject&&e.srcObject.getAudioTracks().length),paused:e.paused,muted:e.muted,otherAudible:o.srcObject? !o.muted && !o.paused : false, chosen: soundEl().id}}}})()")
    rep(st["has"] and not st["paused"] and not st["muted"],f"{who}: voice plays from the {'audio player' if expect_el=='audio' else 'video picture'}",st)
    rep(not st["otherAudible"],f"{who}: no second copy of the sound playing")
    lvl=await pg.evaluate(LEVEL,el); rep(lvl>0.01,f"{who}: real sound is arriving (level {lvl:.3f})")
async def hang(A,B):
    await A.evaluate("hangUp()"); await until(A,"!call",10000); await until(B,"!call",10000); await A.wait_for_timeout(1500)
async def main():
  async with async_playwright() as p:
    args=["--no-sandbox","--no-proxy-server","--use-fake-ui-for-media-stream","--use-fake-device-for-media-stream","--autoplay-policy=no-user-gesture-required"]
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=args)
    I=await person(b,"iPhone",IPH); A=await person(b,"Android",AND); I2=await person(b,"iPhone2",IPH)
    rep(await I.evaluate("IS_IOS===true") and await A.evaluate("IS_IOS===false"),"Phones recognised (iPhone vs Android)")
    for x,y in ((I,A),(A,I),(I,I2),(I2,I)):
        await x.evaluate(f"addContact('{y.id}')")
    await I.wait_for_timeout(1000)
    # 1. iPhone calls Android, voice
    if await call(I,A,False,"iPhone → Android voice"):
        await check_side(I,"iPhone (voice)","audio"); await check_side(A,"Android (voice)","audio")
        rep(await I.evaluate("!document.getElementById('call-remote').srcObject.getVideoTracks().length"),"iPhone: no fake blank picture added any more")
        for pg,who,want in ((A,"Android browser","Get the Raazdar app"),(I,"iPhone Safari","Control Centre")):
            await pg.evaluate("(()=>{webOuts=null;return 0})()")
            if True:
                await pg.evaluate("toggleSpeaker()"); await pg.wait_for_timeout(300)
                t=await pg.inner_text("#modal") if await pg.locator("#modal:not(.hidden)").count() else ""
                over=await pg.evaluate("getComputedStyle(document.getElementById('modal')).zIndex>getComputedStyle(document.getElementById('call')).zIndex")
                rep(want in t and over,f"{who}: Speaker button explains what to do (on top of the call screen)",t[:60].replace("\n"," "))
                await pg.evaluate("closeModal()")
                rep(await pg.evaluate("call && call.pc.connectionState==='connected' && !document.getElementById('call-sound').paused"),f"{who}: call and sound carry on after the help")
    await hang(I,A)
    # 2. Android calls iPhone, voice (iPhone answers)
    if await call(A,I,False,"Android → iPhone voice"):
        await check_side(I,"iPhone answering (voice)","audio")
    await hang(A,I)
    # 3. iPhone ↔ iPhone voice
    if await call(I,I2,False,"iPhone → iPhone voice"):
        await check_side(I,"iPhone 1 (voice)","audio"); await check_side(I2,"iPhone 2 (voice)","audio")
    await hang(I,I2)
    # 4. iPhone video call: sound stays with the picture (loudspeaker), picture plays
    if await call(I,A,True,"iPhone → Android video"):
        await check_side(I,"iPhone (video)","video"); await check_side(A,"Android (video)","audio")
        rep(await I.evaluate("(()=>{const v=document.getElementById('call-remote');return v.srcObject.getVideoTracks().length>0 && v.videoWidth>0})()"),"iPhone: the other person's picture is showing")
    await hang(I,A)
    # 5. video call where the other phone has no camera allowed -> it goes voice; the iPhone must still hear it
    b2=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server","--use-fake-device-for-media-stream","--autoplay-policy=no-user-gesture-required"])  # really refuses the camera
    N=await person(b2,"NoCam",AND,["microphone"]); await N.evaluate(f"addContact('{I.id}')"); await I.evaluate(f"addContact('{N.id}')"); await I.wait_for_timeout(800)
    if await call(I,N,True,"iPhone video → phone without camera"):
        rep(await N.evaluate("call && call.video===false"),"The other phone carried on as voice (camera refused)")
        await check_side(I,"iPhone (their camera off)","audio")
    await hang(I,N)
    # 6. after the call
    rep(await I.evaluate("!document.getElementById('call-sound').srcObject && !document.getElementById('call-remote').srcObject"),"Players cleared after the call")
    for pg,n in ((I,"iPhone"),(A,"Android"),(I2,"iPhone2"),(N,"NoCam")): rep(not pg.errs,f"No errors on {n}",pg.errs[:2])
    await b.close()
  print(f"{sum(R)}/{len(R)} passed")
asyncio.run(main())
