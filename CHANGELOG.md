# Changelog

**English** | [简体中文](CHANGELOG.zh-CN.md)

All notable changes to this project are documented in this file. The
format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic
Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.3] - 2026-12-21

### Fixed

- Packaging metadata moved to the current SPDX license form
  before setuptools drops the old table form in February 2027.
- Host matching now follows the host a browser would actually open.
  A backslash ends the authority, so
  `https://evil.example\@www.amazon.com/...` is no longer read as
  Amazon (its `ref` is content and stays), a real Bilibili host
  written that way is recognised again, and backslash wrappers
  unwrap. Percent-encoded hosts (`www%2ebilibili%2ecom`) and dot
  lookalikes (`www。bilibili。com`) match the same rules as the plain
  host, WeChat hands-off protection included. The link text itself
  is still preserved as pasted.
- Links no browser would open -- a port out of range or not numeric,
  spaces in the host, empty host labels -- are now left alone with a
  warning instead of being "cleaned" as if they were fine.
- Redirect unwrapping validates the decoded target. A wrapper
  pointing at a hostless, space- or newline-carrying "URL" is left
  untouched rather than emitting a broken or multi-line link;
  harmless spaces around a real target are trimmed.
- `pk_*` is no longer stripped wholesale: `pk_id` and friends are
  content identifiers on plenty of sites. Only the campaign names
  Matomo actually defines (`pk_campaign`, `mtm_source`, ...) go.
- Amazon `smid` stays: it names the seller whose offer the page
  shows, so removing it could change the price and seller the
  recipient lands on.
- Full-width characters inside an otherwise ASCII link are data
  (a search term, say) and are now kept byte-for-byte; only a link
  that is full-width from the scheme onwards is folded to ASCII.
- Empty query pairs no longer leave a dangling `?` or `&&` behind
  after a removal, bare domains with a trailing-dot host
  (`www.bilibili.com./video/...`) are recognised, and `--explain`
  now says so when there is nothing to remove.

### Added

- Google `gbraid` / `wbraid` and TikTok `ttclid` click ids, and
  Matomo `mtm_*` campaign names, join the global tracker list.

## [0.1.2] - 2026-12-14

### Changed

- Xiaohongshu rules aligned with the Lua edition: `xsec_token` and
  `xsec_source` are no longer removed on `xiaohongshu.com` /
  `xhslink.com`. They act as an access pass for the note, and a link
  stripped of them can fail to open; `share_id`, `apptime`,
  `app_platform` and `author_share` are still cut.
- X / Twitter rules now also remove `a` and `cn` next to `s` and
  `t`, on `x.com` / `twitter.com` only — the names are too generic
  to touch on any other site, lookalike hosts included.
- TypeStats quick-phrase output (`tj`) now shows today's and the
  all-time total only; the last-7-days figure is gone.

### Added

- `lua/linkclean.lua`: link cleaning as a Fcitx5 for Android Lua
  extension — links are cleaned as they are committed, share blurbs
  are reduced to the link itself, short links pass through
  unchanged, and Xiaohongshu's `xsec_*` pass is kept. See the README
  for installation.

## [0.1.1] - 2026-12-07

### Fixed

- Amazon rules now match only Amazon's real storefront domains (and
  their subdomains). Lookalike hosts such as
  `amazon.com.evil.example` or `www.amazon.evil.example` previously
  had `ref` / `tag` stripped as if they were Amazon; on those hosts
  the parameters are content and now stay.
- Fully-qualified hostnames with a trailing dot (`www.bilibili.com.`,
  `mp.weixin.qq.com.`) now match the same rules as the bare host.
  Before, the dot silently disabled per-domain rules — and, worse,
  disabled the hands-off protection for WeChat article URLs, whose
  query string is the article's address. Redirect wrappers on
  trailing-dot hosts unwrap again too. The URL text itself is still
  preserved byte-for-byte, dot included.
- The hands-off protection now also applies after unwrapping: a
  redirect wrapper pointing at a WeChat article yields the article
  URL untouched, exactly like a direct link to it.

## [0.1.0] - 2026-12-05

First release.

### Added

- `link-cleaner <url>` command that prints the cleaned URL, plus a
  stdin mode that cleans one URL per line. Non-URL lines pass through
  unchanged with a warning on stderr; the tool never crashes on
  malformed input.
- Global tracker removal: the `utm_*` family, ad click ids
  (`fbclid`, `gclid`, `dclid`, `msclkid`, `yclid`, `twclid`,
  `li_fat_id`), Instagram share ids, and Mailchimp / HubSpot email
  click ids. Matching is case-insensitive.
- Per-domain rules for Taobao, Tmall, JD, Amazon (all locales —
  including the affiliate `ref` / `tag` parameters, which are removed
  *only* there), YouTube, Bilibili, Xiaohongshu, Weibo, X/Twitter and
  Douyin. Parameters that address content (`?p=` on Bilibili, `t` and
  `list` on YouTube, `sec_uid` on Douyin profile links) are kept.
- One-level unwrapping of redirect wrappers whose destination sits in
  a query parameter: Facebook and Instagram link shims, Google `/url`,
  Zhihu `/`, YouTube `/redirect`, Steam link filter. The target must
  be an http(s) URL, and it is cleaned after unwrapping.
- `--explain` flag reporting each removed parameter and the rule that
  caught it, on stderr.
- Byte-for-byte preservation of everything else: parameter order,
  encoding, duplicate keys and fragments are never rewritten.
- `mp.weixin.qq.com` is deliberately left untouched — its query
  string is the article's address, not tracking.
- The rule set lives in `rules.py` as commented data, separate from
  the cleaning logic.
- Text-layer cleaning for input the way people actually paste it:
  links inside chat messages are cleaned in place (prose is never
  altered), trailing sentence punctuation (including 。 and ）) is
  recognised and handed back, full-width links are understood, and
  bare domains without a scheme are cleaned in place. Warnings are
  plain-language and bilingual; no input produces a traceback.
- Test suite (71 tests) covering each tracker family, per-domain
  rules, unwrapping, preservation, malformed and hostile input,
  randomised fuzzing, idempotence and the CLI.
- Bilingual documentation (English / 简体中文) and CI on Python
  3.11 / 3.12.
