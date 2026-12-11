"""Tests for the draft rules."""
from grok_x_drafts import rules

SOURCE = "導航上顯示的時間乘以 1.6，再加上 5 分鐘，這是抓交通時間的算法。"
GOOD = "文章裡的抓法是導航上顯示的時間乘以 1.6，再加上 5 分鐘。"


def test_a_draft_that_follows_the_source_is_clean():
    assert rules.check_draft(GOOD, SOURCE) == []


def test_a_generic_subject_is_reported():
    bad = "門到門要乘 1.6，再加上 5 分鐘。"
    issues = rules.check_draft(bad, SOURCE)
    assert any("subject changed" in issue for issue in issues)


def test_numbers_that_are_not_in_the_source_are_reported():
    draft = "文章裡的抓法是導航上顯示的時間乘以 2.5，再加上 5 分鐘。"
    issues = rules.check_draft(draft, SOURCE)
    assert any("2.5" in issue for issue in issues)


def test_numbers_from_the_source_are_kept():
    draft = "文章裡的抓法是導航上顯示的時間乘以 1.6，再加上 5 分鐘。"
    assert not any("not in source" in issue
                   for issue in rules.check_draft(draft, SOURCE))


def test_without_a_source_any_number_needs_an_author():
    issues = rules.check_draft("出門前先整理包包，可以省下 30 分鐘。", None)
    assert any("needs an author" in issue for issue in issues)


def test_statistic_shaped_claims_without_a_source_are_reported():
    issues = rules.check_draft("研究顯示，整理一次房間可以省下兩小時。", None)
    assert issues


def test_hashtags_are_capped():
    draft = "省錢小技巧 #省錢 #生活 #台灣"
    issues = rules.check_draft(draft, None)
    assert any("hashtag" in issue for issue in issues)


def test_two_hashtags_are_allowed():
    draft = "出門旅行前先整理行李 #省錢 #旅遊"
    issues = rules.check_draft(draft, None)
    assert not any("hashtag" in issue for issue in issues)


def test_the_length_limit_is_enforced():
    issues = rules.check_draft("很長" * 200, None, max_chars=200)
    assert any("too long" in issue for issue in issues)


def test_image_references_are_forbidden():
    issues = rules.check_draft("如上圖，這個方式很省事。", None)
    assert any("forbidden phrase" in issue for issue in issues)


def test_claiming_a_personal_test_is_forbidden():
    issues = rules.check_draft("我實測了三個省錢 App，都很好用。", None)
    assert any("forbidden phrase" in issue for issue in issues)


def test_political_topics_are_reported():
    issues = rules.check_draft("這次的投票結果很意外。", None)
    assert any("sensitive topic" in issue for issue in issues)


def test_attribution_is_required_when_there_is_a_source():
    draft = "導航上顯示的時間乘以 1.6，再加上 5 分鐘。"
    issues = rules.check_draft(draft, SOURCE)
    assert any("attribution" in issue for issue in issues)


def test_a_clean_draft_without_a_source_passes():
    draft = "出門旅行前把充電線、藥袋、鑰匙放同一個收納包，找東西快很多。"
    assert rules.is_clean(draft, None)
