"""Task-local screenshot artifact sink used via its visible browser form."""
import base64
import json
import re
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / ".build" / "screens"
ROOT.mkdir(parents=True, exist_ok=True)
HTML = '''<!doctype html><meta charset="utf-8"><title>演示截图保存</title>
<style>body{font:16px sans-serif;max-width:800px;margin:40px auto}input,textarea{display:block;width:100%;margin:15px 0;padding:10px}textarea{height:120px}button{padding:12px 25px}</style>
<h1>演示截图保存</h1><p>仅写入当前项目 .build/screens，用于制作视频与项目文档。</p>
<label>截图名称<input id="name" value="01_home"></label><label>截图数据<textarea id="data"></textarea></label><button id="save">保存截图</button><p id="status"></p>
<script>document.querySelector('#save').onclick=async()=>{let r=await fetch('/',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:document.querySelector('#name').value,data:document.querySelector('#data').value})});document.querySelector('#status').textContent=await r.text();document.querySelector('#data').value='';}</script>'''


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        b = HTML.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_POST(self):
        try:
            j = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", j["name"]):
                raise ValueError("Bad name")
            data = base64.b64decode(j["data"], validate=True)
            extension = ".png"
            if j["name"].endswith("_json"):
                json.loads(data)
                extension = ".json"
            elif data.startswith(b'\xff\xd8\xff'):
                extension = ".jpg"
            elif not data.startswith(b'\x89PNG\r\n\x1a\n') or len(data) > 10000000:
                raise ValueError("PNG required")
            (ROOT / (j["name"] + extension)).write_bytes(data)
            b = ("Saved " + j["name"] + extension).encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b)
        except Exception as exc:
            self.send_error(400, str(exc))

    def log_message(self, *args):
        pass


print("Capture artifact sink http://127.0.0.1:8766", flush=True)
HTTPServer(("127.0.0.1", 8766), Handler).serve_forever()
