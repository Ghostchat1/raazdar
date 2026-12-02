package android.util
object Base64 { const val DEFAULT = 0; const val NO_WRAP = 2
  fun decode(s: String, f: Int): ByteArray = java.util.Base64.getMimeDecoder().decode(s)
  fun encodeToString(b: ByteArray, f: Int): String = java.util.Base64.getEncoder().encodeToString(b) }
