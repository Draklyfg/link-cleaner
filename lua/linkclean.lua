-- 链接净化 (LinkClean) — Fcitx5 Lua extension
-- 安装：把本文件放到
--   /sdcard/Android/data/org.fcitx.fcitx5.android/files/data/lua/imeapi/extensions/
-- 然后重载小企鹅配置（工具栏三点 -> 重载配置，或划掉后台重开）。
-- 作用：上屏文字里含链接时，砍掉追踪参数；
--       整段分享文案（抖音口令等）只保留里面的链接。
-- 短链（b23.tv / v.douyin.com / m.tb.cn / xhslink）本身承载来源信息，
-- 本地砍不掉，原样保留；小红书 xsec_token/xsec_source 是通行证，必须留。

-- 追踪参数黑名单（精确名）
local DROP = {}
for _, k in ipairs({
    "fbclid", "gclid", "msclkid", "igshid", "igsh", "igsi",
    "mc_cid", "mc_eid", "chksm", "scene",
    "spm", "spm_id_from", "spmid", "spm_id",
    "vd_source", "msource", "csource", "bsource", "bbiz",
    "from_source", "from_spmid", "from_module",
    "trackid", "track_id", "unique_k", "bcut_source",
    "buvid", "plat_id", "up_id",
    "app_platform", "app_version", "author_share", "xhsshare",
    "shareRedId", "apptime", "share_id", "track_code", "appuid",
    "exSource", "share_from_user_hidden",
    "si", "feature", "ref_src", "ref_url",
}) do DROP[k:lower()] = true end

-- 追踪参数前缀
local DROP_PREFIX = { "utm_", "share_", "bcut_", "track_" }

-- 永远保留（通行证/功能参数），优先级最高
local KEEP = {}
for _, k in ipairs({ "xsec_token", "xsec_source" }) do KEEP[k] = true end

local function drop_param(key)
    key = key:lower()
    if KEEP[key] then return false end
    if DROP[key] then return true end
    for _, p in ipairs(DROP_PREFIX) do
        if key:sub(1, #p) == p then return true end
    end
    return false
end

-- B站 mid 是 base64 的 UID（带 %3D%3D 填充），微信公众号 mid 是纯数字定位参数，
-- 按值区分：只砍 base64 形态的。
local function clean_url(url)
    -- 先把 #片段 切出来原样保留，清理 query 时不能把它吞掉
    local rest, frag = url:match("^(.-)(#.*)$")
    if not rest then rest, frag = url, "" end
    local base, query = rest:match("^(https?://[^?]+)%?(.*)$")
    if not base then return url end
    -- X/Twitter 的 t= 是分享者 ID、s= 是分享设备，只在这两个域名砍。
    -- 按 host 边界判断，fix.com / notx.com 这类域名不能误伤。
    local host = base:match("^https?://([^/]+)") or ""
    host = host:lower():gsub("^[^@]*@", ""):gsub(":%d+$", "")
    local is_x = host == "x.com" or host:sub(-6) == ".x.com"
        or host == "twitter.com" or host:sub(-12) == ".twitter.com"
    local kept = {}
    for pair in (query .. "&"):gmatch("([^&]*)&") do
        if pair ~= "" then
            local key, val = pair:match("^([^=]+)=?(.*)$")
            local lkey = key:lower()
            local drop = drop_param(key)
            if is_x and (lkey == "t" or lkey == "s" or lkey == "cn" or lkey == "a") then drop = true end
            if lkey == "mid" and val:find("%%3D%%3D$") then drop = true end
            if not drop then kept[#kept + 1] = pair end
        end
    end
    if #kept == 0 then return base .. frag end
    return base .. "?" .. table.concat(kept, "&") .. frag
end

-- 分享文案特征：出现这些词且含链接时，只上屏链接本身
local SHARE_MARKERS = {
    "复制打开抖音", "复制此链接", "打开抖音", "复制打开",
    "打开淘宝", "打开京东", "打开小红书", "打开哔哩哔哩",
    "长按复制", "复制这条信息", "复制这段话",
}

function linkclean_convert(str)
    if not str:find("https?://") then return str end
    -- 找出所有链接并逐个净化（链接以空白或中文标点结尾）
    local cleaned = str:gsub("https?://[^%s<>\"'，。；：、）】》]+", function(u)
        -- 去掉尾部粘连的英文标点
        local trail = u:match("[%.,;:!?%)%]]+$")
        if trail then
            return clean_url(u:sub(1, #u - #trail)) .. trail
        end
        return clean_url(u)
    end)
    for _, m in ipairs(SHARE_MARKERS) do
        if cleaned:find(m, 1, true) then
            local url = cleaned:match("https?://[^%s<>\"'，。；：、）】》]+")
            if url then return url end
        end
    end
    return cleaned
end

ime.register_converter("linkclean_convert", "链接净化")
