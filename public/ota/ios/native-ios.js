// Raazdar for iPhone: a tiny native bridge for the bundled web app (loaded before app.js).
// The app's code lives INSIDE the iPhone app (never downloaded); only messages go to the server.
(function () {
  var KEY = "rz_server", DEF = "https://raazdar.app";
  function get() { try { return localStorage.getItem(KEY) || DEF; } catch (e) { return DEF; } }
  window.GhostNative = {
    platform: function () { return "ios"; },
    server: get,
    setServer: function (v) { try { localStorage.setItem(KEY, String(v || DEF)); } catch (e) {} },
    store: function () { return true; }, // App Store build: no outside "Buy" links
    panic: function () { // wipe everything on this phone (iOS never lets an app uninstall itself)
      try { localStorage.clear(); sessionStorage.clear(); } catch (e) {}
      var done = function () { location.replace("/index.html"); };
      try {
        if (indexedDB.databases) indexedDB.databases().then(function (l) { return Promise.all(l.map(function (d) { return new Promise(function (r) { var q = indexedDB.deleteDatabase(d.name); q.onsuccess = q.onerror = q.onblocked = r; }); })); }).then(done, done);
        else done();
      } catch (e) { done(); }
      try { if (window.caches) caches.keys().then(function (k) { k.forEach(function (n) { caches.delete(n); }); }); } catch (e) {}
    }
  };

  // ---- Face ID / Touch ID unlock (native side: ios/App/App/RaazdarBio.swift) ----
  // app.js asks bioAvail()/bioOn() synchronously, so the answer is fetched once at start-up and kept here;
  // a "rz-bio" event tells the app when it's ready (so the lock screen can offer Face ID straight away).
  var bio = { avail: false, on: false, kind: "none" };
  function nat(method, opts) {
    try {
      var C = window.Capacitor;
      if (C && C.nativePromise) return C.nativePromise("RaazdarBio", method, opts || {});
      if (C && C.Plugins && C.Plugins.RaazdarBio) return C.Plugins.RaazdarBio[method](opts || {});
    } catch (e) {}
    return Promise.reject(new Error("Face ID bridge missing"));
  }
  function reply(r) { try { if (window.onBio) window.onBio(r && r.kind ? r : { kind: "error" }); } catch (e) {} }
  function refresh() {
    return nat("status").then(function (s) {
      bio.avail = !!(s && s.avail); bio.on = !!(s && s.on); bio.kind = (s && s.kind) || "none";
    }, function () {}).then(function () { try { window.dispatchEvent(new Event("rz-bio")); } catch (e) {} });
  }
  var G = window.GhostNative;
  G.bioAvail = function () { return bio.avail; };
  G.bioOn = function () { return bio.on; };
  G.bioKind = function () { return bio.kind; };
  G.bioEnroll = function (p) { nat("enroll", { pass: String(p || "") }).then(function (r) { if (r && r.kind === "enrolled") bio.on = true; reply(r); }, function () { reply({ kind: "error" }); }); };
  G.bioUnlock = function () { nat("unlock").then(function (r) { if (r && (r.kind === "changed" || r.kind === "off")) bio.on = false; reply(r); }, function () { reply({ kind: "error" }); }); };
  G.bioOff = function () { bio.on = false; nat("off").catch(function () {}); };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", refresh); else refresh();

  // ---- camera / microphone for calls (native side: MainViewController.swift, RaazdarSystemPlugin) ----
  function sys(method, opts) {
    try { var C = window.Capacitor; if (C && C.nativePromise) return C.nativePromise("RaazdarSystem", method, opts || {}); } catch (e) {}
    return Promise.reject(new Error("system bridge missing"));
  }
  G.permState = function (k) { return sys("perm", { kind: String(k) }).then(function (r) { return (r && r.state) || ""; }, function () { return ""; }); };
  G.openSettings = function () { sys("openSettings").catch(function () {}); };
  G.openUrl = function (u) { sys("openUrl", { url: String(u) }).catch(function () {}); };
  G.shareText = function (t) { return sys("share", { text: String(t) }).catch(function () {}); };

  // ---- signed instant updates (native side: ios/App/App/RaazdarUpdate.swift) ----
  function upd(method, opts) {
    try {
      var C = window.Capacitor;
      if (C && C.nativePromise) return C.nativePromise("RaazdarUpdate", method, opts || {});
    } catch (e) {}
    return Promise.reject(new Error("update bridge missing"));
  }
  G.otaInfo = function () { return upd("info").then(function (r) { return r && r.json || "{}"; }); };
  G.otaBegin = function (m, s) { return upd("begin", { manifest: String(m), sig: String(s) }).then(function (r) { return !!(r && r.ok); }, function () { return false; }); };
  G.otaPut = function (n, b) { return upd("put", { name: String(n), b64: String(b) }).then(function (r) { return !!(r && r.ok); }, function () { return false; }); };
  G.otaCommit = function () { return upd("commit").then(function (r) { return !!(r && r.ok); }, function () { return false; }); };
  G.otaOk = function () { upd("ok").catch(function () {}); };
})();
