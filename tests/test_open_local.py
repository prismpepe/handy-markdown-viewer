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
    bad = ["x.exe", "x.js", "x.lnk", "x.bat", "x.html", "x.htm", "x.xlsm", "x.docm", "x.pptm", "x.iso", "x.msi", "x.ps1"]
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
