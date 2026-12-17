import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from offers import answer, load_offers, search

OFFERS = load_offers()


def test_dataset_loads_and_is_public_only():
    assert len(OFFERS) >= 8
    for offer in OFFERS:
        assert offer["url"].startswith("https://")
        assert offer["category"] in {"model_api", "gpu", "server", "games"}


def test_no_card_model_apis_exclude_card_offers():
    results = search(OFFERS, "free model APIs with no card")
    names = [o["name"] for o in results]
    assert "AMD Token Factory" in names
    assert "Nebius Token Factory" not in names  # card required
    assert all(o["category"] == "model_api" for o in results)


def test_gpu_query():
    results = search(OFFERS, "free GPU for training")
    assert results and all(o["category"] == "gpu" for o in results)


def test_permanent_servers():
    results = search(OFFERS, "permanent free servers")
    assert results and all(o["permanent"] for o in results)


def test_chinese_query():
    results = search(OFFERS, "免费的模型接口，不用绑卡")
    assert results and all(not o["card_required"] for o in results)


def test_greeting_and_fallback():
    assert "PerkRadar Agent" in answer("hi", OFFERS)
    assert "don't have" in answer("free quantum computers on Mars", OFFERS)


def test_answer_includes_source_urls():
    text = answer("free games", OFFERS)
    assert "https://" in text


def test_no_card_servers_explain_card_options():
    text = answer("免费的服务器，不用绑卡", OFFERS)
    assert "没有已核实的免绑卡" in text
    assert "Oracle Cloud Always Free" in text  # shown as card-required option


def test_chinese_reply_scaffolding_is_chinese():
    text = answer("免费的模型接口，不用绑卡", OFFERS)
    assert "找到" in text
    assert "免绑卡" in text
    assert "Here" not in text


def test_chinese_fallback_is_chinese():
    text = answer("免费的量子计算机", OFFERS)
    assert "没有匹配" in text


def test_every_offer_has_limits_expiry_and_last_checked():
    for offer in OFFERS:
        assert offer.get("limits"), offer["name"]
        assert offer.get("expires"), offer["name"]
        assert offer.get("last_checked"), offer["name"]


def test_answers_show_limits_expiry_and_last_checked():
    text = answer("free model APIs with no card", OFFERS)
    assert "Limits:" in text
    assert "Expiry:" in text
    assert "Last checked:" in text


def test_answers_include_example_prompts():
    assert "Try asking:" in answer("free GPU for training", OFFERS)
    assert "可以这样问" in answer("免费的模型接口，不用绑卡", OFFERS)


def test_help_query_returns_examples():
    text = answer("what can you do? give me examples", OFFERS)
    assert "PerkRadar Agent" in text
    assert "free GPU for training" in text


def test_amd_link_is_global_not_china_region():
    amd = next(o for o in OFFERS if o["name"] == "AMD Token Factory")
    assert ".com.cn" not in amd["url"]
    assert "zh-cn" not in amd["url"]
    assert "region" in amd["summary"].lower()


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
    print("All tests passed.")
