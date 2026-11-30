# Family console: a server installed with PRIVATE_NAME starts invite-only and its owner panel hides sales screens.
# Run the server with PRIVATE_NAME="Demo Family".
import asyncio
from playwright.async_api import async_playwright
L="http://localhost:3999"; R=[]
def rep(ok,t,ev=""): R.append(bool(ok)); print(("PASS" if ok else "FAIL"),t,ev)
async def main():
  KEY=open("/tmp/rzstate/admin.key").read().strip()
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    c=await b.new_context(viewport={"width":1440,"height":950}); a=await c.new_page(); errs=[]; a.on("pageerror",lambda e: errs.append(str(e)))
    await a.goto(L+"/admin"); await a.fill("#key",KEY); await a.click("#go"); await a.wait_for_selector("#shell:not(.hidden)"); await a.wait_for_timeout(1200)
    rep("Demo Family" in await a.inner_text(".brand") and "Family console" in await a.inner_text(".brand"),"Brand shows the family's name")
    rep(await a.inner_text("#vtitle")=="Members & continuity","Opens on Members & continuity")
    for v in ["money","codes","analytics"]: rep(await a.is_hidden(f'#nav a[data-v="{v}"]'),f"{v} screen hidden")
    rep(await a.inner_text("#pvpill")=="On","Invite-only already on from install")
    await a.click('[data-v=overview]'); await a.wait_for_timeout(500)
    m=await a.inner_text("#minis"); rep("Invite-only" in m and "Plus online" not in m and "payments" not in m.lower(),"Overview shows family items, not sales")
    rep(await a.title()=="Raazdar · Family console","Window title")
    await a.screenshot(path="/tmp/family_console.png",full_page=True)
    rep(not errs,"No page errors",errs)
    await b.close()
  print(sum(R),"/",len(R))
asyncio.run(main())
