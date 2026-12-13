# 打字字数统计 (TypeStats)

记录小企鹅输入法（Fcitx5 for Android）的打字字数。两种实现，任选其一：

## Lua 扩展版（推荐，`lua/typestats.lua`）

不用装 App、不用 Root。把 `typestats.lua` 放到：

```
/sdcard/Android/data/org.fcitx.fcitx5.android/files/data/lua/imeapi/extensions/
```

重载小企鹅配置后生效。原理是 fcitx5-lua 的 converter：每次上屏文本
都会过一遍，数完字数原样返回；统计写在 `files/data/typestats.txt`
（每行「日期 字数 上屏次数」，原子落盘）。

查看：长按逗号键右划进快速短语模式，输入 `tj`，候选显示
「今日 X 字 · 近7天 Y 字 · 累计 Z 字」。

覆盖范围：拼音/五笔/中州韵（Rime）等引擎正常上屏全计；剪贴板面板
粘贴、工具栏上屏是 Android 层直接 commit，绕过 fcitx 核心，不计。

## LSPosed 模块版（全覆盖）

作用域只勾 `org.fcitx.fcitx5.android`，hook
`FcitxInputMethodService.commitText` 这个上屏总出口计数，粘贴也计
（≥50 字一次上屏单独统计）。计数经 ContentProvider 汇报给模块 App
存储（校验调用方包名），打开模块 App 看今日/累计/近 7 天，可一键清空。

构建：纯 Java，Xposed API 82（compileOnly），Gradle assembleRelease 后签名。

## 为什么不用小企鹅官方插件 API

服务插件注册功能要绑官方 IPC 服务，其权限是 signature 级，第三方签名
无法注册；且官方 API 没有上屏事件回调。数据插件（词库/引擎）不受此限，
任何人可发布。Lua 扩展是官方留的口子，正好够用。
