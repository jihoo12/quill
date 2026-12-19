# Write a Quill extension

[Quill](../README.md) · [한국어 예제](../README.ko.md#확장-작성하기) · [SDK](../extension.jhp) · [Outline source](../extensions/outline.jhp)

An extension is a long-lived jihoop program. A single init program can
import several modules and dispatch to them by command name. State in
your main loop survives successive commands until you reload.

Save this as `init.jhp` in the Quill checkout and run
`./dev run --init init.jhp notes.md`. Use `C-c h` or **F5**, enter your
name and press Enter. Use `M-x hello` to invoke the same command by name.

```jihoop
import "extension.jhp" as q
import "@std/arena.jhp" { join }

fn main() {
    let e = q.editor()
    q.command(e, "hello", "C-c h", "Ask for a name and insert a greeting")
    q.bind_for(e, "markdown", "F5", "hello")
    q.bind(e, "C-c s", "save-buffer")
    if !q.ready(e) { return }
    while q.next(e) {
        if e.answer == null { q.ask(e, "Name") }
        else if e.answer[0] == 0 { q.done(e) }
        else { q.insert(e, join(e.mem, "Hello, ", e.answer)) }
    }
}
```

If the init file is elsewhere, adjust the import relative to that file.
To load it automatically, use `$XDG_CONFIG_HOME/quill/init.jhp` or
`~/.config/quill/init.jhp`. Fetch dependencies before starting Quill.
The extension worker runs `jihoop run --offline`. An init program runs
with your permissions. Only load code you trust.

## Register commands once

| Call | Behavior |
| --- | --- |
| `q.command(e, name, key, help)` | Adds a command to `M-x`. An empty key leaves it unbound. |
| `q.bind(e, key, name)` | Binds a built-in or extension command globally. |
| `q.bind_for(e, language, key, name)` | Gives a binding priority in buffers with that language, displayed on the mode line. |
| `q.hook(e, event, name)` | Runs an extension command after buffer activation (`after-open`) or a successful save (`after-save`). |
| `q.ready(e)` | Publishes the registration in one operation. |

Use lowercase ASCII letters, digits and hyphens for command names. A name
must be unique and at most 72 bytes. Registration allows 512 entries, keys
up to 96 bytes and help text up to 256 bytes. The most recent binding for
a given key at the same scope wins. Each hook has one handler. It can call
multiple functions. The open hook also runs when the map first loads
and when the user switches buffers.

Use spaces between keystrokes, for example `C-c h` or `C-c s`. Press F3
then the sequence to inspect it. `C-g` and Escape are reserved for
cancellation. A terminal may map several combinations to one byte.

Save the init file and press `C-c r`. The old process remains active
until the new one registers successfully. Compiler errors, unknown command
targets and duplicate commands reject a reload.

## Handle one request at a time

Call `q.next(e)` in a loop. For each request, return exactly one response.
Do not print other data on standard output. The editor and extension use
newline-delimited JSON there. Use standard error for short diagnostics.

| Request field | Meaning |
| --- | --- |
| `e.command` | Registered command name |
| `e.path` and `e.language` | File path, empty for scratch, and the buffer's language ID |
| `e.text` and `e.size` | NUL-terminated snapshot and its byte length |
| `e.point` and `e.mark` | Zero-based byte offsets. An inactive mark is −1. |
| `e.answer` and `e.choice` | Null and −1 initially. An answer contains typed text or the chosen label and the associated choice ID. |
| `e.mem` | Request arena, reset by the next call to `q.next` |

Copy any text you keep between requests to a separate arena. Use
`q.line_start(e)` and `q.line_end(e)` for the current line without its
terminator. `q.newline(e)` gives the document's preferred line ending.

| Response | Effect |
| --- | --- |
| `q.replace(e, start, end, text)` | Replace the half-open byte range in one undo step. |
| `q.insert(e, text)` | Insert at point. |
| `q.move(e, point)` | Move to a valid byte offset. |
| `q.execute(e, name)` | Invoke a built-in command. |
| `q.message(e, text)` or `q.done(e)` | Display a short message or finish quietly. |
| `q.ask(e, title)` | Read a line and invoke this command again with `e.answer`. |
| `q.choose(e, title)` | Show a filterable menu built with `q.option(e, id, label, detail)`. |

For a menu, add up to 1,024 options before calling `q.choose`. The
selected ID is returned in `e.choice`. The [task list](../extensions/outline.jhp)
uses a heading's byte offset as its ID. A cancelled prompt produces no
reply. Return to the dispatch loop after asking so that other commands
can still run.

Quill rejects edits that split UTF-8 code points or CRLF pairs. A late
reply cannot edit another buffer or revision. Changes in cursor, mark,
registration or cancellation can also invalidate it. Keep actions short.
The host allows ten seconds for registration and five seconds per request.
A stopped extension can be started again with `C-c r`.
