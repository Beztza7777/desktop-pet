"""Central configuration for the desktop pet."""
import os

# --- Paths ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATUS_FILE = os.path.join(os.path.dirname(BASE_DIR), ".claude", "pet_status.json")
CONFIG_FILE = os.path.join(BASE_DIR, "pet_config.json")

# --- Window ---
SPRITE_SIZE = 32          # raw pixel sprite dimensions (SPRITE_SIZE x SPRITE_SIZE)
DEFAULT_SCALE = 2         # default zoom multiplier
FPS = 60                  # render loop target

# --- Animation ---
FRAME_DURATION_MS = 250   # ms per animation frame

# --- Status polling ---
STATUS_POLL_INTERVAL_MS = 200   # how often to re-read pet_status.json
PROCESS_CHECK_INTERVAL_S = 2.0  # how often to check if claude.exe is running
MANUAL_OVERRIDE_TIMEOUT_S = 300 # 5 minutes before auto-override expires

# --- Bubble (status text) ---
BUBBLE_FONT_SIZE = 14
BUBBLE_BG_COLOR = (30, 30, 30, 200)
BUBBLE_TEXT_COLOR = (255, 255, 255, 255)

# --- Speech Bubble (AI dialogue) ---
SPEECH_BUBBLE_MAX_WIDTH = 220       # max bubble width in pixels
SPEECH_BUBBLE_PADDING = 10          # internal padding
SPEECH_BUBBLE_TAIL_H = 8            # tail triangle height
SPEECH_BUBBLE_RADIUS = 12           # corner radius
SPEECH_BUBBLE_BG = (255, 255, 255, 245)   # white, semi-translucent
SPEECH_BUBBLE_BORDER = (180, 180, 190, 255)
SPEECH_BUBBLE_TEXT = (30, 30, 40, 255)
SPEECH_BUBBLE_FONT_SIZE = 13
SPEECH_BUBBLE_FADE_MS = 200         # entry/exit animation
SPEECH_BUBBLE_AUTO_DISMISS_S = 7    # auto-dismiss for auto commentary
SPEECH_BUBBLE_CHAT_DISMISS_S = 0    # 0 = manual dismiss only for chat
SPEECH_BUBBLE_GAP = 4               # px between bubble tail and sprite top
SPEECH_BUBBLE_TYPING_INTERVAL = 0.4 # seconds between typing dots

# --- AI Dialogue ---
DIALOGUE_COOLDOWN_S = 10            # minimum seconds between auto commentaries
ANTHROPIC_MODEL = "claude-sonnet-4-20250514"
ANTHROPIC_MAX_TOKENS_COMMENTARY = 80
ANTHROPIC_MAX_TOKENS_CHAT = 150

# --- Progress bar ---
PROGRESS_BAR_HEIGHT = 4
PROGRESS_BAR_COLOR = (78, 205, 196, 255)  # cyan
PROGRESS_BAR_BG = (60, 60, 60, 180)
PROGRESS_BAR_MAX_WIDTH_FACTOR = 1.5  # bar is SPRITE_SIZE * scale * this wide

# --- Window transparency ---
COLORKEY = (255, 0, 255)  # magenta = transparent

# --- Hover highlight ---
HIGHLIGHT_COLOR = (255, 230, 109, 200)  # warm yellow glow
HIGHLIGHT_PULSE_SPEED = 3.0  # pulses per second

# --- Default window position (bottom-right, offset from edge) ---
DEFAULT_WINDOW_X_OFFSET = 100
DEFAULT_WINDOW_Y_OFFSET = 150

# --- Status labels (pet first-person narration) ---
STATUS_LABELS = {
    "idle": "好无聊呀...",
    "thinking": "让我想想...",
    "coding": "写代码中...",
    "executing": "跑起来了!",
    "searching": "找找看...",
    "error": "哎呀出错了!",
    "offline": "zzZ 睡着了",
}
