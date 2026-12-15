#!/usr/bin/env python3
"""おうち仏壇のファイル一式を、1本の Cloudflare Worker（ES モジュール）に埋め込む。

使い方: python3 worker/build.py  →  worker/dist/worker.js ができる
静的ファイルのアップロード（アセット）を使わず、Worker のコードだけで配信するための仕組み。
/ と /index.html はどちらもリダイレクトせずに本体を返す（ホーム画面から開く PWA 対策）。
"""
import base64, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILES = {
    '/index.html': ('text/html; charset=utf-8', 'no-cache'),
    '/sw.js': ('text/javascript; charset=utf-8', 'no-cache'),
    '/manifest.webmanifest': ('application/manifest+json', 'no-cache'),
    '/icon-180.png': ('image/png', 'public, max-age=86400'),
    '/icon-192.png': ('image/png', 'public, max-age=86400'),
    '/icon-512.png': ('image/png', 'public, max-age=86400'),
}

entries = {}
for path, (ctype, cache) in FILES.items():
    data = (ROOT / path.lstrip('/')).read_bytes()
    entries[path] = {'t': ctype, 'c': cache, 'b': base64.b64encode(data).decode()}

js = """// 自動生成: worker/build.py から作られます。直接編集しないでください。
const FILES = %s;
const bin = {};
function body(p) {
  if (!bin[p]) { const s = atob(FILES[p].b); const u = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i); bin[p] = u; }
  return bin[p];
}
export default {
  async fetch(req) {
    if (req.method !== 'GET' && req.method !== 'HEAD') return new Response('Method Not Allowed', { status: 405 });
    let p = new URL(req.url).pathname;
    if (p === '/' || p === '') p = '/index.html';
    const f = FILES[p];
    if (!f) return new Response('Not Found', { status: 404, headers: { 'content-type': 'text/plain; charset=utf-8' } });
    return new Response(req.method === 'HEAD' ? null : body(p), { headers: { 'content-type': f.t, 'cache-control': f.c, 'x-content-type-options': 'nosniff' } });
  },
};
""" % json.dumps(entries)

out = ROOT / 'worker' / 'dist'
out.mkdir(parents=True, exist_ok=True)
(out / 'worker.js').write_text(js, encoding='utf-8')
print(f"worker/dist/worker.js ({len(js)//1024} KB)")
