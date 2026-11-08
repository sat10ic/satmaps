package app.satmaps.live.auth

import app.satmaps.live.core.TokenRecord
import java.io.IOException
import kotlin.coroutines.cancellation.CancellationException
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException
import kotlinx.coroutines.suspendCancellableCoroutine
import okhttp3.Call
import okhttp3.Callback
import okhttp3.HttpUrl.Companion.toHttpUrl
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response

private const val LOGIN_URL = "https://auth.dhan.co/app/generateAccessToken"
private const val RENEW_URL = "https://api.dhan.co/v2/RenewToken"
private val EMPTY_BODY = ByteArray(0).toRequestBody(null)

class DhanAuthClient(private val http: OkHttpClient = OkHttpClient()) {
    private val noRedirect: OkHttpClient = http.newBuilder()
        .followRedirects(false)
        .followSslRedirects(false)
        .build()

    suspend fun login(
        clientId: String,
        pin: String,
        totp: String,
        nowEpochMs: Long = System.currentTimeMillis(),
    ): TokenRecord {
        if (pin.isEmpty() || pin.any { it !in '0'..'9' }) {
            throw IllegalArgumentException("PIN must be digits")
        }
        if (totp.length != 6 || totp.any { it !in '0'..'9' }) {
            throw IllegalArgumentException("TOTP must be 6 digits")
        }
        val request = try {
            loginRequest(clientId, pin, totp)
        } catch (ignored: Exception) {
            throw IllegalStateException("Dhan login failed")
        }
        val body = exchange(request, "Dhan login failed")
        return parseLoginBody(body, clientId, nowEpochMs)
            ?: throw IllegalStateException("Dhan login failed")
    }

    suspend fun renew(
        current: TokenRecord,
        nowEpochMs: Long = System.currentTimeMillis(),
    ): TokenRecord {
        val request = try {
            renewRequest(current)
        } catch (ignored: Exception) {
            throw IllegalStateException("Dhan renew failed")
        }
        val body = exchange(request, "Dhan renew failed")
        return parseLoginBody(body, current.clientId, nowEpochMs)
            ?: throw IllegalStateException("Dhan renew failed")
    }

    private fun loginRequest(clientId: String, pin: String, totp: String): Request {
        val url = LOGIN_URL.toHttpUrl().newBuilder()
            .addQueryParameter("dhanClientId", clientId)
            .addQueryParameter("pin", pin)
            .addQueryParameter("totp", totp)
            .build()
        return Request.Builder().url(url).post(EMPTY_BODY).build()
    }

    private fun renewRequest(current: TokenRecord): Request {
        return Request.Builder()
            .url(RENEW_URL)
            .header("access-token", current.accessToken)
            .header("dhanClientId", current.clientId)
            .get()
            .build()
    }

    private suspend fun exchange(request: Request, failure: String): String {
        val (code, text) = execute(request, failure)
        if (code !in 200..299) throw IllegalStateException(failure)
        return text
    }

    private suspend fun execute(request: Request, failure: String): Pair<Int, String> {
        try {
            return suspendCancellableCoroutine { cont ->
                val call = try {
                    noRedirect.newCall(request)
                } catch (ignored: Exception) {
                    cont.resumeWithException(IllegalStateException(failure))
                    return@suspendCancellableCoroutine
                }
                cont.invokeOnCancellation { call.cancel() }
                try {
                    call.enqueue(object : Callback {
                        override fun onFailure(call: Call, e: IOException) {
                            if (cont.isActive) cont.resumeWithException(IllegalStateException(failure))
                        }

                        override fun onResponse(call: Call, response: Response) {
                            val result = try {
                                response.use { it.code to (it.body?.string() ?: "") }
                            } catch (ignored: Exception) {
                                if (cont.isActive) cont.resumeWithException(IllegalStateException(failure))
                                return
                            }
                            if (cont.isActive) cont.resume(result)
                        }
                    })
                } catch (ignored: Exception) {
                    if (cont.isActive) cont.resumeWithException(IllegalStateException(failure))
                }
            }
        } catch (e: CancellationException) {
            throw e
        } catch (ignored: Exception) {
            throw IllegalStateException(failure)
        }
    }
}
