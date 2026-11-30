import asyncio, json, os, time
from playwright.async_api import async_playwright
L="http://localhost:3999"; P="river lamp mango seven"; KEYF="/tmp/rzstate/admin.key"
CONSENT="if(location.pathname==='/signin'){location.replace('/app?c=2026-11.'+Date.now())}"
R=[]
def rep(ok,t,ev=""): R.append(bool(ok)); print(("PASS" if ok else "FAIL"),t,ev)
def ntfy(): return [json.loads(l) for l in open("/tmp/ntfy.log")] if os.path.exists("/tmp/ntfy.log") else []
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    errs=[]
    adm=await (await b.new_context(viewport={"width":1440,"height":1000})).new_page(); adm.on("pageerror",lambda e: errs.append(str(e)))
    await adm.goto(L+"/admin"); await adm.fill("#key",open(KEYF).read().strip()); await adm.click("#go"); await adm.wait_for_selector("#shell:not(.hidden)")
    # alerts on
    await adm.click("[data-v=settings]"); await adm.wait_for_timeout(400); await adm.click("#alon"); await adm.wait_for_timeout(500)
    url=await adm.inner_text("#alurl"); rep(url.startswith("https://ntfy.sh/raazdar-") and await adm.locator("#alqr svg").count()==1,"Phone alerts: private address + QR",url[:40])
    await adm.click("#altest"); await adm.wait_for_timeout(500); rep(any("test" in (x["title"] or "").lower() for x in ntfy()),"Test alert sent to the phone")
    # website report
    w=await (await b.new_context(viewport={"width":1280,"height":900})).new_page(); w.on("pageerror",lambda e: errs.append(str(e)))
    await w.goto(L+"/report?c=child"); await w.wait_for_timeout(300)
    rep(await w.input_value("#r-cat")=="child" and not await w.is_hidden("#r-child"),"Child-safety link preselects the category and shows the 'never attach images' warning")
    await w.fill("#r-about","ABCD-EFGH-JKMN-PQRS"); await w.fill("#r-text","Someone sent me messages asking for photos of children. ID above."); await w.click("#report-form button"); await w.wait_for_timeout(800)
    ticket=await w.inner_text("#r-ticket"); key=await w.inner_text("#r-key"); rep(ticket.startswith("RZ-") and len(key)>10,"Website report gives a ticket and private key",ticket)
    await w.screenshot(path="/tmp/rep_done.png")
    al=ntfy(); rep(any(x["prio"]=="5" and "URGENT" in x["title"] and "ABCD" not in x["body"] for x in al),"Child-safety report sends an URGENT phone alert (no ID or text in the alert)")
    # bot honeypot
    await w.goto(L+"/report"); await w.evaluate("document.getElementById('r-web').value='spam'"); await w.fill("#r-text","buy cheap followers now now now"); await w.click("#report-form button"); await w.wait_for_timeout(600)
    # app report
    a=await (await b.new_context(viewport={"width":390,"height":844})).new_page(); await a.context.add_init_script(CONSENT); a.on("pageerror",lambda e: errs.append(str(e)))
    await a.goto(L+"/app"); await a.wait_for_selector("#onboard:not(.hidden)"); await a.fill("#ob-name","rep"); await a.fill("#ob-pass",P); await a.fill("#ob-pass2",P); await a.click("#ob-create"); await a.wait_for_selector(".idbox",timeout=90000); await a.click("#modal-actions button:has-text('Close')")
    await a.evaluate("reportDialog('WXYZ-2345-6789-ABCD')"); await a.select_option("#rp-cat","scam"); await a.fill("#rp-why","Fake KYC link scam"); await a.click("#modal-actions button:has-text('Send report')"); await a.wait_for_timeout(900)
    rep("Report sent" in await a.inner_text("#modal-title"),"In-app report goes straight to the inbox with a ticket")
    # panel inbox
    await adm.click("[data-v=reports]"); await adm.wait_for_timeout(600)
    lst=await adm.inner_text("#rlist"); rep(ticket in lst and "Scam or fraud" in lst,"Both reports in the inbox (spam bot report dropped)", str(lst.count("RZ-")))
    rep("followers" not in await adm.evaluate("JSON.stringify(REPS)"),"Honeypot blocked the bot report")
    rep(await adm.locator(".rep.child").count()==1 and "15 days left" in lst,"Child-safety report highlighted, with 15-day countdown")
    rep(not await adm.is_hidden("#rbadge"),"Sidebar badge shows open reports")
    await adm.click(f'.rep[data-t="{ticket}"] .rep-h'); el=adm.locator(f'.rep[data-t="{ticket}"]')
    await el.locator("[data-reply]").fill("Thank you. We removed this ID and reported it to the police."); await el.locator("[data-note]").fill("ID removed, complaint filed")
    await el.locator('[data-s="resolved"]').click(); await el.locator("[data-save]").click(); await adm.wait_for_timeout(700)
    await adm.click('#rfilter [data-f="done"]'); await adm.wait_for_timeout(300); rep(ticket in await adm.inner_text("#rlist"),"Marked resolved with reply and private note")
    await adm.screenshot(path="/tmp/rep_panel.png",full_page=True)
    # reporter checks status
    await w.goto(L+"/report#status"); await w.fill("#s-ticket",ticket); await w.fill("#s-key",key); await w.click("#status-form button[type=submit]"); await w.wait_for_timeout(500)
    out=await w.inner_text("#s-out"); rep("Resolved" in out and "removed this ID" in out,"Reporter sees status and your reply with ticket + key")
    await w.fill("#s-key","wrongkey12345"); await w.click("#status-form button[type=submit]"); await w.wait_for_timeout(400); rep("No report" in await w.inner_text("#s-out"),"Wrong key can't read a report")
    rep(not errs,"No page errors",str(errs[:2]))
    print(f"{sum(R)}/{len(R)} passed"); await b.close()
asyncio.run(main())
