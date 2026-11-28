// Raazdar payment page: makes your Plus code on YOUR device, so our server never sees it.
// 1. pick a secret token and blind it   2. the server signs the blinded value for this paid order
// 3. check the server's proof that it used its one published key   4. unblind -> your code
(function () {
  var box = document.getElementById("issue"); if (!box || !window.RZVOPRF) return;
  var ref = box.getAttribute("data-ref"), plan = box.getAttribute("data-plan"), V = window.RZVOPRF;
  var rand = function (k) { return crypto.getRandomValues(new Uint8Array(k)); };
  var B32 = "0123456789ABCDEFGHJKMNPQRSTVWXYZ";
  function cb32(b) { var bits = 0, val = 0, out = ""; for (var i = 0; i < b.length; i++) { val = ((val << 8) | b[i]) & 0xffff; bits += 8; while (bits >= 5) { out += B32[(val >>> (bits - 5)) & 31]; bits -= 5; } } if (bits) out += B32[(val << (5 - bits)) & 31]; return out; }
  function show(code, fp) {
    box.innerHTML = "";
    var p1 = document.createElement("p"); p1.textContent = "Your Raazdar Plus code:"; box.appendChild(p1);
    var c = document.createElement("p"); c.className = "paycode"; c.textContent = code; box.appendChild(c);
    var cp = document.createElement("button"); cp.type = "button"; cp.textContent = "Copy code"; cp.onclick = function () { try { navigator.clipboard.writeText(code); cp.textContent = "Copied ✓"; } catch (e) {} }; box.appendChild(cp);
    var p2 = document.createElement("p"); p2.innerHTML = "<b>Save it now</b> (copy it or take a screenshot). Then open Raazdar → <b>You → Raazdar Plus</b>, paste the code and tap <b>Redeem</b>. Anyone with the code can use it once."; box.appendChild(p2);
    var p3 = document.createElement("p"); p3.className = "muted"; p3.textContent = "Signed with Raazdar's published key " + fp + "."; box.appendChild(p3);
  }
  function fail(msg) { box.innerHTML = ""; var p = document.createElement("p"); p.textContent = msg + " Your payment is safe: write to us with your payment ID and we'll send your code."; box.appendChild(p); }
  var saved = null; try { saved = JSON.parse(localStorage.getItem("rzcode:" + ref) || "null"); } catch (e) {}
  if (saved && saved.code) return show(saved.code, saved.fp);
  fetch("/api/vkeys").then(function (r) { return r.json(); }).then(function (keys) {
    var key = keys[plan]; if (!key) throw new Error("no key");
    var st = V.blind(plan, rand);
    return fetch("/api/issue", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ref: ref, B: st.B }) })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || "error"); return j; }); })
      .then(function (ev) {
        var code = "RZP-" + cb32(V.finalize(plan, st, key.K, ev)).match(/.{1,4}/g).join("-");
        try { localStorage.setItem("rzcode:" + ref, JSON.stringify({ code: code, fp: key.fp })); } catch (e) {}
        show(code, key.fp);
      });
  }).catch(function (e) { fail(String(e && e.message || "Something went wrong.") === "This order's code was already issued" ? "This order's code was already made in another browser tab or device." : "We couldn't make your code."); });
})();
