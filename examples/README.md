# Examples

**English** | [简体中文](README.zh-CN.md)

Real runs of the tool as shipped (version 0.1.0). Nothing here is
mocked up: each output is what the command actually prints.

## 1. A Taobao link, before and after

```console
$ link-cleaner "https://item.taobao.com/item.htm?id=654321&spm=a1z0d.6639537.1997196601.3&scm=1007.40986.123456.0&utm_source=weixin"
https://item.taobao.com/item.htm?id=654321
```

`spm` records which page block the sharer tapped, `scm` the
recommendation chain that led there, `utm_source` the app it was
shared through. The item is `id=654321`; everything else was about
the sharer, not the product.

## 2. Asking why: --explain

```console
$ link-cleaner --explain "https://www.amazon.com/dp/B0CXYZ1234?tag=deals-20&ref_=cm_sw_r_cp_ud_dp_XYZ&th=1&psc=1"
https://www.amazon.com/dp/B0CXYZ1234?th=1
```

stderr (the cleaned link itself is on stdout):

```
removed tag (amazon tracking parameter)（已删除 tag）
removed ref_ (amazon tracking parameter)（已删除 ref_）
removed psc (amazon tracking parameter)（已删除 psc）
```

`tag` is the affiliate's id — if anyone buys through that link, the
tag owner gets a cut. `th=1` stays: it selects a product variant.

## 3. A whole chat log

Links rarely arrive alone. Pipe the conversation in; the links get
cleaned, the words are not touched — including the full-width
parentheses and the 。 the link is wearing:

```console
$ cat chat.txt
小明：这个视频笑死我了（https://www.bilibili.com/video/BV1GJ411x7h7?p=2&spm_id_from=333.1007.0.0&vd_source=9f8e7d6c）
小红：我看看
小明：歌在这 https://youtu.be/dQw4w9WgXcQ?si=AbCdEfGh&t=42。

$ cat chat.txt | link-cleaner
小明：这个视频笑死我了（https://www.bilibili.com/video/BV1GJ411x7h7?p=2）
小红：我看看
小明：歌在这 https://youtu.be/dQw4w9WgXcQ?t=42。
```

`?p=2` (which part of the video) and `t=42` (start time) survive;
`spm_id_from`, `vd_source` and `si` identified the sharer and are gone.

## 4. A Facebook wrapper

```console
$ link-cleaner "https://l.facebook.com/l.php?u=https%3A%2F%2Fwww.theguardian.com%2Fworld%2F2026%2Fjan%2F05%2Fsome-story%3Futm_source%3Dfacebook%26page%3Dall&h=AT3abc123"
https://www.theguardian.com/world/2026/jan/05/some-story?page=all
```

The real address was sitting inside the wrapper's `u` parameter, with
its own `utm_source` still attached. One level of unwrapping, then a
normal clean.

## 5. No scheme? Still fine

```console
$ link-cleaner "www.xiaohongshu.com/explore/65f2a1b2000000001a02c3d4?xsec_token=ABcd1234xyz%3D&xsec_source=pc_share&share_id=deadbeef&apptime=1700000000"
www.xiaohongshu.com/explore/65f2a1b2000000001a02c3d4?xsec_token=ABcd1234xyz%3D&xsec_source=pc_share
```

A link pasted without its `https://` is cleaned in place and handed
back in the same shape — the tool does not silently rewrite it into a
different form. Note the `xsec_token` / `xsec_source` pair survives:
on Xiaohongshu those are the pass that lets the note open, so only
the share-event parameters (`share_id`, `apptime`) are cut.
