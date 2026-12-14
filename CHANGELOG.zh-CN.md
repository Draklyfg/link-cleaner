# 更新日志

[English](CHANGELOG.md) | **简体中文**

本文件记录这个项目所有值得注意的变更。格式参考
[Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循[语义化版本](https://semver.org/lang/zh-CN/)。

## [0.1.2] - 2026-12-14

### 变更

- 小红书规则与 Lua 版对齐：`xiaohongshu.com` / `xhslink.com` 上
  不再删 `xsec_token` 和 `xsec_source`。它们相当于打开笔记的
  通行证，删掉之后链接可能直接打不开；`share_id`、`apptime`、
  `app_platform`、`author_share` 照常砍。
- X / Twitter 规则在 `s`、`t` 之外新增 `a` 和 `cn`，只在
  `x.com` / `twitter.com` 上删——名字太通用，别的站点（包括
  仿冒域名）一律不动。
- TypeStats 快速短语（`tj`）现在只显示今日与累计字数，去掉
  近 7 天一项。

### 新增

- `lua/linkclean.lua`：小企鹅输入法（Fcitx5 for Android）Lua
  扩展版链接净化——上屏即清理、分享文案只留链接、短链原样
  保留、小红书 `xsec_*` 通行证保留。安装方式见 README。

## [0.1.1] - 2026-12-07

### 修复

- 亚马逊规则现在只匹配亚马逊真实的商店域名（及其子域名）。
  此前 `amazon.com.evil.example`、`www.amazon.evil.example`
  这类仿冒主机也会被当成亚马逊删掉 `ref` / `tag`；在那些站点上
  这些参数是正文寻址信息，现在会保留。
- 带尾点的主机名（`www.bilibili.com.`、`mp.weixin.qq.com.`）
  现在与不带尾点时适用同一套规则。此前尾点会让分站点规则静默
  失效——更糟的是，微信文章链接的「完全不动」保护也会失效，
  而它的查询字符串就是文章地址本身。尾点主机上的跳转包装现在
  也能正常解开。链接文本本身仍然逐字节保留，尾点也在。
- 「完全不动」保护现在在解开跳转包装之后同样生效：跳转包装若
  指向微信文章，得到的是原封不动的文章链接，与直接粘贴文章
  链接完全一致。

## [0.1.0] - 2026-12-05

首个版本。

### 新增

- `link-cleaner <url>` 命令，输出清理后的链接；另有 stdin 模式，
  按行清理链接。不是链接的文本原样通过并在 stderr 上给警告；
  输入再奇怪也不会崩。
- 全局追踪参数删除：`utm_*` 一家、广告点击标识（`fbclid`、
  `gclid`、`dclid`、`msclkid`、`yclid`、`twclid`、`li_fat_id`）、
  Instagram 分享标识、Mailchimp / HubSpot 的邮件点击标识。
  匹配不区分大小写。
- 分站点规则：淘宝、天猫、京东、亚马逊（所有地区站点，含推广
  用的 `ref` / `tag`——只在亚马逊删）、YouTube、Bilibili、
  小红书、微博、X/Twitter、抖音。用来定位内容的参数保留：
  Bilibili 的 `?p=`、YouTube 的 `t` 和 `list`、抖音主页链接的
  `sec_uid`。
- 跳转包装解开一层：真实地址在查询参数里的那种——Facebook 和
  Instagram 的链接中转页、Google `/url`、知乎 `/`、YouTube
  `/redirect`、Steam 链接过滤页。目标必须是 http(s) 链接，
  解出来之后还会再清理一遍。
- `--explain` 选项，在 stderr 上逐条报告删掉了哪个参数、命中了
  哪条规则。
- 其余内容逐字节保留：参数顺序、编码、重复的键和 fragment
  一概不改写。
- `mp.weixin.qq.com` 有意完全不动——它的查询字符串是文章的
  地址，不是追踪参数。
- 规则集放在 `rules.py` 里，是带注释的数据，和清理逻辑分开。
- 面向真实粘贴习惯的文本层清理：聊天消息里的链接原地清理
  （正文一个字都不动），粘在末尾的句子标点（包括 。和 ））
  能识别并原样奉还，全角链接能看懂，没写 https:// 的裸域名
  也能原地清理。警告是双语的人话；任何输入都不会吐出报错
  堆栈。
- 测试套件（71 个测试），覆盖每个追踪参数家族、分站点规则、
  解包、保留行为、异常与恶意输入、随机模糊测试、幂等性和
  命令行界面。
- 双语文档（英文 / 简体中文），CI 跑 Python 3.11 / 3.12。
