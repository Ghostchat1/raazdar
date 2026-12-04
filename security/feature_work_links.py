# Raazdar Work setup links (owner panel) and team join links (Work console).
# Run from the repo root with the test server on :3999 (LIC_DIR=/tmp/rzstate).
import asyncio, json, re, urllib.request
from playwright.async_api import async_playwright
L="http://localhost:3999"; P="river lamp mango seven"; KEY=open("/tmp/rzstate/admin.key").read().strip()
CONSENT="if(location.pathname==='/signin'){location.replace('/app?c=2026-11.'+Date.now()+location.hash)}"
R=[]
def rep(ok,t,ev=""): R.append(bool(ok)); print(("PASS" if ok else "FAIL"),t,ev)
def admin(op, body):
    rq=urllib.request.Request(L+"/api/admin/"+op,data=json.dumps(body).encode(),headers={"Content-Type":"application/json","X-Admin-Key":KEY,"Origin":L},method="POST")
    try: return json.loads(urllib.request.urlopen(rq).read())
    except urllib.error.HTTPError as e: return {"status":e.code,"error":e.read().decode()}
async def until(pg,expr,t=20000):
    for _ in range(t//250):
        try:
            if await pg.evaluate(expr): return True
        except Exception: pass
        await pg.wait_for_timeout(250)
    return False
async def onboard(pg,url,name):
    await pg.goto(url); await pg.wait_for_selector("#onboard:not(.hidden)"); await pg.fill("#ob-name",name); await pg.fill("#ob-pass",P); await pg.fill("#ob-pass2",P)
    await pg.evaluate("(()=>{const w=document.querySelector('#ob-consent-wrap'); if(w&&!w.classList.contains('hidden')){for(const id of ['#ob-consent','#ob-adult']){const x=document.querySelector(id); if(x&&!x.checked) x.click();}} return 0})()")
    await pg.click("#ob-create"); await pg.wait_for_selector(".idbox",timeout=90000); await pg.evaluate("closeModal()"); return await pg.evaluate("S.me.id")
async def newpage(b):
    cx=await b.new_context(); await cx.add_init_script(CONSENT); pg=await cx.new_page(); pg.errs=[]; pg.on("pageerror",lambda e:pg.errs.append(str(e))); return pg
def b64u(s):
    import base64; return base64.urlsafe_b64encode(s.encode()).decode().rstrip("=")
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    rules={"timer":604800000,"noForward":True,"noSave":False,"external":True}
    # ---- owner panel makes a setup link
    r=admin("setup_make",{"name":"Kapoor & Co","seats":4,"months":12,"hours":72})
    rep(r.get("code","").startswith("RZD-") and r.get("exp",0)>0,"Owner panel makes a firm setup link (Work code, valid 72 hours)")
    link=f"{L}/app#setup="+b64u(json.dumps({"v":1,"c":r["code"],"n":"Kapoor & Co","r":rules,"x":r["exp"]}))
    s=admin("setups",{}); rep(s["setups"][0]["status"]=="waiting" and s["setups"][0]["name"]=="Kapoor & Co","Panel lists it as waiting")
    # panel UI renders the card
    ap=await newpage(b); await ap.goto(L+"/admin"); rep(await ap.locator("#su-make").count()==1,"Panel shows the 'Firm setup link' card")
    # ---- owner opens the link on a new phone: signs up, firm is set up
    O=await newpage(b); oid=await onboard(O,link,"Mr Kapoor")
    ok=await until(O,"!document.getElementById('modal').classList.contains('hidden') && document.getElementById('modal-title').textContent.includes('Kapoor')",15000)
    rep(ok,"After sign-up the app offers to set up 'Kapoor & Co'")
    t=await O.inner_text("#modal"); rep("No forwarding" in t and "master key is made on this phone" in t,"…showing its office rules and that the key stays on the phone")
    await O.click("#modal button:has-text('Set up now')")
    ok=await until(O,"S.org&&S.org.name==='Kapoor & Co'&&S.org.role==='admin'&&S.org.policy.noForward&&S.org.policy.timer===604800000",15000)
    rep(ok,"Firm is set up with its name and rules, no typing")
    ok=await until(O,"document.getElementById('modal-title').textContent.includes('is ready')",5000); rep(ok,"…then 'is ready': save backup, make a team join link")
    rep(admin("setups",{})["setups"][0]["status"]=="used","Panel now shows it as set up")
    # reused link
    X=await newpage(b); await onboard(X,link,"Thief")
    await until(X,"document.getElementById('modal-title').textContent.includes('Kapoor')",15000); await X.click("#modal button:has-text('Set up now')")
    ok=await until(X,"document.getElementById('modal-title').textContent.includes(\"Couldn't set it up\")",10000)
    rep(ok and "already been used" in await X.inner_text("#modal"),"The same link can't set up a second firm")
    # cancelled link
    r2=admin("setup_make",{"name":"Gone LLP","seats":2,"months":1,"hours":24}); k2=admin("setups",{})["setups"][0]["key"]; admin("setup_cancel",{"key":k2})
    rep(admin("setups",{})["setups"][0]["status"]=="cancelled","Panel can cancel an unused setup link")
    await X.evaluate("closeModal(); setupLinkDialog(%s)"%json.dumps({"v":1,"c":r2["code"],"n":"Gone LLP","r":rules,"x":r2["exp"]}))
    await X.click("#modal button:has-text('Set up now')"); ok=await until(X,"document.getElementById('modal-title').textContent.includes(\"Couldn't set it up\")",10000)
    rep(ok,"A cancelled setup link doesn't work")
    await X.evaluate("closeModal(); setupLinkDialog({v:1,c:'RZD-AAAA',n:'Old',x:Date.now()-1000})"); rep("expired" in await X.inner_text("#modal-title"),"An expired setup link says so")
    # ---- team join link: auto
    await O.click("#modal button:has-text('Make team join link')"); await O.wait_for_selector("#tl-n"); await O.fill("#tl-n","2"); await O.click("#modal button:has-text('Create link')")
    await O.wait_for_selector("#modal .idbox"); tl=(await O.inner_text("#modal .idbox")).strip()
    rep("/app#team=" in tl,"Owner gets a team join link to share on WhatsApp",tl[:60])
    staff=[]
    for nm in ["Riya","Sunil"]:
        pg=await newpage(b); sid=await onboard(pg,tl,nm); staff.append((pg,sid))
        ok=await until(pg,"document.getElementById('modal-title').textContent.includes('Join Kapoor')",15000)
        if nm=="Riya": rep(ok,"Colleague taps the link, signs up, and is asked to join Kapoor & Co")
        await pg.check("#tj-w"); await pg.click("#modal button:has-text('Join')")
    for pg,sid in staff: await until(pg,"S.org&&S.org.name==='Kapoor & Co'&&S.org.role==='member'",30000)
    ok=all([await pg.evaluate("S.org&&S.org.role==='member'&&S.org.wipeOk===true") for pg,_ in staff])
    rep(ok,"Both join automatically, with no IDs collected (and their erase consent kept)")
    ok=await until(O,"Object.values(S.org.members).filter(m=>m.state==='active').length===2",20000); rep(ok,"Owner's console shows both as joined")
    rep(await staff[0][0].evaluate("hasPlus()") and await staff[0][0].evaluate("S.org.policy.noForward"),"Colleagues get Plus and the office rules")
    # limit reached
    Z=await newpage(b); await onboard(Z,tl,"Extra")
    await until(Z,"document.getElementById('modal-title').textContent.includes('Join')",15000); await Z.fill("#tj-n","Extra"); await Z.click("#modal button:has-text('Join')")
    ok=await until(Z,"document.getElementById('modal-title').textContent.includes(\"Couldn't join\")",20000)
    rep(ok and "as many people" in await Z.inner_text("#modal"),"A third person is refused: the link was for 2 people")
    # approve-each link
    await O.evaluate("closeModal(); teamLinkNew()"); await O.wait_for_selector("#tl-a"); await O.check("#tl-a"); await O.click("#modal button:has-text('Create link')")
    await O.wait_for_selector("#modal .idbox"); tl2=(await O.inner_text("#modal .idbox")).strip(); await O.evaluate("closeModal()")
    await Z.evaluate("closeModal(); takeWorkLinks({team:%s})"%json.dumps(tl2.split("team=")[1])); await until(Z,"document.getElementById('modal-title').textContent.includes('Join')",8000)
    await Z.click("#modal button:has-text('Join')")
    ok=await until(O,"Object.keys(S.org.joinReqs||{}).length===1",20000); rep(ok,"With 'approve each', the request waits for the admin")
    rep(not await Z.evaluate("!!(S.org&&S.org.role==='member')"),"…and the person hasn't joined yet")
    await O.evaluate("teamLinksDialog()"); await O.click(".jr-ok")
    ok=await until(Z,"S.org&&S.org.name==='Kapoor & Co'",20000); rep(ok,"Admin approves: they join")
    # cancelled link
    tok=tl2.split("team=")[1]
    await O.evaluate("(()=>{for(const l of Object.values(S.org.links)) l.off=true; persist(); return 0})()")
    W=await newpage(b); await onboard(W,tl,"Late")
    await until(W,"document.getElementById('modal-title').textContent.includes('Join')",15000); await W.click("#modal button:has-text('Join')")
    ok=await until(W,"document.getElementById('modal-title').textContent.includes(\"Couldn't join\")",20000); rep(ok and "cancelled" in await W.inner_text("#modal"),"A cancelled link is refused")
    await W.evaluate("closeModal(); teamLinkDialog({v:1,a:S.me.id.replace(/./,'Z'),t:'x',n:'Old firm',x:Date.now()-5})"); rep("expired" in await W.inner_text("#modal-title"),"An expired join link says so")
    # record shows team-link joins
    log=await O.evaluate("S.org.log.map(x=>x.e+':'+(x.d||''))")
    rep(any("team link" in x for x in log) and any(x.startswith("link:") for x in log) and any(x.startswith("named:") and "setup link" in x for x in log),"Access history records the setup link, team links and who joined with them")
    errs=O.errs+X.errs+Z.errs+W.errs+ap.errs+sum([pg.errs for pg,_ in staff],[]); rep(not errs,"No errors",errs[:2])
    await b.close()
  print(f"\n{sum(R)}/{len(R)} passed"); raise SystemExit(0 if all(R) else 1)
asyncio.run(main())
