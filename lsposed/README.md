# 剪贴板净化 (ClipClean) — LSPosed module

把 link-cleaner 的规则搬进剪贴板：购物/云盘软件往剪贴板写口令垃圾时拦截，
链接里的追踪参数（淘宝 spm、B站 vd_source、小红书 xsec_token 等）自动去掉。

- 写侧：作用域 App（淘宝/京东/拼多多/闲鱼/抖音/小红书/B站/微博/网盘等）
  写剪贴板时清理，纯口令营销文案直接丢弃。
- 读侧：把小企鹅/Gboard 加进作用域，粘贴时再清理一遍兜底。
- 规则移植自本仓库 `src/link_cleaner/rules.py`（保守原则：只删公认的追踪/
  分享归因参数；微信公众号等靠查询串寻址的链接不动）。

构建：纯 Java，Xposed API 82（compileOnly），Gradle assembleRelease 后签名。
