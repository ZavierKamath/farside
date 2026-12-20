"""Read-only LSP client for one explicitly started, trusted local workspace.

FAR_SIDE_LSP_<LANG> is a shell-quoted argument vector, executed without a
shell. Discovery never runs a server. Only start allocates a child process.
"""

import asyncio
import json
import os
from pathlib import Path
import secrets
import shlex
import shutil
import signal
import tempfile
import threading
import tomllib
from urllib.parse import unquote, urlsplit

from game import valid_path


_SERVERS = {
    "py": ("basedpyright-langserver --stdio", "pyright-langserver --stdio", "pylsp"),
    "js": ("vtsls --stdio", "typescript-language-server --stdio"),
    "rust": ("rust-analyzer",),
    "c": ("clangd -j=2 --background-index=false",),
    "lua": ("lua-language-server",),
    "go": ("gopls",),
    "ruby": ("ruby-lsp", "solargraph stdio"),
    "java": ("jdtls",),
    "custom": (),
}
_SERVERS["ts"] = _SERVERS["js"]
_SERVERS["cpp"] = _SERVERS["c"]

_SOURCES = {
    "python": "py", "javascript": "js mjs cjs", "typescript": "ts mts",
    "rust": "rs", "c": "c h", "cpp": "cpp cc cxx hpp", "go": "go",
    "java": "java", "lua": "lua", "ruby": "rb", "csharp": "cs",
    "php": "php", "kotlin": "kt", "zig": "zig", "swift": "swift", "shellscript": "sh",
}
_LANGUAGE = {ext: language for language, exts in _SOURCES.items() for ext in exts.split()}
_GROUPS = {"py": ("python",), "js": ("javascript", "typescript"), "c": ("c", "cpp")}
_GROUPS["ts"] = _GROUPS["js"]
_GROUPS["cpp"] = _GROUPS["c"]
_METHODS = {"hover": "hover", "completion": "completion", "definition": "definition", "hints": "inlayHint"}
_REQUEST_SECONDS = 5


def _rust_binary(path):
    # Rustup installs a proxy even when the component isn't installed. A
    # mise shim can point right back to it. Don't run either during discovery.
    rustup = path.with_name("rustup")
    if not (rustup.exists() and path.samefile(rustup)) and path.resolve().name not in ("rustup", "mise"):
        return path
    home = Path(os.environ.get("RUSTUP_HOME", Path.home() / ".rustup"))
    toolchain = os.environ.get("RUSTUP_TOOLCHAIN")
    if not toolchain:
        try:
            toolchain = tomllib.loads((home / "settings.toml").read_text())["default_toolchain"]
        except (OSError, KeyError, ValueError):
            return None
    binary = home / "toolchains" / toolchain / "bin/rust-analyzer"
    return binary if binary.is_file() and os.access(binary, os.X_OK) else None


def _discover(lang):
    key = "FAR_SIDE_LSP_" + lang.upper()
    override = os.environ.get(key)
    choices = (override,) if override else _SERVERS[lang]
    share = Path.home() / ".local/share"
    folders = [share / "far-side/lsp/bin", share / "nvim/mason/bin", *os.get_exec_path()]
    for command in choices:
        argv = shlex.split(command)
        if not argv:
            continue
        for folder in folders:
            found = shutil.which(os.path.expanduser(argv[0]), path=str(folder))
            if found:
                binary = Path(found).absolute()
                if binary.name == "rust-analyzer":
                    binary = _rust_binary(binary)
                if binary:
                    return [str(binary), *argv[1:]], binary.name
    return None, " or ".join(shlex.split(c)[0] for c in choices if c.strip()) or key


def _legal(root, name):
    if not isinstance(name, str) or not valid_path(name):
        return False
    path = root / name
    return path.resolve() == path and (not path.exists() or path.is_file())


def _sources(project, files):
    if not isinstance(files, dict) or len(files) > 128:
        raise ValueError("Expected a project snapshot with up to 128 files.")
    docs = {}
    supported = _GROUPS.get(project.lang, (project.lang,))
    size = 0
    for name, text in files.items():
        if not _legal(project.root, name) or not isinstance(text, str):
            raise ValueError("Invalid language server document.")
        length = len(text.encode())
        size += length
        if length > 512000 or size > 2_000_000:
            raise ValueError("Language server snapshot is too large.")
        language = _LANGUAGE.get(Path(name).suffix[1:])
        if project.lang == "cpp" and name.endswith(".h"):
            language = "cpp"
        if language and (project.lang == "custom" or language in supported):
            # In Java 25 a compact source file needs an entry point. Mirror the
            # appended runner in memory without shifting any player positions.
            if project.lang == "java" and name == project.main:
                text += "\nvoid main() {}\n"
            docs[name] = (language, text)
    return docs


def _position(pos):
    if not isinstance(pos, dict) or any(
        type(pos.get(k)) is not int or not 0 <= pos[k] <= 2**31 - 1 for k in ("line", "character")
    ):
        raise ValueError("Invalid language server position.")
    return dict(line=pos["line"], character=pos["character"])


def _end(text):
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return dict(line=len(lines) - 1, character=len(lines[-1].encode("utf-16-le")) // 2)


def _definitions(root, result):
    targets = []
    for item in result if isinstance(result, list) else [result]:
        if not isinstance(item, dict):
            continue
        try:
            uri = urlsplit(item.get("targetUri") or item.get("uri"))
            if uri.scheme != "file" or uri.netloc or uri.fragment or uri.query:
                continue
            path = Path(unquote(uri.path))
            name = path.relative_to(root).as_posix()
            if _legal(root, name) and path.is_file():
                span = item.get("targetSelectionRange") or item.get("targetRange") or item["range"]
                targets.append(dict(name=name, position=_position(span["start"])))
        except (KeyError, OSError, ValueError, TypeError):
            continue
    return targets


def _settings(lang):
    if lang == "py":
        analysis = {"diagnosticMode": "openFilesOnly", "typeCheckingMode": "basic"}
        return {key: {"analysis": analysis} for key in ("python", "basedpyright")}
    if lang in ("js", "ts"):
        hints = dict(parameterNames={"enabled": "all"}, variableTypes={"enabled": True})
        return {"javascript": {"inlayHints": hints},
                "typescript": {"inlayHints": hints, "disableAutomaticTypeAcquisition": True}}
    if lang == "rust":
        # Ask for native semantic diagnostics on unsaved buffers. The runner,
        # not Cargo, supplies main() and compiles the submitted code.
        return {"rust-analyzer": {
            "checkOnSave": False, "numThreads": 2, "diagnostics": {"experimental": {"enable": True}},
            "cargo": {"buildScripts": {"enable": False}}, "procMacro": {"enable": False},
        }}
    if lang == "go":
        return {"gopls": {"hints": {"assignVariableTypes": True, "parameterNames": True}}}
    if lang == "lua":
        return {"Lua": {"diagnostics": {"disable": ["lowercase-global"]}, "workspace": {"checkThirdParty": False}}}
    if lang == "java":
        return {"java": {"project": {"sourcePaths": ["."]}, "configuration": {"updateBuildConfiguration": "disabled"},
                         "inlayHints": {"parameterNames": {"enabled": "all"}}}}
    return {}


class _Invalidated(ValueError):
    """A server restarted analysis while a query was pending."""


class _Client:
    def __init__(self, project, server):
        self.root, self.lang, self.server = project.root, project.lang, server
        self.session = secrets.token_urlsafe(18)
        self.folders = [dict(uri=self.root.as_uri(), name=self.root.name)]
        self.settings = _settings(self.lang)
        self.docs, self.diagnostics, self.pending = {}, {}, {}
        self.serial = self.version = 0
        self.ready = self.incremental = False
        self.provider = None
        self.refresh = asyncio.Event()
        self.failure = ""
        self.data = None

    async def launch(self, argv):
        if self.server == "jdtls" and "-data" not in argv:
            self.data = tempfile.TemporaryDirectory(prefix="far-side-jdt-")
            argv = [*argv, "-data", self.data.name]
        env = dict(os.environ, GOPROXY="off", GOSUMDB="off", GOTOOLCHAIN="local", GOWORK="off",
                   CARGO_NET_OFFLINE="true", RUSTUP_AUTO_INSTALL="0")
        self.proc = await asyncio.create_subprocess_exec(
            *argv, cwd=self.root, env=env, start_new_session=True,
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
        )
        self.reader = asyncio.create_task(self.read())
        self.poller = asyncio.create_task(self.pull_diagnostics())

    async def initialize(self):
        options = self.settings.get(self.server, {})
        if self.lang == "java":
            options = {"settings": self.settings}
        if self.lang in ("c", "cpp"):
            options["fallbackFlags"] = ["-std=c17" if self.lang == "c" else "-std=c++17"]
        caps = dict(
            general={"positionEncodings": ["utf-16"]},
            window={"workDoneProgress": True},
            workspace=dict(configuration=True, workspaceFolders=True, diagnostic={"refreshSupport": True}),
            textDocument=dict(
                hover={"contentFormat": ["plaintext", "markdown"]},
                completion={"completionItem": {"snippetSupport": False}},
                definition={"linkSupport": True}, inlayHint={},
                diagnostic={"dynamicRegistration": True}, publishDiagnostics={"versionSupport": True},
            ),
        )
        result = await self.call("initialize", dict(
            processId=os.getpid(), clientInfo={"name": "Far Side"},
            rootPath=str(self.root), rootUri=self.root.as_uri(), workspaceFolders=self.folders,
            capabilities=caps, initializationOptions=options,
        ), 30 if self.lang == "java" else 12)
        capabilities = result["capabilities"]
        if capabilities.get("positionEncoding", "utf-16").lower() != "utf-16":
            raise ValueError("The language server requires a different position encoding.")
        sync = capabilities.get("textDocumentSync")
        self.incremental = (sync.get("change") if isinstance(sync, dict) else sync) == 2
        self.provider = capabilities.get("diagnosticProvider", self.provider)
        self.notify("initialized", {})
        self.notify("workspace/didChangeConfiguration", {"settings": self.settings})
        self.ready = True

    def send(self, **message):
        writer = self.proc.stdin
        if self.failure or writer.is_closing() or writer.transport.get_write_buffer_size() > 8_000_000:
            raise ValueError(self.failure or "Language server is not reading input.")
        body = json.dumps(dict(jsonrpc="2.0", **message), ensure_ascii=False).encode()
        writer.write(f"Content-Length: {len(body)}\r\n\r\n".encode() + body)

    def notify(self, method, params):
        self.send(method=method, params=params)

    async def call(self, method, params, timeout=None):
        if len(self.pending) >= 16:
            raise ValueError("Too many pending language server requests.")
        self.serial += 1
        key = self.serial
        future = self.pending[key] = asyncio.get_running_loop().create_future()
        try:
            self.send(id=key, method=method, params=params)
            return await asyncio.wait_for(future, timeout or _REQUEST_SECONDS)
        except TimeoutError:
            self.notify("$/cancelRequest", {"id": key})
            raise ValueError(f"{self.server} timed out on {method}.") from None
        finally:
            self.pending.pop(key, None)

    async def read(self):
        try:
            while True:
                headers = await self.proc.stdout.readuntil(b"\r\n\r\n")
                fields = dict(line.split(b":", 1) for line in headers.lower().splitlines() if line)
                size = int(fields[b"content-length"])
                if not 0 < size <= 16_000_000:
                    raise ValueError("Invalid language server response length.")
                msg = json.loads(await self.proc.stdout.readexactly(size))
                if "method" in msg:
                    self.receive(msg)
                else:
                    future = self.pending.get(msg.get("id"))
                    if future and not future.done():
                        # Edits and workspace indexing can invalidate a pending query.
                        if (msg.get("error") or {}).get("code") in (-32801, -32802):
                            future.set_exception(_Invalidated("Document changed."))
                        elif msg.get("error"):
                            future.set_exception(ValueError(msg["error"]["message"]))
                        else:
                            future.set_result(msg.get("result"))
        except asyncio.IncompleteReadError:
            self.failure = f"{self.server} exited."
        except Exception as exc:
            self.failure = f"{self.server} protocol error: {exc}"
        finally:
            for future in self.pending.values():
                if not future.done():
                    future.set_exception(ValueError(self.failure or "Language server stopped."))
            # A malformed or closed channel is terminal, even if nobody polls
            # status again. Drain buffered stdout so Process.wait can finish.
            self.kill_group()
            await self.proc.stdout.read()

    def receive(self, msg):
        method, params = msg["method"], msg.get("params") or {}
        result = None
        if method == "textDocument/publishDiagnostics":
            uri = params["uri"]
            if uri in self.docs:
                name, version, _ = self.docs[uri]
                if params.get("version") in (version, None):
                    self.diagnostics[name] = params["diagnostics"]
        elif method == "workspace/configuration":
            result = []
            for item in params["items"]:
                value = self.settings
                if item.get("section"):
                    for key in item["section"].split("."):
                        value = value.get(key) if isinstance(value, dict) else None
                result.append(value)
        elif method == "workspace/workspaceFolders":
            result = self.folders
        elif method == "workspace/applyEdit":
            result = {"applied": False}
        elif method == "client/registerCapability":
            for registration in params["registrations"]:
                if registration["method"] == "textDocument/diagnostic":
                    self.provider = registration.get("registerOptions", {})
                    self.refresh.set()
        # A pull during initial indexing can legitimately return no diagnostics.
        elif method == "workspace/diagnostic/refresh" or (
            method == "$/progress" and isinstance(params["value"], dict) and params["value"].get("kind") == "end"
        ):
            self.refresh.set()
        elif "id" in msg and method not in (
            "window/workDoneProgress/create", "window/showMessageRequest", "client/unregisterCapability",
            "workspace/inlayHint/refresh", "workspace/semanticTokens/refresh", "workspace/codeLens/refresh",
        ):
            self.send(id=msg["id"], error={"code": -32601, "message": "Unsupported method"})
            return
        if "id" in msg:
            self.send(id=msg["id"], result=result)

    async def pull_diagnostics(self):
        while True:
            await self.refresh.wait()
            await asyncio.sleep(0.15)
            self.refresh.clear()
            if not isinstance(self.provider, dict) or self.failure:
                continue
            for uri, (name, version, _) in list(self.docs.items()):
                if self.refresh.is_set():
                    break
                try:
                    params = {"textDocument": {"uri": uri}}
                    if "identifier" in self.provider:
                        params["identifier"] = self.provider["identifier"]
                    report = await self.call("textDocument/diagnostic", params)
                    if report and "items" in report and uri in self.docs and self.docs[uri][1] == version:
                        self.diagnostics[name] = report["items"]
                except ValueError:
                    pass

    async def sync(self, docs):
        for uri, (name, _, _) in list(self.docs.items()):
            if name not in docs:
                self.notify("textDocument/didClose", dict(textDocument=dict(uri=uri)))
                del self.docs[uri]
                self.diagnostics.pop(name, None)
                self.refresh.set()
        for name, (lang, text) in docs.items():
            uri = (self.root / name).as_uri()
            old = self.docs.get(uri)
            if old and old[2] == text:
                continue
            self.version += 1
            doc = dict(uri=uri, version=self.version)
            if old:
                change = {"text": text}
                if self.incremental:
                    change["range"] = dict(start=dict(line=0, character=0), end=_end(old[2]))
                self.notify("textDocument/didChange", dict(textDocument=doc, contentChanges=[change]))
            else:
                self.notify("textDocument/didOpen", dict(textDocument=dict(doc, languageId=lang, text=text)))
            self.docs[uri] = (name, self.version, text)
            self.diagnostics.pop(name, None)
            self.refresh.set()
        await asyncio.wait_for(self.proc.stdin.drain(), _REQUEST_SECONDS)

    async def query(self, action, q):
        name = q.get("name")
        if not _legal(self.root, name) or (self.root / name).as_uri() not in self.docs:
            raise ValueError("Open a supported source file first.")
        uri = (self.root / name).as_uri()
        params = {"textDocument": {"uri": uri}}
        if action == "hints":
            span = q.get("range") or dict(start=dict(line=0, character=0), end=_end(self.docs[uri][2]))
            if not isinstance(span, dict):
                raise ValueError("Invalid language server range.")
            params["range"] = {key: _position(span.get(key)) for key in ("start", "end")}
        else:
            params["position"] = _position(q.get("position"))
        version = self.version
        for attempt in range(4):
            try:
                result = await self.call("textDocument/" + _METHODS[action], params)
                break
            except _Invalidated:
                if attempt == 3 or self.version != version:
                    return None
                await asyncio.sleep(0.12 * (attempt + 1))
                if self.version != version:
                    return None
        if action == "definition":
            return _definitions(self.root, result)
        if action == "completion" and result:
            items = result["items"] if isinstance(result, dict) else result
            items[:] = [item for item in items if item.get("insertTextFormat", 1) == 1]
            for item in items:
                item.pop("command", None)
                item.pop("additionalTextEdits", None)
        return result

    def kill_group(self):
        try:
            os.killpg(self.proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    async def close(self):
        self.poller.cancel()
        try:
            if self.ready and not self.failure:
                await self.call("shutdown", None, 0.6)
                self.notify("exit", None)
                await asyncio.wait_for(self.proc.wait(), 0.4)
        except (ValueError, OSError, TimeoutError):
            pass
        finally:
            if not self.reader.done():
                self.kill_group()
            self.proc.stdin.close()
            await asyncio.gather(self.poller, self.reader, return_exceptions=True)
            await self.proc.wait()
            if self.data:
                self.data.cleanup()


class Hub:
    """One child at a time. HTTP workers share an event loop independent of Project.lock."""

    def __init__(self):
        self.lock = threading.Lock()
        self.closed = False
        self.thread = self.client = None

    async def _run(self):
        self.loop = asyncio.get_running_loop()
        self.lifecycle = asyncio.Lock()
        self.done = asyncio.Event()
        self.started.set()
        await self.done.wait()
        async with self.lifecycle:
            if self.client:
                await self.client.close()

    def close(self):
        with self.lock:
            if self.closed:
                return
            self.closed = True
            if self.thread:
                self.loop.call_soon_threadsafe(self.done.set)
                self.thread.join()

    def handle(self, project, q):
        action = q.get("action")
        if action not in ("status", "start", "stop", "sync", *_METHODS):
            raise ValueError("Unknown language server action.")
        if project.root.resolve() != project.root:
            raise ValueError("Invalid project folder.")
        docs = _sources(project, q.get("files")) if action in ("start", "sync") else None
        with self.lock:
            if self.closed:
                raise ValueError("Language server hub is closed.")
            if not self.thread:
                if action in ("status", "stop"):
                    return self._offline(project)
                if action != "start":
                    raise ValueError("Start the language server first.")
                self.started = threading.Event()
                self.thread = threading.Thread(target=lambda: asyncio.run(self._run()), daemon=True)
                self.thread.start()
                self.started.wait()
            reply = asyncio.run_coroutine_threadsafe(self._handle(project, q, action, docs), self.loop)
        return reply.result()

    @staticmethod
    def _offline(project, message=""):
        argv, server = _discover(project.lang)
        if not argv and not message:
            message = "Set FAR_SIDE_LSP_CUSTOM." if project.lang == "custom" else f"Could not find {server}."
        return dict(available=bool(argv), server=server, running=False, session=None, diagnostics={}, message=message)

    async def _handle(self, project, q, action, docs):
        async with self.lifecycle:
            client = self.client
            if client and (client.root != project.root or client.lang != project.lang):
                client = None
            if q.get("session") is not None and (not client or client.session != q["session"]):
                raise ValueError("Stale language server session.")
            if action == "start":
                argv, server = _discover(project.lang)
                if not argv:
                    return self._offline(project)
                if self.client:
                    await self.client.close()
                    self.client = None
                client = _Client(project, server)
                try:
                    await client.launch(argv)
                except OSError as exc:
                    if client.data:
                        client.data.cleanup()
                    return self._offline(project, str(exc))
                self.client = client
            elif action == "stop" or (client and client.failure):
                if client:
                    await client.close()
                    self.client = None
                return self._offline(project, client.failure if client and action != "stop" else "")
            elif not client or not client.ready:
                if action == "status":
                    return self._offline(project, "Starting…" if client else "")
                raise ValueError("Start the language server first.")
            elif action != "status" and not q.get("session"):
                raise ValueError("Missing language server session.")

        extra = {}
        if docs is not None:
            try:
                if action == "start":
                    await client.initialize()
                await client.sync(docs)
            except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
                async with self.lifecycle:
                    if client is self.client:
                        await client.close()
                        self.client = None
                return self._offline(project, str(exc) or "Language server stopped responding.")
        if action in _METHODS:
            extra["result"] = await client.query(action, q)
        if client is not self.client:
            raise ValueError("Stale language server session.")
        return dict(available=True, server=client.server, running=True, session=client.session,
                    diagnostics=client.diagnostics.copy(), **extra)
