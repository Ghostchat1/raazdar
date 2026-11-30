import asyncio, json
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
async def send(pg,cid,text):
    await pg.evaluate("id=>openChat(id)",cid); await pg.fill("#msg-input",text); await pg.click("#composer .send")
async def texts(pg,cid): return await pg.evaluate("id=>(S.msgs[id]||[]).filter(m=>!m.sys).map(m=>(m.me?'me:':'them:')+(m.text||m.kind))",cid)
async def until(pg,expr,arg=None,t=20000):
    for _ in range(t//250):
        try:
            if await pg.evaluate(expr,arg): return True
        except Exception: pass
        await pg.wait_for_timeout(250)
    return False
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    errs=[]
    async def mk():
        c=await b.new_context(viewport={"width":1200,"height":850}); await c.add_init_script(CONSENT); pg=await c.new_page(); pg.on("pageerror",lambda e: errs.append(str(e))); return pg
    A=await mk(); B=await mk(); A2=await mk()
    a=await onboard(A,"Asha"); bb=await onboard(B,"Bilal")
    await addc(A,bb); await send(A,bb,"hello before linking")
    rep(await until(B,"id=>(S.msgs[id]||[]).length>0",a),"Normal chat works before linking")
    await B.evaluate("id=>{S.contacts[id].request=false;persist()}",a)
    # --- link a laptop ---
    await A.evaluate("ACTIONS.devices()"); await A.fill("#dv-name","Office laptop")
    await A.click("#modal-actions button:has-text('Link a new device')")
    await A.wait_for_selector("#dv-link",timeout=20000); link=await A.input_value("#dv-link")
    await A.evaluate("closeModal()")
    rep("#link=" in link,"Main phone makes a one-time link (with QR)",link[:60])
    dl=await A.evaluate("S.dl"); rep(dl and len(dl["devs"])==1,"Signed device list has the new device",str(dl and dl["devs"]))
    await A2.goto(link); await A2.wait_for_selector("#rp",timeout=20000); await A2.fill("#rp",P); await A2.click("#modal-actions button:has-text('Restore')")
    await until(A2,"()=>typeof S!=='undefined' && !!S && !!S.me",None,90000)
    me=await A2.evaluate("({id:S.me.id,dev:S.me.dev,spk:S.spks.map(x=>x.id),sess:Object.keys(S.sessions||{}).length})")
    rep(me["id"]==a and me["dev"]==dl["devs"][0],"Laptop opens the SAME ID as a linked device",str(me))
    rep(all(x.startswith(me["dev"]) and len(x)==18 for x in me["spk"]),"Laptop made its OWN prekeys, bound to its device name",str(me["spk"]))
    rep(me["sess"]==0,"No encryption sessions were copied from the phone")
    rep("hello before linking" in "".join(await texts(A2,bb)),"Chat history came across")
    rep(await until(A2,"()=>ready&&dropReady"),"Laptop connects on its own device address")
    keys=json.loads(await B.evaluate("id=>fetch(BASE()+'/api/keys/'+id).then(r=>r.text())",a))
    rep(me["dev"] in keys.get("devs",{}),"Server lists the laptop's signed prekey",str(list(keys.get("devs",{}).keys())))
    # --- Bob learns about the laptop and both copies get his message ---
    rep(await until(B,"([id,d])=>!!((S.contacts[id]||{}).devs||{})[d]",[a,me["dev"]],25000),"Bob's app learns the new device (announced, no 10-minute wait)")
    await send(B,a,"hi from Bilal")
    rep(await until(A,"id=>(S.msgs[id]||[]).some(m=>m.text==='hi from Bilal')",bb),"Phone receives Bilal's message")
    rep(await until(A2,"id=>(S.msgs[id]||[]).some(m=>m.text==='hi from Bilal')",bb),"Laptop receives Bilal's message too")
    nsess=await B.evaluate("id=>Object.keys(S.sessions).filter(k=>k.startsWith(id))",a)
    rep(len(nsess)==2,"Bob has a separate encryption session per device",str(nsess))
    # --- laptop sends: Bob gets it, phone gets a copy as 'mine' ---
    await send(A2,bb,"typed on laptop")
    rep(await until(B,"id=>(S.msgs[id]||[]).some(m=>m.text==='typed on laptop'&&!m.me)",a),"Bob receives the laptop's message from Asha")
    rep(await until(A,"id=>(S.msgs[id]||[]).some(m=>m.text==='typed on laptop'&&m.me)",bb),"Phone shows it as sent by me (synced)")
    await send(A,bb,"typed on phone")
    rep(await until(A2,"id=>(S.msgs[id]||[]).some(m=>m.text==='typed on phone'&&m.me)",bb),"Laptop shows the phone's sent message")
    rep(await until(B,"id=>(S.msgs[id]||[]).some(m=>m.text==='typed on phone')",a),"Bob gets the phone's message")
    # Bob replies, reply reaches both (Bob saw the laptop device in a session)
    await send(B,a,"reply 2")
    rep(await until(A2,"id=>(S.msgs[id]||[]).some(m=>m.text==='reply 2')",bb) and await until(A,"id=>(S.msgs[id]||[]).some(m=>m.text==='reply 2')",bb),"Replies keep reaching both devices (ratchets advance per device)")
    sn=await B.evaluate("id=>safetyNumber?1:0",a) if False else None
    # group created on phone appears on laptop
    gid=await A.evaluate("id=>createGroup('Family',[id]).then(()=>Object.keys(S.groups)[0])",bb)
    rep(await until(A2,"g=>!!(S.groups||{})[g]",gid),"A group made on the phone appears on the laptop")
    await send(B,gid,"group hi")
    rep(await until(A2,"g=>(S.msgs[g]||[]).some(m=>m.text==='group hi')",gid),"Group messages reach the laptop")
    # tampering: the server can't add a device (unsigned list rejected)
    r=await B.evaluate("""async(id)=>{ const k=await (await fetch(BASE()+'/api/keys/'+id)).json(); k.dl.devs.push('zzzzzz'); return k }""",a)
    bad=await B.evaluate("""async([id,k])=>{ const real=window.fetch; window.fetch=async()=>new Response(JSON.stringify(k)); try{ const v=await fetchVerifiedKeys(id); return Object.keys(v.devs).length } catch(e){ return 'err:'+e.message } finally{ window.fetch=real } }""",[a,r])
    rep(bad==0 or str(bad).startswith("err"),"A device list the identity didn't sign is ignored",str(bad))
    # remove the laptop
    await A.evaluate("ACTIONS.devices()"); await A.click("[data-unlink]"); await A.click("#modal-actions button:has-text('Remove')")
    rep(await until(A2,"()=>!S",None,25000),"Removed laptop erases its copy")
    keys=json.loads(await B.evaluate("id=>fetch(BASE()+'/api/keys/'+id).then(r=>r.text())",a))
    rep(not keys.get("devs"),"Server no longer offers the removed device",str(keys.get("devs")))
    rep(await until(B,"id=>!Object.keys((S.contacts[id]||{}).devs||{}).length",a,25000),"Bob's app stops sealing copies for it")
    await send(B,a,"after removal")
    rep(await until(A,"id=>(S.msgs[id]||[]).some(m=>m.text==='after removal')",bb),"Phone keeps working after removal")
    rep(not errs,"No page errors",str(errs[:3]))
    print(f"{sum(R)}/{len(R)} passed"); await b.close()
asyncio.run(main())
