#!/usr/bin/env python3
"""Far Side: run a trusted, local telescope project in your browser."""

import argparse
import json
import secrets
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from engines import LANGUAGES
from game import Conflict, Project
from observations import ARGS, HOOKS, PRACTICE, SETS


def asset(name):
    if __loader__ and hasattr(__loader__, "archive"):
        return __loader__.get_data(str(Path(__file__).parent / name))
    return (Path(__file__).parent / name).read_bytes()


def make_server(home, port=0):
    key = secrets.token_urlsafe(32)
    page = asset("game.html")
    projects = {}
    gate = threading.Lock()
    active = threading.Lock()
    catalog = dict(
        languages=LANGUAGES, home=str(home), hooks=HOOKS, args=ARGS, sets=SETS, practice=PRACTICE
    )

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def respond(self, status, obj):
            raw = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
            self.send_response(status)
            self.send_header("Cache-Control", "no-store")
            self.send_header(
                "Content-Type",
                "text/html; charset=utf-8" if isinstance(obj, bytes) else "application/json",
            )
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; img-src data:; font-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'",
            )
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            try:
                self.wfile.write(raw)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_GET(self):
            if self.path != "/" or self.headers.get("Host") != host:
                return self.respond(404, {})
            self.respond(200, page)

        def do_POST(self):
            if (
                self.path != "/play"
                or self.headers.get("Host") != host
                or self.headers.get("Origin") != "http://" + host
                or not secrets.compare_digest(self.headers.get("X-Far-Side", "").encode(), key.encode())
            ):
                return self.respond(403, {"error": "Open the link printed by the launcher."})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length < 2000000:
                    raise ValueError("Invalid request size")
                q = json.loads(self.rfile.read(length))
                op = q["op"]
                if op == "catalog":
                    return self.respond(200, catalog)
                lang = q["lang"]
                if lang not in LANGUAGES:
                    raise ValueError("Unknown language")
                with gate:
                    if lang not in projects:
                        projects[lang] = Project(home, lang)
                if op in ("run", "practice"):
                    if not active.acquire(blocking=False):
                        raise ValueError("A run is already in progress.")
                    try:
                        result = projects[lang].act(q)
                    finally:
                        active.release()
                else:
                    result = projects[lang].act(q)
                self.respond(200, result)
            except Conflict as e:
                self.respond(409, {"error": str(e)})
            except Exception as e:
                self.respond(400, {"error": str(e) or type(e).__name__})

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    host = "127.0.0.1:" + str(server.server_port)
    return server, "http://" + host + "/#" + key


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--home",
        type=Path,
        default=Path.home() / "FarSide" / "Observatory",
        help="parent of language workspaces",
    )
    p.add_argument("--port", type=int, default=0)
    p.add_argument("--no-browser", action="store_true")
    p.add_argument("--check", choices=LANGUAGES, help="run your current observation from the terminal")
    p.add_argument("--languages", action="store_true", help="check for compilers and interpreters")
    args = p.parse_args()
    home = args.home.expanduser().resolve()
    if args.languages:
        for name, info in LANGUAGES.items():
            print(f"{name:<12} {info['name']:<15} {'ready' if info['available'] else info['requires']}")
        return
    if args.check:
        project = Project(home, args.check)
        info = project.info()
        out = project.act({"op": "run", "rev": info["rev"]})
        if out.get("log"):
            print(out["log"])
        if out.get("error"):
            print(out["error"], file=sys.stderr)
            sys.exit(1)
        test = out["problem"]
        print(f"{HOOKS[out['level']]}{tuple(test['args'])} → {out['answer']}")
        if not out["pass"]:
            print("One valid answer:", test["expected"])
            sys.exit(1)
        print(out["checked"], "checks passed.")
        return
    server, url = make_server(home, args.port)
    print(
        f"Far Side\n{url}\nProjects: {home}\nRun only code you trust. Ctrl+C stops the game.", flush=True
    )
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
