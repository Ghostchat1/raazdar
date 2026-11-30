package net.ghostchat.app

import android.app.Activity
import android.content.Context
import android.hardware.biometrics.BiometricManager
import android.hardware.biometrics.BiometricPrompt
import android.os.Build
import android.os.CancellationSignal
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyPermanentlyInvalidatedException
import android.security.keystore.KeyProperties
import android.util.Base64
import org.json.JSONObject
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/**
 * Fingerprint / face unlock.
 *  - The passcode is encrypted with an AES key that lives in the phone's secure hardware (Android Keystore).
 *  - That key can only be used straight after a strong fingerprint or face check, and it is destroyed
 *    automatically if a new fingerprint is added to the phone (so someone can't add theirs and get in).
 *  - Nothing leaves the phone; the app's data is excluded from backups (allowBackup=false).
 *  - Erase, panic, sign-out and passcode changes call off(), which deletes the key and the encrypted passcode.
 */
class Bio(private val act: Activity, private val send: (String) -> Unit) {
    private val prefs = act.getSharedPreferences("bio", Context.MODE_PRIVATE)
    private val alias = "raazdar_unlock"

    fun available(): Boolean {
        if (Build.VERSION.SDK_INT < 29) return false
        val bm = act.getSystemService(BiometricManager::class.java) ?: return false
        return if (Build.VERSION.SDK_INT >= 30) bm.canAuthenticate(BiometricManager.Authenticators.BIOMETRIC_STRONG) == BiometricManager.BIOMETRIC_SUCCESS
        else @Suppress("DEPRECATION") bm.canAuthenticate() == BiometricManager.BIOMETRIC_SUCCESS
    }

    fun enabled(): Boolean = prefs.contains("ct") && available()

    private fun keystore() = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }

    private fun newKey(): SecretKey {
        keystore().deleteEntry(alias)
        val b = KeyGenParameterSpec.Builder(alias, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setKeySize(256)
            .setUserAuthenticationRequired(true)
            .setInvalidatedByBiometricEnrollment(true)
        if (Build.VERSION.SDK_INT >= 30) b.setUserAuthenticationParameters(0, KeyProperties.AUTH_BIOMETRIC_STRONG)
        val g = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        g.init(b.build())
        return g.generateKey()
    }

    private fun reply(kind: String, extra: String = "") {
        val j = JSONObject().put("kind", kind)
        if (extra.isNotEmpty()) j.put("pass", extra)
        send(j.toString())
    }

    fun enroll(pass: String) = act.runOnUiThread {
        try {
            val c = Cipher.getInstance("AES/GCM/NoPadding")
            c.init(Cipher.ENCRYPT_MODE, newKey())
            prompt(c, "Turn on fingerprint unlock", "Confirm it's you") { ci ->
                val ct = ci.doFinal(pass.toByteArray(Charsets.UTF_8))
                prefs.edit().putString("ct", Base64.encodeToString(ct, Base64.NO_WRAP)).putString("iv", Base64.encodeToString(ci.iv, Base64.NO_WRAP)).apply()
                reply("enrolled")
            }
        } catch (e: Exception) { off(); reply("error") }
    }

    fun unlock() = act.runOnUiThread {
        try {
            val ct = Base64.decode(prefs.getString("ct", null) ?: return@runOnUiThread reply("off"), Base64.NO_WRAP)
            val iv = Base64.decode(prefs.getString("iv", null) ?: return@runOnUiThread reply("off"), Base64.NO_WRAP)
            val key = keystore().getKey(alias, null) as? SecretKey ?: run { off(); return@runOnUiThread reply("changed") }
            val c = Cipher.getInstance("AES/GCM/NoPadding")
            c.init(Cipher.DECRYPT_MODE, key, GCMParameterSpec(128, iv))
            prompt(c, "Unlock Raazdar", "Use your fingerprint or face") { ci -> reply("pass", String(ci.doFinal(ct), Charsets.UTF_8)) }
        } catch (e: KeyPermanentlyInvalidatedException) { off(); reply("changed") // a fingerprint was added or removed
        } catch (e: Exception) { reply("error") }
    }

    fun off() {
        prefs.edit().clear().apply()
        try { keystore().deleteEntry(alias) } catch (e: Exception) { }
    }

    private fun prompt(c: Cipher, title: String, sub: String, ok: (Cipher) -> Unit) {
        val b = BiometricPrompt.Builder(act).setTitle(title).setSubtitle(sub)
            .setNegativeButton("Use passcode", act.mainExecutor) { _, _ -> reply("cancel") }
        if (Build.VERSION.SDK_INT >= 30) b.setAllowedAuthenticators(BiometricManager.Authenticators.BIOMETRIC_STRONG)
        b.build().authenticate(BiometricPrompt.CryptoObject(c), CancellationSignal(), act.mainExecutor,
            object : BiometricPrompt.AuthenticationCallback() {
                override fun onAuthenticationSucceeded(r: BiometricPrompt.AuthenticationResult) {
                    try { ok(r.cryptoObject?.cipher ?: return reply("error")) } catch (e: Exception) { reply("error") }
                }
                override fun onAuthenticationError(code: Int, msg: CharSequence) {
                    reply(if (code == BiometricPrompt.BIOMETRIC_ERROR_USER_CANCELED || code == BiometricPrompt.BIOMETRIC_ERROR_CANCELED) "cancel" else "error")
                }
            })
    }
}
