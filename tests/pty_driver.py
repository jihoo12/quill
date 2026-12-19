"""A PTY driver for Quill's absolute-positioned VT output."""

import codecs
import fcntl
import os
from pathlib import Path
import pty
import re
import select
import signal
import struct
import subprocess
import termios
import time
import unicodedata


class Editor:
    def __init__(self, program, *args, rows=22, cols=90, cwd=None, env=None):
        self.master, self.slave = pty.openpty()
        self.raw = bytearray()
        self.decoder = codecs.getincrementaldecoder("utf8")()
        self.pending = ""
        self.x = self.y = 0
        self.resize(rows, cols)
        self.original = termios.tcgetattr(self.slave)
        self.process = subprocess.Popen([*program, *map(str, args)], stdin=self.slave,
                                        stdout=self.slave, stderr=self.slave, cwd=cwd, env=env)
        self.pid = self.process.pid

    def resize(self, rows, cols):
        self.grid = [[" "] * cols for _ in range(rows)]
        self.rows, self.cols = rows, cols
        size = struct.pack("HHHH", rows, cols, 0, 0)
        fcntl.ioctl(self.slave, termios.TIOCSWINSZ, size)
        if hasattr(self, "process"):
            self.process.send_signal(signal.SIGWINCH)

    @property
    def screen(self):
        return "\n".join("".join(row).rstrip() for row in self.grid)

    def collect(self, timeout):
        if not select.select([self.master], [], [], timeout)[0]:
            return
        chunk = os.read(self.master, 65536)
        self.raw.extend(chunk)
        data = self.pending + self.decoder.decode(chunk)
        i = 0
        while i < len(data):
            if data[i] == "\x1b":
                esc = re.compile(r"\x1b\[([\d;?]*)([A-Za-z~])").match(data, i)
                if not esc:
                    assert len(data) - i < 80, repr(data[i:i+120])
                    break
                code, final = esc.groups()
                if final == "H":
                    y, x = map(int, code.split(";"))
                    self.y, self.x = y - 1, x - 1
                i = esc.end()
            else:
                ch = data[i]
                i += 1
                if unicodedata.combining(ch):
                    if 0 < self.x <= self.cols and self.y < self.rows:
                        self.grid[self.y][self.x - 1] += ch
                    continue
                width = 2 if unicodedata.east_asian_width(ch) in "WF" else 1
                if self.x < self.cols and self.y < self.rows:
                    self.grid[self.y][self.x] = ch
                    if width == 2 and self.x + 1 < self.cols:
                        self.grid[self.y][self.x + 1] = ""
                self.x += width
        self.pending = data[i:]

    def wait(self, predicate, label, timeout=4):
        until = time.monotonic() + timeout
        while not predicate():
            remaining = until - time.monotonic()
            if remaining <= 0 or (self.process.poll() is not None and
                                  not select.select([self.master], [], [], 0)[0]):
                raise AssertionError((label, self.process.poll(), self.screen, self.raw[-180:]))
            self.collect(min(.02, remaining))

    def expect(self, text, timeout=4):
        self.wait(lambda: text in self.screen, text, timeout)

    def send(self, data):
        if isinstance(data, str):
            data = data.encode()
        while data:
            written = os.write(self.master, data)
            data = data[written:]

    def command(self, name):
        self.send("\x1bx" + name + "\r")

    def saved(self, path, expected, timeout=3):
        self.send(b"\x18\x13")
        self.wait(lambda: path.exists() and path.read_bytes() == expected, "save " + path.name, timeout)

    def quit(self):
        self.send(b"\x11")
        self.wait(lambda: b"\x1b[?1049l" in self.raw, "restore screen")
        assert self.process.wait(3) == 0
        assert self.original == termios.tcgetattr(self.slave)

    def __enter__(self):
        self.expect("QUILL")
        assert not termios.tcgetattr(self.slave)[3] & termios.ICANON
        return self

    def __exit__(self, typ, value, trace):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(2)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        os.close(self.master)
        os.close(self.slave)
