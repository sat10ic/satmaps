package app.satmaps.live.feed

import app.satmaps.live.core.FeedFrame

object FeedParser {
    fun parse(bytes: ByteArray): List<FeedFrame> {
        if (bytes.size < 12) return emptyList()
        val out = ArrayList<FeedFrame>(2)
        var offset = 0
        while (offset + 12 <= bytes.size) {
            val length = int16(bytes, offset + 1)
            val remaining = bytes.size - offset
            // length is treated as the full packet size because the Dhan header table calls it the payload packet length and the samples are ambiguous.
            if (length in 12..remaining) {
                out.add(frameAt(bytes, offset))
                offset += length
            } else {
                if (offset == 0) out.add(frameAt(bytes, offset))
                break
            }
        }
        return out
    }

    private fun frameAt(bytes: ByteArray, offset: Int): FeedFrame {
        val code = bytes[offset].toInt() and 0xFF
        val securityId = int32(bytes, offset + 4)
        val ltp = if (code == 2 || code == 4) float32(bytes, offset + 8) else null
        val prevClose = if (code == 6) float32(bytes, offset + 8) else null
        return FeedFrame(code, securityId, ltp, prevClose)
    }

    private fun int16(bytes: ByteArray, offset: Int): Int {
        val v = (bytes[offset].toInt() and 0xFF) or ((bytes[offset + 1].toInt() and 0xFF) shl 8)
        return v.toShort().toInt()
    }

    private fun int32(bytes: ByteArray, offset: Int): Int {
        return (bytes[offset].toInt() and 0xFF) or
            ((bytes[offset + 1].toInt() and 0xFF) shl 8) or
            ((bytes[offset + 2].toInt() and 0xFF) shl 16) or
            ((bytes[offset + 3].toInt() and 0xFF) shl 24)
    }

    private fun float32(bytes: ByteArray, offset: Int): Double {
        return Float.fromBits(int32(bytes, offset)).toDouble()
    }
}
