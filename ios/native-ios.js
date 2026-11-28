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
})();
