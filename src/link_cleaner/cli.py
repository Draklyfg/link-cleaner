"""Command-line interface.

Usage:
    link-cleaner <url> [more urls...]   print the cleaned URLs
    link-cleaner --explain <url>        also say what was removed, and why
    some-command | link-cleaner         clean the URLs in each line

Input does not have to be a bare URL: a line of chat text with a link
in it is fine — the link gets cleaned, the words around it are left
exactly as they were. Cleaned text goes to stdout; explanations and
warnings go to stderr, so piping the output into another tool never
drags commentary along.

Messages are bilingual (English / 中文) and always say what happened
and what to do. This tool never prints a traceback.
"""

from __future__ import annotations

import argparse
import sys

from .cleaner import Result
from .text import TextResult, clean_text


def _report(result: Result) -> None:
    if result.unwrapped_from:
        print(f"unwrapped redirect from {result.unwrapped_from}"
              f"（已解开 {result.unwrapped_from} 的跳转包装）",
              file=sys.stderr)
    for removal in result.removed:
        print(f"removed {removal.name} ({removal.rule})"
              f"（已删除 {removal.name}）", file=sys.stderr)


def _process(line: str, explain: bool, *, single: bool) -> str:
    result = clean_text(line)
    if result.found_url:
        if explain:
            reported = any(r.removed or r.unwrapped_from
                           for r in result.results)
            for r in result.results:
                _report(r)
            if not reported:
                print("nothing to remove（没有可删除的内容）",
                      file=sys.stderr)
    elif single:
        print("warning: no link found here, printed unchanged — "
              "paste a full link, e.g. one starting with https://"
              "（这里没有找到链接，已原样输出——请粘贴完整链接，"
              "比如以 https:// 开头的）", file=sys.stderr)
    elif result.looks_like_url:
        print("warning: this looks like a link but could not be parsed, "
              "left unchanged（这行像链接但无法解析，已原样保留）",
              file=sys.stderr)
    elif explain and not result.found_url:
        print("nothing to remove（没有可删除的内容）", file=sys.stderr)
    return result.text


def main(argv: list[str] | None = None) -> int:
    # Hostile bytes in pasted text must not be able to crash printing.
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="backslashreplace")
        except Exception:
            pass

    parser = argparse.ArgumentParser(
        prog="link-cleaner",
        description="Strip tracking parameters from URLs and unwrap "
                    "redirect wrappers. Works on bare links and on "
                    "chat text containing links. Offline; nothing is "
                    "sent anywhere.")
    parser.add_argument("urls", nargs="*", metavar="URL",
                        help="one or more links (or lines of text "
                             "containing links)")
    parser.add_argument("--explain", action="store_true",
                        help="explain what was removed and which rule "
                             "hit (printed to stderr)")
    args = parser.parse_args(argv)

    try:
        if args.urls:
            for item in args.urls:
                if not item.strip():
                    print("warning: empty input, nothing to clean"
                          "（输入为空，没有可清理的内容）",
                          file=sys.stderr)
                    continue
                print(_process(item, args.explain, single=True))
            return 0

        if sys.stdin.isatty():
            parser.error("give a link, or pipe text in on stdin"
                         "（请给出链接，或通过管道输入文本）")

        for line in sys.stdin:
            line = line.rstrip("\n")
            if line.strip():
                print(_process(line, args.explain, single=False))
            else:
                print()
    except BrokenPipeError:
        # Downstream closed the pipe (e.g. `| head`): a normal ending,
        # not an error worth a traceback.
        try:
            sys.stdout.close()
        except Exception:
            pass
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
