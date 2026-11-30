# Private (invite-only) servers for families and firms, the Guardian status, backup alert person and handover pack
import asyncio, json, urllib.request, os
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
def get(path):
    r=urllib.request.build_opener(urllib.request.HTTPRedirectHandler()); 
    class NoRedir(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*a,**k): return None
    o=urllib.request.build_opener(NoRedir)
    try: x=o.open(L+path); return x.status, dict(x.headers), x.read().decode()
    except urllib.error.HTTPError as e: return e.code, dict(e.headers), ""
async def signup(b, url, invite_field=None):
    c=await b.new_context(viewport={"width":390,"height":844}); await c.add_init_script(CONSENT); pg=await c.new_page()
    await pg.goto(url); await pg.wait_for_selector("#onboard:not(.hidden)"); await pg.wait_for_timeout(700)
    if invite_field is not None: await pg.fill("#ob-invite", invite_field)
    await pg.fill("#ob-pass",P); await pg.fill("#ob-pass2",P); await pg.click("#ob-create")
    ok=await until(pg,"document.querySelector('.idbox')!==null || document.getElementById('ob-err').textContent.length>0",90000)
    return pg, await pg.evaluate("document.querySelector('.idbox')!==null"), await pg.inner_text("#ob-err")
async def main():
  KEY=open(STATE+"/admin.key").read().strip()
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    # a normal (public) server: no invite box
    pg,ok,e=await signup(b,L+"/app"); rep(ok,"Public server: sign-up works without an invite")
    c=await b.new_context(viewport={"width":1440,"height":950},accept_downloads=True); a=await c.new_page(); errs=[]; a.on("pageerror",lambda e: errs.append(str(e)))
    await a.goto(L+"/admin"); await a.fill("#key",KEY); await a.click("#go"); await a.wait_for_selector("#shell:not(.hidden)")
    await a.click("[data-v=private]"); await a.wait_for_timeout(700)
    rep("Starts after" in await a.inner_text("#gdpill"),"Guardian card says it starts after the next update")
    await a.fill("#pvname","Kapoor Family"); await a.click("#pvon"); await a.click("#cf-yes"); await a.wait_for_timeout(800)
    rep(await a.inner_text("#pvpill")=="On","Invite-only turned on")
    rep(os.path.exists(STATE+"/private.on"),"Marker file for deploy scripts written")
    s,h,_=get("/"); rep(s==302 and h.get("Location")=="/app","Private server: home page opens the app")
    s,h,body=get("/robots.txt"); rep("Disallow: /" in body and "noindex" in h.get("X-Robots-Tag",""),"Private server: hidden from search engines")
    # invites
    await a.fill("#ivlabel","Ravi (CFO)"); await a.fill("#ivcount","2"); await a.click("#ivmake"); await a.wait_for_timeout(800)
    rep(await a.evaluate("document.getElementById('ivlist').classList.contains('masked')"),"New invite links start hidden behind the eye")
    links=await a.evaluate("[...document.querySelectorAll('#ivlist code')].map(c=>c.textContent)"); rep(len(links)==2 and "#join=RZI-" in links[0],"Two invite links made",links[0][-40:])
    await a.screenshot(path="/tmp/pv_admin.png",full_page=True)
    # no invite
    pg,ok,e=await signup(b,L+"/app"); rep(not ok and "invite" in e.lower(),"Without an invite, sign-up is refused",e)
    rep("Kapoor Family" in await pg.inner_text("#ob-priv"),"Join screen names the private server")
    await pg.screenshot(path="/tmp/pv_join.png")
    # wrong invite
    pg,ok,e=await signup(b,L+"/app","RZI-0000-0000-0000-0000-0000"); rep(not ok and "isn't valid" in e,"A made-up invite is refused")
    # with link
    pg,ok,e=await signup(b,links[0].replace("http://localhost:3999",L)); rep(ok,"Invite link: joins in one go",e)
    rep(await pg.evaluate("location.hash===''"),"Invite code removed from the address bar")
    pg2,ok2,e2=await signup(b,links[0]); rep(not ok2 and "already used" in e2,"An invite works only once")
    plans=json.load(open(STATE+"/plans.json")); inv=list(plans["invites"].values())
    rep(any(v.get("used") for v in inv) and not any(k for v in inv for k in v if k in ("id","uid")),"Server records only 'used', never which ID")
    rep(not any(links[0].split("#join=")[1] in json.dumps(plans) for _ in [0]),"Invite codes are stored only as hashes")
    # cancel the second invite
    await a.click("[data-v=overview]"); await a.click("[data-v=private]"); await a.wait_for_timeout(700)
    await a.locator("#ivtable [data-rv]").first.click(); await a.click("#cf-yes"); await a.wait_for_timeout(700)
    pg3,ok3,e3=await signup(b,links[1]); rep(not ok3,"A cancelled invite stops working")
    t=await a.inner_text("#ivtable"); rep("Used" in t and "Cancelled" in t,"Invite list shows used and cancelled")
    # existing members keep working: the first user (made before private mode) re-registers fine
    # (register() runs on every app start)
    # Guardian status
    json.dump({"t":int(__import__('time').time()*1000),"ok":True,"problems":[],"checks":["app:ok","caddy:restarted","disk:34%","certificate:61 days","security-updates:on","backups:3"],"history":[{"t":int(__import__('time').time()*1000),"a":"caddy was stopped and has been restarted"}]},open(STATE+"/guardian.json","w"))
    await a.click("[data-v=overview]"); await a.click("[data-v=private]"); await a.wait_for_timeout(700)
    rep(await a.inner_text("#gdpill")=="All good" and "restarted by the Guardian" in await a.inner_text("#gdbody"),"Guardian status and repairs shown")
    # backup person
    await a.evaluate("api('alerts',{action:'create'})"); await a.click("[data-v=overview]"); await a.click("[data-v=private]"); await a.wait_for_timeout(700)
    await a.click("#bkon"); await a.wait_for_timeout(700); rep(await a.is_visible("#bk-on") and "ntfy.sh/raazdar-" in await a.inner_text("#bkurl"),"Backup person address made")
    al=json.load(open(STATE+"/alerts.json")); rep(al.get("backup") and al["backup"]!=al["topic"],"Backup topic separate from the owner's")
    # handover
    await a.fill("#hoit","Anil, +91 98000 00000"); await a.fill("#hosup","Mohit Sharma, mohit@raazdar.app")
    async with a.expect_download() as d: await a.click("#hodl")
    f=await (await d.value).path(); html=open(f).read(); open("/tmp/pv_handover.html","w").write(html)
    rep("Kapoor Family" in html and "Anil" in html and "Guardian" in html and "ghostchat-update" in html,"Handover pack filled in for this server")
    rep(KEY not in html and al["topic"] not in html,"Handover pack contains no keys or alert addresses")
    # turning off
    await a.click("#pvoff"); await a.click("#cf-yes"); await a.wait_for_timeout(600)
    pg4,ok4,e4=await signup(b,L+"/app"); rep(ok4,"After turning off, anyone can join again")
    rep(not os.path.exists(STATE+"/private.on"),"Marker removed")
    rep(not errs,"No owner-panel errors",errs)
    await b.close()
  print(sum(R),"/",len(R))
asyncio.run(main())
