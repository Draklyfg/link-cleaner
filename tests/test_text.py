"""Foolproof tests: input the way people actually paste it."""

import io

from link_cleaner.cli import main
from link_cleaner.text import clean_text, split_trailing_punct


# ---------------------------------------------------------------------------
# Prose mixed with links: clean the link, never touch the words
# ---------------------------------------------------------------------------

def test_url_inside_english_sentence():
    line = "You have to see this https://example.com/watch?v=9&utm_source=chat right now"
    r = clean_text(line)
    assert r.text == "You have to see this https://example.com/watch?v=9 right now"


def test_url_inside_chinese_sentence():
    line = "这个视频不错 https://www.bilibili.com/video/BV1xx?spm_id_from=333&vd_source=abc&p=2 安利一下"
    r = clean_text(line)
    assert r.text == "这个视频不错 https://www.bilibili.com/video/BV1xx?p=2 安利一下"


def test_two_urls_in_one_line():
    line = "compare https://a.example/?utm_source=x&id=1 and https://b.example/?fbclid=y&id=2 ok"
    r = clean_text(line)
    assert r.text == "compare https://a.example/?id=1 and https://b.example/?id=2 ok"
    assert len(r.results) == 2


def test_pure_prose_untouched():
    line = "今天天气不错，我们下午三点在老地方见，别迟到。"
    r = clean_text(line)
    assert r.text == line and not r.found_url


# ---------------------------------------------------------------------------
# Trailing punctuation glued on by chat apps and sentences
# ---------------------------------------------------------------------------

def test_trailing_chinese_period():
    r = clean_text("链接在这：https://example.com/a?id=1&utm_source=x。")
    assert r.text == "链接在这：https://example.com/a?id=1。"


def test_trailing_fullwidth_paren():
    r = clean_text("（https://example.com/a?utm_source=x&id=1）")
    assert r.text == "（https://example.com/a?id=1）"


def test_trailing_ascii_punct_on_bare_url():
    r = clean_text("https://example.com/a?id=1&utm_source=x.")
    assert r.text == "https://example.com/a?id=1."
    r2 = clean_text("https://example.com/a?id=1&utm_source=x!!!")
    assert r2.text == "https://example.com/a?id=1!!!"


def test_balanced_parens_in_url_survive():
    # A URL that legitimately contains (and ends with) a parenthesis.
    url = "https://en.wikipedia.org/wiki/PC_Tools_(Central_Point_Software)"
    assert clean_text(url).text == url


def test_split_trailing_punct():
    core, tail = split_trailing_punct("https://a.example/x\uff09\u3002")
    assert core == "https://a.example/x"
    assert tail == "\uff09\u3002"
    assert split_trailing_punct("https://a.example/x") == (
        "https://a.example/x", "")


# ---------------------------------------------------------------------------
# Full-width input
# ---------------------------------------------------------------------------

def test_fullwidth_url_normalised_and_cleaned():
    r = clean_text("ｈｔｔｐｓ：／／ｅｘａｍｐｌｅ．ｃｏｍ／ａ？ｕｔｍ＿ｓｏｕｒｃｅ＝ｘ＆ｉｄ＝１")
    assert r.text == "https://example.com/a?id=1"


def test_fullwidth_prose_around_url_preserved():
    line = "看这个（测试）https://example.com/a?utm_source=x&id=3，好用！"
    r = clean_text(line)
    assert r.text == "看这个（测试）https://example.com/a?id=3，好用！"


# ---------------------------------------------------------------------------
# Missing scheme
# ---------------------------------------------------------------------------

def test_schemeless_whole_line():
    r = clean_text("www.bilibili.com/video/BV1xx?spm_id_from=333&p=2")
    assert r.text == "www.bilibili.com/video/BV1xx?p=2"
    r2 = clean_text("example.com/watch?v=9&utm_source=chat")
    assert r2.text == "example.com/watch?v=9"


def test_schemeless_not_rewritten_inside_prose():
    # Inside a sentence, a bare filename-like token is left alone:
    # it might be a file name or a version note, not a link.
    line = "把 report.final.docx 发我，版本是 example.com 不是网站"
    r = clean_text(line)
    assert r.text == line


# ---------------------------------------------------------------------------
# Chat-log dumps, duplicates, empty input (CLI level)
# ---------------------------------------------------------------------------

def test_chat_log_dump(capsys, monkeypatch):
    log = ("小明：这个好用 https://item.taobao.com/item.htm?id=5&spm=abc&utm_source=wx\n"
           "小红：谢谢！\n"
           "小明：还有这个（https://youtu.be/abc123?si=zzz&t=10）\n"
           "小红：[表情]\n")
    monkeypatch.setattr("sys.stdin", io.StringIO(log))
    assert main([]) == 0
    out, _ = capsys.readouterr()
    lines = out.strip().split("\n")
    assert lines[0] == "小明：这个好用 https://item.taobao.com/item.htm?id=5"
    assert lines[1] == "小红：谢谢！"
    assert lines[2] == "小明：还有这个（https://youtu.be/abc123?t=10）"
    assert lines[3] == "小红：[表情]"


def test_same_url_twice_same_output(capsys, monkeypatch):
    url = "https://example.com/?utm_source=x&id=1"
    monkeypatch.setattr("sys.stdin", io.StringIO(f"{url}\n{url}\n"))
    assert main([]) == 0
    out, _ = capsys.readouterr()
    assert out.strip().split("\n") == ["https://example.com/?id=1"] * 2


def test_empty_stdin_is_quiet_success(capsys, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    assert main([]) == 0
    out, err = capsys.readouterr()
    assert out == "" and err == ""


def test_empty_argument_warns_in_both_languages(capsys):
    assert main([""]) == 0
    out, err = capsys.readouterr()
    assert out == ""
    assert "empty input" in err and "输入为空" in err


def test_prose_argument_warns_and_passes_through(capsys):
    assert main(["hello there, no link"]) == 0
    out, err = capsys.readouterr()
    assert out.strip() == "hello there, no link"
    assert "no link found" in err and "没有找到链接" in err


def test_multiple_arguments(capsys):
    assert main(["https://a.example/?utm_source=x",
                 "https://b.example/?id=1"]) == 0
    out, _ = capsys.readouterr()
    assert out.strip().split("\n") == ["https://a.example/",
                                        "https://b.example/?id=1"]


def test_fullwidth_characters_in_ascii_link_are_data():
    # The scheme is ASCII, so full-width characters later in the link
    # are a search term, not IME-typed ASCII: they must survive
    # byte-for-byte while the tracker still goes.
    r = clean_text("https://example.com/search?q=ｈｅｌｌｏ&utm_source=x")
    assert r.text == "https://example.com/search?q=ｈｅｌｌｏ"
    r = clean_text("搜 https://example.com/search?q=ｈｅｌｌｏ"
                   "&utm_source=x 好")
    assert r.text == "搜 https://example.com/search?q=ｈｅｌｌｏ 好"


def test_unicode_dot_host_inside_prose():
    r = clean_text("看 https://www。bilibili。com/video/BV?p=2"
                   "&vd_source=abc 好")
    assert r.text == "看 https://www。bilibili。com/video/BV?p=2 好"
    # A sentence full stop after a plain host still ends the link.
    r = clean_text("看https://example.com。下一句")
    assert r.text == "看https://example.com。下一句"


def test_schemeless_trailing_dot_host():
    r = clean_text("www.bilibili.com./video/BV?p=2&vd_source=abc")
    assert r.text == "www.bilibili.com./video/BV?p=2"


def test_cli_explain_says_when_nothing_to_remove(capsys):
    assert main(["--explain", "https://example.com/?id=1"]) == 0
    out, err = capsys.readouterr()
    assert out.strip() == "https://example.com/?id=1"
    assert "nothing to remove" in err and "没有可删除的内容" in err
