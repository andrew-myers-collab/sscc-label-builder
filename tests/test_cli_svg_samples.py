import contextlib
import io
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from ssccl import code128
from ssccl.cli import load_label, main
from ssccl.elemstr import parse_raw
from ssccl.layout import encode_symbol, plan

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"
OK = str(SAMPLES / "pallet_ok.json")
NS = "{http://www.w3.org/2000/svg}"


def run(*argv):
    """Run the CLI and return (exit code, stdout)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        try:
            code = main(list(argv))
        except SystemExit as e:
            code = e.code
    return code, out.getvalue()


class CliSvgTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def build_ok(self, name="a.svg", *extra):
        out = self.dir / name
        code, text = run("build", OK, "--out", str(out), *extra)
        self.assertEqual(code, 0, text)
        return out, text

    def test_svg_parses(self):
        out, text = self.build_ok()
        root = ET.parse(out).getroot()
        self.assertEqual(root.tag, NS + "svg")
        self.assertIn("SSCC 095200000000000011", text)
        self.assertIn("(A6, 2 symbols)", text)

    def test_bar_count_and_sscc_lowest(self):
        out, _ = self.build_ok()
        root = ET.parse(out).getroot()
        bars = [r for r in root.iter(NS + "rect") if r.get("class") == "bar"]
        symbols = plan(load_label(OK))[1]["symbols"]
        self.assertEqual(len(bars), sum((len(s["modules"]) + 1) // 2 for s in symbols))
        # The SSCC symbol is drawn first and has the largest y (lowest on the label).
        sscc_y = float(bars[0].get("y"))
        self.assertTrue(all(float(b.get("y")) <= sscc_y for b in bars))

    def test_hri_text_present(self):
        out, _ = self.build_ok()
        texts = [t.text for t in ET.parse(out).getroot().iter(NS + "text")]
        self.assertIn("(00)095200000000000011", texts)
        self.assertIn("(02)09520000000011(37)48", texts)
        self.assertIn("CONTENT", texts)

    def test_exit_codes(self):
        out = self.dir / "bad.svg"
        self.assertEqual(run("build", str(SAMPLES / "bad_check.json"), "--out", str(out))[0], 1)
        self.assertFalse(out.exists())
        broken = self.dir / "broken.json"
        broken.write_text("{not json", encoding="utf-8")
        self.assertEqual(run("build", str(broken), "--out", str(out))[0], 2)
        self.assertEqual(run("build")[0], 2)
        self.assertEqual(run("check-digit", "12A")[0], 2)
        self.assertEqual(run("check-digit", "09520000000000001"), (0, "095200000000000011\n"))
        self.assertEqual(run("check-digit", "095200000000000012", "--verify"), (1, "LBL001 expected 1 got 2\n"))
        self.assertEqual(run("check-digit", "095200000000000011", "--verify"), (0, "OK\n"))
        self.assertEqual(run("encode", "(00")[0], 2)
        self.assertEqual(run("encode", "(10)A~")[0], 1)
        code, text = run("parse", "(00)095200000000000012")
        self.assertEqual(code, 1)
        self.assertIn("LBL001 error  (00) 095200000000000012  SSCC check digit: expected 1, got 2", text)
        self.assertEqual(run("parse", "(02)09520000000011(37)48")[0], 0)

    def test_json_matches_encode(self):
        enc = self.dir / "enc.json"
        self.build_ok("b.svg", "--json", str(enc))
        built = json.loads(enc.read_text(encoding="utf-8"))["symbols"]
        for sym in built:
            code, text = run("encode", sym["hri"], "--format", "json")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(text)["symbols"][0], sym)

    def test_identical_bytes(self):
        a, _ = self.build_ok("one.svg")
        b, _ = self.build_ok("two.svg")
        self.assertEqual(a.read_bytes(), b.read_bytes())

    def test_duplicate_ai_in_file(self):
        dup = self.dir / "dup.json"
        dup.write_text('{"sscc":{"value":"095200000000000011"},"ais":{"10":"A","10":"B"}}', encoding="utf-8")
        code, text = run("build", str(dup), "--out", str(self.dir / "d.svg"))
        self.assertEqual(code, 1)
        self.assertIn("LBL007", text)


class SamplesTest(unittest.TestCase):
    def test_samples_match_expected(self):
        expected = json.loads((SAMPLES / "expected.json").read_text(encoding="utf-8"))
        self.assertEqual(len(expected), 5)
        for name, exp in expected.items():
            findings, p = plan(load_label(SAMPLES / f"{name}.json"))
            self.assertEqual(sorted({f.code for f in findings}), sorted(exp["findings"]), name)
            self.assertEqual(len(p["groups"]), exp["symbols"], name)

    def test_round_trip_every_sample(self):
        for path in sorted(SAMPLES.glob("*_*.json")):
            p = plan(load_label(path))[1]
            self.assertTrue(p["symbols"], path.name)
            for sym in p["symbols"]:
                pairs = parse_raw(code128.decode(sym["modules"]))
                self.assertEqual(encode_symbol(pairs, p["x"]), sym, path.name)


if __name__ == "__main__":
    unittest.main()
