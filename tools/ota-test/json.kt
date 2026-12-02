package org.json
class JSONObject() {
  val map = LinkedHashMap<String, Any?>()
  constructor(s: String) : this() { val p = P(s); p.ws(); @Suppress("UNCHECKED_CAST") map.putAll((p.value() as JSONObject).map) }
  fun put(k: String, v: Any?): JSONObject { map[k] = v; return this }
  fun has(k: String) = map.containsKey(k)
  fun keys(): Iterator<String> = map.keys.toList().iterator()
  fun getJSONObject(k: String) = map[k] as? JSONObject ?: throw Exception("no $k")
  fun getString(k: String) = map[k] as? String ?: throw Exception("no $k")
  fun optString(k: String, d: String = "") = map[k] as? String ?: d
  fun optLong(k: String, d: Long = 0L) = (map[k] as? Number)?.toLong() ?: d
  fun optInt(k: String, d: Int = 0) = (map[k] as? Number)?.toInt() ?: d
  override fun toString(): String = "{" + map.entries.joinToString(",") { "\"${it.key}\":" + when (val v = it.value) { is String -> "\"$v\""; else -> v.toString() } } + "}"
  private class P(val s: String) { var i = 0
    fun ws() { while (i < s.length && s[i].isWhitespace()) i++ }
    fun value(): Any? { ws(); return when (s[i]) {
      '{' -> { i++; val o = JSONObject(); ws(); if (s[i] == '}') { i++; return o }
        while (true) { ws(); val k = str(); ws(); i++; o.map[k] = value(); ws(); if (s[i] == ',') { i++; continue }; i++; break }; o }
      '"' -> str()
      else -> { val st = i; while (i < s.length && s[i] !in ",}] \n") i++; val t = s.substring(st, i); when (t) { "true" -> true; "false" -> false; "null" -> null; else -> t.toLong() } }
    } }
    fun str(): String { i++; val b = StringBuilder(); while (s[i] != '"') { if (s[i] == '\\') { i++ }; b.append(s[i]); i++ }; i++; return b.toString() }
  }
}
