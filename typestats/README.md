# 打字字数统计 (TypeStats) — Fcitx5 Lua 扩展

记录小企鹅输入法（Fcitx5 for Android）的打字字数，不用装 App、不用 Root。

## 安装

把 `lua/typestats.lua` 放到：

```
/sdcard/Android/data/org.fcitx.fcitx5.android/files/data/lua/imeapi/extensions/
```

重载小企鹅配置（工具栏三点 -> 重载配置，或划掉后台重开）后生效。

## 原理与查看

fcitx5-lua 的 converter：每次上屏文本都会过一遍，数完字数原样返回；
统计写在 `files/data/typestats.txt`（每行「日期 字数 上屏次数」，原子落盘）。

查看：长按逗号键右划进快速短语模式，输入 `tj`，候选显示
「今日 X 字 · 近7天 Y 字 · 累计 Z 字」。

覆盖范围：拼音/五笔/中州韵（Rime）等引擎正常上屏全计；剪贴板面板
粘贴、工具栏上屏是 Android 层直接 commit，绕过 fcitx 核心，不计。

## 为什么不用官方插件 API

服务插件注册功能要绑官方 IPC 服务，其权限是 signature 级，第三方签名
无法注册；且官方 API 没有上屏事件回调。Lua 扩展是官方留的口子，正好够用。
