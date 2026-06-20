"""Pixel art renderer for the desktop pet.

Builds pygame Surfaces from sprite pixel data, handles frame animation,
and draws status bubble + speech bubble + progress bar overlays.
"""
import math
import time
import pygame
from config import (
    SPRITE_SIZE, DEFAULT_SCALE, FRAME_DURATION_MS,
    BUBBLE_FONT_SIZE, BUBBLE_TEXT_COLOR,
    PROGRESS_BAR_HEIGHT, PROGRESS_BAR_COLOR, PROGRESS_BAR_BG,
    PROGRESS_BAR_MAX_WIDTH_FACTOR, COLORKEY,
    HIGHLIGHT_COLOR, HIGHLIGHT_PULSE_SPEED,
    STATUS_LABELS,
    SPEECH_BUBBLE_MAX_WIDTH, SPEECH_BUBBLE_PADDING,
    SPEECH_BUBBLE_TEXT, SPEECH_BUBBLE_FONT_SIZE,
    SPEECH_BUBBLE_FADE_MS, SPEECH_BUBBLE_AUTO_DISMISS_S,
    SPEECH_BUBBLE_CHAT_DISMISS_S, SPEECH_BUBBLE_GAP,
    SPEECH_BUBBLE_TYPING_INTERVAL,
)
from sprites import PALETTE, SPRITES, build_rgba_surface


# Bubble state machine
BUBBLE_HIDDEN = 0
BUBBLE_APPEARING = 1
BUBBLE_SHOWING = 2
BUBBLE_TYPING = 3
BUBBLE_DISMISSING = 4


class BubbleMessage:
    """A message in the speech bubble queue."""
    __slots__ = ('text', 'is_chat', 'created_at')

    def __init__(self, text: str, is_chat: bool = False):
        self.text = text
        self.is_chat = is_chat
        self.created_at = time.time()


class Renderer:
    """Renders the pet sprite with animations and overlays."""

    def __init__(self, scale: int = DEFAULT_SCALE):
        self.scale = scale
        self._frame_index = 0
        self._last_frame_time = time.time()
        self._current_state = "offline"
        self._hovered = False
        self._selected = False
        self._hover_start_time = 0.0

        # Pre-built pygame Surfaces for all frames
        self._surfaces: dict[str, list[pygame.Surface]] = {}
        self._build_all_surfaces()

        # Fonts — use CJK-supporting system font (default pygame font lacks CJK glyphs)
        pygame.font.init()
        self._font = self._load_cjk_font(BUBBLE_FONT_SIZE)
        self._speech_font = self._load_cjk_font(SPEECH_BUBBLE_FONT_SIZE)

        # Speech bubble state
        self._bubble_state = BUBBLE_HIDDEN
        self._bubble_msg = None       # current BubbleMessage being displayed
        self._bubble_queue: list = []  # pending BubbleMessages
        self._bubble_transition_start = 0.0
        self._bubble_needs_resize = False
        self._pending_response: str | None = None  # set by API thread
        self._typing_dot_count = 0
        self._typing_last_dot_time = 0.0
        self._bubble_surface_cache = None  # pre-rendered bubble bg

    @staticmethod
    def _load_cjk_font(size: int) -> pygame.font.Font:
        """Load a CJK-supporting font at the given size.

        Tries common CJK fonts in order, falling back to the default font
        (which won't render Chinese — but at least won't crash).
        """
        cjk_candidates = [
            "Microsoft YaHei",   # Windows CJK
            "SimHei",            # Windows CJK
            "SimSun",            # Windows CJK
            "KaiTi",             # Windows CJK
            "Microsoft JhengHei", # Windows Traditional Chinese
            "PingFang SC",       # macOS Simplified Chinese
            "PingFang TC",       # macOS Traditional Chinese
            "Hiragino Sans GB",  # macOS CJK
            "Noto Sans CJK SC",  # Linux
            "WenQuanYi Micro Hei", # Linux
            "Arial",             # Generic fallback (some CJK on modern systems)
        ]
        for name in cjk_candidates:
            try:
                font = pygame.font.SysFont(name, size)
                # Verify it actually renders CJK by checking a test character
                test = font.render("你", True, (0, 0, 0))  # 你
                test_arr = pygame.surfarray.pixels_alpha(test)
                if (test_arr > 0).sum() > 0:
                    return font
            except Exception:
                continue
        # Last resort: default font (CJK will be invisible but won't crash)
        return pygame.font.Font(None, size)

    def set_scale(self, scale: int):
        """Change zoom level. Rebuilds all surfaces."""
        if scale != self.scale:
            self.scale = scale
            self._build_all_surfaces()

    def set_state(self, state: str):
        """Switch to a new animation state, reset frame counter."""
        if state != self._current_state:
            self._current_state = state
            self._frame_index = 0
            self._last_frame_time = time.time()

    def get_surface(self) -> pygame.Surface:
        """Get the current sprite surface (scaled, with overlays)."""
        now = time.time()
        elapsed = (now - self._last_frame_time) * 1000  # ms

        frames = self._surfaces.get(self._current_state, self._surfaces.get("offline", []))
        if not frames:
            size = SPRITE_SIZE * self.scale
            return pygame.Surface((size, size), pygame.SRCALPHA)

        if elapsed >= FRAME_DURATION_MS:
            self._frame_index = (self._frame_index + 1) % len(frames)
            self._last_frame_time = now

        return frames[self._frame_index]

    def draw_bubble(self, surface: pygame.Surface, text: str, sprite_width: int):
        """Draw transparent status text above the sprite (no background box)."""
        if not text:
            return

        # Shadow for readability against any desktop background
        shadow_surf = self._font.render(text, True, (0, 0, 0, 180))
        text_surf = self._font.render(text, True, BUBBLE_TEXT_COLOR)
        if text_surf is None:
            return

        tw, th = text_surf.get_size()
        bx = (surface.get_width() - tw) // 2
        by = max(0, (surface.get_height() - sprite_width) // 2 - th - 6)

        # Subtle drop shadow (1px offset) for light backgrounds
        surface.blit(shadow_surf, (bx + 1, by + 1))
        surface.blit(text_surf, (bx, by))

    def draw_progress(self, surface: pygame.Surface, progress: float, sprite_width: int):
        """Draw a progress bar below the sprite."""
        if progress <= 0:
            return

        progress = max(0.0, min(1.0, progress))

        max_bar_w = int(sprite_width * PROGRESS_BAR_MAX_WIDTH_FACTOR)
        bar_h = PROGRESS_BAR_HEIGHT

        bx = (surface.get_width() - max_bar_w) // 2
        sprite_bottom = (surface.get_height() + sprite_width) // 2
        by = sprite_bottom + 4

        bg_rect = pygame.Rect(bx, by, max_bar_w, bar_h)
        pygame.draw.rect(surface, PROGRESS_BAR_BG, bg_rect, border_radius=2)

        fill_w = int(max_bar_w * progress)
        if fill_w > 0:
            fill_rect = pygame.Rect(bx, by, fill_w, bar_h)
            pygame.draw.rect(surface, PROGRESS_BAR_COLOR, fill_rect, border_radius=2)

    def get_size(self) -> tuple[int, int]:
        """Get the current total surface size (dynamic: grows when bubble visible)."""
        sprite_px = SPRITE_SIZE * self.scale
        text_height = BUBBLE_FONT_SIZE + 6  # status text when no bubble
        progress_height = PROGRESS_BAR_HEIGHT + 8
        highlight_pad = 8

        base_w = int(sprite_px * PROGRESS_BAR_MAX_WIDTH_FACTOR) + highlight_pad * 2
        base_h = sprite_px + text_height + progress_height + highlight_pad * 2

        # If speech bubble is visible, add space above
        bubble_w, bubble_h = self.get_bubble_size()
        if bubble_h > 0:
            extra_h = bubble_h + SPEECH_BUBBLE_GAP
            return (max(base_w, bubble_w + highlight_pad * 2), base_h + extra_h)

        return (base_w, base_h)

    def set_hovered(self, hovered: bool):
        """Set hover state for highlight glow effect."""
        if hovered != self._hovered:
            self._hovered = hovered
            if hovered:
                self._hover_start_time = time.time()

    def set_selected(self, selected: bool):
        """Set persistent selection highlight with fade-in animation."""
        if selected != self._selected:
            self._selected = selected
            if selected:
                self._select_start_time = time.time()

    @property
    def _select_anim_t(self) -> float:
        """Selection animation progress 0→1, with bounce ease-out."""
        if not hasattr(self, '_select_start_time'):
            return 0.0
        elapsed = time.time() - self._select_start_time
        duration = 0.25  # 250ms animation
        t = min(elapsed / duration, 1.0)
        # Bounce ease-out
        if t < 0.6:
            return 1.2 * (t / 0.6)
        else:
            return 1.2 - 0.2 * ((t - 0.6) / 0.4)

    def draw_highlight(self, surface: pygame.Surface, sprite_x: int, sprite_y: int, sprite_w: int):
        """Draw selection or hover glow border around the sprite."""
        if not self._hovered and not self._selected:
            return

        pad = 5  # gap between sprite edge and border
        r = 8   # rounded corner radius

        glow_rect = pygame.Rect(
            sprite_x - pad, sprite_y - pad,
            sprite_w + pad * 2, sprite_w + pad * 2,
        )
        w, h = glow_rect.width, glow_rect.height
        glow_surf = pygame.Surface((w, h), pygame.SRCALPHA)

        if self._selected:
            t = min(self._select_anim_t, 1.0)

            # Continuous gentle blink after entry animation
            elapsed = time.time() - self._select_start_time
            blink = 0.5 + 0.5 * math.sin(elapsed * 2.5 * math.pi)
            pulse = 0.6 + 0.4 * blink

            # Outer glow — soft white halo
            glow_alpha = min(int(40 * t * pulse), 255)
            pygame.draw.rect(
                glow_surf, (255, 255, 255, glow_alpha),
                glow_surf.get_rect(), border_radius=r, width=4,
            )

            # Main border
            border_alpha = min(int(200 * t * pulse), 255)
            border_rect = pygame.Rect(1, 1, w - 2, h - 2)
            pygame.draw.rect(
                glow_surf, (255, 255, 255, border_alpha),
                border_rect, border_radius=r, width=2,
            )

            # Corner dots — at glow surface corners, outside sprite area
            dot_alpha = min(int(255 * t * (0.7 + 0.3 * blink)), 255)
            dot_r = 2
            edge = 3  # inset from glow surface edge
            corners = [
                (edge, edge),
                (w - edge, edge),
                (edge, h - edge),
                (w - edge, h - edge),
            ]
            for cx, cy in corners:
                pygame.draw.circle(
                    glow_surf, (255, 255, 255, dot_alpha),
                    (cx, cy), dot_r,
                )

        elif self._hovered:
            # Hover: warm yellow soft pulsing glow
            elapsed = time.time() - self._hover_start_time
            pulse = 0.15 + 0.45 * (0.5 + 0.5 * math.sin(
                elapsed * HIGHLIGHT_PULSE_SPEED * 2 * math.pi
            ))
            glow_r, glow_g, glow_b, _ = HIGHLIGHT_COLOR
            alpha = int(255 * pulse)
            pygame.draw.rect(
                glow_surf, (glow_r, glow_g, glow_b, alpha),
                glow_surf.get_rect(), border_radius=r, width=2,
            )

        surface.blit(glow_surf, (glow_rect.x, glow_rect.y))

    # --- Speech bubble system ---

    def queue_message(self, text: str, is_chat: bool = False):
        """Enqueue a message. Shows immediately if bubble is hidden."""
        msg = BubbleMessage(text, is_chat)
        if self._bubble_state == BUBBLE_HIDDEN:
            self._show_bubble(msg)
        else:
            self._bubble_queue.append(msg)

    def dismiss_bubble(self):
        """Start dismiss animation, or jump to hidden if already dismissing."""
        if self._bubble_state in (BUBBLE_HIDDEN, BUBBLE_DISMISSING):
            self._bubble_state = BUBBLE_HIDDEN
            self._bubble_msg = None
            self._bubble_needs_resize = True
            self._bubble_surface_cache = None
            return
        self._bubble_state = BUBBLE_DISMISSING
        self._bubble_transition_start = time.time()

    def on_response_ready(self, text: str):
        """Called from background thread when API response is ready."""
        self._pending_response = text

    @property
    def bubble_visible(self) -> bool:
        return self._bubble_state != BUBBLE_HIDDEN

    @property
    def is_chat_active(self) -> bool:
        return (self._bubble_msg is not None and
                self._bubble_msg.is_chat and
                self._bubble_state != BUBBLE_HIDDEN)

    def update_bubble(self) -> bool:
        """Called every frame. Advances animations, processes pending responses.
        Returns True if window needs resize.
        """
        needs_resize = self._bubble_needs_resize
        self._bubble_needs_resize = False

        now = time.time()

        # Process pending API response
        if self._pending_response is not None:
            text = self._pending_response
            self._pending_response = None
            self._bubble_msg = BubbleMessage(text, self._bubble_msg.is_chat if self._bubble_msg else False)
            self._bubble_state = BUBBLE_SHOWING
            self._bubble_transition_start = now
            self._bubble_surface_cache = None
            needs_resize = True

        if self._bubble_state == BUBBLE_HIDDEN:
            return needs_resize

        # Typing dots animation
        if self._bubble_state == BUBBLE_TYPING:
            if now - self._typing_last_dot_time >= SPEECH_BUBBLE_TYPING_INTERVAL:
                self._typing_dot_count = (self._typing_dot_count % 3) + 1  # 1,2,3 dots
                self._typing_last_dot_time = now

        # Auto-dismiss timer
        if self._bubble_state == BUBBLE_SHOWING and self._bubble_msg:
            dismiss_s = (SPEECH_BUBBLE_CHAT_DISMISS_S if self._bubble_msg.is_chat
                         else SPEECH_BUBBLE_AUTO_DISMISS_S)
            if dismiss_s > 0 and now - self._bubble_transition_start >= dismiss_s:
                self.dismiss_bubble()
                needs_resize = True

        # Dismiss animation complete
        if self._bubble_state == BUBBLE_DISMISSING:
            elapsed = now - self._bubble_transition_start
            if elapsed * 1000 >= SPEECH_BUBBLE_FADE_MS:
                self._bubble_state = BUBBLE_HIDDEN
                self._bubble_msg = None
                self._bubble_surface_cache = None
                needs_resize = True
                # Process next in queue
                if self._bubble_queue:
                    next_msg = self._bubble_queue.pop(0)
                    self._show_bubble(next_msg)
                    needs_resize = True

        return needs_resize

    def _show_bubble(self, msg: BubbleMessage):
        """Show a bubble immediately (internal)."""
        self._bubble_msg = msg
        # If the message is the typing placeholder "...", go straight to typing state
        if msg.text == "..." and not msg.is_chat:
            self._bubble_state = BUBBLE_TYPING
        else:
            self._bubble_state = BUBBLE_APPEARING
        self._bubble_transition_start = time.time()
        self._bubble_surface_cache = None
        self._typing_dot_count = 0
        self._typing_last_dot_time = time.time()
        self._bubble_needs_resize = True

    def _bubble_alpha(self) -> int:
        """Compute current bubble alpha based on state and animation time."""
        if self._bubble_state == BUBBLE_HIDDEN:
            return 0
        if self._bubble_state in (BUBBLE_SHOWING, BUBBLE_TYPING):
            return 255

        elapsed_ms = (time.time() - self._bubble_transition_start) * 1000
        t = min(elapsed_ms / SPEECH_BUBBLE_FADE_MS, 1.0)

        if self._bubble_state == BUBBLE_APPEARING:
            # Ease-out
            return int(255 * (1.0 - (1.0 - t) ** 2))
        else:  # DISMISSING
            return int(255 * (1.0 - t) ** 2)

    def _wrap_text(self, text: str) -> list[str]:
        """Wrap text to fit within SPEECH_BUBBLE_MAX_WIDTH.

        Character-based wrapping suitable for CJK text.  Avoids orphan
        punctuation at line boundaries where possible.
        """
        if not text:
            return []
        max_w = SPEECH_BUBBLE_MAX_WIDTH

        w, _ = self._speech_font.size(text)
        if w <= max_w:
            return [text]

        # Characters that shouldn't start a line
        no_line_start = set("，。！？…~」』）】》〉,.)!?…~:;％")
        # Characters that shouldn't end a line
        no_line_end = set("「『（【《〈(〔｟")

        lines = []
        current = ""
        i = 0
        while i < len(text):
            char = text[i]
            test = current + char
            tw, _ = self._speech_font.size(test)

            if tw > max_w and current:
                # Try to find a better break point
                if char in no_line_start:
                    # This char shouldn't start a line — include it on current
                    # if it fits with a small overflow, or break earlier
                    current += char
                    i += 1
                    # Trim back one more if possible to keep punctuation with preceding text
                    lines.append(current)
                    current = ""
                    continue
                elif current[-1] in no_line_end:
                    # Current line ends with opening bracket — keep it with next line
                    lines.append(current[:-1])
                    current = current[-1] + char
                    i += 1
                    continue
                else:
                    lines.append(current)
                    current = char
            else:
                current = test
            i += 1

        if current:
            lines.append(current)
        return lines

    def get_bubble_size(self) -> tuple[int, int]:
        """Get (width, height) of the speech bubble text area.
        Returns (0, 0) when hidden."""
        if self._bubble_state == BUBBLE_HIDDEN:
            return (0, 0)

        # Use the text from bubble message or "..." for typing
        if self._bubble_state == BUBBLE_TYPING:
            display_text = "." * max(self._typing_dot_count, 1)
        elif self._bubble_msg:
            display_text = self._bubble_msg.text
        else:
            return (0, 0)

        lines = self._wrap_text(display_text)
        if not lines:
            return (0, 0)

        line_h = SPEECH_BUBBLE_FONT_SIZE + 2
        text_h = line_h * len(lines)
        pad = SPEECH_BUBBLE_PADDING
        text_w = max(self._speech_font.size(line)[0] for line in lines)

        bw = text_w + pad * 2
        bh = text_h + pad * 2
        return (bw, bh)

    def draw_speech_bubble(self, surface: pygame.Surface, sprite_width: int):
        """Draw transparent speech bubble text (no background) above the sprite."""
        if self._bubble_state == BUBBLE_HIDDEN:
            return

        alpha = self._bubble_alpha()
        if alpha <= 0:
            return

        # Determine text to display
        if self._bubble_state == BUBBLE_TYPING:
            display_text = "." * max(self._typing_dot_count, 1)
        elif self._bubble_msg:
            display_text = self._bubble_msg.text
        else:
            return

        lines = self._wrap_text(display_text)
        if not lines:
            return

        pad = SPEECH_BUBBLE_PADDING
        line_h = SPEECH_BUBBLE_FONT_SIZE + 2
        text_h = line_h * len(lines)
        text_w = max(self._speech_font.size(line)[0] for line in lines)

        bw = text_w + pad * 2
        bh = text_h + pad * 2

        # Create text-only surface (no background)
        bubble_surf = pygame.Surface((bw, bh), pygame.SRCALPHA)

        # Draw each line with a dark shadow for readability on any desktop
        shadow_color = (0, 0, 0, 255)
        text_color = SPEECH_BUBBLE_TEXT

        for i, line in enumerate(lines):
            line_surf = self._speech_font.render(line, True, text_color)
            shadow_surf = self._speech_font.render(line, True, shadow_color)

            lw = line_surf.get_width()
            tx = (bw - lw) // 2
            ty = pad + i * line_h

            # Shadow offset (1px down-right, 1px up-left for soft effect)
            bubble_surf.blit(shadow_surf, (tx + 1, ty + 1))
            bubble_surf.blit(shadow_surf, (tx - 1, ty - 1))
            # Main text on top
            bubble_surf.blit(line_surf, (tx, ty))

        # Apply alpha fade
        if alpha < 255:
            bubble_surf.set_alpha(alpha)

        # Position: centered horizontally, above sprite
        bx = (surface.get_width() - bw) // 2
        spr_top = (surface.get_height() - sprite_width) // 2
        by = spr_top - bh - SPEECH_BUBBLE_GAP

        surface.blit(bubble_surf, (bx, by))

    def _build_all_surfaces(self):
        """Pre-build pygame Surfaces for all sprite frames at current scale."""
        self._surfaces.clear()
        for state, frames in SPRITES.items():
            rgba_frames = build_rgba_surface(frames)
            self._surfaces[state] = [
                self._rgba_to_surface(rgba_frame) for rgba_frame in rgba_frames
            ]

    def _rgba_to_surface(self, pixels: list[list[tuple]]) -> pygame.Surface:
        """Convert a 32x32 RGBA pixel array to a scaled pygame Surface."""
        raw_size = SPRITE_SIZE
        small = pygame.Surface((raw_size, raw_size), pygame.SRCALPHA)

        for y in range(raw_size):
            for x in range(raw_size):
                color = pixels[y][x]
                if color[3] > 0:
                    small.set_at((x, y), color)

        if self.scale != 1:
            new_size = raw_size * self.scale
            surf = pygame.transform.scale(small, (new_size, new_size))
        else:
            surf = small

        return surf
