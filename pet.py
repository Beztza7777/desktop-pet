#!/usr/bin/env python3
"""Desktop Pet — Claude Code 工作状态桌面宠物.

A pixel-art desktop companion that displays Claude Code's current status
through sprite animations, with drag-to-move and right-click menu.
"""
import json
import os
import sys
import time
import threading
import ctypes
import ctypes.wintypes
import pygame
from config import (
    SPRITE_SIZE, DEFAULT_SCALE, FPS,
    STATUS_POLL_INTERVAL_MS, COLORKEY,
    DEFAULT_WINDOW_X_OFFSET, DEFAULT_WINDOW_Y_OFFSET,
    CONFIG_FILE, STATUS_LABELS,
    DIALOGUE_COOLDOWN_S,
)
from state import PetState
from renderer import Renderer
from menu import PetMenu
from dialogue import DialogueEngine


# Windows API constants
HWND_TOPMOST = -1
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
WS_EX_LAYERED = 0x00080000
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_TOPMOST = 0x00000008
WS_EX_APPWINDOW = 0x00040000
GWL_EXSTYLE = -20


class DesktopPet:
    """Main desktop pet application."""

    def __init__(self):
        self.state_manager = PetState()
        self.scale = DEFAULT_SCALE
        self.renderer = Renderer(self.scale)
        self.menu = PetMenu()
        self._dialogue = DialogueEngine()
        self._running = True
        self._is_topmost = True
        self._dragging = False
        self._hovered = False
        self._selected = False
        self._drag_offset = (0, 0)
        self._click_start_screen = (0, 0)
        self._last_status_poll = 0
        self._window_pos = self._load_position()

        self._screen: pygame.Surface | None = None
        self._clock = pygame.time.Clock()

        # Dialogue state
        self._previous_state = "offline"
        self._last_auto_commentary_time = 0.0
        self._conversation_history: list[dict] = []
        self._dialogue_thread: threading.Thread | None = None
        self._dialogue_cancel = threading.Event()
        self._bubble_resize_pending = False

        self.menu.set_callbacks(
            on_state_change=self._on_manual_state,
            on_scale_change=self._on_scale_change,
            on_reset_position=self._on_reset_position,
            on_exit=self._on_exit,
            on_topmost_toggle=self._on_topmost_toggle,
        )

    # --- Position persistence ---
    def _load_position(self) -> tuple[int, int]:
        try:
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return (data.get("x", self._default_x()),
                            data.get("y", self._default_y()))
        except Exception:
            pass
        return (self._default_x(), self._default_y())

    def _save_position(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump({"x": self._window_pos[0], "y": self._window_pos[1]}, f)
        except Exception:
            pass

    def _save_config(self):
        data = {
            "x": self._window_pos[0],
            "y": self._window_pos[1],
            "scale": self.scale,
            "topmost": self._is_topmost,
        }
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
        except Exception:
            pass

    def _default_x(self):
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        sw = root.winfo_screenwidth()
        root.destroy()
        return sw - SPRITE_SIZE * self.scale * 2 - DEFAULT_WINDOW_X_OFFSET

    def _default_y(self):
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        sh = root.winfo_screenheight()
        root.destroy()
        return sh - SPRITE_SIZE * self.scale * 2 - DEFAULT_WINDOW_Y_OFFSET

    # --- Callbacks ---
    def _on_manual_state(self, state: str):
        self.state_manager.set_manual_override(state)
        self.renderer.set_state(state)

    def _on_scale_change(self, scale: int):
        self.scale = scale
        self.renderer.set_scale(scale)
        self._resize_window()
        self._save_config()

    def _on_reset_position(self):
        self._window_pos = (self._default_x(), self._default_y())
        self._set_window_position(*self._window_pos)
        self._save_config()

    def _on_exit(self):
        self._running = False

    def _on_topmost_toggle(self, value: bool):
        self._is_topmost = value
        self._apply_topmost()

    def _get_cursor_screen_pos(self) -> tuple[int, int]:
        """Get cursor position in screen coordinates via Windows API."""
        pt = ctypes.wintypes.POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        return (pt.x, pt.y)

    # --- Window management ---
    def _create_window(self):
        """Create the transparent topmost pygame window."""
        total_w, total_h = self.renderer.get_size()

        os.environ["SDL_VIDEO_WINDOW_POS"] = f"{self._window_pos[0]},{self._window_pos[1]}"

        self._screen = pygame.display.set_mode(
            (total_w, total_h),
            pygame.NOFRAME,
        )
        pygame.display.set_caption("Desktop Pet")

        self._apply_transparency()
        self._apply_topmost()

    def _apply_transparency(self):
        """Set window transparency color key via Windows API."""
        if self._screen is None:
            return
        try:
            hwnd = pygame.display.get_wm_info()["window"]
            ctypes.windll.user32.SetWindowLongW.restype = ctypes.c_long
            ex_style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            ctypes.windll.user32.SetWindowLongW(
                hwnd, GWL_EXSTYLE,
                ex_style | WS_EX_LAYERED | WS_EX_TOOLWINDOW
            )
            # COLORREF 0x00FF00FF = R=255, G=0, B=255 (magenta)
            ctypes.windll.user32.SetLayeredWindowAttributes(
                hwnd, 0x00FF00FF, 0, 0x00000001  # LWA_COLORKEY
            )
        except Exception:
            pass

    def _apply_topmost(self):
        """Set or clear always-on-top."""
        if self._screen is None:
            return
        try:
            hwnd = pygame.display.get_wm_info()["window"]
            if self._is_topmost:
                ctypes.windll.user32.SetWindowPos(
                    hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                    SWP_NOMOVE | SWP_NOSIZE
                )
            else:
                ctypes.windll.user32.SetWindowPos(
                    hwnd, -2, 0, 0, 0, 0,  # HWND_NOTOPMOST
                    SWP_NOMOVE | SWP_NOSIZE
                )
        except Exception:
            pass

    def _set_window_position(self, x: int, y: int):
        """Move the window to (x, y)."""
        if self._screen is None:
            return
        try:
            hwnd = pygame.display.get_wm_info()["window"]
            ctypes.windll.user32.SetWindowPos(
                hwnd, 0, x, y, 0, 0,
                SWP_NOSIZE
            )
        except Exception:
            pass

    def _resize_window(self):
        """Recreate window with new scale."""
        if self._screen is not None:
            total_w, total_h = self.renderer.get_size()
            self._screen = pygame.display.set_mode(
                (total_w, total_h),
                pygame.NOFRAME,
            )
            self._apply_transparency()
            self._apply_topmost()

    # --- AI Dialogue ---

    def _trigger_auto_commentary(self, status: str, tool_name: str | None):
        """Check cooldown, spawn thread to generate and show status commentary."""
        now = time.time()
        if now - self._last_auto_commentary_time < DIALOGUE_COOLDOWN_S:
            return
        self._last_auto_commentary_time = now

        # Show typing indicator
        self.renderer.queue_message("...", is_chat=False)
        if not self._dragging:
            self._resize_window()

        self._dialogue_cancel.clear()
        self._dialogue_thread = threading.Thread(
            target=self._run_auto_commentary,
            args=(status, tool_name),
            daemon=True,
        )
        self._dialogue_thread.start()

    def _run_auto_commentary(self, status: str, tool_name: str | None):
        """Runs in background thread."""
        text = self._dialogue.generate_status_commentary(status, tool_name)
        if not self._dialogue_cancel.is_set():
            self.renderer.on_response_ready(text)

    def _handle_click_to_chat(self):
        """Show tkinter input, spawn chat thread."""
        import tkinter as tk
        from tkinter import simpledialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        root.geometry(f"+{self._window_pos[0]}+{self._window_pos[1] - 80}")

        user_msg = simpledialog.askstring(
            "和小团子聊天",
            "你想说什么呀~?",
            parent=root,
        )
        root.destroy()

        if not user_msg or not user_msg.strip():
            return

        user_msg = user_msg.strip()
        self._conversation_history.append({"role": "user", "content": user_msg})

        # Show typing
        self.renderer.queue_message("...", is_chat=True)
        if not self._dragging:
            self._resize_window()

        self._dialogue_cancel.clear()
        self._dialogue_thread = threading.Thread(
            target=self._run_chat,
            args=(user_msg, list(self._conversation_history)),
            daemon=True,
        )
        self._dialogue_thread.start()

    def _run_chat(self, user_msg: str, history: list[dict]):
        """Runs in background thread."""
        text = self._dialogue.chat(user_msg, history)
        if not self._dialogue_cancel.is_set():
            self._conversation_history.append({"role": "assistant", "content": text})
            self.renderer.on_response_ready(text)

    def _dismiss_chat(self):
        """Dismiss chat bubble, clear history."""
        self._dialogue_cancel.set()
        self.renderer.dismiss_bubble()
        self._conversation_history.clear()

    # --- Main loop ---
    def run(self):
        """Start the pet application."""
        pygame.init()
        self._create_window()
        self.renderer.set_state(self.state_manager.current)

        while self._running:
            now = pygame.time.get_ticks()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self._running = False

                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        # Screen-space: record where the click happened and grab offset
                        sx, sy = self._get_cursor_screen_pos()
                        self._click_start_screen = (sx, sy)
                        self._drag_offset = (sx - self._window_pos[0], sy - self._window_pos[1])
                        self._dragging = True
                    elif event.button == 3:
                        self._show_menu()

                elif event.type == pygame.MOUSEBUTTONUP:
                    if event.button == 1:
                        self._dragging = False
                        # Detect short click (screen-space distance from original click)
                        csx, csy = self._get_cursor_screen_pos()
                        dx = csx - self._click_start_screen[0]
                        dy = csy - self._click_start_screen[1]
                        if abs(dx) < 5 and abs(dy) < 5:
                            mx, my = pygame.mouse.get_pos()
                            spr_w = SPRITE_SIZE * self.scale
                            total_w, total_h = self.renderer.get_size()
                            sx = (total_w - spr_w) // 2
                            sy = total_h - spr_w
                            on_sprite = sx <= mx <= sx + spr_w and sy <= my <= sy + spr_w
                            if on_sprite:
                                if self._selected:
                                    # Already selected — start chat
                                    self._handle_click_to_chat()
                                else:
                                    self._selected = True
                                    self.renderer.set_selected(self._selected)
                            elif self._selected:
                                # Click outside sprite → deselect or dismiss chat
                                if self.renderer.is_chat_active:
                                    self._dismiss_chat()
                                self._selected = False
                                self.renderer.set_selected(self._selected)
                        self._save_config()

                elif event.type == pygame.MOUSEMOTION:
                    pass  # drag handled in main loop via GetCursorPos polling

            # Drag: poll cursor in screen coords every frame (desktop-shortcut style)
            if self._dragging:
                csx, csy = self._get_cursor_screen_pos()
                new_x = csx - self._drag_offset[0]
                new_y = csy - self._drag_offset[1]
                if new_x != self._window_pos[0] or new_y != self._window_pos[1]:
                    self._window_pos = (new_x, new_y)
                    self._set_window_position(new_x, new_y)

            # State update
            if now - self._last_status_poll >= STATUS_POLL_INTERVAL_MS:
                self._last_status_poll = now
                previous = self.state_manager.current
                self.state_manager.update()
                current = self.state_manager.current
                self.renderer.set_state(current)

                # Detect state change for auto commentary
                if current != previous and current not in ("offline", "idle"):
                    self._trigger_auto_commentary(current, self.state_manager.tool_name)

            # Hover detection
            mx, my = pygame.mouse.get_pos()
            spr_w = SPRITE_SIZE * self.scale
            total_w, total_h = self.renderer.get_size()
            sx = (total_w - spr_w) // 2
            sy = total_h - spr_w
            is_hovered = sx <= mx <= sx + spr_w and sy <= my <= sy + spr_w
            if is_hovered != self._hovered:
                self._hovered = is_hovered
                self.renderer.set_hovered(is_hovered)

            # Bubble update (animation, auto-dismiss, thread results)
            if self.renderer.update_bubble():
                self._bubble_resize_pending = True

            # Resize window for bubble (defer if dragging)
            if self._bubble_resize_pending and not self._dragging:
                self._bubble_resize_pending = False
                self._resize_window()

            self._render()
            self._clock.tick(FPS)

        self._save_config()
        pygame.quit()
        sys.exit(0)

    def _show_menu(self):
        """Show right-click menu at current mouse screen position."""
        try:
            hwnd = pygame.display.get_wm_info()["window"]
            rect = ctypes.wintypes.RECT()
            ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
            mx, my = pygame.mouse.get_pos()
            screen_x = rect.left + mx
            screen_y = rect.top + my
        except Exception:
            mx, my = pygame.mouse.get_pos()
            screen_x = self._window_pos[0] + mx
            screen_y = self._window_pos[1] + my

        self.menu.set_topmost(self._is_topmost)
        self.menu.show(screen_x, screen_y)

    def _render(self):
        """Draw the current frame."""
        if self._screen is None:
            return

        self._screen.fill(COLORKEY)

        sprite_surf = self.renderer.get_surface()
        spr_w = SPRITE_SIZE * self.scale

        total_w, total_h = self.renderer.get_size()
        sx = (total_w - spr_w) // 2
        sy = total_h - spr_w

        self._screen.blit(sprite_surf, (sx, sy))

        # Draw highlight on top — border surrounds pet without blocking
        self.renderer.draw_highlight(self._screen, sx, sy, spr_w)

        # Speech bubble (AI dialogue) or simple status text
        self.renderer.draw_speech_bubble(self._screen, spr_w)

        if not self.renderer.bubble_visible:
            status_label = STATUS_LABELS.get(self.state_manager.current, "???")
            self.renderer.draw_bubble(self._screen, status_label, spr_w)

        progress = self._calc_progress()
        self.renderer.draw_progress(self._screen, progress, spr_w)

        pygame.display.flip()

    def _calc_progress(self) -> float:
        """Calculate progress 0.0-1.0 based on state duration and count."""
        state = self.state_manager.current
        if state in ("idle", "offline", "error"):
            return 0.0

        duration = self.state_manager.state_duration
        count = self.state_manager.count

        if count <= 0:
            return min(duration / 30.0, 0.95)

        progress = min(count * 0.2, 0.95)
        return progress


def main():
    pet = DesktopPet()
    pet.run()


if __name__ == "__main__":
    main()
