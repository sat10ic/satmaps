package app.satmaps.live.auth

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import app.satmaps.live.core.TokenRecord
import java.security.KeyStore
import java.util.Base64
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

private const val PREFS = "satmaps_live_token"
private const val ALIAS = "satmaps_live_token_key"
private const val KEY_CLIENT = "clientId"
private const val KEY_EXPIRY = "expiryEpochMs"
private const val KEY_IV = "iv"
private const val KEY_CIPHER = "ciphertext"
private const val TRANSFORMATION = "AES/GCM/NoPadding"
private const val GCM_TAG_BITS = 128

class KeystoreTokenStore(context: Context) {
    private val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    fun read(): TokenRecord? {
        return try {
            val clientId = prefs.getString(KEY_CLIENT, null) ?: return null
            if (!prefs.contains(KEY_EXPIRY)) return null
            val expiry = prefs.getLong(KEY_EXPIRY, 0L)
            val iv = decode(prefs.getString(KEY_IV, null) ?: return null)
            val ciphertext = decode(prefs.getString(KEY_CIPHER, null) ?: return null)
            TokenRecord(clientId, decrypt(iv, ciphertext), expiry)
        } catch (ignored: Exception) {
            null
        }
    }

    fun write(record: TokenRecord) {
        val (iv, ciphertext) = encrypt(record.accessToken)
        val saved = prefs.edit()
            .putString(KEY_CLIENT, record.clientId)
            .putLong(KEY_EXPIRY, record.expiryEpochMs)
            .putString(KEY_IV, encode(iv))
            .putString(KEY_CIPHER, encode(ciphertext))
            .commit()
        if (!saved) throw IllegalStateException("Token store write failed")
    }

    fun clear() {
        if (!prefs.edit().clear().commit()) throw IllegalStateException("Token store clear failed")
    }

    private fun secretKey(): SecretKey {
        val keyStore = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (keyStore.getKey(ALIAS, null) as? SecretKey)?.let { return it }
        val generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        val spec = KeyGenParameterSpec.Builder(
            ALIAS,
            KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT,
        )
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setKeySize(256)
            .setRandomizedEncryptionRequired(true)
            .build()
        generator.init(spec)
        return generator.generateKey()
    }

    private fun encrypt(plain: String): Pair<ByteArray, ByteArray> {
        val cipher = Cipher.getInstance(TRANSFORMATION)
        cipher.init(Cipher.ENCRYPT_MODE, secretKey())
        return cipher.iv.copyOf() to cipher.doFinal(plain.toByteArray(Charsets.UTF_8))
    }

    private fun decrypt(iv: ByteArray, ciphertext: ByteArray): String {
        val cipher = Cipher.getInstance(TRANSFORMATION)
        cipher.init(Cipher.DECRYPT_MODE, secretKey(), GCMParameterSpec(GCM_TAG_BITS, iv))
        return cipher.doFinal(ciphertext).toString(Charsets.UTF_8)
    }
}

private fun encode(bytes: ByteArray): String = Base64.getEncoder().encodeToString(bytes)

private fun decode(text: String): ByteArray = Base64.getDecoder().decode(text)
