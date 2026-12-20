"""Protocol tests with an actual child process and optional installed-server smoke tests."""

import json
import os
from pathlib import Path
import shlex
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import lsp
from game import Project


# Run with python -c so the protocol peer doesn't import the game or probe compilers.
_FAKE = r"""
import json, os, sys, time
from pathlib import Path

def send(**kw):
    data = json.dumps(dict(jsonrpc='2.0', **kw), ensure_ascii=False).encode()
    sys.stdout.buffer.write(f'Content-Length: {len(data)}\r\nContent-Type: application/vscode-jsonrpc; charset=utf-8\r\n\r\n'.encode() + data)
    sys.stdout.flush()

def receive():
    stream = sys.stdin.buffer
    size = int(stream.readline().split(b':')[1])
    assert stream.readline() == b'\r\n'
    return json.loads(stream.read(size))

mode = sys.argv[1]
root = Path.cwd()
(root / '.pid').write_text(str(os.getpid()))
docs = {}
zero = dict(line=0, character=0)
span = dict(start=zero, end=zero)
while True:
    msg = receive()
    method, params = msg['method'], msg.get('params') or {}
    doc = params.get('textDocument', {})
    uri = doc.get('uri')
    result = None
    if method == 'initialize':
        assert params['rootUri'] == root.as_uri()
        caps = params['capabilities']
        assert caps['general']['positionEncodings'] == ['utf-16']
        assert not caps['textDocument']['completion']['completionItem']['snippetSupport']
        if mode == 'broken':
            print('Content-Length: 99999999\r\n\r\n', end='', flush=True)
            while True:
                sys.stdout.buffer.write(b'x' * 65536)
        if mode == 'die':
            sys.exit(2)
        if mode == 'stall':
            time.sleep(60)
        send(id='a', method='workspace/configuration', params={'items':[{'section':'python.analysis'}, {'section':'unknown'}]})
        settings = receive()['result']
        if mode != 'custom':
            assert settings[0]['typeCheckingMode'] == 'basic' and settings[1] is None
        send(id=2, method='workspace/applyEdit', params={})
        assert not receive()['result']['applied']
        result = {'capabilities': {'textDocumentSync': {'change': 2}}}
        if mode == 'pull':
            result['capabilities']['diagnosticProvider'] = {}
    elif method in ('textDocument/didOpen', 'textDocument/didChange'):
        if 'text' in doc:
            assert doc['languageId'] == 'python'
            assert uri not in docs
            text = doc['text']
        else:
            change, = params['contentChanges']
            old = docs[uri]
            lines = old.split('\n')
            end = dict(line=len(lines)-1, character=len(lines[-1].encode('utf-16-le'))//2)
            assert change['range'] == dict(start=zero, end=end)
            text = change['text']
        docs[uri] = text
        if mode != 'pull':
            for version, message in [(doc['version'], text), (doc['version']-1, 'stale')]:
                send(method='textDocument/publishDiagnostics', params=dict(uri=uri, version=version,
                     diagnostics=[dict(message=message, range=span)]))
    elif method == 'textDocument/didClose':
        del docs[uri]
    elif method == 'textDocument/diagnostic':
        result = dict(kind='full', items=[dict(message=docs[uri], range=span)])
    elif method == 'textDocument/hover':
        if mode == 'hang':
            time.sleep(60)
        if mode == 'error':
            send(id=msg['id'], error=dict(code=-32602, message='Bad hover'))
            continue
        result = dict(contents=[docs[uri], str(len(docs)), str(params['position']['character'])])
    elif method == 'textDocument/completion':
        result = dict(isIncomplete=False, items=[dict(label='read', command={}), dict(label='bad', insertTextFormat=2)])
    elif method == 'textDocument/inlayHint':
        result = [dict(position=params['range']['end'], label='hint')]
    elif method == 'textDocument/definition':
        result = [dict(targetUri=uri, targetRange=span, targetSelectionRange=dict(start=dict(line=2, character=1)))]
        for path in ('sub/foo.py', 'link.py', '.night/progress.json', 'missing.py', '../outside.py'):
            result.append(dict(uri=(root / path).as_uri(), range=span))
        result.append(dict(uri='https://example.com/main.py', range=span))
    elif method == 'shutdown':
        stopped = True
    elif method == 'exit':
        assert stopped
        (root / '.exit').touch()
        break
    if 'id' in msg:
        send(id=msg['id'], result=result)
"""


class Workspace(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Far Side 🌙 ")
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.hub = lsp.Hub()
        self.addCleanup(self.hub.close)

    def wait_for(self, check, timeout=3):
        end = time.monotonic() + timeout
        while not check():
            if time.monotonic() > end:
                self.fail("Language server did not report the expected result.")
            time.sleep(0.05)


class Protocol(Workspace):
    def setUp(self):
        super().setUp()
        self.project = Project(self.home, "py")
        self.root = self.project.root
        self.session = None
        self.fake("normal")

    def fake(self, mode):
        command = shlex.join([sys.executable, "-B", "-c", _FAKE, mode])
        self.enterContext(patch.dict(os.environ, FAR_SIDE_LSP_PY=command))

    def act(self, action, **kw):
        q = dict(op="lsp", action=action, session=self.session, name="main.py", position=dict(line=0, character=3))
        return self.hub.handle(self.project, {**q, **kw})

    def start(self, **files):
        result = self.act("start", files=files or {"main.py": "🌙x"})
        self.assertTrue(result["running"], result)
        self.session = result["session"]

    def test_protocol(self):
        self.assertTrue(self.act("status")["available"])
        self.assertFalse((self.root / ".pid").exists())
        original = (self.root / "main.py").read_text()
        with self.project.lock:
            self.start(**{"main.py": "🌙x", "a.py": "another", "a.js": "ignored"})
        hover = self.act("hover", method="workspace/executeCommand")
        self.assertEqual(hover["result"]["contents"], ["🌙x", "2", "3"])
        self.assertEqual(hover["diagnostics"]["main.py"][0]["message"], "🌙x")
        self.assertEqual(self.act("hints")["result"][0]["position"]["character"], 3)
        self.assertEqual(self.act("completion")["result"]["items"], [{"label": "read"}])
        self.act("sync", files={"main.py": "new\nline"})
        hover = self.act("hover")
        self.assertEqual(hover["result"]["contents"], ["new\nline", "1", "3"])
        self.assertEqual(set(hover["diagnostics"]), {"main.py"})
        self.assertEqual((self.root / "main.py").read_text(), original)
        self.assertFalse(self.act("stop")["running"])
        self.assertTrue((self.root / ".exit").exists())

    def test_pull(self):
        self.fake("pull")
        self.start()
        self.wait_for(lambda: self.act("status")["diagnostics"].get("main.py"))
        self.act("sync", files={"main.py": "updated"})
        self.wait_for(lambda: self.act("status")["diagnostics"].get("main.py"))
        self.assertEqual(self.act("status")["diagnostics"]["main.py"][0]["message"], "updated")

    def test_paths_and_validation(self):
        (self.root / "sub").mkdir()
        (self.root / "sub/foo.py").touch()
        (self.home / "outside.py").touch()
        (self.root / "link.py").symlink_to(self.home / "outside.py")
        self.start()
        self.assertEqual(self.act("definition")["result"], [
            dict(name="main.py", position=dict(line=2, character=1)),
            dict(name="sub/foo.py", position=dict(line=0, character=0)),
        ])
        for name in ("link.py", "../outside.py", ".night/progress.json", "/main.py"):
            with self.assertRaises(ValueError):
                self.act("sync", files={name: "x"})
        for action, args in [
            ("executeCommand", {}), ("sync", {"files": {"main.py": "x" * 512001}}),
            ("hover", {"name": "not-open.py"}), ("hover", {"position": {"line": 1, "character": -1}}),
            ("hints", {"range": "bad"}), ("hover", {"session": None}),
        ]:
            with self.assertRaises(ValueError):
                self.act(action, **args)

    def test_isolation(self):
        self.start()
        other = Project(self.home, "py", chapter=3)
        self.assertFalse(self.hub.handle(other, dict(action="status"))["running"])
        with self.assertRaises(ValueError):
            self.hub.handle(other, dict(action="stop", session=self.session))
        other_result = self.hub.handle(other, dict(action="start", files=other.snapshot()))
        self.assertTrue(other_result["running"])
        self.assertNotEqual(self.session, other_result["session"])
        self.assertTrue((self.root / ".exit").exists())
        with self.assertRaises(ValueError):
            self.act("sync", files={"main.py": "stale"})
        self.assertFalse(self.act("status", session=None)["running"])

    def test_errors_and_close(self):
        for mode in ("broken", "die"):
            self.fake(mode)
            result = self.act("start", files=self.project.snapshot())
            self.assertFalse(result["running"])
            self.assertTrue(result["message"])
        self.fake("error")
        self.start()
        with self.assertRaisesRegex(ValueError, "Bad hover"):
            self.act("hover")
        self.hub.close()
        self.hub.close()
        self.assertTrue((self.root / ".exit").exists())
        with self.assertRaises(ValueError):
            self.act("start", files=self.project.snapshot())

    def test_stop_during_initialization(self):
        from concurrent.futures import ThreadPoolExecutor
        self.fake("stall")
        with ThreadPoolExecutor(1) as pool:
            pending = pool.submit(self.act, "start", files=self.project.snapshot())
            self.wait_for((self.root / ".pid").exists)
            self.assertFalse(self.act("stop")["running"])
            self.assertFalse(pending.result(timeout=2)["running"])
        with self.assertRaises(ProcessLookupError):
            os.kill(int((self.root / ".pid").read_text()), 0)

    def test_unresponsive_server(self):
        self.fake("hang")
        self.start()
        with patch.object(lsp, "_REQUEST_SECONDS", 0.1):
            with self.assertRaisesRegex(ValueError, "timed out"):
                self.act("hover")
        self.hub.close()
        with self.assertRaises(ProcessLookupError):
            os.kill(int((self.root / ".pid").read_text()), 0)

    def test_discovery(self):
        with patch.dict(os.environ, HOME=str(self.home), PATH=str(self.home),
                        FAR_SIDE_LSP_CUSTOM="", FAR_SIDE_LSP_RUST="", RUSTUP_HOME=str(self.home)):
            custom = Project(self.home, "custom")
            self.assertFalse(self.hub.handle(custom, dict(action="status", command=["python"]))["available"])
            proxy = self.home / "rustup"
            proxy.touch(mode=0o755)
            (self.home / "rust-analyzer").symlink_to(proxy)
            self.assertIsNone(lsp._discover("rust")[0])
            binary = self.home / ".local/share/far-side/lsp/bin/rust-analyzer"
            binary.parent.mkdir(parents=True)
            binary.touch(mode=0o755)
            self.assertEqual(lsp._discover("rust")[0], [str(binary)])

    def test_custom_uses_only_configured_command(self):
        self.project = Project(self.home, "custom")
        command = shlex.join([sys.executable, "-B", "-c", _FAKE, "custom"])
        with patch.dict(os.environ, FAR_SIDE_LSP_CUSTOM=command):
            result = self.act("start", files=self.project.snapshot(), command=["invalid"])
            self.assertTrue(result["running"], result)
            self.assertTrue(self.act("hover", session=result["session"])["result"])


class LocalServers(Workspace):
    def test_installed(self):
        tested = []
        for lang in ("py", "js", "ts", "rust", "c", "cpp", "go", "lua", "ruby", "java"):
            with self.subTest(lang=lang):
                project = Project(self.home, lang)
                if os.getenv("FAR_SIDE_LSP_" + lang.upper()) or not self.hub.handle(project, dict(action="status"))["available"]:
                    continue
                tested.append(lang)
                files = project.snapshot()
                result = self.hub.handle(project, dict(action="start", files=files))
                self.assertTrue(result["running"], result)

                def act(action, **kw):
                    return self.hub.handle(project, dict(action=action, name=project.main, session=result["session"], **kw))

                # Ruby LSP resolves classes more reliably than top-level methods.
                if lang == "ruby":
                    files[project.main] += "\nclass Camera\nend\nCamera.new\n"
                    act("sync", files=files)
                    before = files[project.main].split("Camera.new")[0]
                else:
                    before = files[project.main].split("clean", 1)[0]
                position = dict(line=before.count("\n"), character=len(before.split("\n")[-1]) + 1)
                self.wait_for(lambda: act("hover", position=position).get("result"), timeout=15)
                if lang == "java":
                    files[project.main] = files[project.main].replace("return mean;", "return missingValue;")
                else:
                    files[project.main] += "\n{ ({\n"
                act("sync", files=files)
                self.wait_for(lambda: any(d.get("severity") == 1 for d in
                              act("status")["diagnostics"].get(project.main, [])), timeout=15)
                self.assertFalse(act("stop")["running"])
        if not tested:
            self.skipTest("No local language server found.")


if __name__ == "__main__":
    unittest.main()
