# Quill

[한국어](README.ko.md) · [Write an extension](docs/extensions.md) · [Keymap](src/commands.jhp)

Quill is a terminal editor written in [jihoop](https://github.com/jihoop-lang/jihoop).
The UI, language server client, outline indexer and extension host each have a
native thread. You can keep typing while a language server starts, edit your
init program and reload its commands without restarting Quill.

## Try it with a task list

Use a UTF-8 terminal on x86-64 or AArch64 Linux, Git, and the
[current jihoop installer](https://jihoop-lang.github.io/jihoop/#install).
Quill needs `@std/thread.jhp` and `@std/terminal.jhp` from jihoop
`03ab3e6` or later. The original v0.8.0 tag predates these modules.

```sh
git clone https://github.com/jihoop-lang/quill.git
cd quill
./dev run --init extensions/outline.jhp notes.org
```

1. When `C-c a  Add` appears, press **Ctrl+c**, release both keys, then press
   **a**. Enter a task title and press Enter.
2. Press **F6** to cycle through TODO, DOING, DONE and an unmarked heading.
   `C-c t` works in any buffer. F6 is bound only in `.org` files.
3. Use `C-c l` to filter the open tasks in the current buffer by title.
   Enter jumps to the selected task. `C-c n` moves to the next heading
   and `C-c d` duplicates the current line.
4. Save with `C-x C-s` and exit with `C-q`. Repeat the quit command to
   discard unsaved changes.

The [outline extension](extensions/outline.jhp) is an example for Org and
Markdown headings. It supports basic task states, with no scheduling,
cross-file agenda or export.

## Build and launch

`./dev` fetches the [tui](https://github.com/jihoop-lang/tui) revision
pinned in `jihoop.lock` and builds `out/quill`. Set `JIHOOP` to an
absolute path to use a specific compiler. The script otherwise tries a
sibling `../jihoop/out/jihoop` and then `jihoop` on PATH. When running
the binary directly, make jihoop available on PATH or set `JIHOOP` for
extension loading and `check-buffer`.

```sh
./dev
out/quill --no-init README.md src/main.jhp
out/quill --lsp lean --lsp-arg --server Hello.lean
out/quill --lsp clangd main.c
```

Pass one `--lsp-arg` per server argument. The working directory is the
workspace root. Quill infers the language from each path. Use
`--language ID` to override the language ID sent to the server.

**Run trusted programs only.** The init program and optional language
server are native processes with your user permissions. They can access
files and the network. Quill sends the active document to the server and
the buffer snapshot to each extension command. With no `--init FILE`,
Quill looks for `$XDG_CONFIG_HOME/quill/init.jhp` or
`~/.config/quill/init.jhp`. Project-local init files require explicit
selection. `--no-init` skips the user init.

## Find your way around

`C-` means Ctrl, `M-` means Alt. Spaces separate keystrokes. If the
terminal intercepts a shortcut, use **F2** and type the command name.
Press **F3** followed by a key sequence to inspect the active binding.

| Action | Keys |
| --- | --- |
| Search commands, describe a key, cancel | `M-x` or `F2`, `F3`, `C-g` or Esc |
| Open, save, save to a new path | `C-x C-f`, `C-x C-s` or `F4`, `C-x C-w` |
| Switch, create, close a buffer | `C-x b`, `C-x n`, `C-x k` |
| Split horizontally, focus other window, keep current window | `C-x 2`, `C-x o`, `C-x 1` |
| Left/right, up/down, line start/end | `C-b` / `C-f`, `C-p` / `C-n`, `C-a` / `C-e` |
| Move by word, buffer start/end | `M-b` / `M-f`, `M-<` / `M->` |
| Set mark, select all, cut to line end | `C-Space`, `C-x h`, `C-k` |
| Cut, copy, yank using Quill's clipboard | `C-w`, `M-w`, `C-y` |
| Undo, redo | `C-z`, `M-_` |
| Search, find next, finish | `C-s`, `C-s`, Enter |
| Go to line, find a declaration or heading | `M-g g`, `M-i` |
| Reload init, run `jihoop check` on saved file | `C-c r`, `C-c C-k` |
| Hover, complete, jump to next diagnostic | `F1`, `M-/`, `F8` |
| Quit | `C-q` or `C-x C-c` |

Use the arrows or `C-n` / `C-p` to move through a menu. `C-u` clears a
prompt. PageUp and PageDown scroll long hover results. `C-g` dismisses them.
`M-x restart-lsp` restarts the configured server even when its input pipe
and request queue are full.

## How work is divided

- The UI owns the buffers, key sequences and terminal. The
  [persistent rope](src/rope.jhp) stores byte and newline counts in an
  AVL tree. Edits share unchanged nodes with undo history and background
  readers. Compaction preserves recent undo roots and defers freeing old
  storage until all readers release their pins.
- The [LSP client](src/lsp.jhp) handles a single stdio server for the
  active file. It coalesces edits and sends a UTF-16 range when the
  server accepts incremental changes. It also supports full sync, push
  diagnostics, hover and basic text completion. Completions requiring
  snippets or additional edits are declined. Versioned diagnostics for
  an older document are ignored. Unversioned diagnostics depend on the
  server's ordering.
- The [analysis worker](src/analysis.jhp) indexes headings and declarations
  and can run `jihoop check --offline` independently of LSP.
- The [extension worker](src/extensions.jhp) starts a persistent
  `jihoop run --offline` process. A reload replaces the old program only
  after the new command map validates. Extensions can register commands,
  hooks and file-specific bindings, ask for input, show filterable menus
  and return edits. See the [SDK guide](docs/extensions.md).

[Bounded queues](src/channel.jhp) hand off immutable messages. Workers
wake the terminal loop with an event descriptor. The UI never waits for
a language server response to accept input. Local file reads and
durable saves still run on the UI thread.

## Files and tests

Quill edits regular UTF-8 files without NUL bytes up to 16 MiB. It
recognizes LF and CRLF, checks for external changes, writes a temporary
file in the same directory, syncs it and renames it into place. Save As
requires a new path. Open symlink targets directly. Use Save As for
multiple hard links or read-only files. Replacement preserves ordinary
mode bits but may change ownership, ACLs or extended attributes. There is
no crash recovery yet.

`./dev test` uses jihoop and Python 3.9+ at `-O0` and `-O3`. Tests replay
random rope edits and run the editor in a PTY with a stalled server,
a delayed extension, split JSON-RPC frames and live reloads. With Lean 4
installed, run `python3 -B tests/lean.py out/quill /path/to/lean` for an
optional check against a real server.

[Apache-2.0](LICENSE)
