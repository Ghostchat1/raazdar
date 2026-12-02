package net.ghostchat.app

import android.content.Context
import android.util.Base64
import org.json.JSONObject
import java.io.File
import java.security.KeyFactory
import java.security.MessageDigest
import java.security.Signature
import java.security.spec.X509EncodedKeySpec

/**
 * Signed instant updates.
 *
 * The app's code ships inside the APK. Newer code can be installed without a new APK, but ONLY if it
 * comes with a manifest signed by Raazdar's update key (made on GitHub; the server never has it) and
 * every file matches the SHA-256 in that manifest. A hacked server can't make phones run altered code.
 *
 *  - Downloads happen in the web view (so "Hide my IP" / Tor still applies); this class checks and stores.
 *  - A new version is used from the NEXT time the app opens, never mid-session.
 *  - Safety net: if a new version fails to start twice, the phone goes back to the version in the APK.
 *  - Older or equal versions are refused (no downgrades), and the APK's own version wins once it's newer.
 */
class Ota(private val ctx: Context) {
    companion object {
        const val API = 1 // what this APK offers the web code; manifests can require a minimum
        // The update key's public half (SubjectPublicKeyInfo, DER, base64). Empty = instant updates off.
        const val PUB_KEY = "MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEpZY3kXVWasXtb/Xn3L5B3qKnFi/6lBsUuq2T6+TilYcVO6mZG16ASOGLdCbtt3pMrUoUgNrn7H5+0pBj174Ogw=="
        private val NAME = Regex("^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
    }

    private val root = File(ctx.filesDir, "ota")
    private val cur = File(root, "current")
    private val next = File(root, "next")
    private val stage = File(root, "stage")
    private val prefs = ctx.getSharedPreferences("ota", Context.MODE_PRIVATE)
    private var pending: JSONObject? = null

    @Volatile var active: File? = null
        private set
    var activeSeq = 0L
        private set
    var activeVersion = ""
        private set

    private val base: JSONObject by lazy {
        try { JSONObject(ctx.assets.open("www/ota-base.json").bufferedReader().use { it.readText() }) } catch (e: Exception) { JSONObject() }
    }
    val builtinSeq: Long by lazy { base.optLong("seq", 0L) }
    /** When this APK's own (Kotlin) part last changed; a newer one on the server means a new APK is worth installing. */
    val builtinNative: Long by lazy { base.optLong("native", 0L) }

    fun enabled(): Boolean = PUB_KEY.isNotEmpty()

    /** Once at start-up, before the web view loads anything. */
    fun boot() {
        try {
            if (next.isDirectory) {
                cur.deleteRecursively()
                if (next.renameTo(cur)) prefs.edit().putInt("trial", 0).putBoolean("confirmed", false).remove("nextSeq").apply()
            }
            if (!enabled() || !cur.isDirectory) return
            val m = verifyDir(cur) ?: return discard()
            val seq = m.optLong("seq", 0L)
            if (seq <= builtinSeq || m.optInt("min_native", 1) > API) return discard()
            if (!prefs.getBoolean("confirmed", false)) {
                val t = prefs.getInt("trial", 0)
                if (t >= 2) { prefs.edit().putLong("bad", seq).apply(); return discard() } // didn't start twice: go back
                prefs.edit().putInt("trial", t + 1).apply()
            }
            active = File(cur, "files"); activeSeq = seq; activeVersion = m.optString("version", "")
        } catch (e: Exception) { discard() }
    }

    private fun discard() {
        cur.deleteRecursively(); active = null; activeSeq = 0L; activeVersion = ""
        prefs.edit().putInt("trial", 0).putBoolean("confirmed", false).apply()
    }

    /** A file of the installed update, or null (then the APK's own copy is used). */
    fun file(path: String): File? {
        val a = active ?: return null
        if (!NAME.matches(path)) return null
        val f = File(a, path)
        return if (f.isFile) f else null
    }

    /** The web code calls this once it has started properly. */
    fun confirm() { if (active != null) prefs.edit().putBoolean("confirmed", true).putInt("trial", 0).apply() }

    private fun newestSeq(): Long = maxOf(builtinSeq, activeSeq, prefs.getLong("nextSeq", 0L))

    fun info(): String = JSONObject()
        .put("api", API).put("enabled", enabled()).put("seq", newestSeq())
        .put("bad", prefs.getLong("bad", 0L)).put("version", activeVersion).put("native", builtinNative).toString()

    // ---- checks ----
    private fun sha256(b: ByteArray): String = MessageDigest.getInstance("SHA-256").digest(b).joinToString("") { "%02x".format(it) }

    private fun sigOk(text: String, sigB64: String): Boolean = try {
        val key = KeyFactory.getInstance("EC").generatePublic(X509EncodedKeySpec(Base64.decode(PUB_KEY, Base64.DEFAULT)))
        val s = Signature.getInstance("SHA256withECDSA")
        s.initVerify(key); s.update(text.toByteArray(Charsets.UTF_8))
        s.verify(Base64.decode(sigB64.trim(), Base64.DEFAULT))
    } catch (e: Exception) { false }

    private fun manifestOk(text: String, sig: String): JSONObject? {
        if (!enabled() || !sigOk(text, sig)) return null
        val m = JSONObject(text)
        if (m.optString("platform") != "android" || m.optInt("v") != 1) return null
        val files = m.getJSONObject("files")
        for (k in files.keys()) if (!NAME.matches(k)) return null
        if (!files.has("index.html")) return null
        return m
    }

    /** The signature AND every file's hash, every time it's used. */
    private fun verifyDir(d: File): JSONObject? = try {
        val m = manifestOk(File(d, "manifest.json").readText(Charsets.UTF_8), File(d, "manifest.sig").readText(Charsets.UTF_8))
        if (m == null) null else {
            val files = m.getJSONObject("files")
            var ok = true
            for (k in files.keys()) {
                val f = File(File(d, "files"), k)
                if (!f.isFile || sha256(f.readBytes()) != files.getJSONObject(k).getString("sha256")) { ok = false; break }
            }
            if (ok) m else null
        }
    } catch (e: Exception) { null }

    // ---- download steps (called from the web code, one file at a time) ----
    @Synchronized fun begin(text: String, sig: String): Boolean = try {
        val m = manifestOk(text, sig)
        if (m == null || m.optLong("seq", 0L) <= newestSeq() || m.optLong("seq", 0L) == prefs.getLong("bad", 0L) || m.optInt("min_native", 1) > API) false
        else {
            stage.deleteRecursively(); File(stage, "files").mkdirs()
            File(stage, "manifest.json").writeText(text, Charsets.UTF_8)
            File(stage, "manifest.sig").writeText(sig.trim(), Charsets.UTF_8)
            pending = m; true
        }
    } catch (e: Exception) { false }

    @Synchronized fun put(name: String, b64: String): Boolean = try {
        val m = pending
        if (m == null || !NAME.matches(name) || !m.getJSONObject("files").has(name)) false
        else {
            val b = Base64.decode(b64, Base64.DEFAULT)
            if (sha256(b) != m.getJSONObject("files").getJSONObject(name).getString("sha256")) false
            else { File(File(stage, "files"), name).writeBytes(b); true }
        }
    } catch (e: Exception) { false }

    @Synchronized fun commit(): Boolean = try {
        val m = pending
        if (m == null || verifyDir(stage) == null) { stage.deleteRecursively(); false }
        else {
            next.deleteRecursively()
            val ok = stage.renameTo(next)
            if (ok) prefs.edit().putLong("nextSeq", m.optLong("seq", 0L)).apply()
            pending = null; ok
        }
    } catch (e: Exception) { false }
}
