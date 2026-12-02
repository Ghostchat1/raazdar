# Signed instant updates, app side. Setup as feature_iphone_bundle.py, plus test-signed manifests in public/ota
# (python3 tools/ota-sign.py <throwaway-key.pem>) copied to the test server; delete them afterwards.
# Signed instant updates, the app side: the iPhone build downloads the signed manifest and each file from
# the server (allowed cross-origin), checks each SHA-256 itself and hands the files to the native store.
import asyncio, json, hashlib, base64
from playwright.async_api import async_playwright
R=[]
def rep(ok,t,ev=""): R.append(bool(ok)); print(("PASS" if ok else "FAIL"),t,ev)
IPH="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148"
def stub(seq, bad=0):
    return """try{localStorage.setItem('rz_server','http://localhost:3999')}catch(e){}
window.__ota={begin:null,puts:{},commit:false,ok:false};
window.Capacitor={nativePromise:function(pl,m,o){
  if(pl==='RaazdarBio') return Promise.resolve(m==='status'?{avail:false,on:false,kind:'face'}:{kind:'error'});
  if(pl!=='RaazdarUpdate') return Promise.reject('x');
  if(m==='info') return Promise.resolve({json:JSON.stringify({api:1,enabled:true,seq:%d,bad:%d,version:''})});
  if(m==='begin'){ __ota.begin={manifest:o.manifest,sig:o.sig}; return Promise.resolve({ok:true}); }
  if(m==='put'){ __ota.puts[o.name]=o.b64; return Promise.resolve({ok:true}); }
  if(m==='commit'){ __ota.commit=true; return Promise.resolve({ok:true}); }
  if(m==='ok'){ __ota.ok=true; return Promise.resolve({}); }
}};"""%(seq,bad)
async def main():
  man=json.load(open("public/ota/ios.json"))
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--no-proxy-server"])
    c=await b.new_context(viewport={"width":390,"height":844},user_agent=IPH,is_mobile=True); await c.add_init_script(stub(0))
    I=await c.new_page(); errs=[]; I.on("pageerror",lambda e: errs.append(str(e)))
    await I.goto("http://localhost:4000/index.html"); await I.wait_for_selector("#onboard:not(.hidden)")
    rep(await I.evaluate("__ota.ok"),"App tells the phone it started properly (keeps the new version)")
    await I.evaluate("(async()=>{await otaCheck();return 0})()")
    st=await I.evaluate("__ota")
    rep(st["begin"] and st["begin"]["manifest"]==open("public/ota/ios.json").read(),"Signed manifest is passed to the phone exactly as signed")
    ok=set(st["puts"].keys())==set(man["files"].keys())
    rep(ok,"Every file in the update is downloaded",len(st["puts"]))
    good=all(hashlib.sha256(base64.b64decode(v)).hexdigest()==man["files"][k]["sha256"] for k,v in st["puts"].items())
    rep(good,"Each file handed over matches its signed fingerprint")
    rep("native-ios.js" in st["puts"] and b"native-ios.js" in base64.b64decode(st["puts"]["index.html"]),"iPhone update carries the iPhone bridge and its start page")
    rep(st["commit"],"Update is committed")
    rep("ready" in (await I.evaluate("(document.querySelector('.toast')||{}).textContent||''")),"User sees 'ready, starts next time'")
    # already up to date: nothing downloaded
    c2=await b.new_context(user_agent=IPH); await c2.add_init_script(stub(man["seq"])); J=await c2.new_page()
    await J.goto("http://localhost:4000/index.html"); await J.wait_for_selector("#onboard:not(.hidden)"); await J.evaluate("(async()=>{await otaCheck();return 0})()")
    rep(await J.evaluate("__ota.begin===null"),"Phone already on this version: nothing downloaded")
    # a version that crashed before is skipped
    c3=await b.new_context(user_agent=IPH); await c3.add_init_script(stub(0, man["seq"])); K=await c3.new_page()
    await K.goto("http://localhost:4000/index.html"); await K.wait_for_selector("#onboard:not(.hidden)"); await K.evaluate("(async()=>{await otaCheck();return 0})()")
    rep(await K.evaluate("__ota.begin===null"),"A version that failed to start before is not downloaded again")
    # server altered a file after signing: stop before committing
    open("public/qr.js","a").write("\n//altered\n")
    c4=await b.new_context(user_agent=IPH); await c4.add_init_script(stub(0)); L=await c4.new_page()
    await L.goto("http://localhost:4000/index.html"); await L.wait_for_selector("#onboard:not(.hidden)"); await L.evaluate("(async()=>{await otaCheck();return 0})()")
    rep(await L.evaluate("__ota.commit===false && !('qr.js' in __ota.puts)"),"File changed on the server after signing: refused, nothing installed")
    rep(not errs,"No errors",errs[:2])
    await b.close()
  print(f"{sum(R)}/{len(R)} passed")
asyncio.run(main())
