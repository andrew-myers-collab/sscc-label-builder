"""Parse and build GS1 element strings."""
from .ais import TABLE, check_content, check_pairs
from .checkdigit import is_digits

GS = "\x1d"  # FNC1 used as a separator


class ParseError(ValueError):
    pass


def parse(text):
    """Parse the '(AI)value(AI)value' form into (ai, value) pairs."""
    if not text:
        raise ParseError("empty element string")
    pairs, i = [], 0
    while i < len(text):
        if text[i] != "(":
            raise ParseError(f"expected '(' at position {i + 1}")
        j = text.find(")", i)
        if j < 0:
            raise ParseError(f"no ')' after position {i + 1}")
        ai = text[i + 1:j]
        if not (2 <= len(ai) <= 4 and is_digits(ai)):
            raise ParseError(f"bad AI '{ai}'")
        k = text.find("(", j + 1)
        k = len(text) if k < 0 else k
        pairs.append((ai, text[j + 1:k]))
        i = k
    return pairs


def check(pairs):
    """Return all element string findings."""
    return check_pairs(pairs) + check_content(pairs)


def order(pairs):
    """Put fixed-length AIs first, then variable-length AIs, each in input order."""
    known = [p for p in pairs if p[0] in TABLE]
    return [p for p in known if TABLE[p[0]].fixed] + [p for p in known if not TABLE[p[0]].fixed]


def build(pairs):
    """Return the raw data: FNC1 after a variable AI unless it is the last one."""
    out = []
    for n, (ai, value) in enumerate(pairs):
        out.append(ai + value)
        if not TABLE[ai].fixed and n < len(pairs) - 1:
            out.append(GS)
    return "".join(out)


def hri(pairs):
    """Return the human readable interpretation."""
    return "".join(f"({ai}){value}" for ai, value in pairs)


def split(pairs, limit=48):
    """Split pairs into symbols, lowest first: the SSCC alone, then the rest by the 48-character rule."""
    pairs = order(pairs)
    symbols = [[p] for p in pairs if p[0] == "00"]
    current = []
    for p in pairs:
        if p[0] == "00":
            continue
        if current and len(build(current + [p])) > limit:
            symbols.append(current)
            current = []
        current.append(p)
    if current:
        symbols.append(current)
    return symbols


def parse_raw(data):
    """Parse raw data (FNC1 as GS) back into (ai, value) pairs."""
    pairs, i = [], 0
    while i < len(data):
        if data[i] == GS:
            i += 1
            continue
        for n in (2, 3, 4):
            ai = data[i:i + n]
            if ai in TABLE:
                break
        else:
            raise ParseError(f"unknown AI at position {i + 1}")
        spec, i = TABLE[ai], i + len(ai)
        if spec.fixed:
            value, i = data[i:i + spec.max], i + spec.max
        else:
            j = data.find(GS, i)
            j = len(data) if j < 0 else j
            value, i = data[i:j], j
        pairs.append((ai, value))
    return pairs
