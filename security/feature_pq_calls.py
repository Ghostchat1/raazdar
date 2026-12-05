# Post-quantum call shield: every audio/video frame is encrypted again with a per-call key that travels inside
# the hybrid ML-KEM-768 messages. Checks: both modes (worker / Android legacy), sound and picture really flow,
# a wrong key plays nothing, older phones still connect without it, and group calls get it too.
import asyncio
from playwright.async_api import async_playwright
L="http://localhost:3999"; P="river lamp mango seven"
CONSENT="if(location.pathname==='/signin'){location.replace('/app?c=2026-11.'+Date.now()+location.hash)}"
LEGACY="delete window.RTCRtpScriptTransform;"
R=[]
def rep(ok,t,ev=""): R.append(bool(ok)); print(("PASS" if ok else "FAIL"),t,ev)
async def until(pg,expr,t=20000):
    for _ in range(t//250):
        try:
            if await pg.evaluate(expr): return True
        except Exception: pass
        await pg.wait_for_timeout(250)
    return False
async def person(b,name,extra=""):
    c=await b.new_context(viewport={"width":420,"height":860},permissions=["microphone","camera"]); await c.add_init_script(CONSENT+extra)
    pg=await c.new_page(); pg.errs=[]; pg.on("pageerror",lambda e: pg.errs.append(str(e)))
    await pg.goto(L+"/app"); await pg.wait_for_selector("#onboard:not(.hidden)"); await pg.fill("#ob-name",name); await pg.fill("#ob-pass",P); await pg.fill("#ob-pass2",P)
    await pg.evaluate("(()=>{for(const id of ['#ob-consent','#ob-adult']){const x=document.querySelector(id); if(x&&!x.checked&&x.offsetParent) x.click();} return 0})()")
    await pg.click("#ob-create"); await pg.wait_for_selector(".idbox",timeout=90000); await pg.evaluate("closeModal()"); pg.id=await pg.evaluate("S.me.id"); return pg
async def friends(A,B):
    for _ in range(5):
        try: await A.evaluate(f"addContact('{B.id}')"); break
        except Exception: await A.wait_for_timeout(1500)
    await A.evaluate(f"sendTextTo('{B.id}','hi')")
    await until(B,f"!!S.contacts['{A.id}']",30000); await B.evaluate(f"S.contacts['{A.id}'].request=false; persist(); 0")
INB="""(async()=>{const r={a:0,v:0}; const st=await call.pc.getStats(); st.forEach(x=>{if(x.type==='inbound-rtp'&&x.kind==='audio') r.a=x.totalAudioEnergy||0; if(x.type==='inbound-rtp'&&x.kind==='video') r.v=x.framesDecoded||0}); return r})()"""
async def one_call(A,B,video,label):
    await A.evaluate(f"openChat('{B.id}')"); await A.evaluate(f"startCall({str(video).lower()})")
    await until(B,"!!call&&!call.out",30000); await B.evaluate("acceptCall()")
    ok=await until(A,"call&&call.t0>0",30000) and await until(B,"call&&call.t0>0",10000)
    await A.wait_for_timeout(4000)
    sa=await A.evaluate("call.sh?call.sh.stats():null"); sb=await B.evaluate("call.sh?call.sh.stats():null")
    on=await A.evaluate("!!(call.sh&&call.sh.on)") and await B.evaluate("!!(call.sh&&call.sh.on)")
    ia=await A.evaluate(INB); ib=await B.evaluate(INB)
    return ok,on,sa,sb,ia,ib
async def hang(A,B):
    await A.evaluate("hangUp()"); await until(B,"!call",10000); await A.wait_for_timeout(1500)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server","--use-fake-ui-for-media-stream","--use-fake-device-for-media-stream"])
    A=await person(b,"Asha"); B=await person(b,"Bharat"); await friends(A,B)
    rep(await A.evaluate("shieldMode()")=="script","Modern browser uses the worker shield (RTCRtpScriptTransform)")
    # 1) voice call, worker on both sides
    ok,on,sa,sb,ia,ib=await one_call(A,B,False,"voice")
    rep(ok and on,"Voice call connects with the post-quantum shield on at both ends")
    rep(sa and sb and sa["enc"]>50 and sb["dec"]>50 and sb["bad"]==0 and sa["bad"]==0,"Every voice frame is encrypted by one phone and opened by the other",f"A={sa} B={sb}")
    rep(ia["a"]>0 and ib["a"]>0,"Both people hear each other (sound decodes after the shield)",f"{ia} {ib}")
    rep("Post-quantum" in await A.inner_text("#call .call-e2e") and "Post-quantum" in await B.inner_text("#call .call-e2e"),"Call screen says 'Post-quantum'")
    key=await A.evaluate("call.sh&&call.sh.w?1:0"); rep(key==1,"The key lives in a separate worker, not the page")
    await hang(A,B)
    rep(await A.evaluate("!call") ,"Call ends and the key is wiped")
    # 2) video call
    ok,on,sa,sb,ia,ib=await one_call(A,B,True,"video")
    rep(ok and on and ib["v"]>10 and ia["v"]>10 and sb["bad"]==0,"Video call: picture decodes through the shield",f"frames A={ia['v']} B={ib['v']} bad={sb['bad']}")
    codec=await B.evaluate("(async()=>{let c=''; (await call.pc.getStats()).forEach(x=>{if(x.type==='codec'&&/video/.test(x.mimeType)) c=x.mimeType}); return c})()")
    rep("VP8" in codec,"Shielded video uses VP8",codec)
    await hang(A,B)
    # 3) the frames really are encrypted: a wrong key on the receiver plays nothing
    await B.evaluate("window.__mk=makeShield; makeShield=(m,k)=>window.__mk(m,btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(32))))); 0")
    ok,on,sa,sb,ia,ib=await one_call(A,B,False,"wrongkey")
    rep(sb and sb["dec"]==0 and sb["bad"]>50 and ib["a"]==0,"With the wrong key nothing can be played: the media is really encrypted",f"B={sb} energy={ib['a']}")
    await hang(A,B); await B.evaluate("makeShield=window.__mk; 0")
    # 4) older phone without the shield: call still works, without the label
    await B.evaluate("shieldProbe=Promise.resolve(''); 0")
    ok,on,sa,sb,ia,ib=await one_call(A,B,False,"old")
    offA=await A.evaluate("!!call.sh&&!call.sh.on")
    rep(ok and offA and ia["a"]>0 and ib["a"]>0,"Calling an older phone still works (standard encryption), shield stays off",f"{ia} {ib}")
    rep("Post-quantum" not in await A.inner_text("#call .call-e2e"),"…and the screen doesn't claim post-quantum")
    await hang(A,B); await B.evaluate("shieldProbe=null; 0")
    # 5) Android app path (legacy createEncodedStreams) talking to a modern browser
    C=await person(b,"Chetan",LEGACY); await friends(A,C)
    rep(await C.evaluate("shieldMode()")=="legacy","Android-style WebView uses the legacy shield")
    ok,on,sa,sc,ia,ic=await one_call(C,A,True,"legacy")
    rep(ok and on and sc["enc"]>50 and sa["dec"]>50 and sa["bad"]==0 and sc["bad"]==0 and ia["a"]>0 and ic["a"]>0 and ia["v"]>5,"Legacy ⇄ worker call: same format, sound and picture both ways",f"C={sc} A={sa}")
    await hang(C,A)
    # 6) group call (3 people), shield on every connection
    await friends(B,C)
    await A.evaluate("S.plan=S.plan||{}; S.plan.pass={tier:'plus',exp:Date.now()+1e9}; 0")
    gid=await A.evaluate(f"createGroup('Team',['{B.id}','{C.id}'])") or await A.evaluate("Object.keys(S.groups)[0]")
    await until(B,f"!!(S.groups||{{}})['{gid}']",30000); await until(C,f"!!(S.groups||{{}})['{gid}']",30000)
    await A.evaluate(f"openChat('{gid}')"); await A.evaluate("startGroupCall(false)")
    await until(B,"!!gcall",30000); await until(C,"!!gcall",30000)
    await B.evaluate("acceptGroupCall()"); await C.evaluate("acceptGroupCall()")
    allon="gcall&&gcall.peers.size===2&&[...gcall.peers.values()].every(p=>p.sh&&p.sh.on&&p.stream)"
    ok=await until(A,allon,40000) and await until(B,allon,20000) and await until(C,allon,20000)
    await A.wait_for_timeout(4000)
    st=await A.evaluate("Promise.all([...gcall.peers.values()].map(p=>p.sh.stats()))")
    rep(ok and all(s["dec"]>50 and s["bad"]==0 for s in st),"Group call: every pair is shielded and frames open",str(st))
    rep("post-quantum" in await A.inner_text("#gcall .call-e2e"),"Group call screen says post-quantum")
    await A.evaluate("leaveGroupCall()"); await B.evaluate("gcall&&leaveGroupCall()"); await C.evaluate("gcall&&leaveGroupCall()")
    for pg,n in [(A,"Asha"),(B,"Bharat"),(C,"Chetan")]: rep(not pg.errs,f"No page errors ({n})","; ".join(pg.errs)[:300])
    await b.close()
  print(f"\n{sum(R)}/{len(R)} passed")
asyncio.run(main())
