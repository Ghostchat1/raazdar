# WhatsApp invite and chat import. Sample exports in security/samples/. Run from the repo root with the server on :3999.
# WhatsApp invite (one tap) and WhatsApp chat import (Android and iPhone export formats, zip with photos,
# "Share to Raazdar" on Android while locked), plus the iPhone app hiding Plus purchases/codes.
import asyncio, base64, json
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
async def onboard(pg,name):
    await pg.wait_for_selector("#onboard:not(.hidden)"); await pg.fill("#ob-name",name); await pg.fill("#ob-pass",P); await pg.fill("#ob-pass2",P)
    await pg.evaluate("(()=>{const w=document.querySelector('#ob-consent-wrap'); if(w&&!w.classList.contains('hidden')){for(const id of ['#ob-consent','#ob-adult']){const x=document.querySelector(id); if(x&&!x.checked) x.click();}} return 0})()")
    await pg.click("#ob-create"); await pg.wait_for_selector(".idbox",timeout=90000); await pg.evaluate("closeModal()"); return await pg.evaluate("S.me.id")
def b64f(p): return base64.b64encode(open(p,"rb").read()).decode()
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    # ---- Rahul (web) and Mohit on "Android" (native bridge stand-in)
    cr=await b.new_context(); await cr.add_init_script(CONSENT); Rh=await cr.new_page(); await Rh.goto(L+"/app"); rid=await onboard(Rh,"Rahul")
    share=json.dumps({"files":[{"name":"WhatsApp Chat with Rahul Mehta.zip","b64":b64f("security/samples/android.zip")}],"text":""})
    stub="""window.__opened=[];window.__shared=[];window.__pend=%s;
window.GhostNative={server:()=>'%s',setServer:()=>{},store:()=>false,openUrl:(u)=>__opened.push(u),shareText:(t)=>__shared.push(t),takeShare:()=>{const s=window.__pend;window.__pend='';return s||''}};"""%(json.dumps(""),L)
    ca=await b.new_context(viewport={"width":412,"height":900}); await ca.add_init_script(stub); A=await ca.new_page(); A.errs=[]; A.on("pageerror",lambda e:A.errs.append(str(e)))
    await A.goto(L+"/index.html"); mid=await onboard(A,"Mohit")
    await A.evaluate(f"addContact('{rid}')"); await A.wait_for_timeout(500)
    # invite
    await A.evaluate("(()=>{actions? 0:0; inviteDialog(); return 0})()".replace("actions? 0:0; ","")); await A.wait_for_timeout(300)
    t=await A.inner_text("#modal"); rep("Invite on WhatsApp" in t,"Invite screen has a one-tap 'Invite on WhatsApp'")
    await A.click("#modal button:has-text('Invite on WhatsApp')"); await A.wait_for_timeout(300)
    u=(await A.evaluate("__opened"))[-1:]; u=u[0] if u else ""
    rep(u.startswith("https://wa.me/?text=") and "raazdar.app" in __import__("urllib.parse").parse.unquote(u) and mid in u,"…which opens WhatsApp with the message and my link ready",__import__("urllib.parse").parse.unquote(u)[:90])
    await A.evaluate("(()=>{inviteDialog();return 0})()"); await A.click("#modal button:has-text('Share another way')"); await A.wait_for_timeout(300)
    rep(len(await A.evaluate("__shared"))==1,"'Share another way' opens the phone's share sheet")
    await A.evaluate("closeModal()")
    rep(await A.locator("#btn-share-empty").count()==1 and "WhatsApp" in await A.inner_text("#btn-share-empty"),"Empty chat list offers 'Invite on WhatsApp'")
    # ---- one-tap Android share while LOCKED, then unlock
    await A.evaluate("(()=>{lockNow();return 0})()"); await A.wait_for_timeout(1500)
    await A.wait_for_selector("#lock:not(.hidden)",timeout=15000)
    await A.evaluate(f"window.__pend={json.dumps(share)}; onShareIn()"); await A.wait_for_timeout(500)
    rep(await A.evaluate("document.getElementById('modal').classList.contains('hidden')"),"Shared file waits while Raazdar is locked (nothing shown on the lock screen)")
    await A.fill("#unlock-pass",P); await A.evaluate("document.getElementById('unlock-form').requestSubmit()")
    ok=await until(A,"!document.getElementById('modal').classList.contains('hidden') && document.getElementById('modal-title').textContent==='Import WhatsApp chat'",20000)
    rep(ok,"After unlocking, the WhatsApp export opens the import screen by itself")
    t=await A.inner_text("#modal")
    rep("6 messages" not in t and "5" in t and "1" in t and "photos" in t,"It counts the messages and the photo",t.split("\n")[0])
    me=await A.evaluate("document.getElementById('wa-me').value"); rep(me=="Mohit","It guesses which name is you",me)
    await A.click("#modal button:has-text('Import')")
    await until(A,f"current==='{rid}'",10000); await A.wait_for_timeout(800)
    ms=await A.evaluate(f"msgs('{rid}').filter(m=>m.imp).map(m=>({{me:m.me,k:m.kind||'t',t:m.text||'',ts:m.ts}}))")
    rep(len(ms)==5,"5 messages imported (the 'end-to-end encrypted' notice is skipped)",len(ms))
    rep([m["me"] for m in ms]==[False,True,False,False,True],"Mine and theirs are on the right sides")
    rep(any(m["k"]=="img" for m in ms),"The photo is imported as a real photo")
    rep(any("Ferozepur Road" in m["t"] and "\n" in m["t"] for m in ms),"A message over two lines stays together")
    import datetime
    d=[datetime.datetime.fromtimestamp(m["ts"]/1000) for m in ms]
    rep(d[0].day==2 and d[0].month==12 and d[0].hour==21 and d[-1].day==13,"Indian date order and pm times are read correctly",str(d[0]))
    rep(await A.locator("#messages .sys:has-text('imported from WhatsApp')").count()==1,"Chat shows how many messages came from WhatsApp")
    rep(await Rh.evaluate(f"(msgs('{mid}')||[]).length")==0,"Nothing was sent to Rahul")
    # survives a restart (saved in the encrypted vault)
    await A.reload(); await A.wait_for_selector("#lock:not(.hidden)"); await A.fill("#unlock-pass",P); await A.evaluate("document.getElementById('unlock-form').requestSubmit()")
    await until(A,"S && S.msgs",15000); await A.wait_for_timeout(1000)
    rep(await A.evaluate(f"msgs('{rid}').filter(m=>m.imp).length")==5,"Imported history is still there after restarting")
    # shared plain text -> send to a chat
    await A.evaluate("closeModal()"); await A.evaluate("window.__pend=JSON.stringify({files:[],text:'Hello from another app'}); onShareIn()"); await A.wait_for_timeout(500)
    rep("Forward to" in await A.inner_text("#modal"),"Text shared from another app lets you pick a chat to send it to")
    await A.evaluate("closeModal()")
    # ---- iPhone format (US dates, seconds, brackets), zip without compression, through the file picker path
    files=[{"name":"ios.zip","bytes":list(open("security/samples/ios.zip","rb").read())}]
    cp=await b.new_context(); await cp.add_init_script(CONSENT); Pr=await cp.new_page(); await Pr.goto(L+"/app"); pid=await onboard(Pr,"Priya")
    await A.evaluate(f"addContact('{pid}')"); await A.wait_for_timeout(500)
    await A.evaluate("(async()=>{await waImportDialog([{name:'ios.zip',bytes:new Uint8Array(%s)}]);return 0})()"%json.dumps(files[0]["bytes"]))
    await A.wait_for_timeout(500)
    await A.select_option("#wa-me","Mohit"); await A.select_option("#wa-to",pid); await A.click("#modal button:has-text('Import')"); await A.wait_for_timeout(1500)
    ms=await A.evaluate(f"msgs('{pid}').filter(m=>m.imp).map(m=>({{me:m.me,k:m.kind||'t',ts:m.ts}}))")
    d=[datetime.datetime.fromtimestamp(m["ts"]/1000) for m in ms]
    rep(len(ms)==3 and ms[2]["k"]=="img","iPhone export: 3 messages including the photo",len(ms))
    rep(d[0].month==12 and d[0].day==2 and d[2].day==13 and d[0].hour==21 and d[0].second==5,"US date order (12/13) and seconds are read correctly",str(d[0]))
    # plain .txt (without media)
    await A.evaluate("(async()=>{await waImportDialog([{name:'WhatsApp Chat with Rahul Mehta.txt',bytes:new TextEncoder().encode(%s)}]);return 0})()"%json.dumps(open("security/samples/plain.txt").read()))
    await A.wait_for_timeout(400); rep("5 messages" in (await A.inner_text("#modal")).replace("\n"," ") or "<b>5</b>" in await A.inner_html("#modal-body"),"A .txt export without media works too")
    await A.evaluate("closeModal()")
    await A.evaluate("(async()=>{await waImportDialog([{name:'x.zip',bytes:new Uint8Array([1,2,3,4])}]);return 0})()"); await A.wait_for_timeout(300)
    rep("isn't a WhatsApp export" in await A.inner_text("#modal"),"A wrong file gets a clear message")
    await A.evaluate("closeModal()")
    rep(not A.errs,"No errors on the Android stand-in",A.errs[:2])
    # ---- iPhone app: no Plus purchase / code entry
    ci=await b.new_context(); await ci.add_init_script("window.GhostNative={platform:()=>'ios',server:()=>'%s',setServer:()=>{},store:()=>true};"%L); I=await ci.new_page(); await I.goto(L+"/index.html"); await onboard(I,"Iphone")
    await I.evaluate("(()=>{document.querySelector('[data-tab=\"you\"]')&&document.querySelector('[data-tab=\"you\"]').click();return 0})()"); await I.wait_for_timeout(500)
    rep(await I.locator("[data-act='plus']").count()==0,"iPhone app: no 'Raazdar Plus' purchase row for free users (App Store rule)")
    await I.evaluate("(()=>{planDialog();return 0})()"); await I.wait_for_timeout(300)
    rep(await I.locator("#vcode").count()==0 and await I.locator("#buy-plus").count()==0,"iPhone app: no code box and no Buy button")
    await b.close()
  print(f"{sum(R)}/{len(R)} passed")
asyncio.run(main())
