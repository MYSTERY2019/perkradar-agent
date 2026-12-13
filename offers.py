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


def format_offer(offer: dict) -> str:
    card = "card required" if offer["card_required"] else "no card needed"
    term = "permanent free tier" if offer["permanent"] else "check current terms"
    return (
        f"- {offer['name']} ({card}; {term})\n"
        f"  {offer['summary']}\n"
        f"  {offer['url']}"
    )


def answer(query: str, offers: list[dict] | None = None) -> str:
    offers = offers if offers is not None else load_offers()
    text = query.strip()
    chinese = any("\u4e00" <= ch <= "\u9fff" for ch in text)
    if not text or text.lower() in {"hi", "hello", "hey", "你好"}:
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
                lines = [
                    "There is no verified no-card offer in that category right now. "
                    "These free options exist but need a card at signup:"
                ]
                lines.extend(format_offer(o) for o in card_options)
                lines.append("Offers change often — re-check the terms on the provider's page before relying on one.")
                return "\n".join(lines)
        if chinese:
            return (
                "我暂时没有匹配的已核实免费 offer。可以试着问免费模型 API、GPU、"
                "服务器或免费游戏；介意绑卡的话加上「不用绑卡」。"
            )
        return (
            "I don't have a verified public offer matching that yet. "
            "Try asking about free model APIs, GPUs, servers, or games, "
            "and mention \"no card\" if that matters to you."
        )
    lines = [f"Here {'is' if len(results) == 1 else 'are'} {len(results)} free offer(s) that fit:"]
    lines.extend(format_offer(o) for o in results)
    lines.append("Offers change often — re-check the terms on the provider's page before relying on one.")
    return "\n".join(lines)
