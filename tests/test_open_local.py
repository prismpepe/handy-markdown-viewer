"""文書内のファイルへのリンクを、関連づけられたアプリで開く許可リスト（OPEN_EXTENSIONS）。"""
import pytest

import mdviewer


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    return mdviewer.Api(None)


@pytest.fixture
def opened(monkeypatch):
    calls = []
    monkeypatch.setattr(mdviewer.os, "startfile", calls.append, raising=False)
    return calls


def test_メールの添付によくある種類も開く_危険な種類は開かない(api, tmp_path, opened):
    names = ["a.pdf", "資料.zip", "a.7z", "b.RAR", "m.eml", "m.msg", "s.mp3", "s.wav", "v.mp4", "v.mov",
             "d.vsdx", "d.dwg", "show.ppsx"]
    bad = ["x.exe", "x.js", "x.lnk", "x.bat", "x.xlsm", "x.docm", "x.pptm", "x.iso", "x.msi", "x.ps1"]
    for n in names + bad:
        (tmp_path / n).write_text("x", encoding="utf-8")
    cur = str(tmp_path / "cur.md")
    for n in names:
        opened.clear()
        assert api.open_local(cur, n)["error"] is None, n
        assert opened == [str(tmp_path / n)], n
    for n in bad:
        opened.clear()
        assert api.open_local(cur, n)["error"], n
        assert opened == [], n


def test_絶対パスのリンク_file三本スラッシュ_も_markdownなら解決する(api, tmp_path):
    from urllib.parse import quote
    d = tmp_path / "名前 (1)"
    d.mkdir()
    (d / "文書 #1.md").write_text("x", encoding="utf-8")
    (d / "p.pdf").write_text("x", encoding="utf-8")
    cur = str(tmp_path / "a.md")
    p = str(d / "文書 #1.md")
    url = "file:///" + p.replace("\\", "/").replace("%", "%25").replace("#", "%23").replace(" ", "%20")
    assert api.resolve_link(cur, url) == p                                                   # Handy Index の出典のリンク
    assert api.resolve_link(cur, "file:///" + quote(p.replace("\\", "/"), safe="/:") + "#x") == p
    assert api.resolve_link(None, url) == p                                                  # 保存先のない文書でも、絶対パスなら開ける
    (d / "文書2.md").write_text("x", encoding="utf-8")
    assert api.resolve_link(cur, str(d / "文書2.md").replace("\\", "/")) == str(d / "文書2.md")
    assert api.resolve_link(cur, "file:///" + str(d / "p.pdf").replace("\\", "/")) is None   # Markdown 以外は、ここでは開かない（open_local が開く）
    assert api.resolve_link(cur, "file://server/share/a.md") is None                         # ネットワーク上は開かない



def test_html_mhtml_は_確認を受けたときだけ開く(api, tmp_path, opened):
    for n in ("a.mhtml", "b.mht", "c.html", "d.htm", "e.xhtml"):
        (tmp_path / n).write_text("x", encoding="utf-8")
        cur = str(tmp_path / "cur.md")
        opened.clear()
        r = api.open_local(cur, n)
        assert r.get("confirm") == n and not r["error"], n          # 確認が要る。まだ開かない
        assert opened == [], n
        r = api.open_local(cur, n, True)
        assert r["error"] is None and opened == [str(tmp_path / n)], n
    opened.clear()
    assert api.open_local(str(tmp_path / "cur.md"), "none.mhtml", True)["error"]          # 確認済みでも、無いファイルは開かない
    assert opened == []


def test_html_リンクの設定_開かない_確認せずに開く(api, tmp_path, opened):
    (tmp_path / "a.mhtml").write_text("x", encoding="utf-8")
    cur = str(tmp_path / "cur.md")
    assert api.set_prefs({"html_link": "off"}) == {"html_link": "off"}
    assert api.get_prefs()["html_link"] == "off"
    opened.clear()
    assert api.open_local(cur, "a.mhtml", True)["error"] and opened == []          # 開かない: 確認済みでも開かない
    api.set_prefs({"html_link": "on"})
    r = api.open_local(cur, "a.mhtml")
    assert r["error"] is None and not r.get("confirm") and opened == [str(tmp_path / "a.mhtml")]          # 確認せずに開く
    assert api.set_prefs({"html_link": "xxx"}) == {}          # 不正な値は保存しない
    assert api.get_prefs()["html_link"] == "on"
