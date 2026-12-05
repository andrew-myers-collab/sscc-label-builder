"""Label checks and the symbol plan."""
from . import code128
from .ais import TABLE, Finding, check_content, check_pairs, display
from .checkdigit import sscc_from_parts
from .elemstr import build, hri, split

SIZES = {"A6": (105.0, 148.0), "4x6": (101.6, 152.4)}
X_MIN, X_MAX, H_MIN = 0.495, 1.016, 31.75  # GS1-128 logistics values (README)
MAX_WIDTH_MM, MARGINS_MM, MAX_SYMBOLS = 165.0, 10.0, 3


class LabelError(ValueError):
    """The label file has the wrong structure (usage error, exit 2)."""


def width_mm(symbol_chars, x):
    """Return the symbol width: symbol characters incl. start and check, stop, 20 quiet modules."""
    return (11 * symbol_chars + 13 + 20) * x


def encode_symbol(pairs, x):
    """Return the encoding record of one symbol."""
    data = build(pairs)
    values, check = code128.encode(data)
    return {"element_string": data, "hri": hri(pairs), "values": values, "check": check,
            "modules": code128.modules(values, check), "data_chars": len(data),
            "width_mm": round(width_mm(len(values) + 1, x), 3)}


def _sscc(sscc):
    """Return (sscc value or None, findings)."""
    if not isinstance(sscc, dict):
        raise LabelError("'sscc' must be an object")
    if "value" in sscc:
        value = sscc["value"]
        if not isinstance(value, str):
            raise LabelError("'sscc.value' must be a string")
        return value, []
    try:
        parts = [sscc[k] for k in ("extension", "company_prefix", "serial")]
    except KeyError as e:
        raise LabelError(f"'sscc' needs 'value' or the parts; missing {e}") from None
    if not all(isinstance(p, str) for p in parts):
        raise LabelError("SSCC parts must be strings")
    try:
        return sscc_from_parts(*parts), []
    except ValueError as e:
        return None, [Finding("LBL002", "error", "(00) " + "".join(parts), str(e))]


def _number(label, key, default):
    v = label.get(key, default)
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise LabelError(f"'{key}' must be a number")
    return float(v)


def plan(label):
    """Check a label dict. Return (findings, plan). Raise LabelError on bad structure."""
    if not isinstance(label, dict):
        raise LabelError("label file must hold a JSON object")
    size = label.get("size", "A6")
    if size not in SIZES:
        raise LabelError(f"'size' must be one of {', '.join(SIZES)}")
    x, h = _number(label, "x_dim_mm", X_MIN), _number(label, "bar_height_mm", 32.0)
    lines = label.get("from", [])
    if not (isinstance(lines, list) and all(isinstance(s, str) for s in lines)):
        raise LabelError("'from' must be a list of strings")
    ais = label.get("ais", {})
    if not isinstance(ais, dict):
        raise LabelError("'ais' must be an object")
    # A loader can keep duplicate keys in a 'pairs' attribute.
    pairs = list(getattr(ais, "pairs", ais.items()))
    if not all(isinstance(v, str) for _, v in pairs):
        raise LabelError("AI values must be strings")

    sscc, findings = _sscc(label.get("sscc"))
    all_pairs = ([("00", sscc)] if sscc is not None else []) + pairs
    findings += check_pairs(all_pairs) + check_content(all_pairs)
    if x < X_MIN or x > X_MAX:
        findings.append(Finding("LBL009", "warning", f"x_dim_mm {x:g}",
                                f"X-dimension outside {X_MIN} to {X_MAX} mm"))
    if h < H_MIN:
        findings.append(Finding("LBL009", "warning", f"bar_height_mm {h:g}",
                                f"bar height below {H_MIN} mm"))

    groups = split(all_pairs)  # lowest symbol first
    if len(groups) > MAX_SYMBOLS:
        findings.append(Finding("LBL008", "error", "label",
                                f"{len(groups)} symbols needed, at most {MAX_SYMBOLS} allowed"))
    symbols = []
    try:
        symbols = [encode_symbol(g, x) for g in groups]
    except ValueError:
        pass  # bad characters already give LBL006
    limit = min(MAX_WIDTH_MM, SIZES[size][0] - MARGINS_MM)
    for n, s in enumerate(reversed(symbols), 1):
        if s["width_mm"] > limit:
            findings.append(Finding("LBL010", "error", f"symbol {n}",
                                    f"width {s['width_mm']:.2f} mm is more than {limit:g} mm"))

    text = [("SSCC", sscc or "")] + [(TABLE[a].title, display(a, v)) for a, v in pairs if a in TABLE]
    return findings, {"size": size, "x": x, "h": h, "from": lines, "sscc": sscc,
                      "groups": groups, "symbols": symbols, "text": text}


def has_error(findings):
    return any(f.severity == "error" for f in findings)
