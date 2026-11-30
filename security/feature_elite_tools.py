# Payment approvals, legacy letters and staff accounts (Raazdar Private). Run the server with LEGACY_DAY_MS=200.
import asyncio, json, urllib.request
from playwright.async_api import async_playwright
L="http://localhost:3999"; P="river lamp mango seven"; STATE="/tmp/rzstate"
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
def admin(op, body={}):
    r=urllib.request.Request(L+"/api/admin/"+op, data=json.dumps(body).encode(), headers={"Content-Type":"application/json","X-Admin-Key":open(STATE+"/admin.key").read().strip()}, method="POST")
    return json.loads(urllib.request.urlopen(r).read())
async def person(b, name, url=None):
    c=await b.new_context(viewport={"width":420,"height":860}); await c.add_init_script(CONSENT); pg=await c.new_page(); pg.errs=[]; pg.on("pageerror",lambda e: pg.errs.append(str(e)))
    await pg.goto(url or L+"/app"); await pg.wait_for_selector("#onboard:not(.hidden)"); await pg.wait_for_timeout(500)
    await pg.fill("#ob-name",name); await pg.fill("#ob-pass",P); await pg.fill("#ob-pass2",P); await pg.click("#ob-create")
    await pg.wait_for_selector(".idbox",timeout=90000); await pg.evaluate("closeModal()")
    pg.id=await pg.evaluate("S.me.id"); return pg
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    A=await person(b,"Asha"); B=await person(b,"Bharat")
    await A.evaluate(f"addContact('{B.id}')"); await B.evaluate(f"addContact('{A.id}')"); await A.evaluate(f"openChat('{B.id}')"); await B.evaluate(f"openChat('{A.id}')")
    # ---------- payment approval ----------
    await A.evaluate("payDialog()"); await A.fill("#py-amt","5,00,000"); await A.fill("#py-payee","Sharma Builders"); await A.fill("#py-acct","HDFC ••4417"); await A.fill("#py-why","Plot advance <b>")
    await A.locator("#modal-actions button",has_text="Send for approval").click()
    ok=await until(B,"msgs(S.contacts[Object.keys(S.contacts)[0]].id).some(m=>m.kind==='pay')",30000); rep(ok,"Approver receives the payment request")
    await B.evaluate("renderMessages(true)"); await B.wait_for_timeout(500)
    pa=await A.evaluate("(async()=>{const m=msgs(current).find(x=>x.kind==='pay');return await payPics(m)})()"); pb=await B.evaluate("(async()=>{const m=msgs(current).find(x=>x.kind==='pay');return await payPics(m)})()")
    rep(pa==pb and len(pa.split())==4,"Both phones show the same 4 check pictures",pa)
    rep(await A.locator("[data-act=ok]").count()==0,"The requester can't approve their own request")
    await B.locator("[data-act=ok]").first.click(); await B.wait_for_timeout(300)
    await B.locator("#modal-actions button",has_text="Approve").click(); rep("Confirm with them" in await B.inner_text("#pa-err"),"Approving needs a phone or in-person check first")
    await B.check("#pa-call"); await B.fill("#pa-amt","50000"); await B.locator("#modal-actions button",has_text="Approve").click(); rep("doesn't match" in await B.inner_text("#pa-err"),"Wrong amount typed: refused")
    await B.fill("#pa-amt","500000"); await B.locator("#modal-actions button",has_text="Approve").click()
    ok=await until(A,"payState(msgs(current).find(x=>x.kind==='pay')).k==='ok'",20000); rep(ok,"Requester sees it approved")
    await A.evaluate("renderMessages(true)"); await A.wait_for_timeout(400); await A.screenshot(path="/tmp/pay_ok.png")
    # tampered request: the approver's copy differs from what the requester sent
    await A.evaluate("payDialog()"); await A.fill("#py-amt","1200000"); await A.fill("#py-payee","Real Vendor Pvt Ltd"); await A.locator("#modal-actions button",has_text="Send for approval").click()
    await until(B,"msgs(current).filter(m=>m.kind==='pay').length===2",30000)
    await B.evaluate("(()=>{const m=msgs(current).filter(x=>x.kind==='pay')[1]; m.payee='Fraudster & Co'; m.acct='SBI ••0001'; persist(); renderMessages(true)})()")
    await B.wait_for_timeout(300); await B.locator("[data-act=ok]").last.click(); await B.check("#pa-call"); await B.fill("#pa-amt","1200000"); await B.locator("#modal-actions button",has_text="Approve").click()
    ok=await until(A,"payState(msgs(current).filter(x=>x.kind==='pay')[1]).k==='bad'",20000); rep(ok,"Altered details are caught: requester sees 'Don't pay'")
    rep(await until(A,"msgs(current).some(m=>m.sys&&/saw different payment details/.test(m.text))",5000),"A warning appears in the chat")
    await A.locator("[data-act=rec]").first.click(); rec=await A.input_value("#modal-body textarea"); rep("Sharma Builders" in rec and "approved on" in rec and "Fingerprint" in rec,"Approval record for the accounts file"); await A.evaluate("closeModal()")
    # ---------- legacy letter ----------
    await A.click("#btn-menu"); await A.wait_for_timeout(400); await A.click("#you-body [data-act=legacy]"); await A.wait_for_timeout(300); await A.fill("#lg-text","The deeds are in locker 42 at the Mall Road branch. Love, Asha"); await A.check(f"#lg-who input[value='{B.id}']")
    await A.locator("#modal-actions button",has_text="Seal and save").click(); await A.wait_for_timeout(1500)
    rep(await A.evaluate("!!(S.legacy&&S.legacy.vid)"),"Legacy letter sealed and stored")
    plans=open(STATE+"/plans.json").read(); rep("locker 42" not in plans and "Asha" not in plans,"Server can't read the letter or see who wrote it")
    n1=await A.evaluate("S.legacy.next"); await A.wait_for_timeout(1200); await A.evaluate("legacyCheckin()"); await A.wait_for_timeout(500); n2=await A.evaluate("S.legacy.next"); rep(n2>n1,"Opening Raazdar checks in and moves the date forward")
    ok=await until(B,"(S.legacyIn||[]).length>0",30000); rep(ok,"Letter released to the heir after the period without check-in")
    x=await B.evaluate("S.legacyIn&&S.legacyIn[0]"); rep(x and x["ok"] and "locker 42" in x["text"] and x["from"]==A.id,"Heir can read it and the signature proves it's from the writer")
    await B.evaluate("legacyDialog()"); await B.locator("[data-leg]").first.click(); rep("Signed by" in await B.inner_text("#modal-body"),"Heir opens it from Menu → Legacy letters"); await B.screenshot(path="/tmp/legacy.png"); await B.evaluate("closeModal()")
    await B.wait_for_timeout(500); rep("legacyOut" not in open(STATE+"/plans.json").read() or B.id not in json.loads(open(STATE+"/plans.json").read()).get("legacyOut",{}),"Server deletes the letter once delivered")
    # ---------- staff accounts ----------
    admin("private",{"on":True,"name":"Asha Family"}); codes=admin("invite_make",{"label":"Driver","role":"staff"})["codes"]
    C=await person(b,"Driver Raju",L+"/app#join="+codes[0])
    rep(await until(C,"S.staffMode===true",15000),"Staff ID knows it's a staff account")
    rep(await C.evaluate("!!document.getElementById('staff-banner')"),"Staff banner shown")
    try: await C.evaluate(f"addContact('{A.id}')"); okblock=False
    except Exception as e: okblock="message them first" in str(e) or "messaged them first" in str(e)
    rep(okblock,"Staff can't start chats with people who haven't messaged them")
    rep(await C.evaluate("staffBlock('Forwarding')") and await C.evaluate("staffBlock('Saving files')"),"Forwarding and saving files are off for staff")
    await A.evaluate(f"addContact('{C.id}')"); await A.wait_for_timeout(400)
    rep(await A.evaluate(f"!!S.contacts['{C.id}'].staff"),"Family member's app knows it's staff (from the server)")
    rep("Staff" in await A.inner_text("#chat-name"),"Staff label shown in the chat")
    pv=admin("private",{}); rep(pv["staff"]==1 and pv["legacy"]==0,"Owner panel counts staff")
    for pg in (A,B,C): rep(not pg.errs,"No page errors",pg.errs)
    await b.close()
  print(sum(R),"/",len(R))
asyncio.run(main())
