"""Optional smoke test with a local Lean 4 installation."""

import os
from pathlib import Path
import sys
import tempfile

from pty_driver import Editor


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: python3 -B tests/lean.py out/quill /path/to/lean")
    program = Path(sys.argv[1]).absolute()
    lean = Path(sys.argv[2]).absolute()
    env = dict(os.environ, PATH=str(lean.parent) + ":" + os.environ["PATH"])
    with tempfile.TemporaryDirectory(dir="out") as folder:
        root = Path(folder).resolve()
        path = root / "Hello.lean"
        path.write_text("#check Nat.succ\n#check notARealIdentifier\n")
        with Editor([program], "--no-init", "--lsp", lean, "--lsp-arg", "--server",
                    path, cwd=root, env=env) as editor:
            editor.expect("LSP ready", 12)
            editor.expect("issue", 25)
            editor.send(b"\x1b<\x1bf\x1bf\x1bOP")
            editor.expect("Hover", 10)
            editor.expect("Nat.succ (n : Nat)", 10)
            editor.send(b"\x07\x05\x1bb\x0bpred\x1bb\x1bOP")
            editor.wait(lambda: any("Nat.pred" in line and "│" in line
                                    for line in editor.screen.splitlines()), "Nat.pred hover", 10)
            editor.saved(path, b"#check Nat.pred\n#check notARealIdentifier\n")
            editor.send(b"\x07\x1b>\x1b[19~")
            editor.expect("issue", 10)
            editor.quit()
    print("Lean 4 stdio server, diagnostics, Nat.succ and edited Nat.pred hovers passed")


if __name__ == "__main__":
    main()
