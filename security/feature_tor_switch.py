import asyncio, re
import sys, types
_src=open('/home/claude/test/native.py').read().replace('asyncio.run(main())','')
N=types.ModuleType('native'); exec(compile(_src,'native.py','exec'),N.__dict__)
from playwright.async_api import async_playwright
STUB = N.STUB.replace("meshVisible:()=>{} };", """meshVisible:()=>{},
  torGet:()=>JSON.stringify(window.__tor), torSet:(on)=>{window.__calls.push('torSet:'+on); window.__tor.on=on; window.__tor.status=on?'STARTING':'OFF'} };
 window.__tor={available:true,on:false,status:'OFF'};
 window.__ws=0; const W=window.WebSocket; window.WebSocket=function(u,p){window.__ws++; return new W(u,p)}; window.WebSocket.prototype=W.prototype; Object.assign(window.WebSocket,{OPEN:1,CLOSED:3,CONNECTING:0,CLOSING:2});""")
assert STUB != N.STUB
async def main():
    ok = 0; tot = 0
    def chk(name, cond):
        nonlocal ok, tot; tot += 1; ok += bool(cond); print(("PASS " if cond else "FAIL ") + name)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox","--disable-features=LocalNetworkAccessChecks,PrivateNetworkAccessSendPreflights,PrivateNetworkAccessRespectPreflightResults,BlockInsecurePrivateNetworkRequests"])
        ctx = await b.new_context(viewport={"width":390,"height":780})
        await ctx.route(N.APP+"/**", N.route); await ctx.add_init_script(STUB)
        pg = await ctx.new_page(); errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(N.APP+"/"); await pg.wait_for_selector("#ob-server-wrap:not(.hidden)")
        await pg.fill("#ob-server", N.SERVER); await pg.check("#ob-consent"); await pg.check("#ob-adult"); await pg.fill("#ob-name","Torry"); await pg.fill("#ob-pass",N.P); await pg.fill("#ob-pass2",N.P); await pg.click("#ob-create")
        await pg.wait_for_selector(".idbox", timeout=20000); await pg.click("#modal-actions button:has-text('Close')")
        await pg.wait_for_function("typeof ready!=='undefined' && ready && dropReady", timeout=15000)
        chk("calls allowed while Tor is off", await pg.evaluate("CALL_OK()"))
        await pg.evaluate("renderSecurity()")
        html = await pg.inner_html("#sec-body")
        chk("Security shows 'Hide my IP (Tor)' row", "Hide my IP (Tor)" in html)
        chk("check list offers 'Turn on' for the connection", 'data-act="tor"' in html)
        await pg.evaluate("ACTIONS.tor()")
        chk("dialog explains calls are off", "Calls are off while this is on" in await pg.inner_text("#modal-body"))
        await pg.click("#modal-actions button:has-text('Turn on')")
        chk("bridge torSet(true) called", "torSet:true" in await pg.evaluate("__calls"))
        chk("calls blocked as soon as the switch is on", not await pg.evaluate("CALL_OK()"))
        chk("call message explains why", "reveal" in await pg.evaluate("CALL_OFF_MSG()"))
        n0 = await pg.evaluate("__ws")
        await pg.evaluate("__tor.status='ON'; onTorStatus('ON')")
        await pg.wait_for_function(f"__ws >= {n0+2} && ready && dropReady", timeout=20000)
        chk("both sockets reconnected through the new route", True)
        await pg.evaluate("renderSecurity()")
        chk("Security check shows 'Hidden connection (Tor)'", "Hidden connection (Tor)" in await pg.inner_html("#sec-body"))
        await pg.evaluate("securityDialog()")
        chk("Security details: 'Through Tor'", "Through Tor" in await pg.inner_text("#modal-body"))
        await pg.evaluate("closeModal(); ACTIONS.tor()")
        chk("dialog status shows On", "On ✓" in await pg.inner_text("#tor-st"))
        await pg.click("#modal-actions button:has-text('Turn off')")
        chk("bridge torSet(false) called", "torSet:false" in await pg.evaluate("__calls"))
        chk("calls allowed again", await pg.evaluate("CALL_OK()"))
        # no Tor support on this phone -> no row
        await pg.evaluate("__tor.available=false; renderSecurity()")
        chk("row hidden when the phone can't run it", "Hide my IP (Tor)" not in await pg.inner_html("#sec-body"))
        chk("no page errors", not errs)
        if errs: print(errs)
        print(f"{ok}/{tot}")
        await b.close()
asyncio.run(main())
