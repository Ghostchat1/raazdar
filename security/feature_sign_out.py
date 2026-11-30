import asyncio
from playwright.async_api import async_playwright
L="http://localhost:3999"; P="river lamp mango seven"
CONSENT="if(location.pathname==='/signin'){location.replace('/app?c=2026-11.'+Date.now())}"
async def until(pg,expr,t=20000):
    for _ in range(t//250):
        try:
            if await pg.evaluate(expr): return True
        except Exception: pass
        await pg.wait_for_timeout(250)
    return False
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    c=await b.new_context(viewport={"width":390,"height":844}); await c.add_init_script(CONSENT); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e: errs.append(str(e)))
    await pg.goto(L+"/app"); await pg.wait_for_selector("#onboard:not(.hidden)")
    await pg.fill("#ob-name","sam"); await pg.fill("#ob-pass",P); await pg.fill("#ob-pass2",P); await pg.click("#ob-create"); await pg.wait_for_selector(".idbox",timeout=90000)
    myid=(await pg.inner_text(".idbox")).strip(); await pg.click("#modal-actions button:has-text('Close')")
    await pg.evaluate("setTab('you')"); await pg.wait_for_timeout(300)
    t=await pg.inner_text("#view-you")
    print("rows:", "Sign out of this device" in t, "Lock (sign out for now)" in t)
    bk=await pg.evaluate("(async()=>{await flush(); return 'GHOST3:'+btoa(toB64Blob(await IDB.get(slot)))})()")
    await pg.evaluate("ACTIONS.signout()"); await pg.wait_for_timeout(300)
    print("dialog:", "this device only" in await pg.inner_text("#modal-body"))
    await pg.click("#modal-actions button:has-text('Sign out')")
    ok=await until(pg,"()=>!document.querySelector('#onboard').classList.contains('hidden')",15000)
    print("back to welcome screen:", ok)
    r=await pg.evaluate("id=>fetch('/api/keys/'+id).then(r=>r.status)",myid); print("ID still on server:", r==200)
    # sign back in from the backup
    await pg.click("#ob-restore"); await pg.fill("#rk",bk); await pg.fill("#rp",P); await pg.click("#modal-actions button:has-text('Restore')")
    print("signed back in, same ID:", await until(pg,"()=>typeof S!=='undefined'&&!!S&&S.me.id==="+repr(myid),60000))
    print("errors:",errs); await b.close()
asyncio.run(main())
