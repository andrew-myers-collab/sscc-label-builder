"""Command line: build, check-digit, encode, parse."""
import argparse
import json
import sys

from . import elemstr
from .ais import TABLE, fmt
from .checkdigit import complete, is_digits, verify
from .layout import X_MIN, LabelError, encode_symbol, has_error, plan
from .svg import render


class PairDict(dict):
    """A dict that also keeps every key/value pair, so duplicate AIs are seen."""


def _hook(pairs):
    d = PairDict(pairs)
    d.pairs = pairs
    return d


def load_label(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=_hook)


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def cmd_build(a):
    try:
        findings, p = plan(load_label(a.label))
    except (OSError, ValueError) as e:  # JSONDecodeError and LabelError are ValueErrors
        print(f"error: {e}", file=sys.stderr)
        return 2
    for f in findings:
        print(fmt(f))
    if has_error(findings):
        print("no file written")
        return 1
    top_first = list(reversed(p["symbols"]))
    print(f"SSCC {p['sscc']}")
    for n, s in enumerate(top_first, 1):
        print(f"symbol {n}: {s['hri']}  values {len(s['values'])}  width {s['width_mm']:.2f} mm")
    _write(a.out, render(p, a.barcode_only))
    if a.json:
        _write(a.json, json.dumps({"symbols": top_first}, indent=2) + "\n")
    print(f"wrote {a.out} ({p['size']}, {len(top_first)} symbols)")
    return 0


def cmd_check_digit(a):
    d = a.digits
    if not is_digits(d):
        print("error: input must be digits only", file=sys.stderr)
        return 2
    if a.verify:
        if len(d) < 2:
            print("error: need at least 2 digits", file=sys.stderr)
            return 2
        expected, got = verify(d)
        print("OK" if expected == got else f"LBL001 expected {expected} got {got}")
        return 0 if expected == got else 1
    if len(d) not in (12, 13, 17):
        print("error: give 17 digits (SSCC), 12 (GTIN-13) or 13 (GTIN-14)", file=sys.stderr)
        return 2
    print(complete(d))
    return 0


def cmd_encode(a):
    try:
        pairs = elemstr.parse(a.element_string)
    except elemstr.ParseError as e:
        print(f"parse error: {e}", file=sys.stderr)
        return 2
    findings = elemstr.check_pairs(pairs)
    if has_error(findings):
        for f in findings:
            print(fmt(f))
        return 1
    s = encode_symbol(elemstr.order(pairs), X_MIN)
    if a.format == "json":
        print(json.dumps({"symbols": [s]}, indent=2))
        return 0
    print(f"HRI         {s['hri']}")
    print(f"values      {' '.join(map(str, s['values']))}")
    print(f"check       {s['check']}")
    print(f"modules     {s['modules']}")
    print(f"data chars  {s['data_chars']}")
    print(f"width       {s['width_mm']:.2f} mm at X {X_MIN} mm")
    return 0


def cmd_parse(a):
    try:
        pairs = elemstr.parse(a.element_string)
    except elemstr.ParseError as e:
        print(f"parse error: {e}")
        return 1
    findings = elemstr.check(pairs)
    rows = [{"ai": ai, "title": TABLE[ai].title if ai in TABLE else "?", "value": v} for ai, v in pairs]
    if a.format == "json":
        print(json.dumps({"ais": rows, "findings": [f._asdict() for f in findings]}, indent=2))
    else:
        for r in rows:
            print(f"({r['ai']}) {r['title']:<18} {r['value']}")
        for f in findings:
            print(fmt(f))
    return 1 if has_error(findings) else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ssccl", description="Build GS1 logistic labels (SVG) and check SSCC data.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="build a label SVG from a JSON file")
    b.add_argument("label")
    b.add_argument("--out", required=True)
    b.add_argument("--barcode-only", action="store_true")
    b.add_argument("--json")
    c = sub.add_parser("check-digit", help="make or verify an SSCC or GTIN check digit")
    c.add_argument("digits")
    c.add_argument("--verify", action="store_true")
    for name, fn in (("encode", cmd_encode), ("parse", cmd_parse)):
        e = sub.add_parser(name, help=f"{name} an element string like (00)...(10)...")
        e.add_argument("element_string")
        e.add_argument("--format", choices=("text", "json"), default="text")
        e.set_defaults(fn=fn)
    b.set_defaults(fn=cmd_build)
    c.set_defaults(fn=cmd_check_digit)
    a = ap.parse_args(argv)
    return a.fn(a)
