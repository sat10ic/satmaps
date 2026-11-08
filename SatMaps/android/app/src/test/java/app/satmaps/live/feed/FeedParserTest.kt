package app.satmaps.live.feed

import java.nio.ByteBuffer
import java.nio.ByteOrder
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class FeedParserTest {
    @Test
    fun code2Ticker() {
        val frames = FeedParser.parse(packet(code = 2, securityId = 1333, price = 420.65f))
        assertEquals(1, frames.size)
        assertEquals(1333, frames[0].securityId)
        assertEquals(420.65, frames[0].ltp!!, 0.001)
    }

    @Test
    fun eightByteBufferEmpty() {
        assertTrue(FeedParser.parse(ByteArray(8)).isEmpty())
    }

    @Test
    fun code6PrevClose() {
        val frames = FeedParser.parse(packet(code = 6, securityId = 13, price = 18000.5f))
        assertEquals(1, frames.size)
        assertNull(frames[0].ltp)
        assertEquals(18000.5, frames[0].prevClose!!, 0.001)
    }

    private fun packet(code: Int, securityId: Int, price: Float): ByteArray {
        val buf = ByteBuffer.allocate(16).order(ByteOrder.LITTLE_ENDIAN)
        buf.put(code.toByte())
        buf.putShort(16)
        buf.put(1)
        buf.putInt(securityId)
        buf.putFloat(price)
        return buf.array()
    }
}
