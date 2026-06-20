"""State manager for the desktop pet.

Reads pet_status.json, maintains a state machine, detects Claude Code process,
and supports manual override with timeout.
"""
import json
import os
import time
from config import (
    STATUS_FILE, PROCESS_CHECK_INTERVAL_S,
    MANUAL_OVERRIDE_TIMEOUT_S,
)


class PetState:
    """Manages the pet's current state and reads from the shared status file."""

    VALID_STATES = {"idle", "thinking", "coding", "executing", "searching", "error", "offline"}

    def __init__(self):
        self._current = "offline"     # current effective state
        self._last_read_time = 0       # last time we read the status file
        self._last_process_check = 0   # last time we checked for claude process
        self._state_start_time = time.time()  # when current state began
        self._manual_override = None   # manually set state (or None)
        self._manual_override_time = 0 # when manual override was set
        self._tool_name = None         # last tool name from hook
        self._count = 0                # consecutive count for current status
        self._claude_running = False   # cached process check result
        self._last_status_ts = None    # timestamp from status file

    @property
    def current(self) -> str:
        return self._current

    @property
    def tool_name(self) -> str | None:
        return self._tool_name

    @property
    def count(self) -> int:
        return self._count

    @property
    def state_duration(self) -> float:
        """Seconds since current state was entered."""
        return time.time() - self._state_start_time

    @property
    def is_manual(self) -> bool:
        return self._manual_override is not None

    def update(self):
        """Read status file and update state. Call once per frame."""
        now = time.time()

        # Check for manual override timeout
        if self._manual_override is not None:
            if now - self._manual_override_time > MANUAL_OVERRIDE_TIMEOUT_S:
                self._manual_override = None

        # Read status file
        data = self._read_status_file()
        if self._manual_override is not None:
            new_state = self._manual_override
            self._tool_name = "(manual)"
        elif data is not None:
            new_state = data.get("status", "offline")
            self._tool_name = data.get("tool")
            self._count = data.get("count", 0)
            self._last_status_ts = data.get("timestamp")
        else:
            # No status file — check process as fallback
            new_state = self._check_process()

        # State transition
        if new_state != self._current:
            self._current = new_state
            self._state_start_time = now
            if self._manual_override is None and data is None:
                self._tool_name = None
                self._count = 0

    def set_manual_override(self, state: str | None):
        """Set or clear manual state override."""
        if state is not None and state not in self.VALID_STATES:
            raise ValueError(f"Invalid state: {state}")
        self._manual_override = state
        self._manual_override_time = time.time()
        if state is not None:
            self._current = state
            self._state_start_time = time.time()
            self._tool_name = "(manual)"
            self._count = 0

    def toggle_topmost(self) -> bool:
        """Placeholder for topmost toggle — actual logic in pet.py."""
        return True

    def _read_status_file(self) -> dict | None:
        """Read and parse pet_status.json. Returns None if unavailable."""
        try:
            if not os.path.exists(STATUS_FILE):
                return None
            # Check if file is fresh
            mtime = os.path.getmtime(STATUS_FILE)
            with open(STATUS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            # If status is "running" type but file hasn't been updated in 10s,
            # consider it stale → idle
            status = data.get("status", "offline")
            if status not in ("idle", "offline"):
                if time.time() - mtime > 10:
                    return {"status": "idle", "tool": None, "timestamp": None, "count": 0}
            return data
        except (json.JSONDecodeError, OSError):
            return None

    def _check_process(self) -> str:
        """Check if Claude Code process is running. Returns 'offline' or 'idle'."""
        now = time.time()
        if now - self._last_process_check < PROCESS_CHECK_INTERVAL_S:
            # Use cached result
            return "offline" if not self._claude_running else "idle"
        self._last_process_check = now

        try:
            import subprocess
            # Use tasklist on Windows to check for node processes
            result = subprocess.run(
                ["tasklist", "/FI", "IMAGENAME eq node.exe", "/FO", "CSV", "/NH"],
                capture_output=True, text=True, timeout=3
            )
            self._claude_running = "node.exe" in result.stdout
        except Exception:
            try:
                result = subprocess.run(
                    ["tasklist", "/FI", "IMAGENAME eq claude.exe", "/FO", "CSV", "/NH"],
                    capture_output=True, text=True, timeout=3
                )
                self._claude_running = "claude.exe" in result.stdout
            except Exception:
                self._claude_running = False

        return "idle" if self._claude_running else "offline"
