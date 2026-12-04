# End-to-end workflow for Free and Plus users: chat basics, calls, then each Plus feature
# (locked on Free with an upsell, working after buying Plus). Test server on :3999.
import asyncio, json, re, hmac, hashlib, urllib.request
from playwright.async_api import async_playwright
L="http://localhost:3999"; P="river lamp mango seven"; SECRET=b"testsecret"
CONSENT="if(location.pathname==='/signin'){location.replace('/app?c=2026-11.'+Date.now()+location.hash)}"
R=[]
def rep(ok,t,ev=""): R.append(bool(ok)); print(("PASS" if ok else "FAIL"),t,ev)
class NoRedir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k): return None
def pay(plan, seats=1):
    op=urllib.request.build_opener(NoRedir)
    try: op.open(L+f"/buy?plan={plan}&seats={seats}")
    except urllib.error.HTTPError as e: loc=e.headers["Location"]
    lid=re.search(r"/i/(plink_\w+)",loc).group(1); ref=re.search(r"ref=(\w+)",loc).group(1)
    pid="pay_"+ref[-10:]; sig=hmac.new(SECRET,f"{lid}|{ref}|paid|{pid}".encode(),hashlib.sha256).hexdigest()
    html=urllib.request.urlopen(f"{L}/paid?razorpay_payment_id={pid}&razorpay_payment_link_id={lid}&razorpay_payment_link_reference_id={ref}&razorpay_payment_link_status=paid&razorpay_signature={sig}").read().decode()
    return f"{L}/paid?razorpay_payment_id={pid}&razorpay_payment_link_id={lid}&razorpay_payment_link_reference_id={ref}&razorpay_payment_link_status=paid&razorpay_signature={sig}"
async def until(pg,expr,t=20000):
    for _ in range(t//250):
        try:
            if await pg.evaluate(expr): return True
        except Exception: pass
        await pg.wait_for_timeout(250)
    return False
async def person(b,name):
    c=await b.new_context(viewport={"width":420,"height":860},permissions=["microphone","camera"]); await c.add_init_script(CONSENT)
    pg=await c.new_page(); pg.errs=[]; pg.on("pageerror",lambda e: pg.errs.append(str(e)))
    await pg.goto(L+"/app"); await pg.wait_for_selector("#onboard:not(.hidden)"); await pg.fill("#ob-name",name); await pg.fill("#ob-pass",P); await pg.fill("#ob-pass2",P)
    await pg.evaluate("(()=>{for(const id of ['#ob-consent','#ob-adult']){const x=document.querySelector(id); if(x&&!x.checked&&x.offsetParent) x.click();} return 0})()")
    await pg.click("#ob-create"); await pg.wait_for_selector(".idbox",timeout=90000); await pg.evaluate("closeModal()"); pg.id=await pg.evaluate("S.me.id"); return pg
async def title(pg): return (await pg.inner_text("#modal-title")).strip() if await pg.evaluate("!document.getElementById('modal').classList.contains('hidden')") else ""
async def gated(pg, js, label, plus):
    await pg.evaluate("closeModal(); 0"); await pg.evaluate(f"(()=>{{ {js}; return 0 }})()"); await pg.wait_for_timeout(400)
    t=await title(pg); up=("Raazdar Plus" in t)
    if plus: rep(not up and t!="", f"Plus: {label} opens", t)
    else: rep(up, f"Free: {label} shows the Plus offer", t)
    await pg.evaluate("closeModal(); 0")
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server","--use-fake-ui-for-media-stream","--use-fake-device-for-media-stream"])
    A=await person(b,"Asha"); B=await person(b,"Bharat"); C=await person(b,"Chetan")
    rep(await A.evaluate("planLocal().tier")=="free","New account starts on Free")
    # ---------- FREE: messaging basics
    await A.evaluate(f"addContact('{B.id}')"); await A.evaluate(f"sendTextTo('{B.id}','Namaste Bharat')")
    ok=await until(B,f"msgs('{A.id}').some(m=>m.text==='Namaste Bharat')",30000); rep(ok,"Free: text message delivered", "" if ok else await A.evaluate(f"JSON.stringify(msgs('{B.id}'))")+await B.evaluate(f"JSON.stringify(msgs('{A.id}'))"))
    rep(await B.evaluate(f"!!S.contacts['{A.id}'].request"),"Free: first message from a new person arrives as a request")
    await B.evaluate(f"S.contacts['{A.id}'].request=false; sendTextTo('{A.id}','Ji, namaste')")
    ok=await until(A,f"msgs('{B.id}').some(m=>m.text==='Ji, namaste')",30000); rep(ok,"Free: reply delivered back")
    await A.evaluate(f"(()=>{{const m=msgs('{B.id}').find(x=>x.me&&x.text==='Namaste Bharat'); sendCtl('{B.id}',{{k:'edit',mid:rid(),ref:m.mid,text:'Namaste Bharat ji',name:S.me.name}}); m.text='Namaste Bharat ji'; return 0}})()")
    ok=await until(B,f"msgs('{A.id}').some(m=>m.text==='Namaste Bharat ji'&&m.edited)",15000) or await until(B,f"msgs('{A.id}').some(m=>m.text==='Namaste Bharat ji')",3000); rep(ok,"Free: edit reaches the other person")
    await B.evaluate(f"(()=>{{const m=msgs('{A.id}').find(x=>/Namaste/.test(x.text||'')); react('{A.id}',m,'👍'); return 0}})()")
    ok=await until(A,f"msgs('{B.id}').some(m=>m.rx&&JSON.stringify(m.rx).includes('👍'))",15000); rep(ok,"Free: reaction reaches the sender")
    await A.evaluate(f"(()=>{{const m=msgs('{B.id}').find(x=>x.me&&/Namaste/.test(x.text||'')); deleteForAll('{B.id}',m); return 0}})()")
    ok=await until(B,f"msgs('{A.id}').some(m=>m.deleted)&&!msgs('{A.id}').some(m=>/Namaste Bharat/.test(m.text||''))",15000); rep(ok,"Free: delete for everyone works")
    PNG="iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAFklEQVR4nGP8z8DAwMDAxMDAwMDAAAANHQEDasKb6QAAAABJRU5ErkJggg=="
    await A.evaluate(f"sendKind('{B.id}','img',{{data:'{PNG}',w:2,h:2}})")
    ok=await until(B,f"msgs('{A.id}').some(m=>m.kind==='img')",30000); rep(ok,"Free: photo delivered")
    # Free group
    await A.evaluate(f"addContact('{C.id}')"); gid=await A.evaluate(f"createGroup('Ghar',['{B.id}','{C.id}'])")
    gid=gid or await A.evaluate("Object.keys(S.groups)[0]")
    ok=await until(C,"Object.values(S.groups||{}).some(g=>g.name==='Ghar')",30000); rep(ok,"Free: group created and members added")
    await A.evaluate(f"sendTextTo('{gid}','Sab theek?')")
    ok=await until(C,"Object.keys(S.groups||{}).some(g=>msgs(g).some(m=>m.text==='Sab theek?'))",30000); rep(ok,"Free: group message delivered")
    # Free 1:1 call
    await A.evaluate(f"openChat('{B.id}')"); await A.evaluate("startCall(false)")
    ok=await until(B,"!!(typeof call!=='undefined'&&call)||!document.getElementById('call').classList.contains('hidden')",30000); rep(ok,"Free: voice call rings the other person")
    await B.evaluate("acceptCall()"); ok=await until(A,"call&&call.pc&&['connected','completed'].includes(call.pc.iceConnectionState)",30000)
    rep(ok,"Free: voice call connects")
    await A.evaluate("typeof endCall==='function'&&endCall(); 0"); await A.wait_for_timeout(1500)
    # Free limits -> upsell
    await A.evaluate(f"openChat('{B.id}')")
    await gated(A,"themeDialog(); document.querySelectorAll('#modal button, .menu button, .menu-item').forEach(x=>{if(/Blue|Green|Purple|Rose|Teal/.test(x.textContent)&&!window.__t){window.__t=1;x.click()}})","app colours",False)
    await gated(A,"exportChat()","export chat",False)
    await gated(A,"scheduleDialog()","scheduled message",False)
    await gated(A,f"remindDialog(msgs('{B.id}')[0])","reminder",False)
    await gated(A,"folderDialog()","chat folders",False)
    await gated(A,"guestLinkDialog()","guest link",False)
    await A.evaluate(f"openChat('{gid}')"); await gated(A,"startGroupCall(false)","group call",False)
    await A.evaluate(f"openChat('{B.id}')")
    await gated(A,"for(const c of Object.values(S.contacts)) c.pinned=0; Object.values(S.groups||{}).forEach(g=>g.pinned=0); const xs=[...Object.values(S.contacts),...Object.values(S.groups||{})]; for(let i=0;i<4&&i<xs.length;i++) togglePin(xs[i]); for(let i=0;i<4;i++){S.contacts['Z'+i]={id:'Z'+i,name:'z'}}; for(const k of Object.keys(S.contacts)) if(!S.contacts[k].pinned) togglePin(S.contacts[k])","4th pinned chat",False)
    await A.evaluate("for(let i=0;i<4;i++) delete S.contacts['Z'+i]; for(const c of Object.values(S.contacts)) c.pinned=0; persist(); 0")
    rep(await A.evaluate("lim().file")==25*1048576 and await A.evaluate("lim().group")==32,"Free: limits are 25 MB files, 32-person groups")
    # ---------- buy Plus
    pp=await A.context.new_page(); await pp.goto(pay("plus-1")); await pp.wait_for_selector(".paycode",timeout=30000)
    code=(await pp.inner_text(".paycode")).strip(); await pp.close(); rep(len(code)>20,"Plus: after payment the device makes its private Plus code (blind-signed)",code[:12])
    r=await A.evaluate(f"redeem({json.dumps(code)})"); await A.wait_for_timeout(800)
    ok=await until(A,"hasPlus()&&planLocal().tier==='plus'",20000); rep(ok,"Plus: code activates Plus",str(r)[:60])
    rep(await A.evaluate("lim().file")==64*1048576 and await A.evaluate("lim().group")==256,"Plus: limits become 64 MB files, 256-person groups")
    await A.evaluate("closeModal(); 0")
    await A.evaluate(f"openChat('{B.id}')")
    await gated(A,"exportChat()","export chat",True)
    await gated(A,"scheduleDialog()","scheduled message",True)
    await gated(A,f"remindDialog(msgs('{B.id}').find(m=>!m.sys))","reminder",True)
    await gated(A,"folderDialog()","chat folders",True)
    await gated(A,"guestLinkDialog()","guest link",True)
    await A.evaluate("S.settings.theme='sapphire'; applyTheme(); 0")
    rep(await A.evaluate("!!document.documentElement.style.getPropertyValue('--gold')"),"Plus: app colour applies")
    for i in range(5): await A.evaluate(f"S.contacts['Y{i}']={{id:'Y{i}',name:'y'}}; togglePin(S.contacts['Y{i}']); 0")
    rep(await A.evaluate("Object.values(S.contacts).filter(c=>c.pinned).length")>=5,"Plus: more than 3 chats can be pinned")
    await A.evaluate("for(let i=0;i<5;i++) delete S.contacts['Y'+i]; persist(); 0")
    # scheduled message actually sends
    await A.evaluate(f"S.sched=S.sched||[]; S.sched.push({{id:rid(),conv:'{B.id}',text:'Scheduled hello',at:Date.now()-1000}}); persist(); 0")
    ok=await until(B,f"msgs('{A.id}').some(m=>m.text==='Scheduled hello')",40000); rep(ok,"Plus: a scheduled message is sent when due")
    # Plus group call
    await A.evaluate(f"openChat('{gid}')"); await A.evaluate("startGroupCall(false)")
    ok=await until(B,"(typeof gcall!=='undefined'&&!!gcall)||!document.getElementById('call').classList.contains('hidden')",30000) or await until(C,"(typeof gcall!=='undefined'&&!!gcall)",3000)
    rep(ok,"Plus: group call starts and reaches members")
    await A.evaluate("typeof endCall==='function'&&endCall(); 0")
    # B is still Free
    rep(await B.evaluate("!hasPlus()"),"Plus is per account: Bharat is still Free")
    for pg,n in [(A,"Asha"),(B,"Bharat"),(C,"Chetan")]:
        rep(not pg.errs,f"No page errors ({n})","; ".join(pg.errs)[:200])
    await b.close()
  print(f"\n{sum(R)}/{len(R)} passed")
asyncio.run(main())
