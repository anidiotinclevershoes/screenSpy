"""Where recognized text ends up.

Tkinter is used because it ships with CPython on Windows and needs no extra
dependency; the clipboard must be flushed before the interpreter exits or
Windows drops the contents.
"""

from __future__ import annotations

from typing import Protocol

from screenspy.errors import ClipboardError


class ClipboardSink(Protocol):
    def copy_text(self, text: str) -> None: ...


class MemoryClipboard:
    """Records what would have been copied; used by tests and headless runs."""

    def __init__(self) -> None:
        self.text: str | None = None

    def copy_text(self, text: str) -> None:
        self.text = text


class TkClipboard:
    """The real clipboard, via Tk.

    Pass an existing ``tk.Tk`` root when the UI is already running; otherwise a
    hidden root is created and destroyed per copy.
    """

    def __init__(self, root=None) -> None:
        self._root = root

    def copy_text(self, text: str) -> None:
        try:
            import tkinter as tk
        except ImportError as error:  # pragma: no cover - depends on the Python build
            raise ClipboardError("tkinter is unavailable; cannot access the clipboard") from error

        root = self._root
        owns_root = root is None
        if owns_root:
            root = tk.Tk()
            root.withdraw()
        try:
            root.clipboard_clear()
            root.clipboard_append(text)
            root.update()
        except Exception as error:  # pragma: no cover - Tk failure modes are platform specific
            raise ClipboardError(f"could not write to the clipboard: {error}") from error
        finally:
            if owns_root:
                root.destroy()
