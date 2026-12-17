"""Core logic for PerkRadar Agent: find free AI/cloud offers from public data.

Framework-independent on purpose: the uAgents wrapper in agent.py calls
`answer()` and sends the text back over the chat protocol, so this module
can be unit-tested with plain Python.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

DATA_PATH = Path(__file__).with_name("offers.json")

CATEGORIES = {
    "model_api": ("model", "api", "llm", "inference", "chat", "模型", "接口"),
    "gpu": ("gpu", "training", "notebook", "显卡", "算力"),
    "server": ("server", "vps", "cloud", "hosting", "服务器", "云"),
    "games": ("game", "games", "epic", "游戏"),
}

NO_CARD_WORDS = ("no card", "without card", "no credit card", "免绑卡", "不用绑卡", "无需绑卡")
PERMANENT_WORDS = ("permanent", "always free", "long term", "长期", "永久")


def load_offers(path: Path = DATA_PATH) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["offers"]


def detect_category(text: str) -> str | None:
    low = text.lower()
    for category, words in CATEGORIES.items():
        if any(w in low for w in words):
            return category
    return None


def search(offers: list[dict], query: str) -> list[dict]:
    """Filter offers by the intent expressed in a free-text query."""
    low = query.lower()
    category = detect_category(low)
    no_card = any(w in low for w in NO_CARD_WORDS)
    permanent = any(w in low for w in PERMANENT_WORDS)

    results = []
    for offer in offers:
        if category and offer["category"] != category:
            continue
        if no_card and offer["card_required"]:
            continue
        if permanent and not offer["permanent"]:
            continue
        if not category:
            # No category intent: fall back to keyword matching.
            haystack = " ".join(
                [offer["name"], offer["summary"], " ".join(offer["keywords"])]
            ).lower()
            stopwords = {"free", "please", "want", "need", "find", "give", "show", "what", "with", "that", "this", "have", "免费"}
            tokens = [t for t in re.split(r"\W+", low) if len(t) > 3 and t not in stopwords]
            if tokens and not any(t in haystack for t in tokens):
                continue
        results.append(offer)
    return results


EXAMPLES_EN = (
    "Try asking: \"free GPU for training\" · \"model APIs with no card\" · "
    "\"permanent free servers\" · \"free games this week\""
)
EXAMPLES_ZH = "可以这样问：「免费 GPU」·「不用绑卡的免费模型接口」·「永久免费服务器」·「本周免费游戏」"

HELP_WORDS = ("help", "example", "what can you do", "示例", "你能做什么", "怎么问")


def format_offer(offer: dict, chinese: bool = False) -> str:
    if chinese:
        card = "需绑卡" if offer["card_required"] else "免绑卡"
        term = "永久免费档" if offer["permanent"] else "条款以官网为准"
        limits_line = f"  额度：{offer.get('limits', '以官网为准')}"
        expiry_line = (
            f"  到期：{offer.get('expires', '以官网为准')} · "
            f"核实于 {offer.get('last_checked', '未知')}"
        )
    else:
        card = "card required" if offer["card_required"] else "no card needed"
        term = "permanent free tier" if offer["permanent"] else "check current terms"
        limits_line = f"  Limits: {offer.get('limits', 'see provider page')}"
        expiry_line = (
            f"  Expiry: {offer.get('expires', 'see provider page')} · "
            f"Last checked: {offer.get('last_checked', 'unknown')}"
        )
    return (
        f"- {offer['name']} ({card}; {term})\n"
        f"  {offer['summary']}\n"
        f"{limits_line}\n"
        f"{expiry_line}\n"
        f"  {offer['url']}"
    )


def answer(query: str, offers: list[dict] | None = None) -> str:
    offers = offers if offers is not None else load_offers()
    text = query.strip()
    chinese = any("\u4e00" <= ch <= "\u9fff" for ch in text)
    if not text or text.lower() in {"hi", "hello", "hey", "你好"} or any(
        w in text.lower() for w in HELP_WORDS
    ):
        if chinese:
            return (
                "你好，我是 PerkRadar Agent，追踪公开来源里真正免费的 AI 与云服务。可以这样问我：\n"
                "- 「不用绑卡的免费模型接口」\n"
                "- 「免费 GPU」\n"
                "- 「永久免费服务器」\n"
                "- 「本周免费游戏」"
            )
        return (
            "Hi, I'm PerkRadar Agent. I track genuinely free AI and cloud offers "
            "from public sources. Ask me things like:\n"
            "- \"free model APIs with no card\"\n"
            "- \"free GPU for training\"\n"
            "- \"permanent free servers\"\n"
            "- \"free games this week\""
        )
    results = search(offers, text)
    if not results:
        # If the "no card" filter emptied a matched category, say so and
        # show the card-required options instead of a dead end.
        category = detect_category(text.lower())
        no_card = any(w in text.lower() for w in NO_CARD_WORDS)
        if category and no_card:
            card_options = [o for o in offers if o["category"] == category]
            if card_options:
                if chinese:
                    lines = [
                        "这个类别暂时没有已核实的免绑卡 offer。下面这些是免费的，但注册时需要绑卡："
                    ]
                    lines.extend(format_offer(o, chinese=True) for o in card_options)
                    lines.append("优惠经常变动，领取前请到服务商页面复核条款。")
                    lines.append(EXAMPLES_ZH)
                    return "\n".join(lines)
                lines = [
                    "There is no verified no-card offer in that category right now. "
                    "These free options exist but need a card at signup:"
                ]
                lines.extend(format_offer(o) for o in card_options)
                lines.append("Offers change often — re-check the terms on the provider's page before relying on one.")
                lines.append(EXAMPLES_EN)
                return "\n".join(lines)
        if chinese:
            return (
                "我暂时没有匹配的已核实免费 offer。可以试着问免费模型 API、GPU、"
                "服务器或免费游戏；介意绑卡的话加上「不用绑卡」。\n"
                + EXAMPLES_ZH
            )
        return (
            "I don't have a verified public offer matching that yet. "
            "Try asking about free model APIs, GPUs, servers, or games, "
            "and mention \"no card\" if that matters to you.\n"
            + EXAMPLES_EN
        )
    if chinese:
        lines = [f"找到 {len(results)} 个符合条件的免费 offer："]
        lines.extend(format_offer(o, chinese=True) for o in results)
        lines.append("优惠经常变动，领取前请到服务商页面复核条款。")
        lines.append(EXAMPLES_ZH)
        return "\n".join(lines)
    lines = [f"Here {'is' if len(results) == 1 else 'are'} {len(results)} free offer(s) that fit:"]
    lines.extend(format_offer(o) for o in results)
    lines.append("Offers change often — re-check the terms on the provider's page before relying on one.")
    lines.append(EXAMPLES_EN)
    return "\n".join(lines)
