def test_homepage_and_static_javascript_are_available(client):
    homepage = client.get("/")
    assert homepage.status_code == 200
    assert "text/html" in homepage.headers["content-type"]
    assert "Hesap Kitap" in homepage.text

    javascript = client.get("/static/app.js")
    assert javascript.status_code == 200
    assert "text/javascript" in javascript.headers["content-type"]
    assert "parseMoney" in javascript.text
