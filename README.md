# Apple IDE

![Apple IDE banner](apple_banner.svg)

A lightweight PyQt6 IDE for APL, built on the Base IDE skeleton.

## Features
- Top menu bar (File, Edit, View, Theme)
- Toolbar, including an editable **Command:** field for the run invocation
- Left file browser with navigation controls and bookmarks
- Tabbed editor area with line numbers, current-line highlight, and best-effort APL syntax highlighting
- Find/Replace dialog (Ctrl+F)
- Console/terminal panel running the configured command, with an input line
  wired to the running process's stdin
- Status bar with cursor position
- Generic open/save workflow with error dialogs on failure
- Window size, splitter layout, theme, and the run command persisted across restarts

## Requirements
**Dyalog APL** (the free non-commercial edition works fine), providing
`dyalogscript` on `PATH` — this is Dyalog's documented non-interactive
script runner and is the default Command. Verified end-to-end: script
execution, multi-line output, and interactive input via `⍞` (quad-quote)
all work correctly.

No apt package exists for this on Ubuntu; install from dyalog.com
(registration required). GNU APL is not currently supported by the default
command but can be used by editing the **Command:** field in the toolbar —
`{file}` is replaced with the script's temp file path; everything else in
the field is passed through as-is, and the change is saved automatically
with no code edits needed.

Dyalog's session output uses bare `\r` (carriage return) line endings
rather than `\n` — a holdover from APL's terminal-session heritage. The
provider normalizes this before writing to the console.

## Run
```bash
cd "/home/chuck/Dropbox/Programming/Languages_and_Code/Programming_Projects/Programming_Tools/IDES/IDE_Suite 2/APPLE"
./run.sh
```
`run.sh` creates `venv/` and installs requirements automatically (via
`setup.sh`) on first run, then launches the app. Run `./setup.sh` directly
if you just want to (re)provision the environment without launching.

## Build a standalone binary
```bash
source venv/bin/activate
python build.py
```
Produces a self-contained app in `dist/APPLE/` via PyInstaller (see
`build.py` and the generated `APPLE.spec`). This only bundles the IDE
itself — the end user still needs Dyalog APL (or another interpreter)
installed and on `PATH`.

## APL support
`app/apl_language.py`'s `AplLanguageProvider`:
- `create_highlighter` — `AplHighlighter` (plain `RuleBasedHighlighter`,
  since APL's `⍝` comment is single-line only): `⍝` comments, `'...'`
  strings, numbers (including the high-minus `¯` prefix for negatives),
  system variables/functions (`⎕IO`, `⎕PP`, etc.) as builtins, and a broad
  character-class rule over common APL primitive glyphs as "operator".
  This is necessarily best-effort — APL's symbol-dense syntax doesn't map
  cleanly onto keyword-based highlighting.
- `create_toolbar_widget` — the editable "Command:" field described above.
- `run` — `shlex.split()`s the command template, substitutes the literal
  `{file}` token with the temp script path as a single argument (avoiding
  shell-quoting issues), and spawns it via `QProcess`. A `FailedToStart`
  error produces a clear message pointing at installing an interpreter
  and/or fixing the Command field, rather than a silent failure.

## Documentation pane
A tabbed reference-document reader sits at the far right of the window,
always full height, independently resizable, toggled from **View → Toggle
Documentation**. Stage plain text, Markdown, or HTML files in `docs/` —
double-clicking one in the file browser opens it here instead of as an
editor tab.

## Themes
Themes are JSON files in `themes/`, picked from the Theme menu or Edit →
Preferences → Theme. Drop your own `<name>.json` into
`~/.config/apple_ide/themes/` to add a custom one — any color field you
don't specify falls back to the Dark theme's value.

## Other extension points
- Expand the file browser with project management features such as new folders, rename, and delete.
- Add a preferences dialog for editor font size, tab width, etc.

## License
MIT — see [LICENSE](LICENSE).
