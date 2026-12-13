# 打字字数统计 (TypeStats) — LSPosed module

记录小企鹅输入法（Fcitx5 for Android）的打字字数：今日/累计/近 7 天，
粘贴的长文本单独计。

- 作用域只勾 `org.fcitx.fcitx5.android`，hook
  `FcitxInputMethodService.commitText` 这个上屏总出口计数。
- 计数经 ContentProvider 汇报给模块 App 存储（校验调用方包名），
  打开模块 App 即可看统计，可一键清空。
- 为什么不用小企鹅官方插件 API：服务插件的 IPC 权限是 signature 级，
  第三方签名无法注册；且官方 API 没有上屏事件回调。

构建：纯 Java，Xposed API 82（compileOnly），Gradle assembleRelease 后签名。
