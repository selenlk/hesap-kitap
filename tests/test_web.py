def test_homepage_and_static_javascript_are_available(client):
    homepage = client.get("/")
    assert homepage.status_code == 200
    assert "text/html" in homepage.headers["content-type"]
    assert "Hesap Kitap" in homepage.text
    assert "summary-grid" in homepage.text
    assert "workspace-grid" in homepage.text
    assert "Bağlantı kontrol ediliyor" in homepage.text

    javascript = client.get("/static/app.js")
    assert javascript.status_code == 200
    assert "javascript" in javascript.headers["content-type"]
    assert "parseMoney" in javascript.text
