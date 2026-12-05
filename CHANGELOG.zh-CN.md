# 更新日志

[English](CHANGELOG.md) | **简体中文**

本文件记录这个项目所有值得注意的变更。格式参考
[Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循[语义化版本](https://semver.org/lang/zh-CN/)。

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
