"""Cleaning text the way people actually paste it.

`cleaner.clean` handles one well-formed URL. Real input is messier:
links arrive embedded in chat messages, wearing trailing punctuation,
typed in full-width characters, or missing their scheme. This module
finds the URLs inside a line of text and cleans only those, leaving
every other character - the prose around the link - exactly as it was.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .cleaner import Result, clean

# Full-width ASCII and the ideographic space map 1:1 onto ASCII, so a
# translated "probe" string has the same length and indices as the
# original: spans found in the probe line up with the original text,
# whose non-URL parts are kept untouched.
_FULLWIDTH = {0xFF01 + i: 0x21 + i for i in range(94)}
_FULLWIDTH[0x3000] = 0x20  # ideographic space


def _probe(text: str) -> str:
    return text.translate(_FULLWIDTH)


_URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)

# A bare domain with a path or query, e.g. www.bilibili.com/video/BV1xx?p=2
# or example.com/watch?v=3. Only recognised when it is the *whole* line:
# inside prose, schemeless words are too easily filenames or version
# numbers to risk rewriting them.
_SCHEMELESS_RE = re.compile(
    r"^(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}\.?(?::\d+)?(?:[/?#]\S*)?$")

# Punctuation that chat apps and sentences glue onto the end of a URL.
# Closers are only stripped when unbalanced (a URL may legitimately
# end in ")" if it also contains "(").
_TRAILING_PLAIN = set(".,;:!?。，、；：？！…·")
_CLOSERS = {")": "(", "]": "[", "}": "{", "）": "（", "】": "【",
            "」": "「", "』": "『", "〉": "〈", ">": "<"}
_TRAILING_QUOTES = set("\"'“”‘’")
# Characters that terminate a URL in pasted text: CJK sentence
# punctuation and brackets. (Ideographs themselves are *not*
# terminators - a search URL may legitimately contain them.)
_TERMINATORS = set("，。、；：？！…（）【】「」『』〈〉《》·")


def split_trailing_punct(url: str) -> tuple[str, str]:
    """Split sentence punctuation off the end of a pasted URL."""
    tail = ""
    while url:
        ch = url[-1]
        if ch in _TRAILING_PLAIN or ch in _TRAILING_QUOTES:
            url, tail = url[:-1], ch + tail
        elif ch in _CLOSERS and url.count(ch) > url.count(_CLOSERS[ch]):
            url, tail = url[:-1], ch + tail
        else:
            break
    return url, tail


@dataclass
class TextResult:
    text: str
    results: list = field(default_factory=list)
    found_url: bool = False
    looks_like_url: bool = False  # URL-ish but unparseable: warn


def _core_for_clean(core: str, original: str) -> str:
    """Pick the string to hand to the cleaner for one found link.

    ``core`` comes from the full-width-folded probe. If the link as
    pasted already starts with an ASCII scheme (or is an ASCII bare
    domain), the original is cleaned instead: full-width characters
    later in such a link are data -- a search term, say -- and
    folding them would rewrite a parameter we promised to keep
    byte-for-byte. Only a link that is full-width from the scheme
    onwards is treated as an IME-typed ASCII link and folded whole.
    Host and parameter-name matching fold full-width either way, so
    a full-width host or tracker name is still recognised.
    """
    if re.match(r"https?://", original, re.IGNORECASE):
        return original
    if _SCHEMELESS_RE.match(original):
        return original
    return core


def _clean_schemeless(token: str) -> Result:
    """Clean a bare-domain token by lending it a scheme temporarily."""
    result = clean("https://" + token)
    if result.is_url and result.url.startswith("https://"):
        result.url = result.url[len("https://"):]
    return result


def clean_text(line: str) -> TextResult:
    """Clean every URL inside one line of text; prose is never altered."""
    probe = _probe(line)
    stripped = probe.strip()

    # Case 1: the whole line is a single URL, possibly schemeless,
    # possibly wearing trailing punctuation.
    core, tail = split_trailing_punct(stripped)
    if (stripped and " " not in stripped and "\t" not in stripped
            and (re.match(r"https?://", core, re.IGNORECASE)
                 or _SCHEMELESS_RE.match(core))):
        result = None
        orig_core = line.strip()[:len(core)]
        to_clean = _core_for_clean(core, orig_core)
        if re.match(r"https?://", core, re.IGNORECASE):
            result = clean(to_clean)
        elif _SCHEMELESS_RE.match(core):
            result = _clean_schemeless(to_clean)
        if result is not None and result.is_url:
            lead_len = len(line) - len(line.lstrip())
            lead = line[:lead_len]
            trail_ws = line[len(line.rstrip()):]
            # The tail punctuation comes from the original line, not
            # the probe, so full-width characters stay full-width.
            orig_token = line[lead_len:lead_len + len(stripped)]
            orig_tail = orig_token[len(core):] if tail else ""
            return TextResult(text=lead + result.url + orig_tail + trail_ws,
                              results=[result], found_url=True)
        if "://" in stripped or _SCHEMELESS_RE.match(stripped):
            return TextResult(text=line, looks_like_url=True)
        # A single token that is not a URL: fall through to the
        # embedded scan, which will find nothing and pass it through.

    # Case 2: prose with URLs embedded in it. Spans come from the
    # probe (indices align 1:1); prose is copied from the original.
    out = []
    results = []
    pos = 0
    for match in _URL_RE.finditer(probe):
        raw = match.group(0)
        # Cut the match at the first CJK sentence punctuation or
        # bracket in the *original* text: that is where the link ends
        # and the sentence continues. (Indices align with the probe.)
        orig_match = line[match.start():match.end()]
        cut = len(raw)
        # The authority runs from after "://" to the first / ? #.
        # An ideographic full stop inside it, between label
        # characters, is a dot lookalike in the hostname
        # (www。bilibili。com), not the end of the sentence.
        auth_start = raw.find("://") + 3
        auth_end = len(raw)
        for sep in "/?#":
            idx = raw.find(sep, auth_start)
            if idx != -1:
                auth_end = min(auth_end, idx)
        for idx, ch in enumerate(orig_match):
            if ch not in _TERMINATORS:
                continue
            if (ch == "。" and auth_start < idx < auth_end
                    and orig_match[idx - 1].isascii()
                    and orig_match[idx - 1].isalnum()
                    and idx + 1 < len(orig_match)
                    and orig_match[idx + 1].isascii()
                    and orig_match[idx + 1].isalnum()):
                continue
            cut = idx
            break
        core, tail = split_trailing_punct(raw[:cut])
        result = clean(_core_for_clean(core, orig_match[:len(core)]))
        if not result.is_url:
            continue
        out.append(line[pos:match.start()])
        out.append(result.url)
        # Everything after the cleaned core is punctuation/prose from
        # the original line (full-width characters intact).
        orig_match = line[match.start():match.end()]
        out.append(orig_match[len(core):])
        pos = match.end()
        results.append(result)
    if results:
        out.append(line[pos:])
        return TextResult(text="".join(out), results=results,
                          found_url=True)
    return TextResult(text=line, looks_like_url="://" in probe)
