import time
from playwright.sync_api import sync_playwright
L="http://localhost:3999"; R=[]
def rep(ok,t,ev=""): R.append(bool(ok)); print(("PASS" if ok else "FAIL"),t,ev)
def info(pg,sel): return pg.evaluate("s=>{const i=document.querySelector(s);return i?[i.type,getComputedStyle(i).webkitTextSecurity,i.autocomplete,i.className]:null}",sel)
with sync_playwright() as p:
  b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--no-proxy-server'])
  # desktop
  c=b.new_context(viewport={"width":1300,"height":900}); pg=c.new_page(); errs=[]; pg.on("pageerror",lambda e: errs.append(str(e)))
  pg.goto(L+"/report"); pg.wait_for_timeout(500)
  t=info(pg,"#s-key"); rep(t[0]=="text" and t[1]=="disc","Website key box: not a password field, shown as dots",t)
  rep(pg.evaluate("document.querySelectorAll('input[type=password]').length")==0,"Website: no password fields anywhere on the page")
  pg.fill("#s-key","abc"); pg.click("[data-eye-for=s-key]"); rep(info(pg,"#s-key")[1]=="none","Website: Show reveals the key")
  pg.click("[data-eye-for=s-key]"); rep(info(pg,"#s-key")[1]=="disc","Website: Hide masks it again")
  pg.goto(L+"/signin"); pg.wait_for_timeout(400)
  for cb in pg.locator("input[type=checkbox]").all(): cb.check()
  pg.click("#c-go"); pg.wait_for_timeout(1500)
  rep(pg.evaluate("document.querySelectorAll('input[type=password]').length")==0,"App (computer): no password fields")
  for s in ["#ob-pass","#ob-pass2","#unlock-pass"]:
    t=info(pg,s); rep(t and t[0]=="text" and t[1]=="disc" and t[2]=="off",f"App {s}: dots, no autofill",t)
  pg.goto(L+"/admin"); pg.wait_for_timeout(500)
  t=info(pg,"#key"); rep(t[0]=="text" and t[1]=="disc","Owner panel key box: dots, not a password field",t)
  pg.fill("#key","secret"); pg.click("#login .eye.in"); rep(info(pg,"#key")[1]=="none","Owner panel eye shows key")
  rep(not errs,"No page errors",errs)
  # phone browser
  m=b.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True); q=m.new_page()
  q.goto(L+"/signin"); q.wait_for_timeout(400)
  for cb in q.locator("input[type=checkbox]").all(): cb.check()
  q.click("#c-go"); q.wait_for_timeout(1500)
  t=info(q,"#unlock-pass"); rep(t[0]=="password" and t[2]=="off","Phone browser: passcode stays a password field (keyboard won't learn it)",t)
  q.goto(L+"/report"); q.wait_for_timeout(400); t=info(q,"#s-key"); rep(t[0]=="text" and t[1]=="disc","Phone browser: report key shown as dots",t)
  b.close()
print(sum(R),"/",len(R))
