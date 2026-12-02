# Long-press on a message (Android-sized touch screen) shows "Is this safe?" for received AND sent messages.
import asyncio
from playwright.async_api import async_playwright
L="http://localhost:3999"; P="river lamp mango seven"
CONSENT="if(location.pathname==='/signin'){location.replace('/app?c=2026-11.'+Date.now()+location.hash)}"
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
async def person(b,name):
    c=await b.new_context(viewport={"width":412,"height":915},user_agent=AND,is_mobile=True,has_touch=True,device_scale_factor=2.6); await c.add_init_script(CONSENT); pg=await c.new_page(); pg.errs=[]; pg.on("pageerror",lambda e: pg.errs.append(str(e)))
    await pg.goto(L+"/app"); await pg.wait_for_selector("#onboard:not(.hidden)"); await pg.fill("#ob-name",name); await pg.fill("#ob-pass",P); await pg.fill("#ob-pass2",P); await pg.tap("#ob-create")
    await pg.wait_for_selector(".idbox",timeout=90000); await pg.evaluate("closeModal()"); pg.id=await pg.evaluate("S.me.id"); return pg
async def longpress(pg, sel):
    box=await pg.locator(sel).bounding_box(); x=box["x"]+box["width"]/2; y=box["y"]+box["height"]/2
    cdp=await pg.context.new_cdp_session(pg)
    await cdp.send("Input.dispatchTouchEvent",{"type":"touchStart","touchPoints":[{"x":x,"y":y}]})
    await pg.wait_for_timeout(700)
    await cdp.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]})
    await pg.wait_for_timeout(400)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    A=await person(b,"Asha"); B=await person(b,"Bala")
    await A.evaluate(f"addContact('{B.id}')"); await B.evaluate(f"addContact('{A.id}')")
    await A.evaluate(f"openChat('{B.id}')"); await A.fill("#msg-input","Your KYC is pending, update at http://sbi-kyc-update.xyz now or account blocked"); await A.tap("#composer .send")
    await until(B,f"(msgs('{A.id}')||[]).length>0",30000); await B.evaluate(f"openChat('{A.id}')"); await B.wait_for_timeout(800)
    await longpress(B,"#messages .msg:not(.me) >> nth=-1")
    t=await B.inner_text("#modal") if await B.locator("#modal:not(.hidden)").count() else ""
    rep("Is this safe?" in t,"Long-press on a RECEIVED message shows 'Is this safe?' (touch, Android size)")
    if "Is this safe?" in t:
        await B.tap("#modal-actions button:has-text('Is this safe?')"); await B.wait_for_timeout(500)
        v=await B.inner_text("#modal"); rep("Is this safe?" in v and ("scam" in v.lower() or "danger" in v.lower() or "careful" in v.lower()),"It flags the fake KYC message",v[:70].replace("\n"," "))
        await B.evaluate("closeModal()")
    await A.wait_for_timeout(500); await longpress(A,"#messages .msg.me >> nth=-1")
    t=await A.inner_text("#modal") if await A.locator("#modal:not(.hidden)").count() else ""
    rep("Is this safe?" in t,"Long-press on a SENT message also shows 'Is this safe?'")
    rep(not A.errs and not B.errs,"No errors",(A.errs+B.errs)[:2])
    await b.close()
  print(f"{sum(R)}/{len(R)} passed")
asyncio.run(main())
