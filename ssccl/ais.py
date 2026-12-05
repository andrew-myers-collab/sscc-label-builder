"""AI table and value checks."""
from collections import namedtuple
from datetime import date

from .checkdigit import is_digits, verify

Finding = namedtuple("Finding", "code severity subject message")
AI = namedtuple("AI", "title kind min max fixed")

# GS1 AI encodable character set 82.
SET82 = frozenset("!\"%&'()*+,-./0123456789:;<=>?ABCDEFGHIJKLMNOPQRSTUVWXYZ_abcdefghijklmnopqrstuvwxyz")

TABLE = {
    "00": AI("SSCC", "N", 18, 18, True),
    "02": AI("CONTENT", "N", 14, 14, True),
    "10": AI("BATCH/LOT", "X", 1, 20, False),
    "11": AI("PROD DATE", "N", 6, 6, True),
    "15": AI("BEST BEFORE", "N", 6, 6, True),
    "17": AI("USE BY", "N", 6, 6, True),
    "37": AI("COUNT", "N", 1, 8, False),
    "400": AI("ORDER NUMBER", "X", 1, 30, False),
    "410": AI("SHIP TO LOC", "N", 13, 13, True),
    "420": AI("SHIP TO POST", "X", 1, 20, False),
}
for _n in range(6):
    TABLE[f"330{_n}"] = AI("GROSS WEIGHT (kg)", "N", 6, 6, True)

DATE_AIS = ("11", "15", "17")
CHECK_AIS = {"00": "SSCC", "02": "GTIN", "410": "GLN"}


def fmt(f):
    """Return the finding as one text line."""
    return f"{f.code} {f.severity}  {f.subject}  {f.message}"


def full_year(yy):
    """Return the 4-digit year (fixed rule: 00-49 -> 20YY, 50-99 -> 19YY)."""
    return 2000 + yy if yy <= 49 else 1900 + yy


def is_real_date(value):
    """Return True when a 6-digit YYMMDD value is a real date (DD 00 allowed)."""
    yy, mm, dd = int(value[:2]), int(value[2:4]), int(value[4:])
    if dd == 0:
        return 1 <= mm <= 12
    try:
        date(full_year(yy), mm, dd)
    except ValueError:
        return False
    return True


def check_value(ai, value):
    """Return the findings for one AI and its value."""
    subject = f"({ai}) {value}"
    spec = TABLE.get(ai)
    if spec is None:
        return [Finding("LBL007", "error", subject, "AI not in the table")]
    if ai == "00" and not (len(value) == 18 and is_digits(value)):
        return [Finding("LBL002", "error", subject, f"SSCC must be 18 digits, got {len(value)} characters")]
    length_ok = spec.min <= len(value) <= spec.max
    if spec.kind == "N":
        chars_ok = is_digits(value)
        need = f"N{spec.max}" if spec.fixed else f"N..{spec.max}"
    else:
        chars_ok = bool(value) and all(c in SET82 for c in value)
        need = f"X..{spec.max} (character set 82)"
    if not (length_ok and chars_ok):
        return [Finding("LBL006", "error", subject, f"value does not match format {need}")]
    if ai in CHECK_AIS:
        expected, got = verify(value)
        if expected != got:
            code = "LBL001" if ai == "00" else "LBL003"
            return [Finding(code, "error", subject,
                            f"{CHECK_AIS[ai]} check digit: expected {expected}, got {got}")]
    if ai in DATE_AIS and not is_real_date(value):
        return [Finding("LBL005", "error", subject, "not a real YYMMDD date")]
    return []


def check_pairs(pairs):
    """Return value findings plus duplicate AI findings for (ai, value) pairs."""
    findings, seen = [], set()
    for ai, value in pairs:
        if ai in seen:
            findings.append(Finding("LBL007", "error", f"({ai}) {value}", "same AI given twice"))
            continue
        seen.add(ai)
        findings += check_value(ai, value)
    return findings


def check_content(pairs):
    """Return the label-level findings: 02/37 pairing (LBL004) and 15 with 17 (LBL011)."""
    findings, ais = [], dict(pairs)
    if "02" in ais and "37" not in ais:
        findings.append(Finding("LBL004", "error", f"(02) {ais['02']}", "AI 02 needs AI 37 (count)"))
    if "37" in ais and "02" not in ais:
        findings.append(Finding("LBL004", "error", f"(37) {ais['37']}", "AI 37 needs AI 02 (content)"))
    if "15" in ais and "17" in ais:
        findings.append(Finding("LBL011", "warning", "(15) (17)",
                                "both BEST BEFORE and USE BY given; operators may confuse them"))
    return findings


def display(ai, value):
    """Return the value as shown in the text block."""
    if ai in DATE_AIS and len(value) == 6 and is_digits(value) and is_real_date(value):
        yyyy = full_year(int(value[:2]))
        if value[4:] == "00":
            return f"{value[2:4]}.{yyyy}"
        return f"{value[4:]}.{value[2:4]}.{yyyy}"
    if ai.startswith("330") and ai in TABLE and is_digits(value):
        n = int(ai[3])
        whole = str(int(value[:len(value) - n] or "0"))
        return f"{whole}.{value[len(value) - n:]} kg" if n else f"{whole} kg"
    return value
