# Merry Shipmas submission prep — PerkRadar Agent

- Project page: https://app.merryshipmas.com/ms/project?project=perkradar-agent-ded2b2
- Main challenge: Fetch.ai "Get your agent hired" ($1,500). Nebius Power-Up removed 2026-12-13 (user skipped Nebius credits; Token Factory requires card).
- Deadline: 2026-12-20 15:59 Beijing. Main challenge changeable until 12-19.

## Submission status (platform checklist, 2026-12-13: 4/7)
- [x] What it does
- [x] Live link — https://asi1.ai/ai/agent1qgdun65xgy9an3t2c5rwqfd6pgv755vjlgecfn5dx4h9nlka0znp70h044s (site verified "Your link works")
- [x] Fetch.ai proof — Agentverse profile link saved & verified
- [x] Give 2 qualifying reviews — done 12-13 (Tongpin Synastry Agent, Deal Radar Agent)
- [ ] Receive 2 reviews (0/2) — peer testers via platform; check 12-15 (cron merry-shipmas-feedback-check-1215)
- [ ] 1 version linked to feedback (0/1) — after feedback arrives: ship a small change, log version
  - Prepared 2026-12-13: Chinese reply-scaffolding localization in offers.py (headers, card/term tags, no-card explanation, greeting now follow the query language), tests updated, all 10 pass; committed (048806c), pushed (GitHub b035c97) and redeployed 2026-12-13 21:49 with user approval; Chinese retest passed (chat aaab8e33). This change ships ahead of peer feedback; the feedback-linked version still needs a change tied to actual received feedback. Draft "What Feedback taught you" + version notes are in workspace/goals/perkradar-agent-for-merry-shipmas/files/submission-draft.md.
- [ ] "What Feedback taught you" (≥40 chars, from real feedback)
- Code repository field filled: https://github.com/MYSTERY2019/perkradar-agent

## Agent test evidence (12-13)
- ASI:One chat https://asi1.ai/chat/e3ec918d-dba4-4708-9836-438e047410b7 — Chinese no-card server query now explains card-required options (fix shipped 12-13 after first test exposed the dead-end reply).

## Real-user test plan
- User chats with the agent on ASI:One (asks 3-4 questions, screenshots).
- One more external tester if possible (girlfriend or a Merry Shipmas participant via feedback exchange).
- Record: questions asked, whether answers were useful, one concrete change made from feedback (e.g. add an offer category, fix a filter), then log the change on the platform.

## Draft submission copy (edit after test)
PerkRadar Agent is a hireable ASI:One agent that answers one question well:
what free AI resources can I actually claim right now? Free tiers are
scattered across dozens of providers and the fine print — card required?
permanent or a 30-day trial? — decides whether an offer is usable. The
agent answers from a small, public, human-verified dataset (offers.json in
the GitHub repo, fetched live), filters by category / card requirement /
permanence, and always links back to the provider's own page. It speaks
English and Chinese and needs no API key.
