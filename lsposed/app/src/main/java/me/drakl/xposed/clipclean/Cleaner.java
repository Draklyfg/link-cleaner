package me.drakl.xposed.clipclean;

import java.net.URI;
import java.net.URLDecoder;
import java.util.Arrays;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Clipboard text cleaning. Rules ported from the user's link-cleaner
 * project (conservative: only strip what is widely understood to be
 * tracking / share attribution), plus 口令 (share-token) handling for
 * shopping / cloud-drive apps that write junk into the clipboard.
 */
final class Cleaner {

    private Cleaner() {
    }

    // ---- tracking parameter rules (from link-cleaner rules.py) ----

    private static final Set<String> GLOBAL_PARAMS = new HashSet<>(Arrays.asList(
            "utm_source", "utm_medium", "utm_campaign", "utm_term",
            "utm_content", "utm_id", "utm_name",
            "fbclid", "gclid", "dclid", "msclkid", "yclid", "twclid",
            "li_fat_id", "igshid", "igsh",
            "mc_cid", "mc_eid", "_hsenc", "_hsmi",
            "vero_id", "oly_anon_id", "oly_enc_id",
            "rb_clickid", "guccounter", "guce_referrer", "guce_referrer_sig"));

    private static final String[] GLOBAL_PREFIXES = {"utm_", "pk_"};

    private static final Map<String, Set<String>> DOMAIN_PARAMS = new HashMap<>();

    static {
        DOMAIN_PARAMS.put("taobao.com", set("spm", "scm", "abtest", "acm", "ns", "app_pvid"));
        DOMAIN_PARAMS.put("tmall.com", set("spm", "scm", "abtest", "acm", "ns", "app_pvid"));
        DOMAIN_PARAMS.put("jd.com", set("cu", "pcdl", "jingfen", "union_lens"));
        DOMAIN_PARAMS.put("youtube.com", set("si", "feature"));
        DOMAIN_PARAMS.put("youtu.be", set("si", "feature"));
        DOMAIN_PARAMS.put("bilibili.com", set("spm_id_from", "vd_source", "seid", "unique_k",
                "share_source", "share_medium", "share_plat", "share_session_id",
                "share_tag", "from_source", "from_spmid", "is_story_h5", "timestamp"));
        DOMAIN_PARAMS.put("b23.tv", set("spm_id_from", "vd_source", "seid", "unique_k",
                "share_source", "share_medium", "share_plat", "share_session_id", "share_tag"));
        DOMAIN_PARAMS.put("xiaohongshu.com", set("xsec_token", "xsec_source", "share_id",
                "apptime", "app_platform", "author_share"));
        DOMAIN_PARAMS.put("xhslink.com", set("xsec_token", "xsec_source", "share_id",
                "apptime", "app_platform", "author_share"));
        DOMAIN_PARAMS.put("weibo.com", set("luicode", "wm", "fromlog"));
        DOMAIN_PARAMS.put("weibo.cn", set("luicode", "wm", "fromlog"));
        DOMAIN_PARAMS.put("twitter.com", set("s", "t"));
        DOMAIN_PARAMS.put("x.com", set("s", "t"));
        DOMAIN_PARAMS.put("douyin.com", set("u_code", "did", "iid", "with_sec_did",
                "from_aid", "life_from_h5", "app", "activity_info"));
        DOMAIN_PARAMS.put("iesdouyin.com", set("u_code", "did", "iid", "with_sec_did",
                "from_aid", "life_from_h5", "app", "activity_info"));
    }

    private static Set<String> set(String... items) {
        return new HashSet<>(Arrays.asList(items));
    }

    /** Hosts addressed by their query string; never touch. */
    private static final Set<String> HANDS_OFF_HOSTS = set("mp.weixin.qq.com");

    // ---- 口令 / marketing-noise patterns ----

    /** Taobao-style tokens: ￥AbC123￥ or $AbC123$ wrapped in noise text. */
    private static final Pattern TOKEN = Pattern.compile("[￥$][A-Za-z0-9]{6,}[￥$]");
    /** Phrases that mark auto-written marketing clipboard junk. */
    private static final String[] JUNK_PHRASES = {
            "复制这条信息", "复制此条信息", "打开淘宝", "打开【淘宝", "打开手机淘宝",
            "打开京东", "打开拼多多", "打开【拼多多", "打开闲鱼", "打开【闲鱼",
            "打开抖音", "打开快手", "打开小红书", "打开【小红书",
            "点击链接直接打开", "长按复制", "复制口令", "打开APP", "打开App",
            "复制这段内容", "打开百度网盘", "打开夸克", "打开阿里云盘",
            "打开123云盘", "打开迅雷", "打开【百度网盘",
    };

    private static final Pattern URL_RE =
            Pattern.compile("https?://[^\\s<>\"']+", Pattern.CASE_INSENSITIVE);
    private static final Pattern EXTRACT_CODE =
            Pattern.compile("(?:提取码|访问码|密码)[:：\\s]*([A-Za-z0-9]{4,8})");

    static final class Result {
        final String text;      // cleaned text (== input when unchanged)
        final boolean block;    // true: drop the clipboard write entirely
        final String note;      // short description for toast, may be null

        Result(String text, boolean block, String note) {
            this.text = text;
            this.block = block;
            this.note = note;
        }
    }

    /**
     * @param extractOnly keep only the cleaned URL (+ extract code) when a
     *                    URL is present in noisy text
     * @param blockTokens drop pure-口令 marketing writes with no URL
     */
    static Result clean(String input, boolean extractOnly, boolean blockTokens) {
        if (input == null || input.isEmpty()) return new Result(input, false, null);

        Matcher urlMatcher = URL_RE.matcher(input);
        boolean hasUrl = urlMatcher.find();
        boolean hasToken = TOKEN.matcher(input).find();
        boolean hasJunkPhrase = false;
        for (String p : JUNK_PHRASES) {
            if (input.contains(p)) { hasJunkPhrase = true; break; }
        }

        if (!hasUrl) {
            if (blockTokens && hasToken && hasJunkPhrase) {
                return new Result(input, true, "已拦截口令写入剪贴板");
            }
            return new Result(input, false, null);
        }

        // Clean every URL in the text.
        StringBuffer sb = new StringBuffer();
        urlMatcher.reset();
        boolean changed = false;
        String firstCleanUrl = null;
        while (urlMatcher.find()) {
            String raw = urlMatcher.group();
            String[] split = splitTrailingPunct(raw);
            String cleaned = cleanUrl(split[0]);
            if (firstCleanUrl == null) firstCleanUrl = cleaned;
            if (!cleaned.equals(split[0])) changed = true;
            urlMatcher.appendReplacement(sb,
                    Matcher.quoteReplacement(cleaned + split[1]));
        }
        urlMatcher.appendTail(sb);
        String cleanedText = sb.toString();

        if (extractOnly && (hasToken || hasJunkPhrase
                || !input.trim().equals(firstCleanUrl))) {
            StringBuilder out = new StringBuilder(firstCleanUrl);
            Matcher code = EXTRACT_CODE.matcher(input);
            if (code.find()) out.append(" 提取码: ").append(code.group(1));
            String result = out.toString();
            return new Result(result, false,
                    result.equals(input) ? null : "已提取纯链接");
        }

        if (!changed && !hasToken) return new Result(input, false, null);
        // Strip leftover 口令 tokens from prose.
        String noTokens = TOKEN.matcher(cleanedText).replaceAll("");
        if (!noTokens.equals(cleanedText)) changed = true;
        cleanedText = noTokens.replaceAll("[ \\t]{2,}", " ").trim();
        if (cleanedText.equals(input)) return new Result(input, false, null);
        return new Result(cleanedText, false, "已清理剪贴板链接");
    }

    static String cleanUrl(String url) {
        try {
            URI uri = new URI(url);
            String host = uri.getHost();
            if (host == null) return url;
            host = host.toLowerCase(java.util.Locale.US);
            if (HANDS_OFF_HOSTS.contains(host)) return url;
            String query = uri.getRawQuery();
            if (query == null || query.isEmpty()) return url;

            Set<String> domainParams = null;
            for (Map.Entry<String, Set<String>> e : DOMAIN_PARAMS.entrySet()) {
                if (host.equals(e.getKey()) || host.endsWith("." + e.getKey())) {
                    domainParams = e.getValue();
                    break;
                }
            }

            StringBuilder kept = new StringBuilder();
            boolean removed = false;
            for (String pair : query.split("&")) {
                if (pair.isEmpty()) continue;
                String name = pair;
                int eq = pair.indexOf('=');
                if (eq >= 0) name = pair.substring(0, eq);
                String decoded = URLDecoder.decode(name, "UTF-8")
                        .toLowerCase(java.util.Locale.US);
                boolean drop = GLOBAL_PARAMS.contains(decoded)
                        || (domainParams != null && domainParams.contains(decoded));
                if (!drop) {
                    for (String prefix : GLOBAL_PREFIXES) {
                        if (decoded.startsWith(prefix)) { drop = true; break; }
                    }
                }
                if (drop) {
                    removed = true;
                } else {
                    if (kept.length() > 0) kept.append('&');
                    kept.append(pair);
                }
            }
            if (!removed) return url;

            StringBuilder out = new StringBuilder();
            out.append(uri.getScheme()).append("://");
            if (uri.getRawUserInfo() != null) out.append(uri.getRawUserInfo()).append('@');
            out.append(uri.getHost());
            if (uri.getPort() >= 0) out.append(':').append(uri.getPort());
            if (uri.getRawPath() != null) out.append(uri.getRawPath());
            if (kept.length() > 0) out.append('?').append(kept);
            if (uri.getRawFragment() != null) out.append('#').append(uri.getRawFragment());
            return out.toString();
        } catch (Throwable t) {
            return url;
        }
    }

    private static String[] splitTrailingPunct(String url) {
        String tail = "";
        while (!url.isEmpty()) {
            char ch = url.charAt(url.length() - 1);
            if (".,;:!?。，、；：？！…·\"'“”‘’".indexOf(ch) >= 0) {
                url = url.substring(0, url.length() - 1);
                tail = ch + tail;
            } else if (ch == ')' && count(url, ')') > count(url, '(')) {
                url = url.substring(0, url.length() - 1);
                tail = ch + tail;
            } else if (ch == '）' && count(url, '）') > count(url, '（')) {
                url = url.substring(0, url.length() - 1);
                tail = ch + tail;
            } else {
                break;
            }
        }
        return new String[]{url, tail};
    }

    private static int count(String s, char c) {
        int n = 0;
        for (int i = 0; i < s.length(); i++) if (s.charAt(i) == c) n++;
        return n;
    }
}
