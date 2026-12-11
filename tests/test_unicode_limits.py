"""More edge cases: unicode and size limits. Fully offline."""
from grok_x_drafts import drafter, rules


def test_a_draft_exactly_at_the_limit_is_clean_and_one_over_is_not():
    at_limit = "字" * rules.DEFAULT_MAX_CHARS
    assert rules.check_length(at_limit) == []
    assert rules.check_length(at_limit + "字") != []


def test_emoji_and_chinese_count_as_characters():
    assert rules.check_length("🐟" * 201) != []
    assert rules.check_length("🐟" * 200) == []


def test_fullwidth_digits_do_not_crash_the_number_check():
    assert isinstance(rules.check_numbers("價格是１２３元", "價格是123元"), list)


def test_numbers_with_percent_and_decimals_match_the_source():
    assert rules.check_numbers("成長 12.5% 左右", "文章說成長 12.5%") == []
    assert rules.check_numbers("成長 13.5% 左右", "文章說成長 12.5%") != []


def test_empty_draft_does_not_crash_any_check():
    assert isinstance(rules.check_draft("", None), list)
    assert isinstance(rules.check_draft("", "來源"), list)


def test_a_huge_source_is_handled():
    source = ("文章裡的數字是 42。\n" * 50000)
    assert rules.check_numbers("文章裡說 42", source) == []


def test_a_huge_draft_is_flagged_not_crashed():
    assert rules.check_length("字" * 100000) != []


def test_parse_drafts_handles_empty_and_separator_only_answers():
    assert drafter.parse_drafts("") == []
    assert drafter.parse_drafts("---\n---\n---") == []
    assert drafter.parse_drafts(None) == []


def test_parse_drafts_keeps_chinese_and_emoji_text():
    assert drafter.parse_drafts("1. 孔雀魚🐟很可愛\n---\n2) 第二則") == ["孔雀魚🐟很可愛", "第二則"]


def test_generate_with_a_fake_model_and_a_unicode_topic():
    result = drafter.generate("孔雀魚 🐟", None, count=1, chat_fn=lambda m: "孔雀魚很好養")
    assert result["count"] == 1
    assert result["drafts"][0]["clean"]


def test_generate_caps_the_drafts_at_the_requested_count():
    result = drafter.generate("主題", None, count=2, chat_fn=lambda m: "甲\n---\n乙\n---\n丙")
    assert result["count"] == 2


def test_markdown_rendering_survives_a_result_without_drafts_or_source():
    out = drafter.render_markdown({"drafts": [], "source": None})
    assert "貼文草稿" in out
