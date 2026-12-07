"""Regression tests for the 0.1.1 audit fixes.

Each test pins a defect found by adversarial review: host matching
that could be spoofed or evaded, and a hands-off guarantee that did
not survive unwrapping.
"""

from link_cleaner.cleaner import clean


# ---------------------------------------------------------------------------
# Amazon rules must only fire on Amazon's real domains
# ---------------------------------------------------------------------------

def test_amazon_lookalike_suffix_host_not_matched():
    # amazon.com.evil.example is not Amazon: ref/tag are content there.
    url = "https://amazon.com.evil.example/dp/B0?ref=chapter&tag=x-20&id=1"
    r = clean(url)
    assert r.url == url
    assert r.removed == []


def test_amazon_lookalike_label_host_not_matched():
    url = "https://www.amazon.evil.example/dp/B0?ref=chapter&id=1"
    assert clean(url).url == url


def test_amazon_lookalike_glued_label_not_matched():
    url = "https://fakeamazon.com/dp/B0?ref=chapter&id=1"
    assert clean(url).url == url


def test_real_amazon_domains_still_matched():
    for host in ("www.amazon.com", "smile.amazon.de", "www.amazon.co.jp",
                 "www.amazon.com.au", "amazon.co.uk", "www.amazon.in"):
        r = clean(f"https://{host}/dp/B0?ref=aff&tag=x-20&id=1")
        assert r.url == f"https://{host}/dp/B0?id=1", host


# ---------------------------------------------------------------------------
# Trailing-dot (fully-qualified) hostnames match like the bare host
# ---------------------------------------------------------------------------

def test_trailing_dot_wechat_article_still_untouched():
    url = ("https://mp.weixin.qq.com./s?__biz=MzA123&mid=2247484001"
           "&idx=1&sn=abcdef&utm_source=chat")
    assert clean(url).url == url


def test_trailing_dot_domain_rules_apply():
    r = clean("https://www.bilibili.com./video/BV1xx?p=2&vd_source=abc")
    assert r.url == "https://www.bilibili.com./video/BV1xx?p=2"


def test_trailing_dot_amazon_rules_apply():
    r = clean("https://www.amazon.com./dp/B0?ref=x&id=1")
    assert r.url == "https://www.amazon.com./dp/B0?id=1"


def test_trailing_dot_wrapper_still_unwraps():
    r = clean("https://l.facebook.com./l.php"
              "?u=https%3A%2F%2Fexample.com%2F%3Futm_source%3Dx%26id%3D1")
    assert r.url == "https://example.com/?id=1"
    assert r.unwrapped_from == "l.facebook.com."


# ---------------------------------------------------------------------------
# Hands-off protection applies to unwrapped targets too
# ---------------------------------------------------------------------------

def test_unwrapped_wechat_article_left_untouched():
    r = clean("https://l.facebook.com/l.php"
              "?u=https%3A%2F%2Fmp.weixin.qq.com%2Fs%3F__biz%3DMz"
              "%26mid%3D1%26utm_source%3Dchat")
    assert r.url == ("https://mp.weixin.qq.com/s?__biz=Mz&mid=1"
                     "&utm_source=chat")
    assert r.removed == []
    assert r.unwrapped_from == "l.facebook.com"
