import subprocess
import sys

import pytest

from link_cleaner.cleaner import clean
from link_cleaner.cli import main


# ---------------------------------------------------------------------------
# Global trackers
# ---------------------------------------------------------------------------

def test_utm_family_removed():
    r = clean("https://example.com/page?utm_source=weibo&utm_medium=social&id=7")
    assert r.url == "https://example.com/page?id=7"
    assert [x.name for x in r.removed] == ["utm_source", "utm_medium"]


def test_utm_prefix_catches_vendor_variants():
    r = clean("https://example.com/?utm_customthing=x&a=1")
    assert r.url == "https://example.com/?a=1"


def test_utm_matching_is_case_insensitive():
    r = clean("https://example.com/?UTM_SOURCE=x&Fbclid=y&a=1")
    assert r.url == "https://example.com/?a=1"


@pytest.mark.parametrize("param", ["fbclid", "gclid", "dclid", "msclkid",
                                   "igshid", "igsh", "mc_cid", "yclid"])
def test_click_ids_removed(param):
    r = clean(f"https://shop.example/item?{param}=abc123&color=red")
    assert r.url == "https://shop.example/item?color=red"


def test_all_params_removed_drops_question_mark():
    r = clean("https://example.com/?utm_source=x")
    assert r.url == "https://example.com/"


# ---------------------------------------------------------------------------
# Byte preservation of everything legitimate
# ---------------------------------------------------------------------------

def test_legit_params_keep_order_and_encoding():
    url = "https://example.com/search?q=hello%20world&tag=a&tag=b&page=2"
    assert clean(url).url == url


def test_fragment_is_kept():
    r = clean("https://example.com/a?utm_source=x#section-2")
    assert r.url == "https://example.com/a#section-2"


def test_valueless_and_empty_params_kept():
    url = "https://example.com/?flag&empty=&x=1"
    assert clean(url).url == url


def test_scheme_and_host_case_preserved():
    r = clean("HTTPS://Example.COM/Path?utm_source=x&A=1")
    assert r.url == "HTTPS://Example.COM/Path?A=1"


def test_clean_url_is_unchanged():
    url = "https://example.com/watch?v=abc123&t=42s"
    r = clean(url)
    assert r.url == url and r.removed == []


# ---------------------------------------------------------------------------
# ref: tracking on Amazon, meaningful elsewhere
# ---------------------------------------------------------------------------

def test_ref_kept_on_generic_site():
    url = "https://docs.example/guide?ref=chapter-2"
    assert clean(url).url == url


def test_ref_and_tag_removed_on_amazon():
    r = clean("https://www.amazon.com/dp/B0ABC123?tag=someone-20&ref_=pd_sbs_1&th=1")
    assert r.url == "https://www.amazon.com/dp/B0ABC123?th=1"


def test_amazon_locale_domain_matched():
    r = clean("https://www.amazon.co.jp/dp/B0ABC123?ref=cm_sw_r&language=ja_JP")
    assert r.url == "https://www.amazon.co.jp/dp/B0ABC123?language=ja_JP"


# ---------------------------------------------------------------------------
# Per-domain rules
# ---------------------------------------------------------------------------

def test_taobao_spm_scm_removed():
    r = clean("https://item.taobao.com/item.htm?id=123&spm=a1z10.1&w=1&scm=1007")
    assert r.url == "https://item.taobao.com/item.htm?id=123&w=1"


def test_subdomain_of_ruled_domain_matched():
    r = clean("https://detail.tmall.com/item.htm?id=9&spm=a220o")
    assert r.url == "https://detail.tmall.com/item.htm?id=9"


def test_youtube_share_id_removed_but_time_kept():
    r = clean("https://www.youtube.com/watch?v=abc123&si=ZZZ&t=83")
    assert r.url == "https://www.youtube.com/watch?v=abc123&t=83"
    r2 = clean("https://youtu.be/abc123?si=ZZZ&t=83")
    assert r2.url == "https://youtu.be/abc123?t=83"


def test_bilibili_share_params_removed_page_kept():
    r = clean("https://www.bilibili.com/video/BV1xx?p=3&spm_id_from=333.999"
              "&vd_source=deadbeef&share_source=COPY")
    assert r.url == "https://www.bilibili.com/video/BV1xx?p=3"


def test_xiaohongshu_xsec_kept_share_params_removed():
    # xsec_token / xsec_source are an access pass for the note:
    # without them the link can fail to open, so they stay. The
    # share-event parameters around them still go.
    r = clean("https://www.xiaohongshu.com/explore/abc123?xsec_token=XYZ"
              "&xsec_source=pc_share&share_id=deadbeef&apptime=1700000000"
              "&app_platform=ios&author_share=1")
    assert r.url == ("https://www.xiaohongshu.com/explore/abc123"
                     "?xsec_token=XYZ&xsec_source=pc_share")
    assert [x.name for x in r.removed] == [
        "share_id", "apptime", "app_platform", "author_share"]


def test_xhslink_xsec_kept_share_params_removed():
    r = clean("https://xhslink.com/a/AbCdEf?xsec_token=XYZ"
              "&xsec_source=app_share&share_id=deadbeef&apptime=1700000000")
    assert r.url == ("https://xhslink.com/a/AbCdEf"
                     "?xsec_token=XYZ&xsec_source=app_share")


def test_weibo_and_x_share_params():
    r = clean("https://weibo.com/123456/AbCdE?luicode=20000061&wm=3333")
    assert r.url == "https://weibo.com/123456/AbCdE"
    r2 = clean("https://x.com/someone/status/123?s=20&t=abcdef")
    assert r2.url == "https://x.com/someone/status/123"


def test_x_a_and_cn_removed():
    # a / cn ride along on X share links next to s / t.
    r = clean("https://x.com/someone/status/123?s=20&t=abcdef&a=1&cn=2")
    assert r.url == "https://x.com/someone/status/123"
    r2 = clean("https://twitter.com/someone/status/123?s=20&t=abcdef&a=1&cn=2")
    assert r2.url == "https://twitter.com/someone/status/123"
    r3 = clean("https://mobile.twitter.com/someone/status/123?a=1&cn=2")
    assert r3.url == "https://mobile.twitter.com/someone/status/123"


def test_a_and_cn_kept_off_x():
    # a / cn are ordinary parameter names everywhere else.
    url = "https://example.com/page?a=1&cn=2"
    assert clean(url).url == url


@pytest.mark.parametrize("host", ["notx.com", "x.com.evil.example",
                                  "nottwitter.com",
                                  "twitter.com.evil.example"])
def test_a_and_cn_kept_on_lookalike_hosts(host):
    url = f"https://{host}/someone/status/123?s=20&t=abcdef&a=1&cn=2"
    assert clean(url).url == url


def test_douyin_sharer_removed_sec_uid_kept():
    # sec_uid addresses the profile on profile links, so it must stay.
    r = clean("https://www.douyin.com/user/MS4wLjABAAAA?u_code=123&sec_uid=MS4wLjABAAAA")
    assert "u_code" not in r.url
    assert "sec_uid=MS4wLjABAAAA" in r.url


def test_wechat_article_left_untouched():
    # On mp.weixin.qq.com the query string is the article's address.
    url = ("https://mp.weixin.qq.com/s?__biz=MzA123&mid=2247484001&idx=1"
           "&sn=abcdef&chksm=1234&utm_source=chat")
    assert clean(url).url == url


# ---------------------------------------------------------------------------
# Redirect unwrapping
# ---------------------------------------------------------------------------

def test_unwrap_facebook():
    r = clean("https://l.facebook.com/l.php?u=https%3A%2F%2Fexample.com%2Fa%3Fx%3D1&h=AT0xyz")
    assert r.url == "https://example.com/a?x=1"
    assert r.unwrapped_from == "l.facebook.com"


def test_unwrap_google_and_zhihu():
    r = clean("https://www.google.com/url?q=https%3A%2F%2Fexample.org%2Fdoc&sa=U&ved=2ahU")
    assert r.url == "https://example.org/doc"
    r2 = clean("https://link.zhihu.com/?target=https%3A%2F%2Fexample.net%2Fpost")
    assert r2.url == "https://example.net/post"


def test_unwrapped_target_is_also_cleaned():
    r = clean("https://l.facebook.com/l.php?u=https%3A%2F%2Fexample.com%2F%3Futm_source%3Dfb%26id%3D5")
    assert r.url == "https://example.com/?id=5"
    assert [x.name for x in r.removed] == ["utm_source"]


def test_unwrap_only_one_level():
    inner = "https%3A%2F%2Fwww.google.com%2Furl%3Fq%3Dhttps%253A%252F%252Fexample.com"
    r = clean(f"https://l.facebook.com/l.php?u={inner}")
    # One hop lands on the Google wrapper; we do not follow further.
    assert r.url.startswith("https://www.google.com/url?q=")


def test_wrapper_with_non_url_target_left_alone():
    url = "https://l.facebook.com/l.php?u=not-a-url&h=AT0"
    r = clean(url)
    assert r.unwrapped_from is None
    assert r.url.startswith("https://l.facebook.com/l.php?u=not-a-url")


def test_youtube_redirect_unwrapped():
    r = clean("https://www.youtube.com/redirect?q=https%3A%2F%2Fexample.com%2Fout&v=abc")
    assert r.url == "https://example.com/out"


# ---------------------------------------------------------------------------
# Malformed input
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "hello world, this is not a link",
    "www.example.com/?utm_source=x",   # no scheme: not guessed at
    "https://",
    "ftp://example.com/file?utm_source=x",
    "",
])
def test_non_urls_pass_through(text):
    r = clean(text)
    assert r.is_url is False
    assert r.url == text


def test_broken_url_does_not_crash():
    r = clean("https://[::1/bad?utm_source=x")
    assert isinstance(r.url, str)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def test_cli_single_url(capsys):
    assert main(["https://example.com/?utm_source=x&id=1"]) == 0
    out, err = capsys.readouterr()
    assert out.strip() == "https://example.com/?id=1"
    assert err == ""


def test_cli_explain_goes_to_stderr(capsys):
    assert main(["--explain", "https://example.com/?utm_source=x&fbclid=y"]) == 0
    out, err = capsys.readouterr()
    assert out.strip() == "https://example.com/"
    assert "utm_source" in err and "fbclid" in err
    assert "global tracker" in err


def test_cli_explain_unwrap(capsys):
    main(["--explain",
          "https://link.zhihu.com/?target=https%3A%2F%2Fexample.com%2F"])
    out, err = capsys.readouterr()
    assert out.strip() == "https://example.com/"
    assert "unwrapped" in err


def test_cli_stdin_mode(capsys, monkeypatch):
    import io
    monkeypatch.setattr("sys.stdin", io.StringIO(
        "https://a.example/?utm_source=x\n"
        "just some prose, no link here\n"
        "https://b.example/?id=2\n"))
    assert main([]) == 0
    out, err = capsys.readouterr()
    lines = out.strip().split("\n")
    assert lines[0] == "https://a.example/"
    assert lines[1] == "just some prose, no link here"
    assert lines[2] == "https://b.example/?id=2"
    assert err == ""  # plain prose passes silently; stdout stays clean


def test_cli_module_runs():
    proc = subprocess.run(
        [sys.executable, "-m", "link_cleaner",
         "https://example.com/?gclid=zzz&id=9"],
        capture_output=True, text=True)
    assert proc.returncode == 0
    assert proc.stdout.strip() == "https://example.com/?id=9"
