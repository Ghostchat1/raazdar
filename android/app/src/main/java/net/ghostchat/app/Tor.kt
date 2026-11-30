package net.ghostchat.app

import android.content.BroadcastReceiver
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.ServiceConnection
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import java.util.concurrent.Executor
import androidx.localbroadcastmanager.content.LocalBroadcastManager
import androidx.webkit.ProxyConfig
import androidx.webkit.ProxyController
import androidx.webkit.WebViewFeature
import org.json.JSONObject
import org.torproject.jni.TorService

/**
 * "Hide my IP": runs Tor inside the app and sends ALL of the app's traffic through it.
 *
 * Fail-closed: while the switch is on, the app's network is pointed at a dead local port until
 * Tor has finished connecting. So nothing ever leaks out directly, even for a moment.
 * The server then sees a Tor exit (or nothing at all, with the .onion address), never your IP.
 *
 * Calls are switched off while this is on (the app enforces it): calls use UDP, which Tor
 * can't carry, and would reveal your IP.
 */
class Tor(private val a: MainActivity, private val report: (String) -> Unit) {
    private val prefs = a.getSharedPreferences("gc", Context.MODE_PRIVATE)
    @Volatile var status = "OFF"; private set
    private var svc: TorService? = null
    private var bound = false
    private val handler = Handler(Looper.getMainLooper())
    private val main = Executor { r -> handler.post(r) }

    fun supported(): Boolean = try { WebViewFeature.isFeatureSupported(WebViewFeature.PROXY_OVERRIDE) } catch (e: Throwable) { false }
    fun wanted(): Boolean = supported() && prefs.getBoolean("tor", false)
    fun json(): String = JSONObject().put("available", supported()).put("on", wanted()).put("status", status).toString()

    private val rx = object : BroadcastReceiver() {
        override fun onReceive(c: Context, i: Intent) {
            if (i.getStringExtra(TorService.EXTRA_SERVICE_PACKAGE_NAME).let { it != null && it != a.packageName }) return
            val st = i.getStringExtra(TorService.EXTRA_STATUS) ?: return
            if (!bound) return
            when (st) {
                TorService.STATUS_ON -> useTor()
                TorService.STATUS_OFF, TorService.STATUS_STOPPING -> { blackhole(); set("STARTING") }
            }
        }
    }
    private val conn = object : ServiceConnection {
        override fun onServiceConnected(n: ComponentName, b: IBinder) {
            svc = (b as? TorService.LocalBinder)?.service
        }
        override fun onServiceDisconnected(n: ComponentName) { svc = null; if (bound) { blackhole(); set("STARTING") } }
    }

    /** Call once at start-up, BEFORE the app page loads. [then] runs when it's safe to load. */
    fun boot(then: () -> Unit) {
        if (!wanted()) { then(); return }
        set("STARTING")
        if (!blackhole(then)) { prefs.edit().putBoolean("tor", false).apply(); set("ERROR"); then(); return }
        bind()
    }

    fun setOn(on: Boolean) {
        if (!supported()) return
        prefs.edit().putBoolean("tor", on).apply()
        if (on) {
            set("STARTING")
            if (!blackhole()) { prefs.edit().putBoolean("tor", false).apply(); set("ERROR"); return }
            bind()
        } else stop()
    }

    private fun bind() {
        if (bound) return
        LocalBroadcastManager.getInstance(a).registerReceiver(rx, IntentFilter(TorService.ACTION_STATUS))
        bound = a.bindService(Intent(a, TorService::class.java), conn, Context.BIND_AUTO_CREATE)
        if (!bound) { set("ERROR") }
    }

    private fun stop() {
        if (bound) {
            try { LocalBroadcastManager.getInstance(a).unregisterReceiver(rx) } catch (e: Exception) { }
            try { a.unbindService(conn) } catch (e: Exception) { }
        }
        bound = false; svc = null
        try {
            ProxyController.getInstance().clearProxyOverride(main) { set("OFF") }
        } catch (e: Throwable) { set("OFF") }
    }

    fun destroy() {
        if (!bound) return
        try { LocalBroadcastManager.getInstance(a).unregisterReceiver(rx) } catch (e: Exception) { }
        try { a.unbindService(conn) } catch (e: Exception) { }
        bound = false
    }

    /** Tor is connected: point the app at its SOCKS port (it resolves names inside Tor, so no DNS leak). */
    private fun useTor() {
        val port = svc?.socksPort ?: 0
        if (port <= 0) { handler.postDelayed({ if (bound) useTor() }, 500); return }
        if (!proxy("socks5://127.0.0.1:$port") { set("ON") } && !proxy("socks://127.0.0.1:$port") { set("ON") }) set("ERROR")
    }

    /** Points the app at a closed local port: every connection fails instead of going out directly. */
    private fun blackhole(then: (() -> Unit)? = null): Boolean =
        proxy("socks5://127.0.0.1:9") { then?.invoke() } || proxy("socks://127.0.0.1:9") { then?.invoke() }

    private fun proxy(rule: String, done: () -> Unit): Boolean = try {
        // no bypass rules: even "localhost" style addresses go through the proxy
        val cfg = ProxyConfig.Builder().addProxyRule(rule).removeImplicitRules().build()
        ProxyController.getInstance().setProxyOverride(cfg, main) { done() }
        true
    } catch (e: Throwable) { false }

    private fun set(s: String) { status = s; a.runOnUiThread { report(s) } }
}
