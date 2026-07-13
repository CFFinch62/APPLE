"""APL LanguageProvider: syntax highlighting and script execution for Apple IDE.

Runs via Dyalog APL's `dyalogscript`, its documented non-interactive script
runner (verified working: `dyalogscript file.apl` executes the script and
exits). The run command is still exposed as an editable "Command:" toolbar
field rather than hardcoded, so switching to GNU APL or another interpreter
later is a text-field edit, not a code change.

Dyalog's session output uses bare `\\r` (carriage return) line endings
rather than `\\n` — a holdover from APL's terminal-session heritage. Output
forwarding normalizes both to `\\n` before writing to the console, since
QPlainTextEdit doesn't do terminal-style carriage-return overwriting.
"""

from __future__ import annotations

import re
import shlex
import tempfile
from pathlib import Path
from typing import List, Optional

from PyQt6.QtCore import QProcess, QSettings
from PyQt6.QtGui import QTextDocument
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QWidget

from app.language import LanguageProvider
from app.syntax import HighlightRule, RuleBasedHighlighter
from app.themes import SyntaxColors

DEFAULT_COMMAND_TEMPLATE = "dyalogscript {file}"

# Broad class of common APL primitive glyphs, treated as "operator" for
# highlighting. Necessarily best-effort: APL's symbol-dense syntax doesn't
# map cleanly onto keyword-based highlighting the way most languages do.
APL_PRIMITIVES = (
    "←→∆⍟⍳⍴⌽⊖⍉⊂⊃⌷⍋⍒⍎⍕⊤⊥∨∧⍱⍲↑↓⍪⍀⌿∘⍨¨⍣⍤⍥⌸⌺⌶⍠⍡⍢⍬⍮⋄∊∈⊆⌹○*÷+\\-×<≤=≥>≠~?/\\⊣⊢≡≢∇"
)


def _apl_rules() -> List[HighlightRule]:
    return [
        HighlightRule(re.compile(r"⍝.*"), "comment"),
        HighlightRule(re.compile(r"'(?:''|[^'])*'"), "string"),
        HighlightRule(re.compile(r"¯?\d+\.?\d*(?:[eE]¯?\d+)?"), "number"),
        HighlightRule(re.compile(r"⎕[A-Za-z]*"), "builtin"),
        HighlightRule(re.compile("[" + re.escape(APL_PRIMITIVES) + "]"), "operator"),
    ]


class AplHighlighter(RuleBasedHighlighter):
    def __init__(self, document: QTextDocument, syntax_colors: SyntaxColors):
        super().__init__(document, syntax_colors, _apl_rules())


class AplLanguageProvider(LanguageProvider):
    """Runs APL scripts with a user-editable interpreter command."""

    def __init__(self):
        self._settings = QSettings("AppleIDE", "Apple IDE")
        self._command_template = self._settings.value("apl/command", DEFAULT_COMMAND_TEMPLATE)
        self._process: Optional[QProcess] = None
        self._temp_path: Optional[Path] = None

    @property
    def name(self) -> str:
        return "APL"

    @property
    def file_extensions(self) -> List[str]:
        return [".apl"]

    def create_highlighter(self, document: QTextDocument, syntax_colors: SyntaxColors) -> AplHighlighter:
        return AplHighlighter(document, syntax_colors)

    def create_toolbar_widget(self, parent: QWidget) -> QWidget:
        container = QWidget(parent)
        layout = QHBoxLayout(container)
        layout.setContentsMargins(8, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(QLabel("Command:"))

        field = QLineEdit(container)
        field.setText(self._command_template)
        field.setMinimumWidth(220)
        field.setToolTip("Run command template. {file} is replaced with the script's temp path.")
        field.editingFinished.connect(lambda: self._set_command(field.text()))
        layout.addWidget(field)
        return container

    def _set_command(self, text: str) -> None:
        text = text.strip() or DEFAULT_COMMAND_TEMPLATE
        self._command_template = text
        self._settings.setValue("apl/command", text)

    def run(self, source: str, terminal) -> None:
        self._stop_process()

        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".apl", delete=False, encoding="utf-8")
        tmp.write(source)
        tmp.close()
        self._temp_path = Path(tmp.name)

        try:
            tokens = shlex.split(self._command_template)
        except ValueError as exc:
            terminal.write(f"[error] Invalid command template: {exc}")
            return
        if not tokens:
            terminal.write("[error] Command field is empty")
            return

        args = [str(self._temp_path) if tok == "{file}" else tok for tok in tokens[1:]]

        process = QProcess()
        process.setProgram(tokens[0])
        process.setArguments(args)
        process.readyReadStandardOutput.connect(lambda: self._forward_output(process, terminal))
        process.readyReadStandardError.connect(lambda: self._forward_error(process, terminal))
        process.finished.connect(lambda code, _status: self._on_finished(code, terminal))
        process.errorOccurred.connect(lambda _err: self._on_process_error(process, terminal))
        self._process = process
        process.start()

    def _on_process_error(self, process: QProcess, terminal) -> None:
        if process.error() == QProcess.ProcessError.FailedToStart:
            terminal.write(
                f"[error] Could not start '{process.program()}' — install an APL "
                "interpreter and/or fix the Command field above."
            )
        else:
            terminal.write(f"[error] {process.errorString()}")

    def handle_input(self, text: str, terminal) -> None:
        if self._process is not None and self._process.state() == QProcess.ProcessState.Running:
            self._process.write((text + "\n").encode("utf-8"))
        else:
            terminal.write("[No running process to receive input]")

    def _forward_output(self, process: QProcess, terminal) -> None:
        data = bytes(process.readAllStandardOutput().data())
        if data:
            terminal.write(self._normalize_newlines(data))

    def _forward_error(self, process: QProcess, terminal) -> None:
        data = bytes(process.readAllStandardError().data())
        if data:
            terminal.write(self._normalize_newlines(data))

    def _normalize_newlines(self, data: bytes) -> str:
        text = data.decode("utf-8", errors="replace")
        return text.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")

    def _on_finished(self, exit_code: int, terminal) -> None:
        terminal.write(f"\n[Process exited with code {exit_code}]")
        self._cleanup_temp_file()
        self._process = None

    def _stop_process(self) -> None:
        if self._process is not None:
            self._process.kill()
            self._process.waitForFinished(1000)
            self._process = None
        self._cleanup_temp_file()

    def _cleanup_temp_file(self) -> None:
        if self._temp_path is not None and self._temp_path.exists():
            self._temp_path.unlink(missing_ok=True)
        self._temp_path = None
