"""Local demo server. Binds to loopback, serves only task artifacts and public UI."""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import socket
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse, parse_qs

from kernelswarm import __version__
from kernelswarm.core import SKILLS, TaskStore
from kernelswarm.repositories import load_index, search
from kernelswarm.evidence import summary as evidence_summary, import_report, compare
from kernelswarm.agent_loop import config_status

WEB = Path(__file__).parent / "web"


def allowed_hosts() -> set[str]:
    """Loopback is always allowed; extra hosts come from KERNELSWARM_ALLOWED_HOSTS.

    Comma-separated hostnames for a public deployment, e.g.
    KERNELSWARM_ALLOWED_HOSTS="demo.example.com,203.0.113.10". Defaults to
    loopback only so an accidentally exposed instance stays read-only.
    """
    extra = {
        h.strip().lower()
        for h in os.environ.get("KERNELSWARM_ALLOWED_HOSTS", "").split(",")
        if h.strip()
    }
    return {"localhost", "127.0.0.1"} | extra


def host_allowed(value: str) -> bool:
    if not value:
        return False
    return value.rsplit(":", 1)[0].strip("[]").lower() in allowed_hosts()


def make_server(store, port=8765, evidence_dir="evidence/npu", host="127.0.0.1"):
    class Handler(BaseHTTPRequestHandler):
        server_version = "KernelSwarm/1.2"

        def log_message(self, fmt, *args):
            pass

        def send(self, body, status=200, kind="application/json; charset=utf-8", extra=None):
            if isinstance(body, (dict, list)):
                body = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
            elif isinstance(body, str):
                body = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = unquote(urlparse(self.path).path)
            try:
                if path == "/api/health":
                    self.send({"name": "KernelSwarm", "version": __version__, "engine": store.engine,
                               "runtime": getattr(store, "runtime", None), "engine_error": store.engine_error,
                               "execution": "cpu_measured", "npu": "recorded_measurements" if evidence_summary(evidence_dir) else "not_connected",
                               "llm": "默认工作流使用领域规则与工具组件；模型策略为可选 CLI 扩展",
                               "optional_model": config_status()})
                elif path == "/api/tasks":
                    self.send(store.list())
                elif path == "/api/skills":
                    self.send(SKILLS)
                elif path == "/api/repositories":
                    index = load_index()
                    self.send({k: v for k, v in index.items() if k != "entries"})
                elif path == "/api/repositories/search":
                    query = parse_qs(urlparse(self.path).query)
                    self.send(search(query.get("q", [""])[0], query.get("platform", [""])[0]))
                elif path == "/api/experiences":
                    self.send(store.experiences())
                elif path == "/api/npu-evidence":
                    self.send(evidence_summary(evidence_dir))
                elif path == "/api/npu-comparison":
                    query = parse_qs(urlparse(self.path).query)
                    records = {x["file"]: x["report"] for x in evidence_summary(evidence_dir)}
                    self.send(compare(records[query.get("left", [""])[0]], records[query.get("right", [""])[0]]))
                elif re.fullmatch(r"/api/tasks/ks-[0-9a-f]{12}", path):
                    self.send(store.read(path.split("/")[-1]))
                elif re.fullmatch(r"/api/tasks/ks-[0-9a-f]{12}/download", path):
                    tid = path.split("/")[-2]
                    self.send(store.bundle(tid), kind="application/zip", extra={"Content-Disposition": f'attachment; filename="KernelSwarm-{tid}.zip"'})
                elif re.match(r"^/api/tasks/ks-[0-9a-f]{12}/files/", path):
                    tid = path.split("/")[3]
                    name = path.split("/files/", 1)[1]
                    t = store.read(tid)
                    if name not in t["artifacts"] and name not in ("manifest.json", "task.json"):
                        raise FileNotFoundError()
                    p = (store._path(tid) / name).resolve()
                    if not p.is_relative_to(store._path(tid)):
                        raise ValueError("非法路径")
                    self.send({"name": name, "text": p.read_text("utf-8")})
                else:
                    name = path.lstrip("/") or "index.html"
                    if name not in ("index.html", "app.js", "style.css", "effects.js"):
                        raise FileNotFoundError()
                    p = WEB / name
                    self.send(p.read_bytes(), kind=(mimetypes.guess_type(str(p))[0] or "text/plain") + "; charset=utf-8")
            except FileNotFoundError:
                self.send({"error": "资源不存在"}, 404)
            except (ValueError, KeyError) as exc:
                self.send({"error": str(exc)}, 400)

        def do_POST(self):
            # Browser-origin writes require the same local origin and an explicit header.
            host = self.headers.get("Host", "")
            if not host_allowed(host):
                self.send({"error": "非法 Host"}, 403)
                return
            origin = self.headers.get("Origin")
            if (origin and not host_allowed(urlparse(origin).hostname or "")) or self.headers.get("X-KernelSwarm") != "1":
                self.send({"error": "请求来源不合法"}, 403)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                path = urlparse(self.path).path
                if length <= 0 or length > (4_000_000 if path == "/api/npu-evidence/import" else 65536):
                    raise ValueError("请求大小不合法")
                data = json.loads(self.rfile.read(length))
                if not isinstance(data, dict):
                    raise ValueError("请求须为 JSON 对象")
                if path == "/api/tasks":
                    self.send(store.create(data.get("goal", ""), fault=data.get("fault", False), budget=data.get("budget", 4)), 201)
                elif path == "/api/npu-evidence/import":
                    self.send(import_report(evidence_dir, data), 201)
                elif re.fullmatch(r"/api/tasks/ks-[0-9a-f]{12}/actions", path):
                    self.send(store.action(path.split("/")[3], data.get("action")))
                else:
                    self.send({"error": "接口不存在"}, 404)
            except FileNotFoundError:
                self.send({"error": "任务不存在"}, 404)
            except (ValueError, TypeError, KeyError) as exc:
                self.send({"error": str(exc)}, 400)
    return ThreadingHTTPServer((host, port), Handler)


def _env(name: str, fallback: str) -> str:
    value = os.environ.get(name)
    return value if value else fallback


def main():
    parser = argparse.ArgumentParser(description="KernelSwarm local demo")
    parser.add_argument("--port", type=int, default=int(_env("KERNELSWARM_PORT", "8765")))
    parser.add_argument("--host", default=_env("KERNELSWARM_HOST", "127.0.0.1"))
    parser.add_argument("--workspace", default=_env("KERNELSWARM_WORKSPACE", "workspace/kernelswarm"))
    parser.add_argument("--evidence", default=_env("KERNELSWARM_EVIDENCE", "evidence/npu"))
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    store = TaskStore(args.workspace)
    server = make_server(store, args.port, args.evidence, args.host)
    print(f"KernelSwarm http://{args.host}:{server.server_port}  engine={store.engine}", flush=True)
    if args.open:
        webbrowser.open(f"http://127.0.0.1:{server.server_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
