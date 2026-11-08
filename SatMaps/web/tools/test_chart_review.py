from chart_review import gate, clamp

def test_waiting_page_is_not_a_chart():
    assert gate("SGFIN Waiting for price data FYERS: status unavailable") == "no-bars"

def test_failed_fetch_is_not_a_chart():
    assert gate("Failed to fetch") == "no-bars"

def test_drops_a_rupee_price():
    assert clamp("The stop is ₹3180.", {"PETRONET"}) is None

def test_drops_an_outside_symbol():
    assert clamp("THERMAX is weaker.", {"PETRONET"}) is None

def test_keeps_a_plain_note():
    assert clamp("The last bar closed near the low.", {"PETRONET"}) == "The last bar closed near the low."

def test_drops_a_promise_to_read():
    assert clamp("I'll read the PETRONET chart image and describe only what the last bars show.", {"PETRONET"}) is None
