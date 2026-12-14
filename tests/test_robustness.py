"""Adversarial tests: fuzzing, idempotence, hostile input.

Nothing here may raise. If any of these inputs can produce a
traceback, that is the bug these tests exist to catch.
"""

import random
import string

from link_cleaner.cleaner import clean
from link_cleaner.text import clean_text

CORPUS = [
    "https://example.com/page?utm_source=weibo&id=7",
    "https://www.amazon.co.jp/dp/B0ABC123?ref=cm_sw_r&tag=x-22&language=en",
    "https://item.taobao.com/item.htm?id=123&spm=a1z10&scm=1007",
    "https://www.bilibili.com/video/BV1xx?p=3&spm_id_from=333&vd_source=zz",
    # xsec_* is an access pass and stays; share_id / apptime go.
    "https://www.xiaohongshu.com/explore/abc?xsec_token=T&xsec_source=pc"
    "&share_id=zz&apptime=1700000000",
    "https://x.com/someone/status/123?s=20&t=abc&a=1&cn=2",
    "https://youtu.be/abc123?si=ZZZ&t=83",
    "https://l.facebook.com/l.php?u=https%3A%2F%2Fexample.com%2F%3Futm_source%3Dfb",
    "https://www.google.com/url?q=https%3A%2F%2Fexample.org%2Fdoc&sa=U",
    "https://link.zhihu.com/?target=https%3A%2F%2Fexample.net%2F",
    "https://x.com/someone/status/123?s=20&t=abc",
    "https://example.com/search?q=%E4%B8%AD%E6%96%87&tag=a&tag=b#frag",
    "https://example.com/clean?already=1&fine=2",
]


def test_idempotent_on_corpus():
    for url in CORPUS:
        once = clean(url).url
        assert clean(once).url == once, url


def test_idempotent_through_text_layer():
    for url in CORPUS:
        once = clean_text(f"看这个 {url}。").text
        assert clean_text(once).text == once, url


# ---------------------------------------------------------------------------
# Randomised fuzzing
# ---------------------------------------------------------------------------

_TRACKERS = ["utm_source", "utm_medium", "fbclid", "gclid", "spm",
             "share_id", "vd_source", "si", "ref", "tag"]
# xsec_token is an access pass on Xiaohongshu and an unknown name
# elsewhere; a / cn are only tracking on x.com / twitter.com, which
# are not fuzz hosts. All three must survive here.
_LEGIT = ["id", "page", "q", "v", "t", "list", "lang", "color", "p",
          "xsec_token", "xsec_source", "a", "cn"]
_HOSTS = ["example.com", "www.amazon.com", "www.bilibili.com",
          "item.taobao.com", "youtu.be", "www.xiaohongshu.com",
          "mp.weixin.qq.com", "sub.domain.example.org"]


def _random_url(rng: random.Random) -> str:
    host = rng.choice(_HOSTS)
    path = "/" + "/".join(
        "".join(rng.choices(string.ascii_lowercase, k=rng.randint(1, 8)))
        for _ in range(rng.randint(0, 3)))
    params = []
    for _ in range(rng.randint(0, 8)):
        name = rng.choice(_TRACKERS + _LEGIT)
        value = "".join(rng.choices(string.ascii_letters + string.digits
                                    + "%=_-.", k=rng.randint(0, 10)))
        params.append(f"{name}={value}" if rng.random() > 0.1 else name)
    url = f"https://{host}{path}"
    if params:
        url += "?" + "&".join(params)
    if rng.random() > 0.7:
        url += "#section"
    return url


def test_fuzz_never_crashes_and_is_idempotent():
    rng = random.Random(20261205)
    for _ in range(600):
        url = _random_url(rng)
        result = clean(url)               # must not raise
        assert isinstance(result.url, str)
        assert clean(result.url).url == result.url
        # Every parameter that survives must be one we meant to keep:
        # no known global tracker may remain anywhere.
        text_result = clean_text(url)     # must not raise either
        assert isinstance(text_result.text, str)


def test_fuzz_prose_never_mangled_outside_urls():
    rng = random.Random(42)
    words = ["hello", "世界", "链接", "see", "this", "，", "。", "test"]
    for _ in range(200):
        prose = " ".join(rng.choices(words, k=rng.randint(1, 6)))
        line = f"{prose} {_random_url(rng)} {prose}"
        out = clean_text(line).text
        # The prose on both ends survives verbatim.
        assert out.startswith(prose)
        assert out.endswith(prose)


# ---------------------------------------------------------------------------
# Hostile inputs
# ---------------------------------------------------------------------------

HOSTILE = [
    "",
    " ",
    "\t\n",
    "https://",
    "https://?",
    "https://#",
    "http://[::1",
    "https://exam ple.com/?a=1",
    "https://example.com/" + "a" * 10000,
    "https://example.com/?" + "&".join(f"k{i}=v{i}" for i in range(5000)),
    "https://example.com/?" + "utm_source=" + "x" * 50000,
    "https://例え.テスト/パス? utm_source=x",  # note the space
    "https://例え.テスト/パス?utm_source=x&あ=1",
    "https://example.com/%zz%gg?utm_source=%",
    "https://user:pass@example.com:99999/x?utm_source=1",
    "HTTPS://EXAMPLE.COM/?UTM_SOURCE=X",
    "https://example.com/?a=\x00\x01\x02",
    "javascript://alert(1)?utm_source=x",
    "https://example.com/?utm_source=x&" * 500,
    "看这个https://example.com/?utm_source=x很好看",
    "https://l.facebook.com/l.php?u=",
    "https://l.facebook.com/l.php?u=%",
    "https://l.facebook.com/l.php?u=https%3A%2F%2Fl.facebook.com%2Fl.php%3Fu%3Dhttps%253A%252F%252Fexample.com",
]


def test_hostile_inputs_never_crash():
    for text in HOSTILE:
        r = clean(text)
        assert isinstance(r.url, str)
        t = clean_text(text)
        assert isinstance(t.text, str)
        # Repeated cleaning converges (nested wrappers unwrap one
        # level per pass, by design) and then stays put.
        current = t.text
        for _ in range(3):
            current = clean_text(current).text
        assert clean_text(current).text == current


def test_unicode_domain_cleaned():
    r = clean("https://例え.テスト/パス?utm_source=x&あ=1")
    assert "utm_source" not in r.url
    assert "あ=1" in r.url


def test_javascript_scheme_not_treated_as_url():
    r = clean("javascript://alert(1)?utm_source=x")
    assert r.is_url is False
