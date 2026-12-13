-- 打字字数统计 (TypeStats) — Fcitx5 Lua extension
-- 安装：把本文件放到
--   /sdcard/Android/data/org.fcitx.fcitx5.android/files/data/lua/imeapi/extensions/
-- 然后重载小企鹅配置（工具栏三点 -> 重载配置，或划掉后台重开）。
-- 统计文件：files/data/typestats.txt（每行 "日期 字数 上屏次数"）。
-- 查看：长按逗号键右划进快速短语模式，输入 tj。

local STATS_FILE = "/sdcard/Android/data/org.fcitx.fcitx5.android/files/data/typestats.txt"
local TMP_FILE = STATS_FILE .. ".tmp"

local function today()
    return os.date("%Y-%m-%d")
end

-- Count UTF-8 characters; tolerant of invalid sequences
-- (utf8.len returns nil on invalid input, byte count would overcount).
local function char_count(str)
    local n = utf8.len(str)
    if n then return n end
    local _, count = str:gsub("[^\128-\193]", "")
    return count
end

-- In-memory stats, loaded once: stats[day] = {chars=, commits=}
local stats = {}
do
    local f = io.open(STATS_FILE, "r")
    if f then
        for line in f:lines() do
            local day, chars, commits =
                line:match("^(%d%d%d%d%-%d%d%-%d%d)%s+(%d+)%s*(%d*)$")
            if day then
                stats[day] = { chars = tonumber(chars),
                               commits = tonumber(commits) or 0 }
            end
        end
        f:close()
    end
end

-- Atomic write (tmp + rename) so a killed IME process can't corrupt the file.
local function save()
    local days = {}
    for day in pairs(stats) do table.insert(days, day) end
    table.sort(days)
    local f = io.open(TMP_FILE, "w")
    if not f then return end
    for _, day in ipairs(days) do
        local s = stats[day]
        f:write(string.format("%s %d %d\n", day, s.chars, s.commits))
    end
    f:close()
    if not os.rename(TMP_FILE, STATS_FILE) then
        -- Some Android external-storage layers refuse rename-over-existing
        -- and the return value was unchecked: counts would silently stop
        -- updating after the first save. Fall back to remove + rename;
        -- if that also fails, the tmp file remains and the next save
        -- retries against a now-missing destination.
        os.remove(STATS_FILE)
        os.rename(TMP_FILE, STATS_FILE)
    end
end

-- Converter: called on every commit through fcitx core.
-- Count characters, return text unchanged. Saves on every commit:
-- the file is tiny, and batching would lose counts when Android
-- kills the IME process.
function typestats_count(str)
    -- Don't count the tj stats candidate itself if it gets committed.
    if str:find("字 · 累计", 1, true) then return str end
    local day = today()
    local s = stats[day]
    if not s then
        s = { chars = 0, commits = 0 }
        stats[day] = s
    end
    s.chars = s.chars + char_count(str)
    s.commits = s.commits + 1
    save()
    return str
end

ime.register_converter("typestats_count", "打字字数统计")

-- QuickPhrase command: type "tj" to see stats as a candidate.
function typestats_show(input)
    local total, week = 0, 0
    local now = os.time()
    for day, s in pairs(stats) do
        total = total + s.chars
        local y, m, d = day:match("^(%d+)-(%d+)-(%d+)$")
        local t = os.time({ year = y, month = m, day = d, hour = 12 })
        if now - t < 7 * 86400 then week = week + s.chars end
    end
    local t = stats[today()]
    return { string.format("今日 %d 字 · 近7天 %d 字 · 累计 %d 字",
                           t and t.chars or 0, week, total) }
end

ime.register_command("tj", "typestats_show", "打字字数统计", "none", "")
