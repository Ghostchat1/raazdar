package net.ghostchat.app

import android.content.ComponentName
import android.content.Context
import android.content.pm.PackageManager
import android.webkit.JavascriptInterface
import android.content.ContentValues
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import android.util.Base64
import android.widget.Toast
import java.io.File

/** The small set of native powers the web app may use (window.GhostNative in JavaScript). */
/** Server used unless the person enters another one. */
const val DEFAULT_SERVER = "https://raazdar.app"

class GhostBridge(private val a: MainActivity) {
    private val prefs = a.getSharedPreferences("gc", Context.MODE_PRIVATE)
    // https anywhere; plain http ONLY for .onion, which Tor already encrypts (VAPT fix A2)
    private val serverRe = Regex("^(https://[A-Za-z0-9.-]+(:\\d+)?|http://[a-z2-7]{56}\\.onion(:\\d+)?)$")

    @JavascriptInterface
    fun server(): String = prefs.getString("server", DEFAULT_SERVER) ?: DEFAULT_SERVER

    /** Saves a received (already decrypted) file to the phone's Downloads folder. */
    @JavascriptInterface
    fun saveFile(name: String, mime: String, b64: String) {
        val safe = name.replace(Regex("[\\\\/:*?\"<>|\\u0000-\\u001f]"), "_").take(80).ifBlank { "file" }
        try {
            val bytes = Base64.decode(b64, Base64.DEFAULT)
            if (Build.VERSION.SDK_INT >= 29) {
                val v = ContentValues().apply {
                    put(MediaStore.Downloads.DISPLAY_NAME, safe)
                    put(MediaStore.Downloads.MIME_TYPE, mime.ifBlank { "application/octet-stream" })
                }
                val uri = a.contentResolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v) ?: throw Exception("no uri")
                a.contentResolver.openOutputStream(uri)?.use { it.write(bytes) }
            } else {
                val dir = a.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS) ?: throw Exception("no dir")
                File(dir, safe).writeBytes(bytes)
            }
            a.runOnUiThread { Toast.makeText(a, "Saved to Downloads: $safe", Toast.LENGTH_SHORT).show() }
        } catch (e: Exception) {
            a.runOnUiThread { Toast.makeText(a, "Couldn't save the file", Toast.LENGTH_SHORT).show() }
        }
    }

    /** Call audio: "earpiece" (held to the ear), "speaker" (loudspeaker) or "off" (call ended). */
    @JavascriptInterface
    fun callAudio(mode: String) { a.runOnUiThread { a.setCallAudio(mode) } }

    @JavascriptInterface
    fun store(): Boolean = BuildConfig.STORE

    // Fingerprint / face unlock (see Bio.kt). Results come back through window.onBio(...)
    @JavascriptInterface fun bioAvail(): Boolean = a.bio.available()
    @JavascriptInterface fun bioOn(): Boolean = a.bio.enabled()
    @JavascriptInterface fun bioEnroll(pass: String) { a.bio.enroll(pass) }
    @JavascriptInterface fun bioUnlock() { a.bio.unlock() }
    @JavascriptInterface fun bioOff() { a.bio.off() }

    @JavascriptInterface
    fun ring(on: Boolean) { a.runOnUiThread { a.ring(on) } }

    /** Scam-protection check: remote-control apps, apps that can read the screen, screen recording. */
    @JavascriptInterface
    fun safetyScan(): String = a.safetyScan()

    @JavascriptInterface
    fun setServer(url: String) {
        if (serverRe.matches(url)) prefs.edit().putString("server", url).apply()
    }

    /** The calculator disguise was retired in 7.9.20: any call just puts the normal Raazdar icon back. */
    @JavascriptInterface
    fun setDisguise(@Suppress("UNUSED_PARAMETER") on: Boolean) { a.runOnUiThread { a.restoreIcon() } }

    /** Camera / microphone for calls: "granted", "ask" (Android will show its Allow box) or "blocked" (only Settings can fix it). */
    @JavascriptInterface
    fun permState(kind: String): String {
        val p = if (kind == "cam") android.Manifest.permission.CAMERA else android.Manifest.permission.RECORD_AUDIO
        if (a.checkSelfPermission(p) == PackageManager.PERMISSION_GRANTED) return "granted"
        val asked = prefs.getBoolean("asked_$p", false)
        return if (asked && !a.shouldShowRequestPermissionRationale(p)) "blocked" else "ask"
    }

    @JavascriptInterface fun takeShare(): String = a.takeShare()
    /** A Raazdar link or QR code that opened the app: {"add":"ID"}, or "". */
    @JavascriptInterface fun takeLink(): String = a.takeLink()

    // ---- "Ring when Raazdar is closed" (WakeService.kt) ----
    @JavascriptInterface fun wakeOn(url: String): Boolean = a.wakeOn(url)
    @JavascriptInterface fun wakeOff() { WakeService.turnOff(a) }
    @JavascriptInterface fun wakeState(): String = a.wakeState()
    @JavascriptInterface fun wakeBattery() { a.runOnUiThread { a.wakeBattery() } }
    @JavascriptInterface fun wakeFullScreen() { a.runOnUiThread { a.wakeFullScreen() } }
    /** Which notice opened the app: "call", "answer", "msg" or "". */
    @JavascriptInterface fun takeWake(): String = a.takeWake()
    @JavascriptInterface fun callNote(on: Boolean) { a.runOnUiThread { a.callNote(on) } }
    @JavascriptInterface fun openUrl(url: String) { a.runOnUiThread { a.openExternal(url) } }
    @JavascriptInterface fun shareText(text: String) { a.runOnUiThread { a.shareText(text) } }

    /** Opens Raazdar's page in Android Settings (Permissions is one tap away). */
    @JavascriptInterface
    fun openSettings() {
        a.runOnUiThread {
            try {
                val i = android.content.Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, android.net.Uri.fromParts("package", a.packageName, null))
                i.addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK)
                a.startActivity(i)
            } catch (e: Exception) { }
        }
    }

    // ---- signed instant updates (see Ota.kt): the web code downloads, the app checks and stores ----
    @JavascriptInterface fun otaInfo(): String = a.ota.info()
    @JavascriptInterface fun otaBegin(manifest: String, sig: String): Boolean = a.ota.begin(manifest, sig)
    @JavascriptInterface fun otaPut(name: String, b64: String): Boolean = a.ota.put(name, b64)
    @JavascriptInterface fun otaCommit(): Boolean = a.ota.commit()
    @JavascriptInterface fun otaOk() { a.ota.confirm() }

    /** Panic: wipe all app data and show Android's uninstall prompt. */
    @JavascriptInterface
    fun panic() { a.runOnUiThread { a.panic() } }

    @JavascriptInterface
    fun meshStart(id: String) { a.runOnUiThread { a.startMesh(id) } }

    @JavascriptInterface
    fun meshStop() { a.mesh.stop() }

    @JavascriptInterface
    fun meshSend(to: String, mid: String, env: String) { a.mesh.send(to, mid, env) }

    @JavascriptInterface
    fun meshStatus(): String = a.mesh.status()

    /** "Hide my IP" (Tor): {"available":bool,"on":bool,"status":"OFF|STARTING|ON|ERROR"} */
    @JavascriptInterface
    fun torGet(): String = a.tor.json()

    @JavascriptInterface
    fun torSet(on: Boolean) { a.runOnUiThread { a.tor.setOn(on); WakeService.start(a) } } // "Ring when closed" pauses while Tor is on

    @JavascriptInterface
    fun meshVisible() { a.runOnUiThread { a.makeVisible() } }
}
