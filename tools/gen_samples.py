"""Write the synthetic sample labels and expected.json to samples/ (deterministic)."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "samples"
FROM = ["Example Shipper Ltd", "1 Demo Road", "Sampletown 00000"]
PARTS = {"extension": "0", "company_prefix": "9520000", "serial": "000000001"}


def label(ais, sscc=None, **extra):
    d = {"size": "A6", "x_dim_mm": 0.495, "bar_height_mm": 32.0, "from": FROM,
         "sscc": sscc or PARTS, "ais": ais}
    d.update(extra)
    return d


# name: (label, expected finding IDs, expected symbol count)
SAMPLES = {
    # 02 + 37 is what fits an A6 label at X 0.495 mm next to the SSCC (see README).
    "pallet_ok": (label({"02": "09520000000011", "37": "48"}), [], 2),
    # Planted: 37 without 02. Four variable AIs in one symbol are also too wide for A6.
    "pallet_mixed": (label({"10": "L1", "37": "48", "420": "12345", "400": "P7"}),
                     ["LBL004", "LBL010"], 2),
    # Planted: last SSCC digit changed from 1 to 2.
    "bad_check": (label({}, sscc={"value": "095200000000000012"}), ["LBL001"], 1),
    # Planted: month 13, and both 15 and 17.
    "bad_date": (label({"15": "271331", "17": "271231"}), ["LBL005", "LBL011"], 2),
    # 400 with 30 characters and 10 with 20 characters: 2 extra symbols, too wide for A6.
    "long_data": (label({"400": "PO-DEMO-" + "1234567890" * 2 + "12",
                         "10": "LOT-DEMO-ABCDEFGHIJK"}), ["LBL010"], 3),
}


def main():
    OUT.mkdir(exist_ok=True)
    expected = {}
    for name, (data, ids, count) in SAMPLES.items():
        (OUT / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
        expected[name] = {"findings": ids, "symbols": count}
    (OUT / "expected.json").write_text(json.dumps(expected, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {len(SAMPLES)} samples and expected.json to {OUT}")


if __name__ == "__main__":
    main()
