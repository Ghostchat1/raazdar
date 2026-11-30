import asyncio
from playwright.async_api import async_playwright
L="http://localhost:3999"; P="river lamp mango seven"
CONSENT="if(location.pathname==='/signin'){location.replace('/app?c=2026-11.'+Date.now()+(location.search?'&'+location.search.slice(1):'')+location.hash)}"
R=[]
def rep(ok,t,ev=""): R.append(bool(ok)); print(("PASS" if ok else "FAIL"),t,ev)
async def onboard(pg,n):
    await pg.goto(L+"/app"); await pg.wait_for_selector("#onboard:not(.hidden)")
    await pg.fill("#ob-name",n); await pg.fill("#ob-pass",P); await pg.fill("#ob-pass2",P); await pg.click("#ob-create"); await pg.wait_for_selector(".idbox",timeout=90000)
    i=(await pg.inner_text(".idbox")).strip(); await pg.click("#modal-actions button:has-text('Close')"); return i
async def addc(pg,i):
    await pg.click("#fab"); await pg.click("[data-nc=contact]"); await pg.fill("#add-id",i); await pg.click("#modal-actions button:has-text('Start chat')"); await pg.wait_for_timeout(1200)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    errs=[]
    async def mk():
        c=await b.new_context(viewport={"width":1200,"height":850}); await c.add_init_script(CONSENT); pg=await c.new_page(); pg.on("pageerror",lambda e: errs.append(str(e))); return pg
    A=await mk(); B=await mk(); C=await mk()
    a=await onboard(A,"Asha"); bb=await onboard(B,"Bilal"); cc=await onboard(C,"Chetan")
    await addc(A,bb); await addc(A,cc)
    gid=await A.evaluate("([x,y])=>createGroup('Team',[x,y])",[bb,cc]); await A.wait_for_timeout(2500)
    gid=await A.evaluate("Object.keys(S.groups)[0]")
    await A.evaluate("id=>openChat(id)",gid)
    # poll
    await A.click("#btn-plus"); await A.click(".attach-grid [data-a=poll]")
    await A.fill("#pl-q","Lunch?"); opts=A.locator(".pl-o"); await opts.nth(0).fill("Pizza"); await opts.nth(1).fill("Dosa"); await opts.nth(2).fill("Salad")
    await A.click("#modal-actions button:has-text('Send poll')"); await B.wait_for_timeout(2500)
    await B.evaluate("id=>openChat(id)",gid); await B.wait_for_timeout(500)
    rep(await B.locator(".poll .popt").count()==3,"Poll arrives in the group with 3 options")
    await B.locator(".popt").nth(1).click(); await A.wait_for_timeout(2000)
    await C.evaluate("id=>openChat(id)",gid); await C.wait_for_timeout(300); await C.locator(".popt").nth(1).click(); await A.wait_for_timeout(2000)
    t=await A.evaluate("id=>{const m=msgs(id).find(x=>x.kind==='poll'); return Object.values(m.votes).map(v=>v.join())}",gid)
    rep(sorted(t)==["1","1"],"Votes from both members reach the poll creator",str(t))
    w=await A.evaluate("()=>[...document.querySelectorAll('.pbar')].map(x=>x.style.width)")
    rep(w[1]=="100%","Vote bars drawn (CSP-safe)",str(w))
    # mention
    await B.evaluate("id=>openChat(id)",bb) if False else None
    await C.fill("#msg-input","hi all"); await C.click("#composer .send"); await A.wait_for_timeout(2500)
    await C.evaluate("()=>{ const k=Object.keys(S.groups)[0]; S.groups[k].muteUntil=9e15; closeChat && closeChat(); }")
    await A.evaluate("id=>openChat(id)",gid); await A.fill("#msg-input","hey @Chet"); await A.dispatch_event("#msg-input","input")
    await A.wait_for_timeout(300); n=await A.locator("#mention-bar [data-men]").count()
    rep(n==1,"Typing @ suggests the matching member")
    await A.click("#mention-bar [data-men]"); v=await A.input_value("#msg-input"); rep(v.startswith("hey @Chetan "),"Picking inserts the name",v)
    await A.fill("#msg-input", v+"please check"); await A.click("#composer .send"); await C.wait_for_timeout(2500)
    st=await C.evaluate("()=>{const g=Object.values(S.groups)[0]; const m=msgs(g.gid).slice(-1)[0]; return {men:!!m.men, mention:!!g.mention, unread:g.unread}}")
    rep(st["men"] and st["mention"],"Mentioned member is flagged even with the group muted",str(st))
    # archive & mute UI
    await B.evaluate("id=>{ toggleArchive(conv(id)); }",gid); await B.wait_for_timeout(300)
    hidden=await B.evaluate("id=>!document.querySelector(`.chat-item[data-id='${id}']`)",gid)
    rep(hidden and await B.locator(".arch-row").count()==1,"Archived chat leaves the list; 'Archived' row appears")
    await B.click(".arch-row"); shown=await B.evaluate("id=>!!document.querySelector(`.chat-item[data-id='${id}']`)",gid); rep(shown,"Archived view shows it")
    # contact card
    await A.evaluate("id=>openChat(id)",bb); await A.click("#btn-plus"); await A.click(".attach-grid [data-a=contact]")
    items=await A.locator("#modal-actions .menu-item").all_inner_texts(); print("   share menu:",items)
    await A.locator("#modal-actions .menu-item").nth(1).click(); await B.wait_for_timeout(3000)
    print("   B knows A:", await B.evaluate("id=>({c:!!S.contacts[id], h:!!(S.hidden||{})[id], m:(S.msgs[id]||[]).map(x=>x.kind||'text')})",a), "A sent:", await A.evaluate("id=>msgs(id).map(x=>[x.kind,x.status])",bb))
    await B.evaluate("id=>{showArchived=false; openChat(id)}",a); await B.wait_for_timeout(400)
    rep(await B.locator(".ccard").count()==1,"Contact card arrives")
    await B.click(".ccard [data-addc]"); await B.wait_for_timeout(1500)
    rep(await B.evaluate("id=>!!S.contacts[id]",cc),"Tapping Message adds that contact and opens the chat")
    # voice speed button present on a fake voice message
    await B.evaluate("id=>{msgs(id).push({mid:'v1',from:id,me:false,kind:'voice',data:'',dur:3,ts:Date.now()}); renderMessages()}",a)
    await B.evaluate("id=>openChat(id)",a); await B.click("[data-spd]"); sp=await B.inner_text("[data-spd]"); rep(sp=="1.5×","Voice speed cycles",sp)
    rep(not errs,"No page errors",str(errs[:3]))
    print(f"{sum(R)}/{len(R)} passed"); await b.close()
asyncio.run(main())
