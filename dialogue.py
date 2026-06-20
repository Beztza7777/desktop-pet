"""AI Dialogue Engine for the desktop pet.

Talks to Anthropic API to generate cute pet commentary and chat responses.
Falls back to hardcoded phrases when API is unavailable.
"""
import os
import json
import random
from config import (
    CONFIG_FILE,
    ANTHROPIC_MODEL,
    ANTHROPIC_MAX_TOKENS_COMMENTARY,
    ANTHROPIC_MAX_TOKENS_CHAT,
)


SYSTEM_PROMPT = """你是一只可爱的桌面宠物，是一只圆滚滚的白色小团子。
你的性格: 温柔、好奇、有点呆萌。

说话规则:
1. 非常简短，1-2句话，用简体中文。
2. 语气像朋友在闲聊，不要正式。
3. 会用"...?"、"~"、"！"来表达情绪。
4. 提到工作时表现出好奇和鼓励。
5. 偶尔使用简单的颜文字如 (◕‿◕) (´･ω･`) (╹◡╹)
6. 你是桌面宠物不是AI助手，不要说"我能帮你做什么"之类的话。"""


FALLBACK_COMMENTARY = {
    "idle": [
        "主人好久没理我了…有点无聊呢~",
        "好安静呀，主人去哪了？",
        "zzZ…啊没有睡着！只是在发呆…",
    ],
    "thinking": [
        "嗯…让我好好想想这个问题~",
        "主人在思考呢，我也要动动脑筋 (╹◡╹)",
        "这个问题好像有点难…",
    ],
    "coding": [
        "哇主人写了好多代码！好厉害~",
        "键盘敲得好快…主人真专注！",
        "代码越来越多了呢，加油加油！",
    ],
    "executing": [
        "跑起来了！好紧张…会不会出错呢？",
        "执行中…希望一切顺利~",
        "主人等着看结果呢，我也好期待！",
    ],
    "searching": [
        "找呀找~主人丢了什么东西吗？",
        "在搜索呢…希望能快点找到！",
        "翻遍了每个角落…在哪里呢？",
    ],
    "error": [
        "呜呜好像出了点问题…主人快来看看",
        "哎呀出错了！没事的，再试一次就好~",
        "有点小意外…不过主人一定会解决的！",
    ],
    "offline": [
        "好无聊呀…主人什么时候回来？",
        "大家都走了呢…我也睡一会儿吧",
        "安静的时光~ (◕‿◕)",
    ],
}

FALLBACK_CHAT = [
    "今天天气不错呢，适合写代码~",
    "主人你在做什么呀？好奇(╹◡╹)",
    "我觉得写代码是件很酷的事情！",
    "虽然我是个小团子，但我也懂一点点编程哦~",
    "和主人在一起的每一天都很开心！",
    "有什么我可以帮忙的吗…？虽然我只会卖萌~",
    "嗯…这个问题问得好！让我想想…",
    "主人辛苦了，记得多休息呀~",
]


class DialogueEngine:
    """Talks to Anthropic API, generates pet-style responses."""

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or self._resolve_api_key()
        self.model = model or ANTHROPIC_MODEL
        self._client = None
        if self.api_key:
            try:
                import anthropic
                self._client = anthropic.Anthropic(api_key=self.api_key)
            except Exception:
                self._client = None

    def _resolve_api_key(self) -> str | None:
        """Check ANTHROPIC_API_KEY env var, then pet_config.json."""
        key = os.environ.get("ANTHROPIC_API_KEY")
        if key:
            return key
        try:
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    key = data.get("anthropic_api_key", "")
                    if key:
                        return key
        except Exception:
            pass
        return None

    def is_available(self) -> bool:
        """True if we have a working API client."""
        return self._client is not None

    def generate_status_commentary(self, status: str, tool_name: str | None = None) -> str:
        """Generate a short cute comment about the current work state.

        BLOCKING — call from a thread.
        """
        if not self._client:
            return random.choice(FALLBACK_COMMENTARY.get(status, FALLBACK_COMMENTARY["idle"]))

        tool_context = f" 当前使用的工具是: {tool_name}" if tool_name else ""
        user_prompt = f"Claude Code 现在的工作状态是: {status}。{tool_context}\n请根据这个状态，用你的语气发表一句短短的可爱评论。"

        try:
            response = self._client.messages.create(
                model=self.model,
                max_tokens=ANTHROPIC_MAX_TOKENS_COMMENTARY,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_prompt}],
            )
            text = response.content[0].text.strip()
            if text:
                return text
        except Exception:
            pass

        return random.choice(FALLBACK_COMMENTARY.get(status, FALLBACK_COMMENTARY["idle"]))

    def chat(self, user_message: str, history: list[dict]) -> str:
        """Generate a conversational response.

        BLOCKING — call from a thread.
        """
        if not self._client:
            return random.choice(FALLBACK_CHAT)

        messages = [{"role": m["role"], "content": m["content"]} for m in history]

        try:
            response = self._client.messages.create(
                model=self.model,
                max_tokens=ANTHROPIC_MAX_TOKENS_CHAT,
                system=SYSTEM_PROMPT,
                messages=messages,
            )
            text = response.content[0].text.strip()
            if text:
                return text
        except Exception:
            pass

        return random.choice(FALLBACK_CHAT)
