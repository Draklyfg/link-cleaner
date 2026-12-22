"""URL cleaning logic.

The cleaner works on the *raw* query string: it splits on ``&`` and
only ever drops whole pairs. Kept pairs are rejoined untouched, so
parameter order, percent-encoding and duplicate keys survive
byte-for-byte. Nothing is re-encoded, ever.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import SplitResult, unquote, unquote_plus, urlsplit

from . import rules

_URL_RE = re.compile(r"^https?://", re.IGNORECASE)

# Full-width ASCII maps 1:1 onto ASCII. It is folded for *matching*
# only (a host or parameter name typed through an IME in full-width
# still means the same thing); the URL text itself is never rewritten.
_FULLWIDTH = {0xFF01 + i: 0x21 + i for i in range(94)}
# Dot lookalikes that browsers / IDNA treat as label separators.
_DOT_LOOKALIKES = {"。": ".", "․": ".", "‥": "..", "｡": "."}
# Characters that can never appear in a hostname a browser accepts.
_BAD_HOST_CHARS = set('<>"^`{|}')
_EDGE_CONTROLS = re.compile(r"^[\x00-\x20]+|[\x00-\x20]+$")


@dataclass
class Removal:
    """One removed parameter and the rule that caught it."""

    name: str          # parameter name, normalised for display
    rule: str          # human-readable rule, e.g. "global tracker (utm_*)"


@dataclass
class Result:
    url: str                              # the cleaned URL
    removed: list[Removal] = field(default_factory=list)
    unwrapped_from: str | None = None     # wrapper host, if unwrapped
    is_url: bool = True                   # False for non-URL input


def _match_host(hostname: str | None) -> str:
    """Normalise a hostname for *matching* only (never for output).

    Several spellings reach the same host in a browser but not in a
    naive string comparison, and each one used to slip past the
    domain rules -- including the hands-off list that protects
    WeChat article URLs:

    - a trailing dot (``www.bilibili.com.``),
    - percent-encoded labels (``www%2ebilibili%2ecom``: browsers
      percent-decode the host before resolving it),
    - full-width characters and dot lookalikes
      (``www。bilibili。com``) from IME-typed links.

    The URL itself is always rebuilt from the original string.
    """
    host = unquote(hostname or "").translate(_FULLWIDTH)
    for lookalike, dot in _DOT_LOOKALIKES.items():
        host = host.replace(lookalike, dot)
    return host.lower().rstrip(".")


def _parse(text: str) -> SplitResult | None:
    """Parse ``text`` the way a browser would see it, or return None.

    The returned parts come from a probe string, used only for
    decisions (which host is this, which wrapper is this); output is
    always rebuilt from the original text. The probe mirrors two
    browser behaviours that otherwise let a link be read as pointing
    at a different host than the one it will actually open:

    - ASCII tab / CR / LF are removed anywhere in the URL.
    - A backslash before the query is a path separator, so it ends
      the authority: in ``https://evil.example\\@www.amazon.com/``
      the host is ``evil.example`` and the rest is path -- treating
      ``www.amazon.com`` as the host would strip parameters that are
      content on the real destination.

    A URL whose authority no browser would accept (no host, a port
    out of range or not numeric, spaces or controls in the netloc,
    empty host labels) is not a URL for our purposes: it is left
    alone with a warning instead of being "cleaned".
    """
    probe = text.translate({0x09: None, 0x0A: None, 0x0D: None})
    head_end = len(probe)
    for sep in ("?", "#"):
        idx = probe.find(sep)
        if idx != -1:
            head_end = min(head_end, idx)
    probe = probe[:head_end].replace("\\", "/") + probe[head_end:]
    try:
        parts = urlsplit(probe)
        _ = parts.port  # urlsplit only validates the port on access
    except ValueError:
        return None
    host = parts.hostname
    if not host:
        return None
    if any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in parts.netloc):
        return None
    if any(ch in _BAD_HOST_CHARS for ch in host):
        return None
    if ":" not in host:  # not an IPv6 literal: check the labels
        labels = _match_host(host).split(".")
        if any(label == "" for label in labels):
            return None
    return parts


def _domain_rules(host: str) -> tuple[set[str], str | None]:
    """Return (extra parameter names, site label) for a host."""
    host = _match_host(host)
    for domain in rules.AMAZON_DOMAINS:
        if host == domain or host.endswith("." + domain):
            return rules.AMAZON_PARAMS, "amazon"
    for domain, params in rules.DOMAIN_PARAMS.items():
        if host == domain or host.endswith("." + domain):
            return params, domain
    return set(), None


def _match(name: str, domain_params: set[str], site: str | None) -> str | None:
    """Return the rule description if `name` is a tracker, else None."""
    low = name.lower()
    if low in rules.GLOBAL_PARAMS:
        return "global tracker"
    for prefix in rules.GLOBAL_PREFIXES:
        if low.startswith(prefix):
            return f"global tracker ({prefix}*)"
    if low in domain_params:
        return f"{site} tracking parameter"
    return None


def _unwrap(parts: SplitResult) -> str | None:
    """If this URL is a known redirect wrapper, return its target."""
    key = (_match_host(parts.hostname), parts.path or "/")
    param = rules.WRAPPERS.get(key)
    if param is None:
        return None
    for pair in parts.query.split("&"):
        name, _, value = pair.partition("=")
        if unquote_plus(name) == param:
            target = _EDGE_CONTROLS.sub("", unquote(value))
            # The decoded target must be a URL a browser would open.
            # Anything else -- a dangerous scheme, a hostless
            # "https:///path", a space or newline smuggled in through
            # percent-encoding -- leaves the wrapper untouched rather
            # than emitting a broken or multi-line "cleaned" link.
            if any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in target):
                return None
            if not _URL_RE.match(target) or _parse(target) is None:
                return None
            return target
    return None


def clean(raw: str) -> Result:
    """Clean one URL. Non-URL input is returned unchanged."""
    text = raw.strip()
    if not _URL_RE.match(text):
        return Result(url=raw, is_url=False)
    parts = _parse(text)
    if parts is None:
        return Result(url=raw, is_url=False)

    if _match_host(parts.hostname) in rules.HANDS_OFF_HOSTS:
        # The query string *is* the address on these hosts (see rules.py).
        return Result(url=text)

    unwrapped_from = None
    target = _unwrap(parts)
    if target is not None:
        unwrapped_from = parts.hostname
        target_parts = _parse(target)
        if target_parts is None:  # _unwrap already checked; be safe
            return Result(url=text)
        parts = target_parts
        text = target
        if _match_host(parts.hostname) in rules.HANDS_OFF_HOSTS:
            # The wrapper pointed at a hands-off host: the unwrapped
            # address gets the same protection as a direct link to it.
            return Result(url=text, unwrapped_from=unwrapped_from)

    domain_params, site = _domain_rules(parts.hostname or "")

    # Rebuild from the original string rather than urlunsplit, so the
    # scheme, host and path survive byte-for-byte (urlsplit lowercases
    # the scheme and would hide other small differences).
    head, hash_sep, fragment = text.partition("#")
    base, q_sep, query = head.partition("?")
    removed: list[Removal] = []
    kept: list[str] = []
    if q_sep:
        for pair in query.split("&"):
            raw_name = pair.partition("=")[0]
            # Match on the decoded, folded name (``%75tm%5Fsource`` and
            # its full-width spelling are the same tracker), but keep
            # or drop the pair exactly as it appeared.
            name = unquote_plus(raw_name).translate(_FULLWIDTH)
            name = name.translate({0x09: None, 0x0A: None, 0x0D: None})
            rule = _match(name, domain_params, site)
            if rule is None:
                kept.append(pair)
            else:
                removed.append(Removal(name=name, rule=rule))

    if removed:
        # Empty pairs ("?&", "&&") carry nothing; once something was
        # removed they would leave a dangling "?" or "&&" behind.
        # With nothing removed the query is left exactly as found.
        kept = [pair for pair in kept if pair != ""]

    cleaned = base
    if kept:
        cleaned += "?" + "&".join(kept)
    if hash_sep:
        cleaned += "#" + fragment
    return Result(url=cleaned, removed=removed,
                  unwrapped_from=unwrapped_from)
