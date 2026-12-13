# PerkRadar Agent

A Fetch.ai uAgent you can hire to find genuinely free AI and cloud offers.

Free tiers are scattered across dozens of providers, and the fine print
(card required? permanent or a 30-day trial? which region?) decides
whether an offer is actually usable. PerkRadar Agent answers from a
small, public, human-verified dataset and always links back to the
provider's own page so you can re-check the terms yourself.

## What it does

Ask in plain English or Chinese, for example:

- "free model APIs with no card"
- "free GPU for training"
- "permanent free servers"
- "free games this week"
- "免费的模型接口，不用绑卡"

The agent filters offers by category, card requirement, and whether the
free tier is permanent, then returns matching offers with source links.

## How it works

- `offers.json` — the public dataset. Public offers only; no personal
  accounts, keys, or private data.
- `offers.py` — framework-independent search/answer logic (unit-tested).
- `agent.py` — the uAgents wrapper speaking the ASI:One chat protocol
  (`AgentChatProtocol 0.3.0`), so the agent is discoverable and
  chattable on ASI:One and Agentverse.
- `agent.py` is self-contained for single-file deployment on Agentverse
  hosted agents: it inlines the same logic as `offers.py`, fetches
  `offers.json` live from this repo, and falls back to an embedded
  snapshot if the fetch fails. It needs no API key.

## Run it

```bash
pip install -r requirements.txt
python agent.py
```

Or deploy `agent.py` as a hosted agent on Agentverse and start it there;
it becomes discoverable on ASI:One once registered in the Almanac.

## Tests

```bash
python tests/test_offers.py
```

## Data policy

Offers change often. Every answer ends with a reminder to re-check
terms at the source. Entries are added only after a human has verified
the offer on the provider's own page.

Built for Merry Shipmas 2026 (Fetch.ai "Get your agent hired").
