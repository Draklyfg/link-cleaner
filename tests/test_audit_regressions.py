"""Regression tests for the audit fixes (0.1.1 and 0.1.3).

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


# ---------------------------------------------------------------------------
# 0.1.3 audit: the host a browser opens is the host we match
# ---------------------------------------------------------------------------

def test_backslash_ends_authority_like_a_browser():
    # In a browser the backslash ends the authority: the host is
    # evil.example and "@www.amazon.com/dp" is path. ref is content
    # there and must stay; the same trick must not fake WeChat
    # hands-off protection, nor hide a real Bilibili host.
    url = r"https://evil.example\@www.amazon.com/dp/B0?ref=chapter&id=1"
    assert clean(url).url == url
    r = clean(r"https://evil.example\@mp.weixin.qq.com/s?mid=1"
              r"&utm_source=x")
    assert r.url.endswith("?mid=1")
    r = clean(r"https://www.bilibili.com\@evil.example/video/BV"
              r"?p=2&vd_source=abc")
    assert r.url.endswith("?p=2")


def test_backslash_wrapper_still_unwraps():
    r = clean(r"https://l.facebook.com\l.php"
              r"?u=https%3A%2F%2Fexample.com%2F%3Fid%3D1")
    assert r.url == "https://example.com/?id=1"


def test_percent_encoded_host_matches_like_the_plain_host():
    # Browsers percent-decode the host before resolving it.
    r = clean("https://www%2ebilibili%2ecom/video/BV?p=2&vd_source=abc")
    assert r.url == "https://www%2ebilibili%2ecom/video/BV?p=2"
    url = ("https://mp%2eweixin%2eqq%2ecom/s?mid=1&idx=1&sn=abc"
           "&utm_source=x")
    assert clean(url).url == url
    # ...but decoding must not turn a lookalike into Amazon.
    url = "https://www.amazon.com%2eevil.example/dp?ref=chapter&id=1"
    assert clean(url).url == url


def test_unicode_dot_host_matches_like_the_plain_host():
    r = clean("https://www。bilibili。com/video/BV?p=2&vd_source=abc")
    assert r.url == "https://www。bilibili。com/video/BV?p=2"


def test_invalid_authority_is_not_a_url():
    for url in ("https://example.com:99999/x?utm_source=1&id=2",
                "https://example.com:abc/x?utm_source=1&id=2",
                "https://exam ple.com/x?utm_source=1&id=2",
                "https://example..com/x?utm_source=1&id=2",
                "https://.example.com/x?utm_source=1&id=2"):
        r = clean(url)
        assert r.is_url is False, url
        assert r.url == url, url
    # Underscore hosts and IPv6 literals are still fine.
    assert clean("https://my_host.example/?utm_source=1&id=2").url == \
        "https://my_host.example/?id=2"
    assert clean("https://[2001:db8::1]:8443/?utm_source=1&id=2").url == \
        "https://[2001:db8::1]:8443/?id=2"


# ---------------------------------------------------------------------------
# 0.1.3 audit: unwrapping must not emit a broken or injected link
# ---------------------------------------------------------------------------

def test_wrapper_with_unusable_target_is_left_alone():
    from urllib.parse import quote
    for target in ("https:///path?utm_source=x&id=1",
                   "https://?utm_source=x&id=1",
                   "https://exam ple.com/?id=1",
                   "https://example.com:99999/?id=1",
                   "https://example.com/my file?id=1",
                   "https://example.com/?id=1\nhttps://evil.example/"):
        url = "https://l.facebook.com/l.php?u=" + quote(target, safe="")
        r = clean(url)
        assert r.url == url, target
        assert r.unwrapped_from is None, target


def test_wrapper_target_edge_whitespace_is_trimmed():
    from urllib.parse import quote
    url = ("https://l.facebook.com/l.php?u="
           + quote("  https://example.com/?id=1&utm_source=x", safe=""))
    assert clean(url).url == "https://example.com/?id=1"


# ---------------------------------------------------------------------------
# 0.1.3 audit: functional parameters that were being eaten
# ---------------------------------------------------------------------------

def test_pk_prefix_is_not_stripped_wholesale():
    # pk_id is a content identifier; only Matomo's own names go.
    r = clean("https://example.com/item?pk_id=5&utm_source=x")
    assert r.url == "https://example.com/item?pk_id=5"
    r = clean("https://example.com/item?pk_campaign=spring"
              "&mtm_source=news&id=5")
    assert r.url == "https://example.com/item?id=5"


def test_amazon_smid_seller_offer_stays():
    # smid names the seller whose offer the page shows; ref still goes.
    r = clean("https://www.amazon.com/dp/B0?smid=ATVPDKIKX0DER"
              "&ref=aff&id=1")
    assert r.url == "https://www.amazon.com/dp/B0?smid=ATVPDKIKX0DER&id=1"


def test_google_and_tiktok_click_ids_removed():
    r = clean("https://example.com/?gbraid=a&wbraid=b&ttclid=c&id=1")
    assert r.url == "https://example.com/?id=1"


def test_empty_pairs_do_not_leave_a_dangling_question_mark():
    assert clean("https://example.com/?utm_source=x&").url == \
        "https://example.com/"
    assert clean("https://example.com/?id=1&&utm_source=x&").url == \
        "https://example.com/?id=1"
    # Nothing removed: the query is left exactly as found.
    url = "https://example.com/?id=1&"
    assert clean(url).url == url
