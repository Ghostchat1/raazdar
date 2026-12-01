# Photos from strangers aren't opened by the phone until tapped; fake images are blocked; calls from strangers don't ring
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
async def person(b,name):
    c=await b.new_context(viewport={"width":420,"height":860}); await c.add_init_script(CONSENT); pg=await c.new_page(); pg.errs=[]; pg.on("pageerror",lambda e: pg.errs.append(str(e)))
    await pg.goto(L+"/app"); await pg.wait_for_selector("#onboard:not(.hidden)"); await pg.fill("#ob-name",name); await pg.fill("#ob-pass",P); await pg.fill("#ob-pass2",P); await pg.click("#ob-create")
    await pg.wait_for_selector(".idbox",timeout=90000); await pg.evaluate("closeModal()"); pg.id=await pg.evaluate("S.me.id"); return pg
PNG="iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAFklEQVR4nGP8z8DAwMDAxMDAwMDAAAANHQEDasKb6QAAAABJRU5ErkJggg=="
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    A=await person(b,"Stranger"); B=await person(b,"Target")
    await A.evaluate(f"addContact('{B.id}')"); await A.evaluate(f"sendKind('{B.id}','text',{{text:'Kya aap inhe jaante h?'}})")
    await until(B,f"!!(S.contacts['{A.id}']||{{}}).request",30000)
    await B.evaluate("(()=>{window.__cleaned=0; const o=cleanImage; cleanImage=async(d)=>{window.__cleaned++; return o(d)}; return 0})()")
    await A.evaluate(f"sendKind('{B.id}','img',{{data:'{PNG}',w:2,h:2}})")
    ok=await until(B,f"msgs('{A.id}').some(m=>m.kind==='img'&&m.pend)",30000); rep(ok,"Stranger's photo arrives unopened")
    cn=await B.evaluate("window.__cleaned"); rep(cn==0,"The phone did not open (decode) it on arrival",cn)
    await B.evaluate(f"openChat('{A.id}')"); await B.wait_for_timeout(500)
    rep("hasn't been opened" in await B.inner_text("#messages"),"Shown as a locked photo with a warning")
    await B.locator("[data-reveal]").first.click(); ok=await until(B,f"msgs('{A.id}').some(m=>m.kind==='img'&&m.data&&!m.pend)",10000)
    rep(ok and await B.evaluate("window.__cleaned")==1,"Tapping checks and rebuilds it, then shows it")
    # a fake 'photo' (an Android app inside) from the stranger
    await A.evaluate(f"sendKind('{B.id}','img',{{data:btoa('PK\\u0003\\u0004'+'classes.dex'+'x'.repeat(200)),w:2,h:2}})")
    await until(B,f"msgs('{A.id}').filter(m=>m.pend).length===1",30000); await B.evaluate("renderMessages(true)"); await B.wait_for_timeout(300)
    await B.locator("[data-reveal]").last.click(); ok=await until(B,f"msgs('{A.id}').some(m=>m.sys&&/blocked this photo/.test(m.text))",8000)
    rep(ok,"A fake photo is blocked when tapped")
    # calls from the stranger don't ring
    await A.evaluate(f"callSignal(S.contacts['{B.id}'],{{t:'offer',id:rid(),video:false,sdp:'v=0',ts:Date.now(),name:'Stranger'}})")
    ok=await until(B,f"msgs('{A.id}').some(m=>m.sys&&/Silenced a voice call/.test(m.text))",20000); rep(ok,"A call from a stranger is silenced")
    rep(await B.evaluate("!call"),"Nothing rang on the target's phone")
    # once added, photos open normally
    await B.evaluate(f"(()=>{{const c=S.contacts['{A.id}']; delete c.request; persist()}})()")
    await A.evaluate(f"sendKind('{B.id}','img',{{data:'{PNG}',w:2,h:2}})")
    ok=await until(B,f"msgs('{A.id}').filter(m=>m.kind==='img'&&m.data&&!m.pend).length===2",30000); rep(ok,"From someone you've accepted, photos are cleaned and shown as before")
    for pg in (A,B): rep(not pg.errs,"No page errors",pg.errs[:2])
    await b.close()
  print(sum(R),"/",len(R))
asyncio.run(main())
