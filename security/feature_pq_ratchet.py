import asyncio, json
from playwright.async_api import async_playwright
L="http://localhost:3999"; P="river lamp mango seven"
CONSENT="if(location.pathname==='/signin'){location.replace('/app?c=2026-11.'+Date.now()+(location.search?'&'+location.search.slice(1):'')+location.hash)}"
R=[]
def rep(ok,t,ev=""): R.append(ok); print(("PASS" if ok else "FAIL"),t,ev)
async def onboard(pg,n):
    await pg.goto(L+"/app"); await pg.wait_for_selector("#onboard:not(.hidden)")
    await pg.fill("#ob-name",n); await pg.fill("#ob-pass",P); await pg.fill("#ob-pass2",P); await pg.click("#ob-create"); await pg.wait_for_selector(".idbox",timeout=90000)
    i=(await pg.inner_text(".idbox")).strip(); await pg.click("#modal-actions button:has-text('Close')"); return i
async def addc(pg,i):
    await pg.click("#fab"); await pg.click("[data-nc=contact]"); await pg.fill("#add-id",i); await pg.click("#modal-actions button:has-text('Start chat')"); await pg.wait_for_timeout(1200)
async def say(pg,i,t): await pg.evaluate("id=>openChat(id)",i); await pg.fill("#msg-input",t); await pg.click("#composer .send"); await pg.wait_for_timeout(1200)
has=lambda pg,i,t: pg.evaluate("([id,t])=>msgs(id).filter(m=>m.text===t).length",[i,t])
st=lambda pg,i: pg.evaluate("""id=>{const s=S.sessions[id]; const x=s.s[s.active]; return x?{pqAt:x.pqAt||0, kemAd:!!x.kemAd, kemR:x.kemR?{id:x.kemR.id,used:x.kemR.used}:null, kemS:x.kemS?{id:x.kemS.id,dk:!!x.kemS.dk}:null, kemCt:!!x.kemCt}:null}""",i)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    errs=[]
    async def mk():
        c=await b.new_context(); await c.add_init_script(CONSENT); pg=await c.new_page(); pg.on("pageerror",lambda e: errs.append(str(e))); return pg
    A=await mk(); B=await mk()
    a=await onboard(A,"Alice"); bb=await onboard(B,"Bob")
    await addc(A,bb); await say(A,bb,"hi 1"); await B.wait_for_timeout(1500); await say(B,a,"hello 1"); await A.wait_for_timeout(1500)
    rep(await has(B,a,"hi 1")==1 and await has(A,bb,"hello 1")==1,"Normal chat works")
    # force a PQ step to be due on Alice's side
    await A.evaluate("id=>{const s=S.sessions[id]; s.s[s.active].pqAt=1;}",bb)
    t0=await st(A,bb)
    for k in range(3):
        await say(A,bb,f"a{k}"); await B.wait_for_timeout(1200); await say(B,a,f"b{k}"); await A.wait_for_timeout(1200)
    sa,sb=await st(A,bb),await st(B,a)
    ok=all([await has(B,a,f"a{k}")==1 and await has(A,bb,f"b{k}")==1 for k in range(3)])
    rep(ok,"Messages keep flowing through post-quantum steps")
    rep(sb["kemR"] is not None and sb["kemR"]["used"] and sa["pqAt"]>t0["pqAt"] and sa["kemS"] and not sa["kemS"]["dk"],"Alice's fresh ML-KEM key was used by Bob and then destroyed on Alice's phone",f"A={sa} B={sb}")
    # now Bob's side due too
    await B.evaluate("id=>{const s=S.sessions[id]; s.s[s.active].pqAt=1;}",a)
    for k in range(3):
        await say(B,a,f"c{k}"); await A.wait_for_timeout(1200); await say(A,bb,f"d{k}"); await B.wait_for_timeout(1200)
    sa,sb=await st(A,bb),await st(B,a)
    ok=all([await has(A,bb,f"c{k}")==1 and await has(B,a,f"d{k}")==1 for k in range(3)])
    rep(ok and sa["kemR"] and sa["kemR"]["used"] and sb["kemS"] and not sb["kemS"]["dk"],"And in the other direction",f"A={sa} B={sb}")
    # out-of-order: Alice sends 3 quickly while due, Bob receives them
    await A.evaluate("id=>{const s=S.sessions[id]; s.s[s.active].pqAt=1;}",bb)
    await A.evaluate("id=>openChat(id)",bb)
    for k in range(3): await A.fill("#msg-input",f"burst{k}"); await A.click("#composer .send")
    await B.wait_for_timeout(3000); await say(B,a,"after burst"); await A.wait_for_timeout(2000); await say(A,bb,"final"); await B.wait_for_timeout(2000)
    ok=all([await has(B,a,f"burst{k}")==1 for k in range(3)]) and await has(A,bb,"after burst")==1 and await has(B,a,"final")==1
    rep(ok,"Bursts of messages during a PQ step all arrive")
    # old-app compatibility: Bob ignores advertised keys (like an older app)
    await B.evaluate("()=>{ window.pqNoteHeader = ()=>{}; }")
    await B.add_init_script("") 
    await A.evaluate("id=>{const s=S.sessions[id]; s.s[s.active].pqAt=1;}",bb)
    await B.evaluate("()=>{ pqNoteHeader = function(){}; }")
    for k in range(2):
        await say(A,bb,f"old{k}"); await B.wait_for_timeout(1200); await say(B,a,f"oldr{k}"); await A.wait_for_timeout(1200)
    ok=all([await has(B,a,f"old{k}")==1 and await has(A,bb,f"oldr{k}")==1 for k in range(2)])
    rep(ok,"Chats with an older app (no PQ ratchet) keep working")
    sz=await A.evaluate("id=>JSON.stringify(S.sessions[id]).length",bb); rep(sz<60000,"Session state stays small",f"{sz} bytes")
    rep(not errs,"No page errors",str(errs[:2]))
    print(f"{sum(R)}/{len(R)} passed"); await b.close()
asyncio.run(main())
