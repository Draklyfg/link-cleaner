# 示例

[English](README.md) | **简体中文**

这里都是工具发布版本（0.1.0）的真实运行结果，没有摆拍：每段
输出都是命令实际打印出来的。

## 1. 一条淘宝链接，清理前后

```console
$ link-cleaner "https://item.taobao.com/item.htm?id=654321&spm=a1z0d.6639537.1997196601.3&scm=1007.40986.123456.0&utm_source=weixin"
https://item.taobao.com/item.htm?id=654321
```

`spm` 记录分享者点的是页面上哪个区块，`scm` 是把他引到这件
商品的推荐链路，`utm_source` 是从哪个 App 分享出来的。商品
本身只有 `id=654321`，其余的全是关于分享者的，不是关于商品的。

## 2. 问清楚删了什么：--explain

```console
$ link-cleaner --explain "https://www.amazon.com/dp/B0CXYZ1234?tag=deals-20&ref_=cm_sw_r_cp_ud_dp_XYZ&th=1&psc=1"
https://www.amazon.com/dp/B0CXYZ1234?th=1
```

stderr 上的解释（清理后的链接本身在 stdout 上）：

```
removed tag (amazon tracking parameter)（已删除 tag）
removed ref_ (amazon tracking parameter)（已删除 ref_）
removed psc (amazon tracking parameter)（已删除 psc）
```

`tag` 是推广者的 id——有人通过这条链接下单，tag 的主人能
拿到分成。`th=1` 留下：它选的是商品规格。

## 3. 一整段聊天记录

链接很少单独出现。把对话整个管道进来：链接被清理，文字一个
字都不动——包括链接外面包着的全角括号和句号：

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

`?p=2`（视频第几 P）和 `t=42`（起始时间）活了下来；
`spm_id_from`、`vd_source` 和 `si` 标明的是分享者是谁，删掉。

## 4. Facebook 的跳转包装

```console
$ link-cleaner "https://l.facebook.com/l.php?u=https%3A%2F%2Fwww.theguardian.com%2Fworld%2F2026%2Fjan%2F05%2Fsome-story%3Futm_source%3Dfacebook%26page%3Dall&h=AT3abc123"
https://www.theguardian.com/world/2026/jan/05/some-story?page=all
```

真实地址藏在包装的 `u` 参数里，还带着自己的 `utm_source`。
解开一层，再正常清理一遍。

## 5. 没有 https:// 也行

```console
$ link-cleaner "www.xiaohongshu.com/explore/65f2a1b2000000001a02c3d4?xsec_token=ABcd1234xyz%3D&xsec_source=pc_share&share_id=deadbeef&apptime=1700000000"
www.xiaohongshu.com/explore/65f2a1b2000000001a02c3d4?xsec_token=ABcd1234xyz%3D&xsec_source=pc_share
```

粘贴时丢了 `https://` 的链接会原地清理，再按原来的样子交
回来——工具不会自作主张把它改写成另一种形式。注意
`xsec_token` / `xsec_source` 这一对留下来了：在小红书上它们是
打开笔记的通行证，所以只砍 `share_id`、`apptime` 这类分享事件
参数。
