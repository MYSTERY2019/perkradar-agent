"""PerkRadar Agent — a Fetch.ai uAgent that finds free AI/cloud offers.

Runs on the ASI:One chat protocol so anyone can hire it from ASI:One Chat
or Agentverse. Answers come from a small, public, human-verified dataset
(offers.json in the GitHub repo, fetched live; an embedded snapshot covers
fetch failures). The agent needs no API key and serves only public offer
information — no accounts, no keys, no personal data.

This file is self-contained for single-file deployment on Agentverse
hosted agents. The same search/answer logic lives in offers.py with unit
tests (tests/test_offers.py).
"""

from __future__ import annotations

import json
import re
import urllib.request
from datetime import datetime, timezone
from uuid import uuid4

from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    TextContent,
    chat_protocol_spec,
)

DATA_URL = (
    "https://raw.githubusercontent.com/MYSTERY2019/perkradar-agent"
    "/main/offers.json"
)

EMBEDDED_OFFERS = [{'card_required': False, 'category': 'model_api', 'keywords': ['amd', 'token factory', 'open models', 'free api'], 'name': 'AMD Token Factory', 'permanent': True, 'summary': "Free OpenAI-compatible API access to hosted open models via AMD's Token Factory on the AMD China developer platform (developer.amd.com.cn); registration and eligibility are region-specific, so check the global AMD developer hub first.", 'url': 'https://www.amd.com/en/developer.html', 'limits': 'Free hosted open-model API for registered developers; model set and rate limits follow platform terms', 'expires': 'No published expiry; free-tier terms can change', 'last_checked': '2026-12-15'}, {'card_required': False, 'category': 'model_api', 'keywords': ['cloudflare', 'workers ai', 'neurons', 'edge inference'], 'name': 'Cloudflare Workers AI', 'permanent': True, 'summary': "Daily free neuron allowance on Cloudflare's Workers AI inference platform; no card needed to start.", 'url': 'https://developers.cloudflare.com/workers-ai/', 'limits': '10,000 neurons/day free allocation; no card needed to start', 'expires': 'No expiry date — ongoing free tier (provider can change terms)', 'last_checked': '2026-12-15'}, {'card_required': True, 'category': 'model_api', 'keywords': ['nebius', 'token factory', 'llama', 'qwen', 'openai compatible'], 'name': 'Nebius Token Factory', 'permanent': False, 'summary': 'OpenAI-compatible inference API for open models (Llama, Qwen, Kimi, GLM and more). Billing account required; check current promo terms before assuming a free tier.', 'url': 'https://tokenfactory.nebius.com', 'limits': 'Per-token billing after any promo credit; no standing free tier confirmed', 'expires': 'Promo-dependent; no published expiry — check current terms', 'last_checked': '2026-12-15'}, {'card_required': False, 'category': 'gpu', 'keywords': ['kaggle', 't4', 'notebook', 'training'], 'name': 'Kaggle Notebooks GPU', 'permanent': True, 'summary': 'Free weekly GPU quota (T4/P100 class) in Kaggle notebooks for registered users.', 'url': 'https://www.kaggle.com', 'limits': 'About 30 GPU-hours/week (T4/P100 class); session length limits apply', 'expires': 'No expiry date — ongoing free quota (provider can change terms)', 'last_checked': '2026-12-15'}, {'card_required': False, 'category': 'gpu', 'keywords': ['colab', 'google', 'notebook', 't4'], 'name': 'Google Colab free tier', 'permanent': True, 'summary': 'Free notebook runtime with a basic GPU when available; availability and session length vary.', 'url': 'https://colab.research.google.com', 'limits': 'Free GPU when available; GPU type and session length vary, no guaranteed quota', 'expires': 'No expiry date — ongoing free tier (provider can change terms)', 'last_checked': '2026-12-15'}, {'card_required': True, 'category': 'server', 'keywords': ['oracle', 'arm', 'vps', 'always free', 'ampere'], 'name': 'Oracle Cloud Always Free', 'permanent': True, 'summary': 'Always-free ARM compute instances and other free-tier resources. Home region is fixed at signup, so choose it carefully.', 'url': 'https://www.oracle.com/cloud/free/', 'limits': 'Always Free ARM up to 4 OCPU / 24 GB RAM total, home region only; card required at signup', 'expires': 'No expiry date — Always Free tier (provider can change terms)', 'last_checked': '2026-12-15'}, {'card_required': True, 'category': 'server', 'keywords': ['google cloud', 'gcp', 'e2-micro', 'vps'], 'name': 'Google Cloud free tier', 'permanent': True, 'summary': 'Small always-free e2-micro instance in selected US regions plus other free-tier quotas; billing account required.', 'url': 'https://cloud.google.com/free', 'limits': '1 e2-micro instance in selected US regions plus free-tier quotas; billing account required', 'expires': 'No expiry date for Always Free quotas; trial credit (if offered) is time-limited', 'last_checked': '2026-12-15'}, {'card_required': False, 'category': 'games', 'keywords': ['epic', 'free games', 'weekly'], 'name': 'Epic Games free games', 'permanent': True, 'summary': 'Epic Games Store gives away one or more PC games every week; claim during the window to keep them.', 'url': 'https://store.epicgames.com/en-US/free-games', 'limits': 'One or more PC games per week; claim within the weekly window to keep them permanently', 'expires': 'Each giveaway runs about a week; the weekly program is ongoing', 'last_checked': '2026-12-15'}, {'card_required': False, 'category': 'model_api', 'keywords': ['copilot', 'github', 'coding assistant', 'autocomplete'], 'name': 'GitHub Copilot free plan', 'permanent': True, 'summary': 'Free Copilot tier with monthly code completions and chat for individual developers.', 'url': 'https://github.com/features/copilot', 'limits': 'Monthly code-completion and chat allowance for individual developers', 'expires': 'No expiry date — ongoing free plan (provider can change terms)', 'last_checked': '2026-12-15'}]


def load_offers(ctx: Context) -> list[dict]:
    try:
        req = urllib.request.Request(DATA_URL, headers={"User-Agent": "perkradar-agent"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        offers = data.get("offers")
        if isinstance(offers, list) and offers:
            return offers
    except Exception as exc:  # noqa: BLE001 - embedded snapshot is the fallback
        ctx.logger.info(f"live dataset fetch failed, using embedded snapshot: {exc}")
    return EMBEDDED_OFFERS


CATEGORIES = {
    "model_api": ("model", "api", "llm", "inference", "chat", "模型", "接口"),
    "gpu": ("gpu", "training", "notebook", "显卡", "算力"),
    "server": ("server", "vps", "cloud", "hosting", "服务器", "云"),
    "games": ("game", "games", "epic", "游戏"),
}

NO_CARD_WORDS = ("no card", "without card", "no credit card", "免绑卡", "不用绑卡", "无需绑卡")
PERMANENT_WORDS = ("permanent", "always free", "long term", "长期", "永久")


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


def answer(query: str, offers: list[dict]) -> str:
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


agent = Agent(name="perkradar-agent")
protocol = Protocol(spec=chat_protocol_spec)


@protocol.on_message(ChatMessage)
async def handle_chat(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(
        sender,
        ChatAcknowledgement(
            timestamp=datetime.now(timezone.utc), acknowledged_msg_id=msg.msg_id
        ),
    )
    text = ""
    for item in msg.content:
        if isinstance(item, TextContent):
            text += item.text
    reply = answer(text, load_offers(ctx))
    await ctx.send(
        sender,
        ChatMessage(
            timestamp=datetime.now(timezone.utc),
            msg_id=uuid4(),
            content=[TextContent(type="text", text=reply)],
        ),
    )


@protocol.on_message(ChatAcknowledgement)
async def handle_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    ctx.logger.info(f"ack from {sender} for {msg.acknowledged_msg_id}")


agent.include(protocol)

if __name__ == "__main__":
    agent.run()
