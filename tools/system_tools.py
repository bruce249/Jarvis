"""
Jarvis — System Tools
OS-level actions: open apps, files, list directories, click UI elements.
"""
import logging
import os
import subprocess
import shutil
from pathlib import Path

import pyautogui
import psutil

from state_manager import StateManager

logger = logging.getLogger("jarvis.tools")
state = StateManager()

# Disable pyautogui fail-safe in automated context (move mouse to corner to abort)
pyautogui.FAILSAFE = True


def open_app(name: str) -> str:
    """
    Launch an application by name.
    Tries common Windows locations and PATH lookup.
    """
    logger.info("open_app: %s", name)
    name_lower = name.lower().strip()

    # Common app aliases → executable names
    aliases = {
        "notepad": "notepad.exe",
        "calculator": "calc.exe",
        "calc": "calc.exe",
        "file manager": "explorer.exe",
        "explorer": "explorer.exe",
        "file explorer": "explorer.exe",
        "chrome": "chrome.exe",
        "google chrome": "chrome.exe",
        "firefox": "firefox.exe",
        "edge": "msedge.exe",
        "microsoft edge": "msedge.exe",
        "cmd": "cmd.exe",
        "command prompt": "cmd.exe",
        "terminal": "wt.exe",
        "windows terminal": "wt.exe",
        "powershell": "powershell.exe",
        "task manager": "taskmgr.exe",
        "paint": "mspaint.exe",
        "word": "winword.exe",
        "excel": "excel.exe",
        "powerpoint": "powerpnt.exe",
        "code": "code",
        "vscode": "code",
        "visual studio code": "code",
    }

    exe = aliases.get(name_lower, name_lower)

    try:
        # Try to find on PATH first
        full_path = shutil.which(exe)
        if full_path:
            subprocess.Popen([full_path], shell=False)
        else:
            # Fallback: let Windows resolve it
            subprocess.Popen(exe, shell=True)

        state.update(active_application=name)
        state.add_command(f"open_app({name})")
        return f"✅ Opened {name}"

    except Exception as e:
        logger.error("Failed to open %s: %s", name, e)
        return f"⚠️ Could not open {name}: {e}"


def open_file(path: str) -> str:
    """Open a file with its default application (Windows os.startfile)."""
    logger.info("open_file: %s", path)
    p = Path(path)
    if not p.exists():
        return f"⚠️ File not found: {path}"
    try:
        os.startfile(str(p))
        state.add_command(f"open_file({path})")
        return f"✅ Opened {p.name}"
    except Exception as e:
        return f"⚠️ Could not open {path}: {e}"


def list_directory(path: str | None = None) -> str:
    """
    List contents of a directory. Returns a formatted string.
    Updates state so contextual commands like 'open the second file' work.
    """
    path = path or state.current_directory
    logger.info("list_directory: %s", path)
    p = Path(path)
    if not p.is_dir():
        return f"⚠️ Not a directory: {path}"

    items = sorted(p.iterdir(), key=lambda x: (x.is_file(), x.name.lower()))
    lines = []
    ui_elements = []

    for i, item in enumerate(items, 1):
        icon = "📁" if item.is_dir() else "📄"
        lines.append(f"  {i}. {icon} {item.name}")
        ui_elements.append({"index": i, "name": item.name, "path": str(item), "is_dir": item.is_dir()})

    state.update(current_directory=str(p), visible_ui_elements=ui_elements)
    state.add_command(f"list_directory({path})")

    header = f"📂 {p}\n"
    return header + "\n".join(lines) if lines else header + "  (empty)"


def click_ui_element(x: int, y: int) -> str:
    """Click at screen coordinates (x, y)."""
    logger.info("click_ui_element: (%d, %d)", x, y)
    try:
        pyautogui.click(x, y)
        state.add_command(f"click_ui_element({x}, {y})")
        return f"✅ Clicked at ({x}, {y})"
    except Exception as e:
        return f"⚠️ Click failed: {e}"


def resolve_contextual_reference(text: str) -> str | None:
    """
    Resolve phrases like 'the second file' or 'item 3'
    against the current visible_ui_elements.
    """
    ordinals = {
        "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5,
        "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10,
    }
    text_lower = text.lower()
    elements = state.get_recent_files()

    if not elements:
        return None

    for word, idx in ordinals.items():
        if word in text_lower:
            for el in elements:
                if el["index"] == idx:
                    return el["path"]

    # Try numeric: "item 3", "number 3"
    import re
    m = re.search(r'(?:item|number|#)\s*(\d+)', text_lower)
    if m:
        idx = int(m.group(1))
        for el in elements:
            if el["index"] == idx:
                return el["path"]

    return None
