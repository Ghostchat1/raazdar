import asyncio, types
_src=open('/home/claude/test/native.py').read().replace('asyncio.run(main())','')
N=types.ModuleType('native'); exec(compile(_src,'native.py','exec'),N.__dict__)
from playwright.async_api import async_playwright
STUB = N.STUB.replace("meshVisible:()=>{} };", """meshVisible:()=>{}, callAudio:()=>{}, ring:()=>{},
  torGet:()=>JSON.stringify(window.__tor), torSet:(on)=>{window.__calls.push('torSet:'+on); window.__tor.on=on; window.__tor.status=on?'STARTING':'OFF'; setTimeout(()=>{window.__tor.status=on?'ON':'OFF'; onTorStatus(window.__tor.status)},on?800:300)} };
 window.__tor={available:true,on:true,status:'ON'};""")
L="http://localhost:3999"; P=N.P
CONSENT="if(location.pathname==='/signin'){location.replace('/app?c=2026-11.'+Date.now()+(location.search?'&'+location.search.slice(1):'')+location.hash)}"
R=[]
def rep(ok,t,ev=""): R.append(bool(ok)); print(("PASS" if ok else "FAIL"),t,ev)
async def until(pg,expr,arg=None,t=20000):
    for _ in range(t//250):
        try:
            if await pg.evaluate(expr,arg): return True
        except Exception: pass
        await pg.wait_for_timeout(250)
    return False
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--use-fake-ui-for-media-stream","--use-fake-device-for-media-stream","--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessSendPreflights,PrivateNetworkAccessRespectPreflightResults,BlockInsecurePrivateNetworkRequests"])
    errs=[]
    ca=await b.new_context(viewport={"width":390,"height":780}, permissions=["microphone","camera"]); await ca.route(N.APP+"/**",N.route); await ca.add_init_script(STUB)
    A=await ca.new_page(); A.on("pageerror",lambda e: errs.append(str(e)))
    await A.goto(N.APP+"/"); await A.wait_for_selector("#ob-server-wrap:not(.hidden)")
    await A.fill("#ob-server",N.SERVER); await A.check("#ob-consent"); await A.check("#ob-adult"); await A.fill("#ob-name","Asha"); await A.fill("#ob-pass",P); await A.fill("#ob-pass2",P); await A.click("#ob-create")
    await A.wait_for_selector(".idbox",timeout=90000); a=(await A.inner_text(".idbox")).strip(); await A.click("#modal-actions button:has-text('Close')")
    cb=await b.new_context(viewport={"width":390,"height":780}, permissions=["microphone","camera"]); await cb.add_init_script(CONSENT); B=await cb.new_page(); B.on("pageerror",lambda e: errs.append(str(e)))
    await B.goto(L+"/app"); await B.wait_for_selector("#onboard:not(.hidden)"); await B.fill("#ob-name","Bilal"); await B.fill("#ob-pass",P); await B.fill("#ob-pass2",P); await B.click("#ob-create"); await B.wait_for_selector(".idbox",timeout=90000)
    bb=(await B.inner_text(".idbox")).strip(); await B.click("#modal-actions button:has-text('Close')")
    await B.evaluate("id=>addContact(id)",a); await B.wait_for_timeout(800); await B.evaluate("id=>{openChat(id)}",a); await B.fill("#msg-input","hi"); await B.click("#composer .send")
    rep(await until(A,"id=>!!S.contacts[id]",bb),"Message arrives while Hide my IP is on")
    await A.evaluate("id=>{S.contacts[id].request=false; openChat(id)}",bb)
    await A.evaluate("callNow(false)")
    body=await A.inner_text("#modal-body")
    rep("other person never sees your IP" in body,"Tapping Call offers to turn Tor off for this call",body[:80])
    await A.click("#modal-actions button:has-text('Turn off for this call')")
    rep(await until(B,"()=>!!call && !call.out",None,25000),"Bilal's phone rings")
    rep("torSet:false" in await A.evaluate("__calls"),"Hide my IP switched off only after asking")
    await B.evaluate("acceptCall()")
    rep(await until(A,"()=>!!call && !!call.t0",None,25000),"Call connects")
    await A.evaluate("endCall('Call ended')")
    rep(await until(A,"()=>__calls.filter(x=>x==='torSet:true').length==1",None,8000),"Hide my IP turns back on by itself when the call ends")
    rep(await until(A,"()=>__tor.on && ready && dropReady",None,10000),"App reconnects through Tor")
    # cancel path: nothing changes
    n=len(await A.evaluate("__calls")); await A.evaluate("callNow(true)"); await A.click("#modal-actions button:has-text('Cancel')"); await A.wait_for_timeout(500)
    rep(len(await A.evaluate("__calls"))==n and await A.evaluate("__tor.on"),"Cancel leaves Hide my IP on")
    rep(not errs,"No page errors",str(errs[:3]))
    print(f"{sum(R)}/{len(R)} passed"); await b.close()
asyncio.run(main())
