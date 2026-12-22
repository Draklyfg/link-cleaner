# link-cleaner

**English** | [简体中文](README.zh-CN.md)

[![CI](https://github.com/Draklyfg/link-cleaner/actions/workflows/ci.yml/badge.svg)](https://github.com/Draklyfg/link-cleaner/actions/workflows/ci.yml)

**Share the link, not the tracking that rode in on it.**

Copy a link out of a shopping app, a social feed or a video app and it
usually drags a long tail behind it:

```
https://item.taobao.com/item.htm?id=654321&spm=a1z0d.6639537.1997196601.3&scm=1007.40986.123456.0&utm_source=weixin
```

That tail — `spm`, `utm_*`, `fbclid`, `vd_source` and friends — is not
part of the address. It records where the link was shared from, which
ad or post it came through, and often *who* shared it. Forward the link
and you forward all of that. `link-cleaner` cuts the tail off:

```
https://item.taobao.com/item.htm?id=654321
```

It runs entirely on your machine. No network, no account, nothing is
sent anywhere — it is a small text tool, not a service.

## Install

```sh
python3 -m venv .venv
.venv/bin/pip install .
```

Requires Python 3.11+. There are no runtime dependencies; the standard
library does everything.

## Usage

Clean one link:

```console
$ link-cleaner "https://www.bilibili.com/video/BV1GJ411x7h7?p=2&spm_id_from=333.1007.0.0&vd_source=9f8e7d6c5b4a&share_source=COPY"
https://www.bilibili.com/video/BV1GJ411x7h7?p=2
```

(The `?p=2` stays: it picks which part of the video to open. Only the
share tracking goes.)

Clean a stream of links, one per line — handy after pasting a whole
chat export or a list of bookmarks:

```console
$ cat links.txt | link-cleaner
```

And the input does not have to be a bare link. Paste a whole chat
message and only the link inside it is cleaned — the words around it
come back exactly as they went in, punctuation included:

```console
$ link-cleaner "看这个（https://www.bilibili.com/video/BV1GJ411x7h7?p=2&spm_id_from=333.1007.0.0&vd_source=9f8e7d6c）"
看这个（https://www.bilibili.com/video/BV1GJ411x7h7?p=2）
```

Real pasted input is messy, so the tool meets it halfway:

- **Trailing punctuation** stuck to a link (`.`, `!`, `。`, `）`, ...)
  is recognised as sentence punctuation, not as part of the address,
  and handed back untouched.
- **Full-width links** (ｈｔｔｐｓ：／／...) are understood and come
  back in normal half-width form.
- **A missing scheme** is fine: a bare `www.example.com/watch?...`
  line is cleaned in place and returned in the same shape.
- **Prose is never altered.** Lines without links pass through
  byte-for-byte; if something looks like a link but cannot be parsed,
  it is left alone and you get a plain-language warning (in English
  and Chinese) saying so. Nothing ever produces a traceback.

Not sure what it will take off? Ask:

```console
$ link-cleaner --explain "https://www.amazon.com/dp/B0CXYZ1234?tag=deals-20&ref_=cm_sw_r_cp_ud_dp_XYZ&th=1&psc=1"
https://www.amazon.com/dp/B0CXYZ1234?th=1
```

with the explanation on stderr, so it never pollutes the output:

```
removed tag (amazon tracking parameter)
removed ref_ (amazon tracking parameter)
removed psc (amazon tracking parameter)
```

Links that are not URLs at all pass through unchanged, with a warning
on stderr. The tool never edits a link in place and never rewrites
anything it was not asked to remove — see the guarantees below.

## What gets removed

**Everywhere:**

- `utm_*` campaign tags (`utm_source`, `utm_medium`, ...)
- Ad click ids: `fbclid` (Facebook), `gclid` / `gbraid` / `wbraid` /
  `dclid` (Google), `msclkid` (Microsoft), `yclid`, `twclid`,
  `ttclid`, `li_fat_id`
- Instagram share ids (`igshid`, `igsh`), Mailchimp and HubSpot email
  click ids, and a handful of other known fingerprint tokens

**On specific sites**, parameters that are tracking there but could
mean something elsewhere:

- Taobao / Tmall: `spm`, `scm`, ...
- Amazon (all locales): `ref`, `ref_`, `tag`, `linkCode`, ... — `ref`
  is *only* removed on Amazon. On other sites `ref` can be a genuine
  content reference, so it stays.
- YouTube: the `si` share id and `feature` (playback parameters like
  `t` and `list` stay)
- Bilibili: `spm_id_from`, `vd_source`, the `share_*` family
  (`?p=` for multi-part videos stays)
- Xiaohongshu: `share_id`, `apptime`, `app_platform`,
  `author_share`. `xsec_token` and `xsec_source` deliberately stay:
  they act as an access pass for the note, and a link stripped of
  them can fail to open at all.
- Weibo, X/Twitter (`s`, `t`, `a`, `cn` — stripped on `x.com` /
  `twitter.com` only; names that generic mean something elsewhere),
  Douyin (`u_code`, device ids;
  `sec_uid` stays — on a profile link it *is* the address)

**Redirect wrappers** are unwrapped one level when the real address
sits in a query parameter — Facebook's `l.facebook.com/l.php?u=`,
Google's `google.com/url?q=`, Zhihu's `link.zhihu.com/?target=`,
YouTube's `/redirect`, Instagram's `l.instagram.com`, Steam's link
filter. The unwrapped address is then cleaned like any other link.

## Guarantees and deliberate choices

- **Byte-for-byte preservation.** The cleaner only drops whole
  parameters. What remains keeps its original order, encoding,
  duplicate keys and `#fragment`, character for character.
- **Conservative by default.** A parameter is removed only when it is
  widely understood to exist for tracking. When in doubt, it stays —
  a cleaned link that lands on the wrong page is worse than a long one.
- **WeChat articles are untouched.** On `mp.weixin.qq.com` the query
  string (`mid`, `idx`, `sn`, ...) is the article's address, not
  tracking; removing it would break the link, so the whole host is
  left alone.
- **Fragments are kept.** Some apps stash state in the `#...` part;
  link-cleaner does not touch it.
- **Short links can't be expanded offline.** `b23.tv`, `t.co`,
  `xhslink.com` and friends only reveal their destination by visiting
  them, which would mean sending your links to a server. Their own
  tracking parameters are still stripped; the redirect itself is left
  for your browser.
- **One level of unwrapping.** A wrapper wrapped in a wrapper gets
  unwrapped once, so behaviour stays predictable.

## Lua edition for Fcitx5 on Android

If you type with Fcitx5 (小企鹅输入法) on Android, the same idea can
run inside the keyboard, so links are cleaned at the moment you send
them instead of after the fact. Two small Lua extensions live in this
repository:

- **`lua/linkclean.lua`** — link cleaning as a converter. Whenever
  committed text contains a link, its tracking parameters are cut
  before the text lands. A whole share blurb (the "复制打开抖音……"
  kind) is reduced to just the link inside it. Short links
  (`b23.tv`, `v.douyin.com`, `m.tb.cn`, `xhslink.com`) carry their
  source information in the short code itself, which cannot be cut
  locally, so they pass through unchanged; and Xiaohongshu's
  `xsec_token` / `xsec_source` are kept, same as in the Python
  rules — they are the pass that lets the note open.
- **`typestats/lua/typestats.lua`** — a typing counter. It counts
  the characters you commit and shows today's and the all-time
  total when you type `tj` in quick-phrase mode. Details are in
  [typestats/README.md](typestats/README.md) (Chinese).

Install either file by copying it to

```
/sdcard/Android/data/org.fcitx.fcitx5.android/files/data/lua/imeapi/extensions/
```

then reload the Fcitx5 configuration (toolbar ⋮ → reload config, or
swipe the app away and reopen it). No root, no extra app; everything
stays on the phone.

## Development

```sh
.venv/bin/pip install -e . pytest
.venv/bin/python -m pytest -q
```

The rule set lives in `src/link_cleaner/rules.py` as commented data —
if you find a tracker it misses, that file is the place to argue with.
See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE).
