package app.satmaps.live.auth

import app.satmaps.live.core.TokenRecord
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class LoginParseTest {
    @Test
    fun tokenAtRoot() {
        assertEquals(
            TokenRecord("cid", "root-access", 0L),
            parseLoginBody("""{"accessToken":"root-access","expiryTime":"1970-01-01T00:00:00Z"}""", "cid", 9L),
        )
        assertEquals(
            TokenRecord("cid", "root-token", 0L),
            parseLoginBody("""{"token":"root-token","expiryTime":"1970-01-01T00:00:00Z"}""", "cid", 9L),
        )
        assertEquals(
            "root-access",
            parseLoginBody(
                """{"accessToken":"root-access","token":"root-token","data":{"accessToken":"nested"}}""",
                "cid",
                9L,
            )?.accessToken,
        )
    }

    @Test
    fun tokenNestedUnderData() {
        assertEquals(
            TokenRecord("cid", "nested-access", 1000L),
            parseLoginBody("""{"data":{"accessToken":"nested-access","expiryTime":"1970-01-01T00:00:01Z"}}""", "cid", 9L),
        )
        assertEquals(
            TokenRecord("cid", "nested-token", 1000L),
            parseLoginBody("""{"data":{"token":"nested-token","expiryTime":"1970-01-01T00:00:01Z"}}""", "cid", 9L),
        )
        assertEquals(
            TokenRecord("cid", "nested-token", 1000L),
            parseLoginBody(
                """{"accessToken":"bad token","data":{"token":"nested-token","expiryTime":"1970-01-01T00:00:01Z"}}""",
                "cid",
                9L,
            ),
        )
    }

    @Test
    fun missingTokenReturnsNull() {
        assertNull(parseLoginBody("{}", "cid", 0L))
        assertNull(parseLoginBody("""{"data":{}}""", "cid", 0L))
        assertNull(parseLoginBody("""{"accessToken":""}""", "cid", 0L))
        assertNull(parseLoginBody("not-json", "cid", 0L))
        assertNull(parseLoginBody("", "cid", 0L))
        assertNull(parseLoginBody("[]", "cid", 0L))
        assertNull(parseLoginBody("null", "cid", 0L))
    }

    @Test
    fun unusableTokenReturnsNull() {
        assertNull(parseLoginBody("""{"accessToken":"has space"}""", "cid", 0L))
        assertNull(parseLoginBody("""{"token":"a'b"}""", "cid", 0L))
        assertNull(parseLoginBody("{\"accessToken\":\"a\\\"b\"}", "cid", 0L))
    }

    @Test
    fun expiryTimeRespected() {
        assertEquals(
            TokenRecord("cid", "abc", 0L),
            parseLoginBody("""{"accessToken":"abc","expiryTime":"1970-01-01T00:00:00Z"}""", "cid", 50L),
        )
        assertEquals(
            TokenRecord("cid", "abc", 0L),
            parseLoginBody("""{"accessToken":"abc","expiryTime":"1970-01-01T05:30:00+05:30"}""", "cid", 50L),
        )
        assertEquals(
            TokenRecord("cid", "abc", 5_000L),
            parseLoginBody("""{"accessToken":"abc","data":{"expiryTime":"1970-01-01T00:00:05Z"}}""", "cid", 50L),
        )
        assertEquals(
            TokenRecord("cid", "abc", 0L),
            parseLoginBody(
                """{"accessToken":"abc","expiryTime":"1970-01-01T00:00:00Z","data":{"expiryTime":"1970-01-01T00:00:05Z"}}""",
                "cid",
                50L,
            ),
        )
        assertEquals(
            TokenRecord("cid", "abc", 0L),
            parseLoginBody("""{"accessToken":"abc","expiryTime":"1970-01-01T05:30:00"}""", "cid", 50L),
        )
    }

    @Test
    fun missingExpiryTimeIsNowPlus24h() {
        val now = 1_700_000_000_000L
        val day = 24L * 60L * 60L * 1000L
        assertEquals(
            TokenRecord("cid", "abc", now + day),
            parseLoginBody("""{"accessToken":"abc"}""", "cid", now),
        )
        assertEquals(
            TokenRecord("cid", "abc", now + day),
            parseLoginBody("""{"accessToken":"abc","expiryTime":"not-a-date"}""", "cid", now),
        )
    }
}
