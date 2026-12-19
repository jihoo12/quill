"""Exercise editing, live extension replacement and blocked language servers."""

import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time

from pty_driver import Editor

PROGRAM = [str(Path(s).absolute()) for s in sys.argv[1:]]
BASE = Path.cwd()
SERVER = BASE / "tests/server.py"


def files(tmp):
    one = tmp / "file one.jhp"
    two = tmp / "notes.org"
    one.write_bytes("fn main() {}\r\n한é🐇\r\n".encode())
    one.chmod(0o750)
    two.write_text("* TODO Editor\n** Threads\n")
    with Editor(PROGRAM, "--no-init", one, two) as e:
        e.expect("fn main()")
        e.send(b"\x0e\x06\x06\x7f")  # C-n, C-f, C-f, backspace deletes e + accent
        e.send("글")
        e.saved(one, "fn main() {}\r\n한글🐇\r\n".encode())
        assert stat.S_IMODE(one.stat().st_mode) == 0o750
        e.send(b"\x1a")
        e.saved(one, "fn main() {}\r\n한🐇\r\n".encode())
        e.command("redo")
        e.saved(one, "fn main() {}\r\n한글🐇\r\n".encode())
        e.send(b"\x18" + b"2")
        e.expect("Threads")
        e.send(b"\x18o")
        e.send(b"\x1bi")
        e.expect("Outline")
        e.send("Threads\r")
        e.expect("2:1")
        e.send(b"\x05!\x18" + b"1")
        e.saved(two, b"* TODO Editor\n** Threads!\n")
        e.send(b"\x13TODO\r\x00\x06\x06\x06\x06\x17")
        e.saved(two, b"*  Editor\n** Threads!\n")
        e.send(b"\x19")
        e.saved(two, b"* TODO Editor\n** Threads!\n")
        e.send(b"\x18bfile one\r")
        e.expect("fn main()")
        e.resize(12, 58)
        e.expect("QUILL")
        e.send(b"\x1b[200~foo\x11\x1b[2J\r")
        e.send("한글")
        e.send(b"\x1b[201~")
        e.saved(one, "fn main() {}\r\n한글foo\x11\x1b[2J\r\n한글🐇\r\n".encode())
        assert e.raw.count(b"\x1b[2J") == 1, "text escaped into VT controls"
        one.write_text("external edit")
        e.send(b"x\x18\x13")
        e.expect("changed on disk")
        assert one.read_text() == "external edit"
        e.send(b"\x11")
        e.expect("Unsaved")
        e.quit()
    assert not list(tmp.glob(".quill-*"))
    print("UTF-8, undo, selection, CRLF, split windows, paste, resize, save conflicts and quit passed")


def live(tmp):
    path = tmp / "outline.org"
    path.write_text("* Work\n")
    source = (BASE / "extensions/outline.jhp").read_text()
    source = source.replace("../extension.jhp", str(BASE / "extension.jhp"))
    init = tmp / "init.jhp"
    init.write_text(source)
    other = tmp / "code.jhp"
    with Editor(PROGRAM, "--init", init, path, other) as e:
        e.expect("Task")
        e.send(b"\x1bOR\x03t")
        e.expect("C-c t   cycle-task")
        e.send(b"\x1b[17~")
        e.expect("* TODO Work")
        e.saved(path, b"* TODO Work\n")
        init.write_text("fn main() { broken_function() }")
        e.send(b"\x03r")
        e.expect("load failed")
        e.send(b"\x03t")
        e.expect("* DOING Work")
        e.saved(path, b"* DOING Work\n")
        init.write_text(source.replace("C-c t", "C-c u").replace("DONE ", "FINISHED "))
        e.command("reload-extensions")
        e.expect("C-c u")
        e.send(b"\x03u")
        e.expect("* FINISHED Work")
        e.saved(path, b"* FINISHED Work\n")
        e.send(b"\x1bxduplicate")
        e.expect("duplicate-line")
        e.send(b"\r")
        e.wait(lambda: e.screen.count("FINISHED Work") == 2, "duplicate via palette")
        e.send(b"\x1a")
        e.send(b"\x18\x1b[C")
        e.expect("jihoop")
        e.expect("C-c u")
        e.send(b"\x1b[17~")
        e.expect("Unbound key  F6")
        e.send(b"\x18\x17")
        e.expect("Save as")
        e.send(str(tmp / "saved.org") + "\r")
        e.expect("Saved  saved.org")
        e.send(b"\x1bOR\x1b[17~")
        e.expect("F6   cycle-task")
        e.quit()
    print("Live init, hooks, rollback, command palette, describe-key and local bindings passed")


def outline(tmp):
    path = tmp / "일정.org"
    text = "** TODO first\r\n** DONE second\r\n** DOING 한글\r\n"
    path.write_bytes(text.encode())
    with Editor(PROGRAM, "--init", BASE / "extensions/outline.jhp", path) as e:
        e.expect("C-c a")
        e.send(b"\x03a")
        e.expect("New task")
        e.send("발표 준비\r")
        e.expect("** TODO 발표 준비")
        written = text.replace("first", "first\r\n** TODO 발표 준비")
        e.saved(path, written.encode())
        e.send(b"\x03l")
        e.expect("Open tasks")
        e.expect("Enter to jump")
        e.send("한글\r")
        e.expect("4:1")
        e.send(b"\x03t")
        e.expect("** DONE 한글")
        e.saved(path, written.replace("DOING", "DONE").encode())
        e.send(b"\x03a")
        e.expect("New task")
        e.send("취소\x07")
        e.quit()
    print("Extension text input, filtered task menu, Korean titles, CRLF and cancellation passed")


def cancellation(tmp):
    path = tmp / "cancel.org"
    path.write_text("unchanged")
    gate = Path(str(path) + ".gate")
    mark = Path(str(path) + ".waiting")
    gate.touch()
    with Editor(PROGRAM, "--init", BASE / "tests/pause.jhp", path) as e:
        e.expect("Test extension ready")
        e.send(b"\x03p")
        e.wait(mark.exists, "command waiting")
        e.send(b"\x07\x1bOR")
        e.expect("Describe key")
        e.send(b"\x07")
        e.command("hello")
        gate.unlink()
        e.expect("Test extension ready")
        assert "LATE" not in e.screen
        e.quit()
    print("C-g cancelled a pending extension edit without moving point")


def examples(tmp):
    for doc, name, greeting in (("README.ko.md", "지후", "안녕하세요, 지후"),
                                ("docs/extensions.md", "Quill", "Hello, Quill")):
        config = tmp / "config" / "quill"
        config.mkdir(parents=True, exist_ok=True)
        code = (BASE / doc).read_text().split("```jihoop\n")[1].split("```")[0]
        init = config / "init.jhp"
        init.write_text(code.replace('"extension.jhp"', f'"{BASE}/extension.jhp"'))
        env = dict(os.environ, XDG_CONFIG_HOME=str(config.parent))
        path = tmp / (name + ".md")
        with Editor(PROGRAM, path, env=env) as e:
            e.expect("Extensions loaded")
            e.send(b"\x1b[15~")
            e.expect("Name")
            e.send(name + "\r")
            e.expect(greeting)
            e.saved(path, greeting.encode())
            e.quit()
    with Editor(PROGRAM, "--no-init", path, env=env) as e:
        e.send(b"\x03r")
        e.expect("Set --init")
        e.quit()
    print("SDK guide and Korean README examples, XDG init and --no-init passed")


def guards(tmp):
    data = tmp / "bytes"
    link = tmp / "alias"
    link.symlink_to(data)
    for path, payload, error in ((link, b"original", "link target"), (data, b"a\0b", "UTF-8"),
                                 (data, b"\xc0\x80", "UTF-8"), (tmp, b"original", "regular file")):
        data.write_bytes(payload)
        p = subprocess.run([*PROGRAM, "--no-init", path], capture_output=True, timeout=3)
        assert p.returncode == 2 and error in p.stderr.decode(), p
        assert data.read_bytes() == payload

    os.link(data, tmp / "hard-link")
    with Editor(PROGRAM, "--no-init", data) as e:
        e.send(b"x\x18\x13")
        e.expect("Multiple hard links")
        e.send(b"\x18\x17" + str(link).encode() + b"\r")
        e.expect("link target")
        e.send(b"\x1a")
        e.quit()
    assert data.read_bytes() == b"original" and link.is_symlink()
    print("Invalid UTF-8, NUL, symlink, hard link and non-file guards passed")


def server(tmp):
    path = tmp / "project 한글.jhp"
    path.write_text("a한🐇")
    log = tmp / "events"
    init = tmp / "init"
    hover = tmp / "hover"
    for gate in (init, hover, tmp / "flood"):
        gate.touch()

    def recorded(message):
        return log.exists() and message in log.read_text().splitlines()

    with Editor(PROGRAM, "--no-init", "--lsp", sys.executable, "--lsp-arg", SERVER,
                "--lsp-arg", tmp, path) as e:
        e.wait(lambda: recorded("blocked init"), "server waiting in initialize")
        threads = len(list(Path(f"/proc/{e.pid}/task").iterdir()))
        assert threads >= 4, threads
        start = time.monotonic()
        e.send(b"\x05x")
        e.expect("a한🐇x", 1)
        e.saved(path, "a한🐇x".encode(), 1)
        init_ms = (time.monotonic() - start) * 1000
        assert init.exists() and not recorded("textDocument/didOpen")
        init.unlink()
        e.expect("LSP ready")
        e.wait(lambda: recorded("textDocument/didSave"), "document saved")
        e.send(b"\x1bOP")
        e.wait(lambda: recorded("blocked hover"), "server waiting in hover")
        start = time.monotonic()
        e.send("y")
        e.expect("a한🐇xy", 1)
        e.saved(path, "a한🐇xy".encode(), 1)
        hover_ms = (time.monotonic() - start) * 1000
        assert hover.exists()
        hover.unlink()
        e.expect("1 issue")
        assert recorded("edit 0 to 1")
        e.send(b"\x1b[19~")
        e.expect("Current diagnostic")
        assert "Stale diagnostic" not in e.screen and "Symbol at 5" not in e.screen
        (tmp / "pages").touch()
        e.send(b"\x05\x1bOP")
        e.expect("Symbol at 6")
        def prose():
            return "".join(line.split("│")[1].replace(" ", "")
                           for line in e.screen.splitlines() if "│" in line)
        e.wait(lambda: "한글문서" * 22 + "첫문단끝" in prose(), "all wrapped Korean words")
        assert "```" not in e.screen and "마지막 문단" not in e.screen
        e.send(b"\x1b[6~")
        e.expect("마지막 문단")
        e.send(b"\x1b[5~")
        e.expect("Symbol at 6")
        e.send(b"\x1b/")
        e.expect("exampleName")
        e.send(b"\r")
        e.saved(path, b"exampleName")
        e.quit()
    assert recorded("shutdown") and recorded("exit"), log.read_text()
    print(f"{threads} threads. Keystroke, screen feedback and save while blocked in initialize "
          f"{init_ms:.1f} ms, hover {hover_ms:.1f} ms. Diagnostics, completion and shutdown passed")


def restart(tmp):
    root = tmp / "restart"
    root.mkdir()
    path = root / "long.jhp"
    original = b"x" * (1024 * 1024 + 1)
    path.write_bytes(original)
    log = root / "events"
    gate = root / "read"
    gate.touch()

    def occurrences(event):
        return log.read_text().splitlines().count(event) if log.exists() else 0

    with Editor(PROGRAM, "--no-init", "--lsp", sys.executable, "--lsp-arg", SERVER,
                "--lsp-arg", root, path) as e:
        e.wait(lambda: occurrences("blocked read") == 1, "first server blocked")
        e.send(b"\x05Y")
        e.expect("1:1048579")
        e.send(b"\x1bOP" * 40)
        e.expect("Language queue is busy")
        e.command("restart-lsp")
        e.wait(lambda: occurrences("blocked read") == 2, "restart past full queue and pipe", 3)
        gate.unlink()
        e.wait(lambda: occurrences("textDocument/didOpen") == 1, "reopened after restart")
        e.send(b"\x1bOP")
        e.expect("Symbol at 1048578")
        assert occurrences("textDocument/hover") == 1
        e.saved(path, original + b"Y")
        e.wait(lambda: occurrences("textDocument/didSave") == 1, "latest document saved")
        e.quit()
    print("Restart bypassed a full queue and pipe, resynced the long line and dropped old hover requests")


def pressure(tmp):
    path = tmp / "pressure.jhp"
    original = b"fn hello() {}\n" * 80000
    path.write_bytes(original)
    gate = Path(str(path) + ".gate")
    waiting = Path(str(path) + ".waiting")
    gate.touch()
    (tmp / "read").touch()
    with Editor(PROGRAM, "--init", BASE / "tests/pause.jhp", "--lsp", sys.executable,
                "--lsp-arg", SERVER, "--lsp-arg", tmp, path) as e:
        e.expect("Test extension ready")
        e.wait(lambda: "blocked read" in (tmp / "events").read_text(), "full server input pipe")
        e.send(b"\x03p")
        e.wait(waiting.exists, "extension waiting")
        start = time.monotonic()
        keys = b"x" * 999 + b"\r"
        for i in range(10):
            e.send(keys)
            e.expect(f"{i + 2}:1", 2)
        expected = (b"x" * 999 + b"\n") * 10 + original
        e.saved(path, expected)
        duration = time.monotonic() - start
        assert gate.exists() and (tmp / "read").exists()
        gate.unlink()
        e.expect("Ignored late extension result")
        assert "LATE" not in e.screen
        e.send(b"\x18k")
        e.expect("*scratch*")
        start = time.monotonic()
        e.quit()
        assert time.monotonic() - start < 2
    assert path.read_bytes() == expected
    print(f"10,000 keys and a 1 MiB save in {duration:.3f} s while both peers blocked. "
          "Compaction, stale edits, full pipes and bounded exit passed")


def check_buffer(tmp):
    file = tmp / "demo.jhp"
    file.write_text("fn main() { typo }\n")
    with Editor(PROGRAM, "--no-init", file) as e:
        e.send(b"\x03\x0b")
        e.expect("unknown name typo")
        e.send(b"\x1b[19~")
        e.wait(lambda: e.screen.split("\n")[-2].endswith("1:13"), "jump to error")
        e.send(b"\x18hfn main() {}\r")
        e.saved(file, b"fn main() {}\n")
        e.send(b"\x03\x0b")
        e.expect("jihoop check passed")
        e.quit()
    print("Background jihoop check and diagnostic navigation passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir="out") as folder:
        root = Path(folder).absolute()
        files(root)
        guards(root)
        live(root)
        outline(root)
        cancellation(root)
        examples(root)
        server(root)
        restart(root)
        pressure(root)
        check_buffer(root)
