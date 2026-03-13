"""
Jarvis — Assistant Orchestrator
Receives user text (from chat or voice), classifies it, and dispatches
to the appropriate handler.
"""
import logging
import re
from pathlib import Path

from state_manager import StateManager
from router.command_router import CommandRouter
from cloud.nvidia_client import NvidiaClient
from cloud.document_reader import DocumentReader
from tools import system_tools
from tools.automation import run_plan

logger = logging.getLogger("jarvis.assistant")
state = StateManager()


class Assistant:
    """Central orchestrator — the brain of Jarvis."""

    def __init__(self):
        self.router = CommandRouter()
        self.nvidia = NvidiaClient()
        self.doc_reader = DocumentReader(self.nvidia)

    def handle(self, user_text: str) -> str:
        """
        Process a user message end-to-end:
          1. Add to conversation history
          2. Classify via the command router
          3. Dispatch to the correct handler
          4. Return the response string
        """
        state.add_message("user", user_text)
        state.add_command(user_text)

        category = self.router.classify(user_text)
        logger.info("Category: %s", category)

        response = self._dispatch(category, user_text)

        state.add_message("assistant", response)
        return response

    # ── Dispatch table ─────────────────────────
    def _dispatch(self, category: str, text: str) -> str:
        handlers = {
            "SYSTEM_COMMAND": self._handle_system_command,
            "FILE_OPERATION": self._handle_file_operation,
            "APP_CONTROL":    self._handle_app_control,
            "CLOUD_QUERY":    self._handle_cloud_query,
            "DOCUMENT_QUERY": self._handle_document_query,
            "AUTOMATION_TASK": self._handle_automation,
        }
        handler = handlers.get(category, self._handle_cloud_query)
        return handler(text)

    # ── Handlers ───────────────────────────────

    def _handle_system_command(self, text: str) -> str:
        """Run a shell command extracted from the request."""
        # Ask cloud to extract the actual command
        cmd = self.nvidia.chat([
            {"role": "system", "content": (
                "Extract the shell command from the user's request. "
                "Output ONLY the command, nothing else. "
                "If no clear command, output a reasonable one for Windows."
            )},
            {"role": "user", "content": text},
        ], max_tokens=100, temperature=0.0)

        import subprocess
        try:
            proc = subprocess.run(
                cmd.strip(), shell=True, capture_output=True, text=True, timeout=30,
            )
            output = proc.stdout or proc.stderr or "(no output)"
            return f"**Command:** `{cmd.strip()}`\n\n{output}"
        except subprocess.TimeoutExpired:
            return f"⚠️ Command timed out: `{cmd.strip()}`"
        except Exception as e:
            return f"⚠️ Error running command: {e}"

    def _handle_file_operation(self, text: str) -> str:
        """Handle open/list/create file operations."""
        text_lower = text.lower()

        # Check for contextual references ("open the second file")
        ref_path = system_tools.resolve_contextual_reference(text)
        if ref_path:
            p = Path(ref_path)
            if p.is_dir():
                return system_tools.list_directory(ref_path)
            return system_tools.open_file(ref_path)

        # Try to extract a path from the text
        path = self._extract_path(text)
        if path:
            p = Path(path)
            if p.is_dir():
                return system_tools.list_directory(path)
            elif p.exists():
                return system_tools.open_file(path)
            else:
                return f"⚠️ Path not found: {path}"

        # "list files", "show directory", etc.
        if any(w in text_lower for w in ["list", "show", "directory", "folder", "dir"]):
            return system_tools.list_directory()

        return "Please specify a file or directory path."

    def _handle_app_control(self, text: str) -> str:
        """Open or control applications."""
        text_lower = text.lower()

        # Contextual: "open the second file" from a listing
        ref_path = system_tools.resolve_contextual_reference(text)
        if ref_path:
            return system_tools.open_file(ref_path)

        # Extract app name
        app_name = self._extract_app_name(text)
        if app_name:
            if any(w in text_lower for w in ["close", "quit", "exit", "kill"]):
                return self._close_app(app_name)
            return system_tools.open_app(app_name)

        return "Please specify which application to open or control."

    def _handle_cloud_query(self, text: str) -> str:
        """Forward to NVIDIA NIM for general reasoning."""
        # Build context from conversation history
        history = state.conversation_history[-10:]  # last 10 messages
        messages = [
            {"role": "system", "content": (
                "You are Jarvis, an intelligent desktop AI assistant. "
                "Be concise, helpful, and friendly. "
                "Format answers with markdown when useful."
            )}
        ]
        messages.extend(history)
        return self.nvidia.chat(messages)

    def _handle_document_query(self, text: str) -> str:
        """Extract and summarise a document."""
        path = self._extract_path(text)
        if not path:
            return "Please provide the path to the document you'd like me to read."
        return self.doc_reader.summarise(path, query=text)

    def _handle_automation(self, text: str) -> str:
        """Multi-step automation via plan-and-execute."""
        return run_plan(text, self.nvidia)

    # ── Helpers ────────────────────────────────

    @staticmethod
    def _extract_path(text: str) -> str | None:
        """Try to find a file/directory path in the user text."""
        # Windows absolute path  (e.g. C:\Users\...)
        m = re.search(r'[A-Za-z]:\\[^\s"\']+', text)
        if m:
            return m.group(0).rstrip(".,;:!?")

        # Unix-style path
        m = re.search(r'(?:/[\w.\-]+)+', text)
        if m:
            return m.group(0)

        # Quoted string
        m = re.search(r'["\']([^"\']+)["\']', text)
        if m:
            p = Path(m.group(1))
            if p.exists():
                return str(p)

        return None

    @staticmethod
    def _extract_app_name(text: str) -> str | None:
        """Pull an application name from phrases like 'open chrome'."""
        patterns = [
            r'(?:open|launch|start|run)\s+(.+?)(?:\s+app|\s+application)?$',
            r'(?:close|quit|exit|kill)\s+(.+?)$',
        ]
        for pat in patterns:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                return m.group(1).strip()
        return None

    @staticmethod
    def _close_app(name: str) -> str:
        """Attempt to close an application by name."""
        import psutil
        name_lower = name.lower()
        killed = []
        for proc in psutil.process_iter(["name"]):
            try:
                if name_lower in proc.info["name"].lower():
                    proc.terminate()
                    killed.append(proc.info["name"])
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        if killed:
            return f"✅ Closed: {', '.join(set(killed))}"
        return f"⚠️ No running process matched '{name}'"
