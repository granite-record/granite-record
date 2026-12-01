#!/usr/bin/env python3
# GRANITE_VERSION: 2026-12-01.1
"""
The text of a file the General Court serves, whatever encoding it was saved in.

Its bulk files are UTF-8, with a byte-order mark or without. On the night of
1 December 2026 its Members.txt came as UTF-16, two bytes a letter, the same
text as the night before to the letter's count: 165,308 bytes against 82,653.
Opened as UTF-8 it held no column any reader knows, and nothing failed: every
sitting member's committees and title were empty on the site that morning. And
a file of twice the bytes is a trap behind it: the next one in the old encoding
is "much smaller than the copy it would replace", which stops a whole night
(snapshot_gencourt.shrunk).

  decode(raw)  the text of the bytes: UTF-16 by its byte-order mark, or, with
               none, by a NUL in every other byte of its first line; else UTF-8,
               as every reader of these files has read them
  lines(raw)   its lines, each ended by a newline or a carriage return
  weight(raw)  the bytes it would be as UTF-8, which is what one night's copy of
               a file can be compared with another's by
"""

HEAD = 400      # how much of a file says what it is, where no mark does


def _utf16(raw):
    """The codec of UTF-16 bytes, or ""."""
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return "utf-16"
    head = raw[:HEAD]
    half = len(head) // 2
    if half >= 20:
        for codec, part in (("utf-16-le", head[1::2]), ("utf-16-be", head[0::2])):
            if part.count(0) > 0.9 * half:
                return codec
    return ""


def decode(raw):
    return raw.decode(_utf16(raw) or "utf-8-sig", "replace")


def lines(raw):
    return decode(raw).replace("\r\n", "\n").replace("\r", "\n").split("\n")


def weight(raw):
    return len(decode(raw).encode("utf-8")) if _utf16(raw) else len(raw)
