"""A controllable stdio peer for Quill integration tests."""

import json
import os
from pathlib import Path
import sys
import time


def receive():
    length = None
    while True:
        header = sys.stdin.buffer.readline()
        if not header:
            raise EOFError()
        if header == b"\r\n":
            break
        if header.lower().startswith(b"content-length:"):
            length = int(header.split(b":")[1])
    data = json.loads(sys.stdin.buffer.read(length))
    assert data["jsonrpc"] == "2.0"
    return data


def send(**body):
    raw = json.dumps(dict(jsonrpc="2.0", **body), ensure_ascii=False).encode()
    wire = f"Content-Type: application/vscode-jsonrpc; charset=utf-8\r\ncontent-length: {len(raw)}\r\n\r\n".encode()
    os.write(1, wire[:13])
    os.write(1, wire[13:] + raw[:3])
    sys.stdout.buffer.write(raw[3:])
    sys.stdout.buffer.flush()


def record(message):
    if root:
        with (root / "events").open("a") as output:
            print(message, file=output)


def gate(reason):
    if root and (root / reason).exists():
        record("blocked " + reason)
        while (root / reason).exists():
            time.sleep(.01)


def offset(document, position):
    lines = document.split("\n")
    row = position["line"]
    line = lines[row].removesuffix("\r")
    count = 2 * position["character"]
    data = line.encode("utf-16-le")
    assert 0 <= row < len(lines) and 0 <= count <= len(data)
    return sum(len(s) + 1 for s in lines[:row]) + len(data[:count].decode("utf-16-le"))


root = Path(sys.argv[1]) if len(sys.argv) > 1 else None
request = receive()
assert request["method"] == "initialize"
record("initialize")
gate("init")
send(id=request["id"], result=dict(capabilities=dict(
    positionEncoding="utf-16", textDocumentSync=dict(openClose=True, change=2, save=dict(includeText=True)),
    hoverProvider=True, completionProvider={})))
assert receive()["method"] == "initialized"
send(id="config", method="workspace/configuration", params={"items": [{"section": "one"}]})
gate("read")
uri = None
version = None
while True:
    request = receive()
    if "method" not in request:
        assert request["id"] == "config" and request["result"] == [None]
        continue
    method = request["method"]
    params = request.get("params")
    record(method)
    if method == "textDocument/didOpen":
        doc = params["textDocument"]
        uri, version, text = doc["uri"], doc["version"], doc["text"]
        if root and (root / "flood").exists():
            for _ in range(100):
                send(method="window/logMessage", params={"type": 3, "message": "a" * 8192})
    elif method == "textDocument/didChange":
        assert uri == params["textDocument"]["uri"]
        changes = params["contentChanges"]
        assert len(changes) == 1 and "range" in changes[0]
        region = changes[0]["range"]
        start = offset(text, region["start"])
        end = offset(text, region["end"])
        assert start <= end
        old = version
        replacement = changes[0]["text"]
        record(f"edit {end - start} to {len(replacement)}")
        text = text[:start] + replacement + text[end:]
        version = params["textDocument"]["version"]
        assert version > old
        position = dict(line=0, character=0)
        def report(v, message):
            send(method="textDocument/publishDiagnostics", params=dict(uri=uri, version=v, diagnostics=[
                dict(message=message, severity=1, range=dict(start=position, end=position))]))
        report(version, "Current diagnostic")
        report(old, "Stale diagnostic")
    elif method == "textDocument/didSave":
        assert params["text"] == text and params["textDocument"]["uri"] == uri
    elif method == "textDocument/hover":
        assert params["textDocument"]["uri"] == uri
        gate("hover")
        info = "Symbol at " + str(params["position"]["character"])
        if root and (root / "pages").exists():
            info = "```jihoop\n" + info + "\n```\n***\n" + ("한글 문서 " * 22) + "첫 문단 끝"
            info += "\n" + "\n".join(f"Line {n}" for n in range(14)) + "\n마지막 문단"
            contents = dict(kind="markdown", value=info)
        else:
            contents = dict(kind="plaintext", value=info)
        send(id=request["id"], result={"contents": contents})
    elif method == "textDocument/completion":
        send(id=request["id"], result={"items": [{"label": "exampleName", "kind": 6}]})
    elif method == "textDocument/didClose":
        assert uri == params["textDocument"]["uri"]
        uri = None
    elif method == "$/cancelRequest":
        pass
    elif method == "shutdown":
        assert uri is None
        send(id=request["id"], result=None)
    elif method == "exit":
        break
    else:
        raise AssertionError(method)
