"""Application bootstrap: logging, root window and main loop."""

import logging
import os
import sys
import tkinter as tk

from . import __version__
from .config import config
from .logging_config import setup_logging

logger = logging.getLogger(__name__)


def default_log_file() -> str:
    """Log next to the settings file, in the platform config directory."""
    from .settings_store import get_settings_path

    return os.path.join(os.path.dirname(get_settings_path()), "app.log")


def create_root() -> tk.Tk:
    """Create the root window, using drag & drop support when available."""
    try:
        from tkinterdnd2 import TkinterDnD

        return TkinterDnD.Tk()
    except Exception:
        return tk.Tk()


def main() -> None:
    """Application entry point."""
    log_file = None
    try:
        log_file = default_log_file()
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
    except OSError:
        log_file = None
    setup_logging(logging.INFO, log_file)

    logger.info(
        "Starting %s %s (Python %s, Tk %s, log %s)",
        config.name,
        __version__,
        sys.version.split()[0],
        tk.TkVersion,
        log_file or "disabled",
    )

    from .ui import ManipulatorApp

    root = create_root()
    ManipulatorApp(root)
    root.mainloop()
