from five_ch_analysis.analyze import _build_tokenizer, extract_terms
from five_ch_analysis.normalize import normalize_body, normalize_term


def test_normalize_strips_url_and_anchor():
    text = "見ろ https://example.com/foo と >>123 テスト"
    assert "http" not in normalize_body(text)
    assert ">>" not in normalize_body(text)


def test_normalize_replacement():
    text = "生成 AI が流行る"
    assert "生成AI" in normalize_body(text)


def test_normalize_body_nfkc_fullwidth_alnum():
    assert "AI" in normalize_body("ＡＩは凄い")
    assert "Python" in normalize_body("Ｐｙｔｈｏｎ好き")


def test_normalize_term_ascii_casefold():
    assert normalize_term("Python") == "python"
    assert normalize_term("LLM") == "llm"
    assert normalize_term("生成AI") == "生成AI"


def test_extract_terms_merges_ascii_case():
    tok = _build_tokenizer()
    terms = extract_terms("Pythonは楽しい pythonも", tok)
    assert "python" in terms
    assert "Python" not in terms