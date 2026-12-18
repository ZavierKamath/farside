#!/usr/bin/env python3
"""Far Side: run your telescope or flight computer locally."""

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
from flight import cases as balloon
from observations import ARGS, HOOKS, PRACTICE, SETS


def asset(name):
    if __loader__ and hasattr(__loader__, "archive"):
        return __loader__.get_data(str(Path(__file__).parent / name))
    return (Path(__file__).parent / name).read_bytes()


def make_server(home, port=0, chapter=1):
    key = secrets.token_urlsafe(32)
    page = asset("game.html")
    projects = {}
    gate = threading.Lock()
    active = threading.Lock()
    catalog = dict(
        languages=LANGUAGES, home=str(home), hooks=HOOKS, args=ARGS, sets=SETS, practice=PRACTICE
    )

    flight_catalog = dict(languages=LANGUAGES, home=str(Path(home) / 'flight'), hooks=balloon.HOOKS,
                          args=balloon.ARGS, sets=balloon.SETS, practice=balloon.PRACTICE)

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
            if self.path not in ('/', '/?chapter=2') or self.headers.get("Host") != host:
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
                flight = q.get('chapter') == 2
                if op == "catalog":
                    return self.respond(200, flight_catalog if flight else catalog)
                lang = q["lang"]
                if lang not in LANGUAGES:
                    raise ValueError("Unknown language")
                project_id = (lang, flight)
                with gate:
                    if project_id not in projects:
                        projects[project_id] = Project(home, lang, flight)
                    project = projects[project_id]
                if op in ("run", "practice"):
                    if not active.acquire(blocking=False):
                        raise ValueError("A run is already in progress.")
                    try:
                        result = project.act(q)
                    finally:
                        active.release()
                else:
                    result = project.act(q)
                self.respond(200, result)
            except Conflict as e:
                self.respond(409, {"error": str(e)})
            except Exception as e:
                self.respond(400, {"error": str(e) or type(e).__name__})

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    host = "127.0.0.1:" + str(server.server_port)
    return server, 'http://' + host + ('/?chapter=2#' if chapter == 2 else '/#') + key


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--home",
        type=Path,
        default=Path.home() / "FarSide" / "Observatory",
        help="parent of language workspaces",
    )
    p.add_argument('--chapter', type=int, choices=(1,2), default=1, help='1: The Long Night, 2: Above the Lake')
    p.add_argument("--port", type=int, default=0)
    p.add_argument("--no-browser", action="store_true")
    p.add_argument("--check", choices=LANGUAGES, help="test your code on the current full job, including earlier jobs")
    p.add_argument("--languages", action="store_true", help="check for compilers and interpreters")
    args = p.parse_args()
    home = args.home.expanduser().resolve()
    if args.languages:
        for name, info in LANGUAGES.items():
            print(f"{name:<12} {info['name']:<15} {'ready' if info['available'] else info['requires']}")
        return
    if args.check:
        project = Project(home, args.check, args.chapter == 2)
        info = project.info()
        out = project.act({"op": "run", "rev": info["rev"]})
        names = balloon.HOOKS if args.chapter == 2 else HOOKS
        log = out.get("log") or ""
        # A run error already ends with the output tail. Print it once.
        if log and not (out.get("error") and out["error"].endswith(log.strip())):
            print(log, flush=True)
        if out.get("error"):
            print(out["error"], file=sys.stderr)
            if out.get("problem") and out.get("level") is not None:
                call = json.dumps(out["problem"]["args"])[1:-1]
                call = call if len(call) <= 300 else call[:299] + "…"
                print(f"The error came from this call: {names[out['level']]}({call})", file=sys.stderr)
            sys.exit(1)
        test = out["problem"]
        call = json.dumps(test["args"])[1:-1]
        print(f"{names[out['level']]}({call}) → {out['answer']}")
        if not out["pass"]:
            if out["level"] != info["level"]:
                print(f"Your {names[out['level']]} passed before and fails now. "
                      "Each run checks earlier jobs too. Fix this call first.")
            if out.get("detail"):
                print(out["detail"])
            if out.get("preview"):
                print(f"The flight still ran on that reading and lost {out['loss']} light.")
            if "score" in test:
                # As in the game, don't give away a plan when the player runs a check.
                units = {"route": "Fewest pulses", "pilot": "Most light guaranteed",
                         "survey": "Most light", "watch": "Most value after a flare"}
                label = units.get(names[out["level"]], "Best value")
                print(f"{label}: {test['score']}")
            else:
                print("Expected:", test["expected"])
            sys.exit(1)
        print(out["checked"], "checks passed.")
        return
    server, url = make_server(home, args.port, args.chapter)
    if args.chapter == 2:
        home = home / 'flight'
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
