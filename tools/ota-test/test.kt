import android.content.*
import net.ghostchat.app.Ota
import java.io.File
var pass = 0; var fail = 0
fun rep(ok: Boolean, t: String) { if (ok) pass++ else fail++; println((if (ok) "PASS " else "FAIL ") + t) }
fun b64(b: ByteArray) = java.util.Base64.getEncoder().encodeToString(b)
fun main() {
  val pub = File("public"); val text = File(pub, "ota/android.json").readText(); val sig = File(pub, "ota/android.sig").readText()
  val m = org.json.JSONObject(text); val files = m.getJSONObject("files")
  fun fresh(seqBuiltin: Long): Pair<File, File> { val d = kotlin.io.path.createTempDirectory("ota").toFile(); val a = File(d, "assets/www"); a.mkdirs(); File(a, "ota-base.json").writeText("{\"seq\":$seqBuiltin}"); return Pair(File(d, "files").also { it.mkdirs() }, File(d, "assets")) }
  fun ota(fd: File, ad: File) = Ota(Context(fd, AssetManager(ad)))
  Context.prefs.clear()
  var (fd, ad) = fresh(100L)
  var o = ota(fd, ad); o.boot()
  rep(o.enabled() && o.active == null, "Starts on the version inside the APK")
  rep(!o.begin(text.replace("\"seq\":", "\"seq\":9"), sig), "Changed manifest (one character) is refused")
  val mid = sig.length / 2; val bad = sig.substring(0, mid) + (if (sig[mid] == 'A') 'B' else 'A') + sig.substring(mid + 1)
  rep(!o.begin(text, bad), "Bad signature is refused")
  rep(o.begin(text, sig), "Properly signed manifest is accepted")
  rep(!o.put("app.js", b64("alert('evil')".toByteArray())), "A file that doesn't match its signed hash is refused")
  rep(!o.put("../../evil.js", b64(byteArrayOf(1))), "Path tricks are refused")
  rep(!o.put("extra.js", b64(byteArrayOf(1))), "Files not in the signed list are refused")
  for (k in files.keys()) if (!o.put(k, b64(File(pub, k).readBytes()))) rep(false, "put $k")
  rep(o.commit(), "Complete, correct update is stored")
  rep(org.json.JSONObject(o.info()).optLong("seq") == m.optLong("seq"), "It won't be downloaded again")
  rep(o.active == null, "Not switched mid-session")
  o = ota(fd, ad); o.boot()
  rep(o.active != null && o.file("app.js") != null && o.file("app.js")!!.readBytes().contentEquals(File(pub, "app.js").readBytes()), "Next start uses the new version")
  rep(o.file("../manifest.sig") == null && o.file("nothere.js") == null, "Only listed files are served from the update")
  o.confirm()
  rep(!o.begin(text, sig), "Same version can't be installed twice (no replays)")
  // tamper on disk
  File(fd, "ota/current/files/app.js").appendText("//x")
  o = ota(fd, ad); o.boot()
  rep(o.active == null && !File(fd, "ota/current").exists(), "A file changed on the phone after install: update thrown away, APK version used")
  // crash safety net
  Context.prefs.clear(); val p2 = fresh(100L); fd = p2.first; ad = p2.second
  o = ota(fd, ad); o.begin(text, sig); for (k in files.keys()) o.put(k, b64(File(pub, k).readBytes())); o.commit()
  o = ota(fd, ad); o.boot(); val first = o.active != null
  o = ota(fd, ad); o.boot(); val second = o.active != null
  o = ota(fd, ad); o.boot()
  rep(first && second && o.active == null, "New version that never starts properly: after 2 tries the phone goes back to the APK version")
  rep(!o.begin(text, sig), "That broken version isn't downloaded again")
  // APK newer than update
  Context.prefs.clear(); val p3 = fresh(m.optLong("seq") + 10); fd = p3.first; ad = p3.second
  o = ota(fd, ad); rep(!o.begin(text, sig), "An update older than the installed APK is refused")
  println("$pass/${pass + fail} passed")
}
