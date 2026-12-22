"""Fastest run-length encoder.

Reads the single input line from /input/<id>.in and writes its run-length
encoding (letter + decimal run length, a run of one written with count 1)
to /output/<id>.out.

Method, chosen for the many-short-runs shape of large inputs and built
only from C-speed whole-buffer operations (no per-run Python loop, no re):

* One bigint xor of the line with itself shifted by one byte marks every
  run boundary: byte i of the xor is zero exactly when letter i repeats
  letter i-1, and the first byte is the first letter itself.
* Masking the line with 0xFF at boundaries and deleting the zero bytes
  yields the run letters in order.  If every letter starts a run, the
  answer is just the line interleaved with "1".
* Translating the xor to separators at boundaries and splitting gives one
  piece per run whose length is the run length minus one, so
  bytes(map(len, pieces)) is the whole count column in one C pass.
* Letters and single-digit counts are interleaved into a preallocated
  bytearray by strided slice assignment.
* Counts of 10 or more are rare: each distinct such count is first
  written as one placeholder byte (a byte value that is neither a letter
  nor a digit), then expanded to its decimal text, either with a few
  bytes.replace scans when there are few distinct counts, or with one
  translate/split/join pass when there are many.  Runs longer than 255
  keep their true length aside and are expanded per occurrence, in
  order, the same way.
"""

import os
from array import array

# xor byte -> 0xFF at a run boundary (nonzero), 0 inside a run.
_MASK = bytes([0] + [255] * 255)
# xor byte -> separator 0 at a boundary, filler 'x' inside a run.
_SEP = bytes([120] + [0] * 255)
# (run length - 1) -> digit byte for counts 1..9, identity above that.
_DIGIT = bytes(range(49, 58)) + bytes(range(9, 256))
# (run length - 1) values below 9, deleted to isolate counts >= 10.
_SMALL = bytes(range(9))
# Placeholder byte values: anything that is not a letter or a digit.
_SAFE = [i for i in range(256) if not 97 <= i <= 122 and not 48 <= i <= 57]


def _expand(out, repl):
    """Replace each placeholder byte in out by its decimal count bytes.

    repl maps placeholder byte value -> count text.  With few distinct
    counts a replace scan each is cheapest; with many, one pass that
    splits on all placeholders at once and rejoins with the counts in
    order of appearance wins.
    """
    if len(repl) <= 8:
        for safe, cnt in repl.items():
            out = out.replace(bytes([safe]), cnt)
        return out
    seq = out.translate(None, bytes(i for i in range(256) if i not in repl))
    table = bytearray(range(256))
    for safe in repl:
        table[safe] = 0
    parts = out.translate(bytes(table)).split(b"\x00")
    buf = [parts[0]]
    for i, part in enumerate(parts[1:]):
        buf.append(repl[seq[i]])
        buf.append(part)
    return b"".join(buf)


def _plain(s):
    """Reference encoder, used only if placeholder bytes would run out
    (more distinct counts >= 10 than there are spare byte values)."""
    out = []
    prev = s[0]
    cnt = 1
    for c in s[1:]:
        if c == prev:
            cnt += 1
        else:
            out.append(bytes([prev]) + str(cnt).encode())
            prev = c
            cnt = 1
    out.append(bytes([prev]) + str(cnt).encode())
    return b"".join(out)


def encode(s):
    n = len(s)
    if n == 0:
        return b""
    if s == s[:1] * n:
        return s[:1] + str(n).encode()
    x = int.from_bytes(s, "big")
    d = (x ^ (x >> 8)).to_bytes(n, "big")
    masked = x & int.from_bytes(d.translate(_MASK), "big")
    letters = masked.to_bytes(n, "big").translate(None, b"\x00")
    runs = len(letters)
    if runs == n:
        out = bytearray(2 * n)
        out[::2] = s
        out[1::2] = b"1" * n
        return bytes(out)
    # One piece per run; piece length is run length minus one.  The
    # leading separator (first letter) makes pieces[0] empty.
    pieces = d.translate(_SEP).split(b"\x00")
    try:
        counts = bytes(map(len, pieces))[1:]
        big = None
    except ValueError:
        # Some run is longer than 255: keep the low byte of every
        # (length - 1) for now and remember the long runs in order;
        # their digit slots are overwritten with one shared placeholder
        # below and expanded with their true counts afterwards.  A low
        # byte of a long run may alias a short count in the table, but
        # that slot is overwritten before any expansion, so it is safe.
        lengths = list(map(len, pieces))[1:]
        counts = array("I", lengths).tobytes()[::4]
        big = [(i, length + 1) for i, length in enumerate(lengths)
               if length >= 255]
    rest = counts.translate(None, _SMALL)
    if not rest and not big:
        out = bytearray(2 * runs)
        out[::2] = letters
        out[1::2] = counts.translate(_DIGIT)
        return bytes(out)
    distinct = set(rest)
    if len(distinct) >= len(_SAFE):
        return _plain(s)
    table = bytearray(_DIGIT)
    repl = {}
    for j, value in enumerate(distinct):
        table[value] = _SAFE[j]
        repl[_SAFE[j]] = str(value + 1).encode()
    digits = bytearray(counts.translate(bytes(table)))
    if big:
        safe_big = _SAFE[len(repl)]
        for i, _cnt in big:
            digits[i] = safe_big
        out = bytearray(2 * runs)
        out[::2] = letters
        out[1::2] = digits
        out = _expand(bytes(out), repl)
        parts = out.split(bytes([safe_big]))
        buf = [parts[0]]
        for i, part in enumerate(parts[1:]):
            buf.append(str(big[i][1]).encode())
            buf.append(part)
        return b"".join(buf)
    out = bytearray(2 * runs)
    out[::2] = letters
    out[1::2] = digits
    return _expand(bytes(out), repl)


def main():
    name = os.listdir("/input")[0]
    with open("/input/" + name, "rb") as f:
        data = f.read()
    if data[-1:] == b"\n":
        data = data[:-1]
    if data[-1:] == b"\r":
        data = data[:-1]
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open("/output/" + out_name, "wb") as f:
        f.write(encode(data))
        f.write(b"\n")


if __name__ == "__main__":
    main()
