from app.trend_intelligence import collectors


class _Response:
    def __init__(self, text: str):
        self.text = text

    def raise_for_status(self) -> None:
        return None


def test_html_news_collection_normalises_unique_article_links(monkeypatch):
    page = """
    <html><body>
      <a href="/news/fashion/linen-is-having-a-moment/202611300001">Linen is having a moment</a>
      <a href="/news/fashion/linen-is-having-a-moment/202611300001">Linen is having a moment</a>
      <a href="/news">News index</a>
      <a href="/company">About us</a>
    </body></html>
    """

    monkeypatch.setattr(
        collectors.requests,
        "get",
        lambda *args, **kwargs: _Response(page),
    )

    signals = collectors.collect_html_news_page(
        source_name="FashionUnited",
        page_url="https://fashionunited.com/news",
        max_items=5,
    )

    assert len(signals) == 1
    assert signals[0]["source_name"] == "FashionUnited"
    assert signals[0]["title"] == "Linen is having a moment"
    assert signals[0]["url"].startswith("https://fashionunited.com/news/fashion/")
    assert signals[0]["evidence_type"] == "editorial_mention"
