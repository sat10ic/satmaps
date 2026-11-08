package app.satmaps.live.feed

data class ScripMap(val equity: Map<String, Int>, val index: Map<String, Int>)

fun parseScripMaster(csv: String): ScripMap {
    val lines = csv.removePrefix("\uFEFF").split('\n')
    var headerAt = 0
    while (headerAt < lines.size && lines[headerAt].trimEnd('\r').isBlank()) headerAt++
    if (headerAt >= lines.size) return ScripMap(emptyMap(), emptyMap())
    val header = splitCsv(lines[headerAt].trimEnd('\r'))
    val symCol = column(header, "SEM_TRADING_SYMBOL", "TRADING_SYMBOL")
    val idCol = column(header, "SEM_SMST_SECURITY_ID", "SECURITY_ID")
    val exchCol = column(header, "SEM_EXM_EXCH_ID", "EXCH_ID")
    val segCol = column(header, "SEM_SEGMENT", "SEGMENT")
    val instCol = column(header, "SEM_INSTRUMENT_NAME", "INSTRUMENT")
    if (symCol < 0 || idCol < 0) return ScripMap(emptyMap(), emptyMap())
    val equity = LinkedHashMap<String, Int>()
    val index = LinkedHashMap<String, Int>()
    for (i in headerAt + 1 until lines.size) {
        val raw = lines[i].trimEnd('\r')
        if (raw.isBlank()) continue
        val row = splitCsv(raw)
        val symbol = cell(row, symCol).uppercase()
        val id = cell(row, idCol).toIntOrNull() ?: continue
        if (symbol.isEmpty()) continue
        val exch = cell(row, exchCol).uppercase()
        val segment = cell(row, segCol).uppercase()
        val instrument = if (instCol < 0) "" else cell(row, instCol).uppercase()
        val equityRow = exch == "NSE" &&
            (segment == "E" || segment == "EQ" || segment == "NSE_EQ") &&
            (instrument == "EQUITY" || instrument == "EQ" || instrument.isEmpty())
        val indexRow = segment == "I" || exch == "IDX"
        if (equityRow && symbol !in equity) equity[symbol] = id
        if (indexRow && symbol !in index) index[symbol] = id
    }
    return ScripMap(equity, index)
}

private fun column(header: List<String>, vararg names: String): Int {
    val normalized = header.map { it.trim().removePrefix("\uFEFF").trim().lowercase() }
    for (name in names) {
        val at = normalized.indexOf(name.lowercase())
        if (at >= 0) return at
    }
    return -1
}

private fun cell(row: List<String>, index: Int): String {
    if (index < 0 || index >= row.size) return ""
    return row[index].trim()
}

private fun splitCsv(line: String): List<String> {
    val out = ArrayList<String>()
    val cur = StringBuilder()
    var quoted = false
    var i = 0
    while (i < line.length) {
        val c = line[i]
        if (quoted) {
            if (c == '"') {
                if (i + 1 < line.length && line[i + 1] == '"') {
                    cur.append('"')
                    i++
                } else {
                    quoted = false
                }
            } else {
                cur.append(c)
            }
        } else if (c == '"') {
            quoted = true
        } else if (c == ',') {
            out.add(cur.toString())
            cur.clear()
        } else {
            cur.append(c)
        }
        i++
    }
    out.add(cur.toString())
    return out
}
