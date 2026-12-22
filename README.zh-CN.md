# link-cleaner

[English](README.md) | **简体中文**

[![CI](https://github.com/Draklyfg/link-cleaner/actions/workflows/ci.yml/badge.svg)](https://github.com/Draklyfg/link-cleaner/actions/workflows/ci.yml)

**分享链接本身，别把跟着它一起来的追踪参数也分享出去。**

从购物 App、社交平台、视频 App 里复制出来的链接，后面通常拖着
一条长长的尾巴：

```
https://item.taobao.com/item.htm?id=654321&spm=a1z0d.6639537.1997196601.3&scm=1007.40986.123456.0&utm_source=weixin
```

这条尾巴——`spm`、`utm_*`、`fbclid`、`vd_source` 之类——不是链接
地址的一部分。它记录的是这个链接从哪儿分享出来的、经过了哪条
广告或哪条帖子，很多时候还包括**是谁分享的**。你转发链接，就等于
把这些也一并转发了。`link-cleaner` 干的事就是把尾巴剪掉：

```
https://item.taobao.com/item.htm?id=654321
```

它完全在本机运行。不联网、不要账号、什么都不往外发——它是个
小小的文本工具，不是一个服务。

## 安装

```sh
python3 -m venv .venv
.venv/bin/pip install .
```

需要 Python 3.11+。没有运行时依赖，标准库就能干完所有活。

## 用法

清理一条链接：

```console
$ link-cleaner "https://www.bilibili.com/video/BV1GJ411x7h7?p=2&spm_id_from=333.1007.0.0&vd_source=9f8e7d6c5b4a&share_source=COPY"
https://www.bilibili.com/video/BV1GJ411x7h7?p=2
```

（`?p=2` 留着：它表示打开视频的第 2 分 P。去掉的只是分享追踪
参数。）

按行清理一串链接——粘贴一整段聊天记录或一份书签列表时很顺手：

```console
$ cat links.txt | link-cleaner
```

而且输入不必是光秃秃的链接。把一整条聊天消息粘进来，只有里面
的链接会被清理——周围的文字原样返回，标点也不动：

```console
$ link-cleaner "看这个（https://www.bilibili.com/video/BV1GJ411x7h7?p=2&spm_id_from=333.1007.0.0&vd_source=9f8e7d6c）"
看这个（https://www.bilibili.com/video/BV1GJ411x7h7?p=2）
```

真实粘贴进来的东西总是乱糟糟的，所以这个工具会往前迎一步：

- **粘在链接末尾的标点**（`.`、`!`、`。`、`）` 等）会被认作
  句子的标点，而不是地址的一部分，原样奉还。
- **全角链接**（ｈｔｔｐｓ：／／……）能识别，返回时是正常的
  半角形式。
- **丢了开头的 https:// 也没关系**：一行光秃秃的
  `www.example.com/watch?...` 会原地清理，再按原来的样子返回。
- **正文一个字都不动。** 没有链接的行逐字节通过；某行看着像
  链接但解析不了，就原样保留，并给你一条说人话的警告（中英
  双语）。任何输入都不会让它吐出报错堆栈。

想先弄清楚它到底会摘掉什么，可以加 `--explain`：

```console
$ link-cleaner --explain "https://www.amazon.com/dp/B0CXYZ1234?tag=deals-20&ref_=cm_sw_r_cp_ud_dp_XYZ&th=1&psc=1"
https://www.amazon.com/dp/B0CXYZ1234?th=1
```

解释打在 stderr 上，不会污染输出：

```
removed tag (amazon tracking parameter)
removed ref_ (amazon tracking parameter)
removed psc (amazon tracking parameter)
```

根本不是链接的文本会原样通过，并在 stderr 上给一条警告。这个
工具不会原地改你的链接，也不会动它没打算删的任何东西——具体
保证见下面。

## 会删掉什么

**所有网站上都删：**

- `utm_*` 活动标签（`utm_source`、`utm_medium` 等）
- 广告点击标识：`fbclid`（Facebook）、`gclid` / `gbraid` / `wbraid` /
  `dclid`（Google）、`msclkid`（微软）、`yclid`、`twclid`、
  `ttclid`、`li_fat_id`
- Instagram 分享标识（`igshid`、`igsh`）、Mailchimp 和 HubSpot 的
  邮件点击标识，以及其它一些已知的指纹型 token

**只在特定站点删**（这些参数在别的站点可能有正经含义）：

- 淘宝 / 天猫：`spm`、`scm` 等
- 亚马逊（所有地区站点）：`ref`、`ref_`、`tag`、`linkCode` 等——
  `ref` **只在亚马逊删**。在别的站点上 `ref` 可能是正经的内容
  引用，所以保留。
- YouTube：分享标识 `si` 和 `feature`（`t`、`list` 这类播放
  参数保留）
- Bilibili：`spm_id_from`、`vd_source`、`share_*` 一家（多分 P
  视频的 `?p=` 保留）
- 小红书：`share_id`、`apptime`、`app_platform`、`author_share`。
  `xsec_token` 和 `xsec_source` 有意保留：它们相当于打开笔记的
  通行证，删掉之后链接可能直接打不开。
- 微博、X/Twitter（`s`、`t`、`a`、`cn`——只在 `x.com` /
  `twitter.com` 上删；这么通用的名字在别的站点可能有正经含义）、
  抖音（`u_code` 和设备标识；
  `sec_uid` 保留——在主页链接里它就是地址本身）

**跳转包装会解开一层**：真实地址藏在查询参数里的那种——
Facebook 的 `l.facebook.com/l.php?u=`、Google 的
`google.com/url?q=`、知乎的 `link.zhihu.com/?target=`、YouTube
的 `/redirect`、Instagram 的 `l.instagram.com`、Steam 的链接
过滤页。解出来的地址会再按普通链接清理一遍。

## 保证与有意为之的选择

- **逐字节保留。** 清理器只整段丢弃参数。剩下的部分——顺序、
  编码、重复的键、`#` 后面的 fragment——一个字符都不动。
- **默认保守。** 只有公认是为追踪而存在的参数才会被删。拿不准
  的就留着——清理完跳错页面，比链接长一点糟糕得多。
- **微信公众号文章完全不动。** 在 `mp.weixin.qq.com` 上，查询
  字符串（`mid`、`idx`、`sn` 等）就是文章的地址，不是追踪；
  删掉链接就坏了，所以整个域名都放过。
- **fragment 保留。** 有些 App 会把状态放在 `#...` 里，
  link-cleaner 不碰它。
- **短链接没法离线展开。** `b23.tv`、`t.co`、`xhslink.com` 这类
  链接只有真正访问一次才知道跳去哪儿，而那意味着把你的链接发
  给服务器。它们自带的追踪参数照样会删，跳转本身留给你浏览器
  处理。
- **只解一层包装。** 包装里再套一层包装的，只解最外面一层，
  行为保持可预期。

## Lua 版（安卓小企鹅输入法）

如果你在安卓上用小企鹅输入法（Fcitx5），同样的思路可以塞进
键盘里：链接在上屏的那一刻就清理好，不用事后补救。仓库里有
两个小小的 Lua 扩展：

- **`lua/linkclean.lua`**——链接净化，挂在 converter 上。上屏
  文字里只要含链接，追踪参数会在文字落地之前被砍掉；整段分享
  文案（「复制打开抖音……」那种）只保留里面的链接本身。短链
  （`b23.tv`、`v.douyin.com`、`m.tb.cn`、`xhslink`）的来源信息
  就藏在短码里，本地砍不掉，原样保留；小红书的 `xsec_token` /
  `xsec_source` 和 Python 版规则一致，必须留——那是打开笔记的
  通行证。
- **`typestats/lua/typestats.lua`**——打字字数统计。数你上屏的
  字数，在快速短语模式输入 `tj` 就能看今日和累计。细节见
  [typestats/README.md](typestats/README.md)。

安装：把文件放到

```
/sdcard/Android/data/org.fcitx.fcitx5.android/files/data/lua/imeapi/extensions/
```

然后重载小企鹅配置（工具栏三点 → 重载配置，或划掉后台重开）。
不用 Root、不用装 App，数据全留在手机本地。

## 开发

```sh
.venv/bin/pip install -e . pytest
.venv/bin/python -m pytest -q
```

规则集在 `src/link_cleaner/rules.py` 里，是带注释的数据——
发现漏掉的追踪参数，就去那个文件里讲道理。见
[CONTRIBUTING.md](CONTRIBUTING.zh-CN.md)。

## 许可证

MIT，见 [LICENSE](LICENSE)。
