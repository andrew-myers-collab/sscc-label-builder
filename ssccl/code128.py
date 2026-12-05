"""Code 128 (subsets B and C) with FNC1: patterns, encoder, decoder."""

# Bar/space widths for values 0..105 (103 data values, Start A/B/C).
PATTERNS = (
    "212222 222122 222221 121223 121322 131222 122213 122312 132212 221213 "
    "221312 231212 112232 122132 122231 113222 123122 123221 223211 221132 "
    "221231 213212 223112 312131 311222 321122 321221 312212 322112 322211 "
    "212123 212321 232121 111323 131123 131321 112313 132113 132311 211313 "
    "231113 231311 112133 112331 132131 113123 113321 133121 313121 211331 "
    "231131 213113 213311 213131 311123 311321 331121 312113 312311 332111 "
    "314111 221411 431111 111224 111422 121124 121421 141122 141221 112214 "
    "112412 122114 122411 142112 142211 241211 221114 413111 241112 134111 "
    "111242 121142 121241 114212 124112 124211 411212 421112 421211 212141 "
    "214121 412121 111143 111341 131141 114113 114311 411113 411311 113141 "
    "114131 311141 411131 211412 211214 211232"
).split()
STOP = "2331112"
CODE_C, CODE_B, FNC1, START_B, START_C = 99, 100, 102, 104, 105
GS = "\x1d"


def _digit_run(data, i):
    """Return the count of digits from position i."""
    n = i
    while n < len(data) and data[n] in "0123456789":
        n += 1
    return n - i


def encode(data):
    """Encode raw data (GS = FNC1 separator). Return (values from start, check)."""
    values, subset, i = [START_C, FNC1], "C", 0
    while i < len(data):
        ch = data[i]
        if ch == GS:
            values.append(FNC1)
            i += 1
        elif subset == "C":
            if _digit_run(data, i) >= 2:
                values.append(int(data[i:i + 2]))
                i += 2
            else:
                values.append(CODE_B)
                subset = "B"
        else:
            run = _digit_run(data, i)
            # An odd run of 5 or more puts its first digit in B, then the even rest goes to C.
            if run >= 4 and run % 2 == 0:
                values.append(CODE_C)
                subset = "C"
                continue
            if not 32 <= ord(ch) <= 127:
                raise ValueError(f"character {ch!r} not in Code 128 subset B")
            values.append(ord(ch) - 32)
            i += 1
    return values, check_symbol(values)


def check_symbol(values):
    """Return the mod-103 check symbol; the start value has weight 1, data positions count from 1."""
    return (values[0] + sum(n * v for n, v in enumerate(values[1:], 1))) % 103


def modules(values, check):
    """Return the width string: start, data, check, stop."""
    return "".join(PATTERNS[v] for v in values + [check]) + STOP


def decode(widths):
    """Decode a width string back to raw data (GS for FNC1 separators)."""
    if len(widths) < 6 * 3 + 7 or (len(widths) - 7) % 6 or widths[-7:] != STOP:
        raise ValueError("bad symbol length or no stop pattern")
    lookup = {p: v for v, p in enumerate(PATTERNS)}
    try:
        values = [lookup[widths[i:i + 6]] for i in range(0, len(widths) - 7, 6)]
    except KeyError as e:
        raise ValueError(f"unknown pattern {e}") from None
    *values, check = values
    if check_symbol(values) != check:
        raise ValueError("check symbol does not match")
    subset = {START_B: "B", START_C: "C"}.get(values[0])
    if subset is None:
        raise ValueError("start code must be Start B or Start C")
    out = []
    for n, v in enumerate(values[1:], 1):
        if v == FNC1:
            if n > 1:  # the leading FNC1 marks GS1-128; it is not data
                out.append(GS)
        elif subset == "C" and v < 100:
            out.append(f"{v:02d}")
        elif subset == "B" and v < 96:
            out.append(chr(v + 32))
        elif v == CODE_B and subset == "C":
            subset = "B"
        elif v == CODE_C and subset == "B":
            subset = "C"
        else:
            raise ValueError(f"value {v} not supported in subset {subset}")
    return "".join(out)
