-- 打字字数统计 (TypeStats) — Fcitx5 Lua extension
-- 安装：把本文件放到
--   /sdcard/Android/data/org.fcitx.fcitx5.android/files/data/lua/imeapi/extensions/
-- 然后重载小企鹅配置（工具栏三点 -> 重载配置，或划掉后台重开）。
-- 统计文件：同目录上一级的 typestats.txt（每行 "日期 字数"）。
-- 查看：快速短语模式输入 tj 即可看到今日/累计字数（候选形式，不上屏也行）。

local STATS_FILE = "/sdcard/Android/data/org.fcitx.fcitx5.android/files/data/typestats.txt"

local pending = 0
local pending_day = nil

local function today()
    return os.date("%Y-%m-%d")
end

local function load_stats()
    local stats = {}
    local f = io.open(STATS_FILE, "r")
    if f then
        for line in f:lines() do
            local day, count = line:match("^(%d%d%d%d%-%d%d%-%d%d)%s+(%d+)$")
            if day then stats[day] = tonumber(count) end
        end
        f:close()
    end
    return stats
end

local function flush()
    if pending == 0 then return end
    local stats = load_stats()
    stats[pending_day] = (stats[pending_day] or 0) + pending
    local days = {}
    for day in pairs(stats) do table.insert(days, day) end
    table.sort(days)
    local f = io.open(STATS_FILE, "w")
    if f then
        for _, day in ipairs(days) do
            f:write(string.format("%s %d\n", day, stats[day]))
        end
        f:close()
        pending = 0
    end
end

-- Converter: called on every commit through fcitx core.
-- Count characters, return text unchanged.
function typestats_count(str)
    -- Don't count the tj stats candidate itself if it gets committed.
    if str:find("字 · 累计", 1, true) then return str end
    local n = utf8.len(str) or #str
    local day = today()
    if pending_day ~= day then
        flush()
        pending_day = day
    end
    pending = pending + n
    -- Flush on every commit: the stats file is tiny, and batching would
    -- lose up to 19 chars whenever Android kills the IME process.
    flush()
    return str
end

ime.register_converter("typestats_count", "打字字数统计")

-- QuickPhrase command: type "tj" to see stats as a candidate.
function typestats_show(input)
    flush()
    local stats = load_stats()
    local total = 0
    for _, count in pairs(stats) do total = total + count end
    local t = stats[today()] or 0
    return { string.format("今日 %d 字 · 累计 %d 字", t, total) }
end

ime.register_command("tj", "typestats_show", "打字字数统计", "none", "")
