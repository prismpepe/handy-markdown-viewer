"""起動引数 --line N / --find 語（Handy Search などが、位置を指定して開く）を、実際の画面で確かめる（ビューア用）。

    .venv\\Scripts\\python tests\\gui_check_openargs.py

設定の置き場所は一時フォルダーへ向ける。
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
from handy_core import shellreg

work = tempfile.mkdtemp(prefix='md_openargs_')
doc = os.path.join(work, '議事録.md')
lines = ["# 議事録", ""]
for i in range(1, 60):
    lines += ["段落%d の本文です。" % i, ""]
lines += ["## 修繕積立金", "", "修繕積立金の残高は、前期より増えています。", "", "終わり。"]
with open(doc, 'w', encoding='utf-8', newline='\n') as f:
    f.write("\n".join(lines) + "\n")
want_line = next(i for i, l in enumerate(lines) if l.startswith("修繕積立金の残高"))          # 0 始まり

opened = shellreg.parse_open_args([doc, '--line', str(want_line + 1), '--find', '修繕積立金'])
api = mdviewer.Api(opened['path'], opened['line'], opened['find'])
w = webview.create_window('t', html=mdviewer.build_html(), js_api=api, width=1200, height=800, x=20, y=20)
api._window = w
results = []


def js(code):
    return w.evaluate_js(code)


def check(name, got, want):
    ok = got == want
    results.append(ok)
    print(('OK ' if ok else 'NG ') + name + ('' if ok else f'\n    実際: {got!r}\n    期待: {want!r}'), flush=True)


def drive():
    try:
        run()
    except Exception:
        import traceback; traceback.print_exc(); sys.stdout.flush()
        print('RESULT', sum(results), '/', len(results), '(例外で中断)', flush=True)
        os._exit(1)


VISIBLE = "(el => { const r = el.getBoundingClientRect(); return r.top >= 0 && r.bottom <= window.innerHeight; })"


def run():
    time.sleep(9)
    check('ファイルが開いている', js("current ? current.split('\\\\').pop() : ''"), '議事録.md')
    check('--find: 検索バーに語が入り、一致が数えられている', js("[document.getElementById('sq').value, finder.count()]"), ['修繕積立金', 2])
    cur = js("(() => { const m = document.querySelector('#content mark.find-hit.cur'); return m ? m.closest('[data-line]').textContent : ''; })()")
    check('--find: 現在の一致は、--line の段落の「修繕積立金」（見出しの同じ語ではなく）', cur.startswith('修繕積立金の残高'), True)
    check('--find: その一致が、画面の中に見える', js("(() => { const m = document.querySelector('#content mark.find-hit.cur'); return m ? %s(m) : false; })()" % VISIBLE), True)
    # 語なし: 行のブロックへ移り、短く強調
    js("finder.close()")
    js("document.getElementById('content').scrollTop = 0; window.scrollTo(0, 0)")
    js("jumpStart(%d, '')" % (want_line + 1))
    time.sleep(0.4)
    check('--line だけ: その行のブロックが強調され、見える',
          js("(() => { const e = document.querySelector('#content .jump-flash'); return e ? [e.textContent.startsWith('修繕積立金の残高'), %s(e)] : null; })()" % VISIBLE), [True, True])
    js("jumpStart(1, '')")
    check('先頭の行を指定しても落ちない', js("!!document.querySelector('#content .jump-flash')"), True)
    print('RESULT', sum(results), '/', len(results), flush=True)
    os._exit(0)


threading.Thread(target=drive, daemon=True).start()
webview.start()
