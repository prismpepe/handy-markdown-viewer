"""長い文書で、Home / End キーが、本文の先頭・末尾へ動くことを、実際の画面で確かめる（ビューア用。実ウィンドウ。設定は一時フォルダー）。

    .venv\\Scripts\\python tests\\gui_check_homeend.py
検索欄などの入力欄の中の Home / End は、ふつうの動き（行頭・行末）のまま。
"""
import json
import os
import sys
import tempfile
import threading
import time

sys.path.insert(0, '.')
os.environ['APPDATA'] = tempfile.mkdtemp(prefix='md_appdata_')
import webview
import mdviewer
import gui_nodialog  # noqa: F401

tmp = tempfile.mkdtemp()
doc = os.path.join(tmp, 'a.md')
open(doc, 'w', encoding='utf-8').write("# 長い文書\n\n" + "".join("## 項目%d\n\n%s\n\n" % (i, "本文の行です。" * 20) for i in range(1, 80)))

api = mdviewer.Api(None)
w = webview.create_window('t', html=mdviewer.build_html(), js_api=api, width=1100, height=700, x=20, y=20)
api._window = w
results = []
js = lambda c: w.evaluate_js(c)
KEY = "(() => { const t = %s; t.dispatchEvent(new KeyboardEvent('keydown', {key: '%s', bubbles: true, cancelable: true, %s})); })()"


def check(name, got, want):
    ok = got == want
    results.append(ok)
    print(('OK ' if ok else 'NG ') + name + ('' if ok else f'\n    実際: {got!r}\n    期待: {want!r}'), flush=True)


def drive():
    try:
        time.sleep(8)
        js("loadFolder(%s, true).then(() => openFile(%s))" % (json.dumps(tmp), json.dumps(doc)))
        t = time.time()
        while time.time() - t < 12 and not js("document.querySelector('#content h1') !== null"):
            time.sleep(.2)
        s = "document.getElementById('scroll')"
        js("document.activeElement && document.activeElement.blur(); null")
        js(KEY % ("document.body", "End", ""))
        time.sleep(0.5)
        check('End で、末尾へ行く', js("%s.scrollTop + %s.clientHeight >= %s.scrollHeight - 2" % (s, s, s)), True)
        js(KEY % ("document.body", "Home", ""))
        time.sleep(0.5)
        check('Home で、先頭へ行く', js("%s.scrollTop" % s), 0)
        js("%s.scrollTop = 800; null" % s); time.sleep(0.3)
        js(KEY % ("document.body", "End", "ctrlKey: true")); time.sleep(0.4)
        check('Ctrl+End は、ここでは何もしない（位置が変わらない）', js("%s.scrollTop" % s), 800)
        js(KEY % ("document.body", "End", "shiftKey: true")); time.sleep(0.4)
        check('Shift+End も、何もしない', js("%s.scrollTop" % s), 800)
        js("document.getElementById('filter').focus(); null"); time.sleep(0.2)
        js(KEY % ("document.getElementById('filter')", "End", "")); time.sleep(0.4)
        check('入力欄の中の End は、本文を動かさない', js("%s.scrollTop" % s), 800)
        print('RESULT', sum(results), '/', len(results), flush=True)
    except Exception:
        import traceback; traceback.print_exc()
    os._exit(0)


threading.Thread(target=drive, daemon=True).start()
webview.start()
