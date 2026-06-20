"""Right-click context menu using tkinter popup."""
import tkinter as tk
from config import STATUS_LABELS


class PetMenu:
    """Manages the right-click popup menu for the pet."""

    STATUS_ORDER = ["idle", "thinking", "coding", "executing", "searching", "error", "offline"]
    SCALE_OPTIONS = [
        (1, "1x (32×32)"),
        (2, "2x (64×64)"),
        (3, "3x (96×96)"),
    ]

    def __init__(self):
        self._root = None
        self._on_state_change = None
        self._on_scale_change = None
        self._on_reset_position = None
        self._on_exit = None
        self._on_topmost_toggle = None
        self._is_topmost = True

    def set_callbacks(self, on_state_change=None, on_scale_change=None,
                      on_reset_position=None, on_exit=None, on_topmost_toggle=None):
        self._on_state_change = on_state_change
        self._on_scale_change = on_scale_change
        self._on_reset_position = on_reset_position
        self._on_exit = on_exit
        self._on_topmost_toggle = on_topmost_toggle

    def set_topmost(self, value: bool):
        self._is_topmost = value

    def show(self, x: int, y: int):
        """Display the context menu at screen position (x, y)."""
        self._root = tk.Tk()
        self._root.withdraw()
        self._root.attributes("-topmost", True)

        menu = tk.Menu(self._root, tearoff=0)

        # Status submenu
        status_menu = tk.Menu(menu, tearoff=0)
        for state_key in self.STATUS_ORDER:
            label = STATUS_LABELS.get(state_key, state_key)
            status_menu.add_command(
                label=label,
                command=lambda s=state_key: self._handle_state_change(s)
            )
        menu.add_cascade(label="手动切换状态", menu=status_menu)

        menu.add_separator()

        # Topmost toggle
        topmost_label = "✓ 置顶窗口" if self._is_topmost else "  置顶窗口"
        menu.add_command(label=topmost_label, command=self._handle_topmost_toggle)

        # Scale submenu
        scale_menu = tk.Menu(menu, tearoff=0)
        for scale_val, scale_label in self.SCALE_OPTIONS:
            scale_menu.add_command(
                label=scale_label,
                command=lambda s=scale_val: self._handle_scale_change(s)
            )
        menu.add_cascade(label="缩放", menu=scale_menu)

        # Reset position
        menu.add_command(label="回到默认位置", command=self._handle_reset_position)

        menu.add_separator()

        # Exit
        menu.add_command(label="退出宠物", command=self._handle_exit)

        menu.tk_popup(x, y)

        self._root.destroy()
        self._root = None

    def _handle_state_change(self, state: str):
        if self._on_state_change:
            self._on_state_change(state)

    def _handle_scale_change(self, scale: int):
        if self._on_scale_change:
            self._on_scale_change(scale)

    def _handle_reset_position(self):
        if self._on_reset_position:
            self._on_reset_position()

    def _handle_topmost_toggle(self):
        self._is_topmost = not self._is_topmost
        if self._on_topmost_toggle:
            self._on_topmost_toggle(self._is_topmost)

    def _handle_exit(self):
        if self._on_exit:
            self._on_exit()
