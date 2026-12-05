# sscc-label-builder

[![ci](https://github.com/andrew-myers-collab/sscc-label-builder/actions/workflows/ci.yml/badge.svg)](https://github.com/andrew-myers-collab/sscc-label-builder/actions/workflows/ci.yml)

## Problem
Logistic labels fail at the receiving dock when the SSCC check digit is wrong, a variable-length field has no FNC1 separator, or a date is not a real date. This tool reads a pallet label from a JSON file. It makes the SSCC-18 with its check digit, checks each application identifier (AI) value, encodes GS1-128 symbols (Code 128 subsets B and C with FNC1), and draws the label as SVG with a from block, a text block and a barcode block. It is a design and test aid. It is not a barcode verifier, and it does not claim that a label is GS1 compliant or scannable.

## Quick start
Python 3.12 or later, standard library only.

```
python tools/gen_samples.py
python -m ssccl build samples/pallet_ok.json --out demo_label.svg --json demo_label.json
python -m ssccl parse "(00)095200000000000012"
python -m ssccl check-digit 09520000000000001
python -m ssccl encode "(00)095200000000000011(10)LOT-A1"
python -m unittest discover -s tests -t .
```

Commands:

| Command | Does | Exit |
|---|---|---|
| `build LABEL.json --out LABEL.svg [--barcode-only] [--json ENC.json]` | check, then write the SVG (and the encoding JSON) | 0; 1 on any LBL error (no file written); 2 on usage error or bad JSON |
| `check-digit DIGITS [--verify]` | 17 digits give an SSCC, 12 give a GTIN-13, 13 give a GTIN-14; `--verify` prints `OK` or `LBL001 expected <d> got <d>` | 0 or 1; 2 on non-digits |
| `encode "(AI)value..." [--format text\|json]` | symbol values, check symbol, width string, data characters, HRI (one symbol, X = 0.495 mm) | 0; 1 on LBL error; 2 on parse error |
| `parse "(AI)value..." [--format text\|json]` | each AI, its data title and value, then the findings | 0 or 1 |

## Label layout
```
+------------------------------+
| FROM  Example Shipper Ltd    |  from block
|       1 Demo Road ...        |
|------------------------------|
| SSCC                         |  text block: TITLE on one line,
| 095200000000000011           |  value under it
| CONTENT          COUNT       |
| 09520000000011   48          |
|                              |
|  ||| |||| || |||| ||| |      |  barcode block: extra symbols above,
|   (02)09520000000011(37)48   |  HRI under each symbol
|  || |||| ||| || |||| ||      |
|    (00)095200000000000011    |  SSCC symbol always lowest
+------------------------------+
```
Sizes: `A6` (105 x 148 mm) and `4x6` (101.6 x 152.4 mm). Text uses the SVG `monospace` family. Bars are SVG rectangles.

## Label JSON
```json
{"size":"A6","x_dim_mm":0.495,"bar_height_mm":32.0,
 "from":["Example Shipper Ltd","1 Demo Road","Sampletown 00000"],
 "sscc":{"extension":"0","company_prefix":"9520000","serial":"000000001"},
 "ais":{"02":"09520000000011","37":"48"}}
```
`sscc` is the parts (extension 1 digit, prefix 7 to 10 digits, serial so that the total is 17 digits) or `{"value":"095200000000000011"}`. AI values are strings in raw GS1 form: dates are `YYMMDD`, weight is 6 digits and the last AI digit gives the decimal places.

## AI table
| AI | Data title | Format | FNC1 after it |
|---|---|---|---|
| 00 | SSCC | N18 | no (fixed) |
| 02 | CONTENT | N14 | no (fixed) |
| 10 | BATCH/LOT | X..20 | yes (variable) |
| 11 | PROD DATE | N6 | no (fixed) |
| 15 | BEST BEFORE | N6 | no (fixed) |
| 17 | USE BY | N6 | no (fixed) |
| 37 | COUNT | N..8 | yes (variable) |
| 3300 to 3305 | GROSS WEIGHT (kg) | N6 | no (fixed) |
| 400 | ORDER NUMBER | X..30 | yes (variable) |
| 410 | SHIP TO LOC | N13 | no (fixed) |
| 420 | SHIP TO POST | X..20 | yes (variable) |

X is the GS1 AI encodable character set 82.

## Encoding rules
- Check digit (GS1 mod 10): weights 3,1,3,1... from the rightmost data digit; `check = (10 - sum % 10) % 10`.
- Element string: fixed-length AIs first, then variable-length AIs, each group in input order. FNC1 follows a variable-length AI unless it is the last AI in the symbol.
- Code 128: Start C (105), then FNC1 (102). Subset C while at least 2 digits come next. Code B (100) when fewer than 2 digits remain before a non-digit, FNC1 or the end. In B, Code C (99) only for a digit run of 4 or more; an odd run puts its first digit in B. FNC1 is 102 in both subsets. B value = ASCII - 32.
- Check symbol: `(105 + sum(position x value)) mod 103`, positions from 1 after the start. Then the stop pattern `2331112`.
- Split: the SSCC symbol holds only `(00)`. Other AIs fill extra symbols; a new symbol starts when the next AI would pass 48 data characters (AI digits, data, FNC1 separators; not the leading FNC1). At most 3 symbols.
- Width: `(11 x symbol characters incl. start and check + 13 + 20 quiet modules) x X`.
- Text block: dates show as `DD.MM.YYYY` (day 00 shows as `MM.YYYY`); weight shows with its decimal point and `kg`.

## Checks
| ID | Severity | Fires when |
|---|---|---|
| LBL001 | error | SSCC or GTIN check digit wrong |
| LBL002 | error | SSCC not 18 digits, parts do not add to 17 digits, prefix not 7 to 10 digits, or extension not 0 to 9 |
| LBL003 | error | AI 02 or 410 check digit wrong |
| LBL004 | error | AI 02 without 37, or 37 without 02 |
| LBL005 | error | date AI (11, 15, 17) not a real YYMMDD date; DD = 00 is allowed |
| LBL006 | error | value length or character class wrong for the AI format; X characters outside set 82 |
| LBL007 | error | AI not in the table, or the same AI twice |
| LBL008 | error | more than 3 symbols needed |
| LBL009 | warning | `x_dim_mm` < 0.495 or > 1.016, or `bar_height_mm` < 31.75 |
| LBL010 | error | a symbol is wider than 165 mm or wider than the label width less 10 mm |
| LBL011 | warning | both 15 and 17 given (allowed; operators may confuse them) |

Finding line format: `LBL003 error  (02) 09520000000012  GTIN check digit: expected 1, got 2`. The build stops when any error exists.

The LBL009 values (X from 0.495 to 1.016 mm, bar height at least 31.75 mm) are the GS1-128 logistics values given in this project's spec, which cites the GS1 General Specifications, Release 26.0 (January 2026). This build did not re-check them against the current symbol specification table.

## Sample output
```
$ python -m ssccl build samples/pallet_ok.json --out demo_label.svg --json demo_label.json
SSCC 095200000000000011
symbol 1: (02)09520000000011(37)48  values 12  width 87.12 mm
symbol 2: (00)095200000000000011  values 12  width 87.12 mm
wrote demo_label.svg (A6, 2 symbols)

$ python -m ssccl parse "(00)095200000000000012"
(00) SSCC               095200000000000012
LBL001 error  (00) 095200000000000012  SSCC check digit: expected 1, got 2

$ python -m ssccl encode "(00)095200000000000011(10)LOT-A1"
HRI         (00)095200000000000011(10)LOT-A1
values      105 102 0 9 52 0 0 0 0 0 0 11 10 100 44 47 52 13 33 17
check       21
modules     211232411131212222221213213311212222212222212222212222212222212222231212...2331112
data chars  28
width       130.68 mm at X 0.495 mm
```
Symbols are numbered from the top; the last one is the SSCC symbol. The `--json` file lists the symbols in the same order.

![demo label](docs/demo_label.svg)

## Samples
`tools/gen_samples.py` writes these files to `samples/`. `samples/expected.json` holds the finding IDs and symbol count for each file.

| File | Content | Expected |
|---|---|---|
| `pallet_ok.json` | SSCC, 02, 37 | no finding, 2 symbols |
| `pallet_mixed.json` | SSCC, 10, 37, 420, 400 (37 without 02) | LBL004, LBL010, 2 symbols |
| `bad_check.json` | SSCC value with the last digit changed | LBL001 |
| `bad_date.json` | 15 = `271331`, plus 17 | LBL005, LBL011 |
| `long_data.json` | 400 with 30 characters, 10 with 20 characters | LBL010, 3 symbols |

## Design notes
- SVG: it is plain text, it is easy to test with `xml.etree`, and every browser shows it. No barcode library or font file is used.
- No subset A: GS1 data uses only digits and set 82 characters, so subsets B and C cover it.
- Split rule: the SSCC symbol stays alone and lowest, so a dock scanner finds it in the same position on every label.
- The width check is honest about physics. At X = 0.495 mm an A6 label (95 mm usable) holds about 11 data symbol characters per symbol, which is about 22 digits. Only short AI groups such as `(02)` with `(37)` fit next to the SSCC. A label that needs 3 symbols under the 48-character rule always has a symbol that is too wide for A6 or 4 x 6, so it gets LBL010. For this reason `pallet_ok.json` holds only 02 and 37, and `long_data.json` gives LBL010.

## Limits
- Not a verifier. It checks only the rules in the table above. It does not grade print quality (ISO/IEC 15416) and does not decode an image.
- Simplified century rule: YY 00 to 49 means 20YY and 50 to 99 means 19YY. The GS1 rule uses a sliding window.
- The `(AI)value` form cannot hold a value that contains `(`.
- The text block can overlap the barcode block when 3 symbols are drawn. Such a label always fails LBL010 on A6 or 4 x 6, so no file is written.
- Only the AIs in the table. No GS1 DataMatrix, QR, Digital Link, ZPL, PDF or PNG.

## References
- GS1 General Specifications, Release 26.0, January 2026.
- GS1 Logistic Label Guideline, Release 1.3.0, July 2019.
- ISO/IEC 15417:2007 (Code 128).

All data is synthetic. Prefix 952 is used for demonstration only.

License: MIT.
