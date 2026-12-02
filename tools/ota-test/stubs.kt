package android.content
import java.io.File
class AssetManager(val dir: File) { fun open(p: String): java.io.InputStream = File(dir, p).inputStream() }
interface SharedPreferences {
  interface Editor { fun putInt(k:String,v:Int):Editor; fun putLong(k:String,v:Long):Editor; fun putBoolean(k:String,v:Boolean):Editor; fun remove(k:String):Editor; fun apply() }
  fun edit(): Editor; fun getInt(k:String,d:Int):Int; fun getLong(k:String,d:Long):Long; fun getBoolean(k:String,d:Boolean):Boolean
}
class MemPrefs: SharedPreferences {
  val m = HashMap<String, Any>()
  override fun edit() = object: SharedPreferences.Editor {
    val ch = HashMap<String, Any?>()
    override fun putInt(k:String,v:Int) = this.also{ch[k]=v}; override fun putLong(k:String,v:Long)=this.also{ch[k]=v}
    override fun putBoolean(k:String,v:Boolean)=this.also{ch[k]=v}; override fun remove(k:String)=this.also{ch[k]=null}
    override fun apply(){ for((k,v) in ch) if(v==null) m.remove(k) else m[k]=v }
  }
  override fun getInt(k:String,d:Int)=(m[k] as? Int)?:d; override fun getLong(k:String,d:Long)=(m[k] as? Long)?:d; override fun getBoolean(k:String,d:Boolean)=(m[k] as? Boolean)?:d
}
open class Context(val filesDir: File, val assets: AssetManager) {
  companion object { const val MODE_PRIVATE = 0; val prefs = HashMap<String, MemPrefs>() }
  fun getSharedPreferences(n: String, mode: Int): SharedPreferences = prefs.getOrPut(n) { MemPrefs() }
}
