"""URL cleaning logic.

The cleaner works on the *raw* query string: it splits on ``&`` and
only ever drops whole pairs. Kept pairs are rejoined untouched, so
parameter order, percent-encoding and duplicate keys survive
byte-for-byte. Nothing is re-encoded, ever.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import unquote, unquote_plus, urlsplit

from . import rules

_URL_RE = re.compile(r"^https?://", re.IGNORECASE)


@dataclass
class Removal:
    """One removed parameter and the rule that caught it."""

    name: str          # parameter name as it appeared in the URL
    rule: str          # human-readable rule, e.g. "global tracker (utm_*)"


@dataclass
class Result:
    url: str                              # the cleaned URL
    removed: list[Removal] = field(default_factory=list)
    unwrapped_from: str | None = None     # wrapper host, if unwrapped
    is_url: bool = True                   # False for non-URL input


def _match_host(hostname: str | None) -> str:
    """Normalise a hostname for *matching* only (never for output).

    A fully-qualified hostname may carry a trailing dot
    (``www.bilibili.com.``); without normalising, such hosts would
    silently escape every domain rule — including the hands-off list
    that protects WeChat article URLs. The URL itself is always
    rebuilt from the original string, dot and all.
    """
    return (hostname or "").lower().rstrip(".")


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


def _unwrap(parts) -> str | None:
    """If this URL is a known redirect wrapper, return its target."""
    key = (_match_host(parts.hostname), parts.path or "/")
    param = rules.WRAPPERS.get(key)
    if param is None:
        return None
    for pair in parts.query.split("&"):
        name, _, value = pair.partition("=")
        if unquote_plus(name) == param:
            target = unquote(value)
            if _URL_RE.match(target):
                return target
            return None  # wrapper present but target is not a URL: bail
    return None


def clean(raw: str) -> Result:
    """Clean one URL. Non-URL input is returned unchanged."""
    text = raw.strip()
    if not _URL_RE.match(text):
        return Result(url=raw, is_url=False)
    try:
        parts = urlsplit(text)
    except ValueError:
        return Result(url=raw, is_url=False)
    if not parts.hostname:
        return Result(url=raw, is_url=False)

    if _match_host(parts.hostname) in rules.HANDS_OFF_HOSTS:
        # The query string *is* the address on these hosts (see rules.py).
        return Result(url=text)

    unwrapped_from = None
    target = _unwrap(parts)
    if target is not None:
        unwrapped_from = parts.hostname
        try:
            parts = urlsplit(target)
        except ValueError:
            return Result(url=text)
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
            name = unquote_plus(raw_name)
            rule = _match(name, domain_params, site)
            if rule is None:
                kept.append(pair)
            else:
                removed.append(Removal(name=name, rule=rule))

    cleaned = base
    if kept:
        cleaned += "?" + "&".join(kept)
    if hash_sep:
        cleaned += "#" + fragment
    return Result(url=cleaned, removed=removed,
                  unwrapped_from=unwrapped_from)
