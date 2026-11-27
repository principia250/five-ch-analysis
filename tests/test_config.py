from five_ch_analysis.config import thread_url


def test_thread_url_suffixes():
    assert thread_url("1795759849", "l50").endswith("/1795759849/l50")
    assert thread_url("1795759849", "") == "https://medaka.5ch.io/test/read.cgi/prog/1795759849"