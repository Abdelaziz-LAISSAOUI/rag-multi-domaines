from src.silver import multilingual_processor as silver


def test_long_pdf_page_is_split_without_losing_text(monkeypatch):
    monkeypatch.setattr(silver, "MAX_TOKENS", 100)
    page = "\n".join(f"Ligne {i} sur le coffrage et le ferraillage." for i in range(60))
    pieces = silver._split_long_paragraph(page)
    assert len(pieces) > 1
    assert all(silver.count_tokens(piece) <= 110 for piece in pieces)
    assert "".join(pieces) == page


def test_short_paragraph_is_untouched():
    assert silver._split_long_paragraph("Un DTU est une norme.") == ["Un DTU est une norme."]
