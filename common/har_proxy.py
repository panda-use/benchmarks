import asyncio
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
import aiohttp
from aiohttp import web


class HarProxy:
    def __init__(self, upstream: str, listen_port: int = 7780, extra_headers: dict[str, str] | None = None):
        self.upstream = upstream.rstrip("/")
        self.listen_port = listen_port
        self.extra_headers = extra_headers or {}
        self.entries: list[dict] = []
        self._runner: web.AppRunner | None = None
        self._session: aiohttp.ClientSession | None = None
        self._upstream_host = urlsplit(self.upstream).netloc

    def reset_trace(self):
        self.entries = []

    def save_har(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        har = {
            "log": {
                "version": "1.2",
                "creator": {"name": "stategraph-bench-proxy", "version": "1.0"},
                "entries": self.entries,
            }
        }
        path.write_text(json.dumps(har))

    async def start(self):
        self._session = aiohttp.ClientSession(auto_decompress=False, cookie_jar=aiohttp.DummyCookieJar())
        app = web.Application(client_max_size=50 * 1024 * 1024)
        app.router.add_route("*", "/{tail:.*}", self._handle)
        self._runner = web.AppRunner(app, access_log=None)
        await self._runner.setup()
        site = web.TCPSite(self._runner, "127.0.0.1", self.listen_port)
        await site.start()

    async def stop(self):
        if self._runner:
            await self._runner.cleanup()
        if self._session:
            await self._session.close()

    def _rewrite_url(self, val: str) -> str:
        if not val:
            return val
        local = f"http://localhost:{self.listen_port}"
        val = val.replace(self.upstream, local)
        val = val.replace(f"https://{self._upstream_host}", local)
        val = val.replace(f"http://{self._upstream_host}", local)
        return val

    async def _handle(self, request: web.Request) -> web.StreamResponse:
        t0 = time.perf_counter()
        started = datetime.now(timezone.utc).isoformat()
        target = self.upstream + request.raw_path
        req_body = await request.read()

        fwd_headers = {}
        local_origin = f"http://localhost:{self.listen_port}"
        upstream_http = f"http://{self._upstream_host}"
        for k, v in request.headers.items():
            lk = k.lower()
            if lk in ("host", "content-length", "connection", "transfer-encoding", "accept-encoding"):
                continue
            if lk in ("referer", "origin"):
                v = v.replace(local_origin, upstream_http)
            fwd_headers[k] = v
        fwd_headers["Host"] = self._upstream_host
        fwd_headers["Accept-Encoding"] = "identity"
        for k, v in self.extra_headers.items():
            fwd_headers[k] = v

        async with self._session.request(
            request.method,
            target,
            headers=fwd_headers,
            data=req_body if req_body else None,
            allow_redirects=False,
            timeout=aiohttp.ClientTimeout(total=60),
        ) as resp:
            resp_body = await resp.read()
            ct = resp.headers.get("Content-Type", "")
            is_text = any(x in ct.lower() for x in ("text/", "json", "javascript", "xml", "html"))
            local = f"http://localhost:{self.listen_port}".encode()
            local_esc = f"http:\\/\\/localhost:{self.listen_port}".encode()
            local_u = f"http\\u003A\\u002F\\u002Flocalhost\\u003A{self.listen_port}".encode()
            local_host = f"localhost:{self.listen_port}".encode()
            local_host_u = f"localhost\\u003A{self.listen_port}".encode()
            h = self._upstream_host.encode()
            h_u = self._upstream_host.replace("-", "\\u002D").encode()
            h_ul = self._upstream_host.replace("-", "\\u002d").encode()
            if is_text and (h in resp_body or h_u in resp_body or h_ul in resp_body):
                resp_body = resp_body.replace(b"https://" + h, local)
                resp_body = resp_body.replace(b"http://" + h, local)
                resp_body = resp_body.replace(b"https:\\/\\/" + h, local_esc)
                resp_body = resp_body.replace(b"http:\\/\\/" + h, local_esc)
                resp_body = resp_body.replace(b"https\\u003A\\u002F\\u002F" + h_u, local_u)
                resp_body = resp_body.replace(b"http\\u003A\\u002F\\u002F" + h_u, local_u)
                resp_body = resp_body.replace(b"https\\u003a\\u002f\\u002f" + h_ul, local_u)
                resp_body = resp_body.replace(b"http\\u003a\\u002f\\u002f" + h_ul, local_u)
                resp_body = resp_body.replace(h, local_host)
                resp_body = resp_body.replace(h_u, local_host_u)
                resp_body = resp_body.replace(h_ul, local_host_u)

            out_headers = []
            resp_hdrs_har = []
            for k, v in resp.raw_headers:
                ks = k.decode("latin1")
                vs = v.decode("latin1")
                lk = ks.lower()
                if lk in ("content-length", "transfer-encoding", "connection", "content-encoding"):
                    continue
                if lk == "location":
                    vs = self._rewrite_url(vs)
                elif lk == "set-cookie":
                    vs = re.sub(r";\s*domain=[^;]+", "", vs, flags=re.IGNORECASE)
                    vs = vs.replace("; Secure", "").replace("; secure", "")
                out_headers.append((ks, vs))
                resp_hdrs_har.append({"name": ks, "value": vs})

            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            full_local_url = f"http://localhost:{self.listen_port}{request.raw_path}"
            skip_static = any(
                request.path.lower().endswith(ext)
                for ext in (".css", ".js", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".woff", ".woff2", ".ttf", ".ico", ".map")
            )
            if not skip_static:
                entry_req = {
                    "method": request.method,
                    "url": full_local_url,
                    "httpVersion": "HTTP/1.1",
                    "headers": [{"name": k, "value": v} for k, v in request.headers.items()],
                    "queryString": [{"name": k, "value": v} for k, v in request.query.items()],
                    "cookies": [],
                    "headersSize": -1,
                    "bodySize": len(req_body),
                }
                if req_body:
                    entry_req["postData"] = {
                        "mimeType": request.headers.get("Content-Type", "application/x-www-form-urlencoded"),
                        "text": req_body.decode("utf-8", errors="replace"),
                    }
                entry_resp = {
                    "status": resp.status,
                    "statusText": resp.reason or "",
                    "httpVersion": "HTTP/1.1",
                    "headers": resp_hdrs_har,
                    "cookies": [],
                    "content": {
                        "size": len(resp_body),
                        "mimeType": ct,
                        "text": resp_body[:200000].decode("utf-8", errors="replace") if is_text else "",
                    },
                    "redirectURL": self._rewrite_url(resp.headers.get("Location", "")),
                    "headersSize": -1,
                    "bodySize": len(resp_body),
                }
                self.entries.append({
                    "startedDateTime": started,
                    "time": elapsed_ms,
                    "request": entry_req,
                    "response": entry_resp,
                    "cache": {},
                    "timings": {"send": 0, "wait": elapsed_ms, "receive": 0},
                })

            out = web.Response(status=resp.status, body=resp_body)
            for ks, vs in out_headers:
                out.headers.add(ks, vs)
            return out
