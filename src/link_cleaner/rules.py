"""The rule set: which query parameters count as tracking, and where.

Everything in this module is data, not logic, so the rules are easy to
audit and easy to argue with. The design principle is *conservative*:
a parameter is only removed when it is widely understood to exist for
tracking or share attribution. If a parameter might carry meaning for
the page itself, it stays.

Three layers, applied in order:

1. GLOBAL_PARAMS / GLOBAL_PREFIXES — trackers that mean the same thing
   on every site (ad-platform click ids, campaign tags).
2. DOMAIN_PARAMS — parameters that are tracking on one site but could
   be meaningful elsewhere. ``ref`` is the classic example: it is an
   affiliate tag on Amazon and a content reference on plenty of other
   sites, so it is only stripped where it is known to be a tag.
3. WRAPPERS — redirect pages whose real destination sits in a query
   parameter (Facebook's link shim, Google's /url, ...).
"""

# ---------------------------------------------------------------------------
# 1. Global trackers
# ---------------------------------------------------------------------------

#: Exact parameter names removed on every site. Matching is
#: case-insensitive: some apps emit ``UTM_SOURCE`` or ``Fbclid``.
GLOBAL_PARAMS = {
    # Campaign tags (Google Analytics and friends).
    "utm_source", "utm_medium", "utm_campaign", "utm_term",
    "utm_content", "utm_id", "utm_name",
    # Ad-platform click identifiers. These are per-click fingerprints:
    # whoever gets the link can see which ad, and often which person,
    # it came from.
    "fbclid",    # Facebook
    "gclid",     # Google Ads
    "dclid",     # DoubleClick
    "msclkid",   # Microsoft Advertising
    "yclid",     # Yandex
    "twclid",    # X / Twitter ads
    "li_fat_id",  # LinkedIn
    "igshid",    # Instagram share sheet (older links)
    "igsh",      # Instagram share sheet (current links)
    # Email-marketing click ids.
    "mc_cid", "mc_eid",          # Mailchimp
    "_hsenc", "_hsmi",           # HubSpot
    "vero_id",                   # Vero
    "oly_anon_id", "oly_enc_id",  # Olytics
    # Misc fingerprint / referral tokens seen in the wild.
    "rb_clickid",
    "guccounter", "guce_referrer", "guce_referrer_sig",  # Yahoo consent flow
}

#: Name prefixes removed on every site. Anything starting with one of
#: these is a campaign tag by construction.
GLOBAL_PREFIXES = (
    "utm_",   # any utm_* variant, including vendor-specific ones
    "pk_",    # Matomo campaign parameters (pk_campaign, pk_kwd, ...)
)

# ---------------------------------------------------------------------------
# 2. Per-domain trackers
# ---------------------------------------------------------------------------

#: Maps a domain (matched against the host and all its subdomains) to
#: parameter names that are tracking *on that site*.
DOMAIN_PARAMS = {
    # Taobao / Tmall share links grow a long tail: spm encodes the exact
    # page block the sharer tapped, scm the recommendation chain.
    "taobao.com": {"spm", "scm", "abtest", "acm", "ns", "app_pvid"},
    "tmall.com": {"spm", "scm", "abtest", "acm", "ns", "app_pvid"},
    # JD share / promotion links.
    "jd.com": {"cu", "pcdl", "jingfen", "union_lens"},
    # YouTube share sheet: si is a share id tied to the sharer,
    # feature marks which surface produced the link. Playback
    # parameters (t, list, index) are meaningful and stay.
    "youtube.com": {"si", "feature"},
    "youtu.be": {"si", "feature"},
    # Bilibili: spm_id_from and vd_source identify the sharing user;
    # the share_* family and seid describe the share event. The video
    # itself is addressed by the path and ?p= (page), which stay.
    "bilibili.com": {
        "spm_id_from", "vd_source", "seid", "unique_k",
        "share_source", "share_medium", "share_plat",
        "share_session_id", "share_tag", "from_source", "from_spmid",
        "is_story_h5", "timestamp",
    },
    "b23.tv": {
        "spm_id_from", "vd_source", "seid", "unique_k",
        "share_source", "share_medium", "share_plat",
        "share_session_id", "share_tag",
    },
    # Xiaohongshu: apptime / share_id and friends describe the share
    # event and go. xsec_token / xsec_source deliberately stay: they
    # act as an access pass for the note, and a link stripped of them
    # can fail to open at all — a working link beats a shorter one.
    "xiaohongshu.com": {
        "share_id", "apptime", "app_platform", "author_share",
    },
    "xhslink.com": {
        "share_id", "apptime", "app_platform", "author_share",
    },
    # Weibo in-app shares.
    "weibo.com": {"luicode", "wm", "fromlog"},
    "weibo.cn": {"luicode", "wm", "fromlog"},
    # X / Twitter share sheet: s, t, a and cn are share attribution.
    # The names are far too generic to touch anywhere else, so they
    # are stripped on these two domains only.
    "twitter.com": {"s", "t", "a", "cn"},
    "x.com": {"s", "t", "a", "cn"},
    # Douyin share links: u_code identifies the sharer, did/iid the
    # device and install. sec_uid is *not* listed: on profile links it
    # is the address of the profile itself.
    "douyin.com": {
        "u_code", "did", "iid", "with_sec_did", "from_aid",
        "life_from_h5", "app", "activity_info",
    },
    "iesdouyin.com": {
        "u_code", "did", "iid", "with_sec_did", "from_aid",
        "life_from_h5", "app", "activity_info",
    },
}

#: ``ref`` and friends are affiliate tags on Amazon in every locale,
#: but content parameters on other sites, so Amazon gets its own rule
#: keyed on Amazon's real storefront domains (and their subdomains).
#: Matching by domain suffix — never by "the host mentions amazon" —
#: keeps lookalike hosts such as ``amazon.com.evil.example`` or
#: ``www.amazon.evil.example`` from being treated as Amazon: on those,
#: ``ref`` may be a genuine content parameter and must stay.
AMAZON_DOMAINS = {
    "amazon.com", "amazon.ca", "amazon.com.mx", "amazon.com.br",
    "amazon.co.uk", "amazon.de", "amazon.fr", "amazon.it",
    "amazon.es", "amazon.nl", "amazon.pl", "amazon.se", "amazon.ie",
    "amazon.com.be", "amazon.cn", "amazon.co.jp", "amazon.in",
    "amazon.sg", "amazon.com.au", "amazon.ae", "amazon.sa",
    "amazon.com.tr", "amazon.co.za", "amazon.eg",
}
AMAZON_PARAMS = {"ref", "ref_", "tag", "linkcode", "camp", "creative",
                 "creativeasin", "ascsubtag", "psc", "smid"}

# ---------------------------------------------------------------------------
# 3. Redirect wrappers
# ---------------------------------------------------------------------------

#: Maps (domain, path) to the query parameter holding the real URL.
#: Only one level is unwrapped: a wrapper pointing at another wrapper
#: is left alone after the first hop, and the unwrapped value must be
#: an http(s) URL or it is not trusted.
WRAPPERS = {
    ("l.facebook.com", "/l.php"): "u",
    ("lm.facebook.com", "/l.php"): "u",
    ("l.instagram.com", "/"): "u",
    ("www.google.com", "/url"): "q",
    ("link.zhihu.com", "/"): "target",
    ("www.youtube.com", "/redirect"): "q",
    ("steamcommunity.com", "/linkfilter/"): "u",
}

#: Hosts whose article URLs are *addressed* by their query string.
#: On mp.weixin.qq.com, mid/idx/sn are not tracking — they are the
#: article's address; removing them breaks the link. These hosts are
#: therefore left completely untouched (documented in the README).
HANDS_OFF_HOSTS = {"mp.weixin.qq.com"}
