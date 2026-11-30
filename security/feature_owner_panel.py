import asyncio, hmac, hashlib, struct, time, base64, json, urllib.request
from playwright.async_api import async_playwright
L="http://localhost:3999"; KEYF="/tmp/rzstate/admin.key"
R=[]
def rep(ok,t,ev=""): R.append(bool(ok)); print(("PASS" if ok else "FAIL"),t,ev)
def totp(sec, off=0):
    k=base64.b32decode(sec); m=struct.pack(">Q", int(time.time()//30)+off); h=hmac.new(k,m,hashlib.sha1).digest(); o=h[19]&15
    return "%06d"%((struct.unpack(">I",h[o:o+4])[0]&0x7fffffff)%1000000)
def raw(op, headers):
    r=urllib.request.Request(L+"/api/admin/"+op, data=b"{}", headers={"Content-Type":"application/json",**headers}, method="POST")
    try: return urllib.request.urlopen(r).status
    except urllib.error.HTTPError as e: return e.code
async def main():
  KEY=open(KEYF).read().strip()
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    c=await b.new_context(viewport={"width":1440,"height":950}); pg=await c.new_page(); errs=[]; pg.on("pageerror",lambda e: errs.append(str(e))); pg.on("console",lambda m: m.type=="error" and errs.append(m.text))
    await pg.goto(L+"/admin"); await pg.screenshot(path="/tmp/adm_login.png")
    await pg.fill("#key","wrong"); await pg.click("#go"); await pg.wait_for_timeout(600)
    rep("Wrong" in await pg.inner_text("#lerr"),"Wrong key refused")
    await pg.fill("#key",KEY); await pg.click("#go"); await pg.wait_for_selector("#shell:not(.hidden)",timeout=10000)
    await pg.wait_for_timeout(800)
    rep("Registered IDs" in await pg.inner_text("#kpis"),"Overview KPIs shown")
    await pg.screenshot(path="/tmp/adm_overview.png",full_page=True)
    rep(await pg.evaluate("sessionStorage.getItem('rzsess')!==null && !Object.values(sessionStorage).includes(%s)"%json.dumps(KEY)),"Key isn't kept in the browser; only a session token")
    # codes
    await pg.click("[data-v=codes]"); await pg.click("#tierseg [data-t=work]"); await pg.fill("#seats","5"); await pg.fill("#count","2"); await pg.click("#make"); await pg.wait_for_timeout(700)
    codes=(await pg.inner_text("#codelist")).split("\n"); rep(len(codes)==2 and codes[0].startswith("RZD-"),"Made 2 Work codes",codes[0][:14])
    await pg.fill("#ccode",codes[0]); await pg.click("#check"); await pg.wait_for_timeout(500); rep("Valid, not used yet" in await pg.inner_text("#cres"),"Check a code")
    await pg.click("#cancel"); await pg.click("#cf-yes"); await pg.wait_for_timeout(500); rep("Cancelled" in await pg.inner_text("#cres"),"Cancel a code (with confirm box)")
    await pg.screenshot(path="/tmp/adm_codes.png",full_page=True)
    # safety
    await pg.click("[data-v=safety]"); await pg.fill("#banid","AAAA-BBBB-CCCC-DDDD"); await pg.click("#lookup"); await pg.wait_for_timeout(500)
    rep("Registered" in await pg.inner_text("#lookupout"),"Look up an ID shows a readable table")
    rep(await pg.get_attribute("#banid","autocomplete")=="off","ID box won't be auto-filled by the browser")
    await pg.fill("#notice","Test notice"); await pg.click("#savenotice"); await pg.wait_for_timeout(400); rep("Test notice" in await pg.inner_text("#nbar"),"Notice preview + save")
    await pg.click("#clearnotice"); await pg.wait_for_timeout(400)
    await pg.screenshot(path="/tmp/adm_safety.png",full_page=True)
    # activity
    await pg.click("[data-v=activity]"); await pg.wait_for_timeout(700); feed=await pg.inner_text("#feed")
    rep("Signed in" in feed and "Wrong key" in feed,"Activity feed shows sign-in and the blocked attempt")
    await pg.screenshot(path="/tmp/adm_activity.png",full_page=True)
    # settings: backup, two-step, rotate
    await pg.click("[data-v=settings]"); await pg.wait_for_timeout(300)
    async with pg.expect_download() as d: await pg.click("#backup")
    dl=await d.value; data=json.load(open(await dl.path())); rep("issued" in json.dumps(data) and "users" not in data,"Server backup downloads (business data, no users)")
    await pg.click("#tsstart"); await pg.wait_for_timeout(400); sec=(await pg.inner_text("#tssecret")).replace(" ","")
    rep(await pg.locator("#tsqr svg").count()==1 and len(sec)==32,"Two-step: QR code and key shown")
    await pg.screenshot(path="/tmp/adm_settings.png",full_page=True)
    await pg.fill("#tscode","000000"); await pg.click("#tsenable"); await pg.wait_for_timeout(400)
    await pg.fill("#tscode",totp(sec)); await pg.click("#tsenable"); await pg.wait_for_timeout(600)
    rep("On" in await pg.inner_text("#tspill"),"Two-step turned on with a real authenticator code")
    rep(raw("stats",{"X-Admin-Key":KEY})==401,"With two-step on, the key alone no longer opens the API")
    # sign out and back in with code
    await pg.click("#out"); await pg.wait_for_timeout(400); await pg.fill("#key",KEY); await pg.click("#go"); await pg.wait_for_timeout(600)
    rep(not await pg.is_hidden("#otp-wrap"),"Sign-in now asks for the 6-digit code")
    await pg.fill("#otp",totp(sec,1) if False else totp(sec)); await pg.click("#go")
    ok=False
    for _ in range(20):
        if not await pg.is_hidden("#shell"): ok=True; break
        await pg.wait_for_timeout(300)
    if not ok:  # same 30-second window code was used already: wait for the next one
        await pg.wait_for_timeout(31000); await pg.fill("#otp",totp(sec)); await pg.click("#go"); await pg.wait_for_selector("#shell:not(.hidden)",timeout=8000); ok=True
    rep(ok,"Signed in with key + code")
    # rotate key
    await pg.click("[data-v=settings]"); await pg.click("#rotate"); await pg.click("#cf-yes"); await pg.wait_for_timeout(600)
    nk=await pg.inner_text("#newkeyval"); rep(len(nk)>20 and nk!=KEY and open(KEYF).read().strip()==nk,"Admin key changed and shown once")
    # turn two-step off again for the other test suites
    await pg.wait_for_timeout(31000); await pg.fill("#tsoffcode",totp(sec)); await pg.click("#tsdisable"); await pg.click("#cf-yes"); await pg.wait_for_timeout(600)
    rep("Off" in await pg.inner_text("#tspill"),"Two-step can be turned off with a code")
    # mobile
    m=await b.new_context(viewport={"width":390,"height":844},device_scale_factor=2); mp=await m.new_page()
    await mp.goto(L+"/admin"); await mp.fill("#key",nk); await mp.click("#go"); await mp.wait_for_selector("#shell:not(.hidden)"); await mp.wait_for_timeout(700); await mp.screenshot(path="/tmp/adm_mobile.png")
    rep(not errs,"No page errors",str(errs[:3]))
    print(f"{sum(R)}/{len(R)} passed"); await b.close()
asyncio.run(main())
