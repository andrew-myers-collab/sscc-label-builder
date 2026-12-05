import unittest

from ssccl.elemstr import build, split
from ssccl.layout import plan, width_mm

SSCC = ("00", "095200000000000011")


def label(ais, **extra):
    d = {"size": "A6", "x_dim_mm": 0.495, "bar_height_mm": 32.0, "from": ["Demo"],
         "sscc": {"value": SSCC[1]}, "ais": ais}
    d.update(extra)
    return d


def codes(lbl):
    return [f.code for f in plan(lbl)[0]]


class SplitLayoutTest(unittest.TestCase):
    def test_sscc_alone_lowest(self):
        groups = split([("02", "09520000000011"), SSCC, ("37", "48")])
        self.assertEqual(groups, [[SSCC], [("02", "09520000000011"), ("37", "48")]])

    def test_48_character_split(self):
        base = [("400", "P" * 30), ("15", "271231")]
        fits = split(base + [("10", "ABCD")])
        self.assertEqual(len(fits), 1)
        self.assertEqual(len(build(fits[0])), 48)
        self.assertEqual(split(base + [("10", "ABCDE")]),
                         [[("15", "271231"), ("400", "P" * 30)], [("10", "ABCDE")]])

    def test_lbl008_four_symbols(self):
        lbl = label({"400": "P" * 30, "10": "L" * 20, "420": "Z" * 20, "11": "270101",
                     "17": "271231", "02": "09520000000011", "37": "12345678"})
        groups = plan(lbl)[1]["groups"]
        self.assertGreater(len(groups), 3)
        self.assertIn("LBL008", codes(lbl))

    def test_width_formula(self):
        self.assertAlmostEqual(width_mm(13, 0.495), 87.12)
        sym = plan(label({}))[1]["symbols"][0]
        self.assertEqual(len(sym["values"]) + 1, 13)
        self.assertAlmostEqual(sym["width_mm"], 87.12)

    def test_lbl010(self):
        self.assertNotIn("LBL010", codes(label({}, x_dim_mm=0.53)))
        self.assertIn("LBL010", codes(label({}, x_dim_mm=0.53, size="4x6")))
        wide = label({"02": "09520000000011", "37": "48", "15": "271231", "10": "LOT-A1"})
        self.assertIn("LBL010", codes(wide))

    def test_date_display_in_text_block(self):
        text = dict(plan(label({"15": "271231", "11": "270100", "3301": "012345"}))[1]["text"])
        self.assertEqual(text["BEST BEFORE"], "31.12.2027")
        self.assertEqual(text["PROD DATE"], "01.2027")
        self.assertEqual(text["GROSS WEIGHT (kg)"], "1234.5 kg")


class ChecksTest(unittest.TestCase):
    def test_lbl001(self):
        self.assertEqual(codes(label({}, sscc={"value": "095200000000000012"})), ["LBL001"])

    def test_lbl002(self):
        self.assertEqual(codes(label({}, sscc={"value": "09520000000000001"})), ["LBL002"])
        parts = {"extension": "0", "company_prefix": "9520000", "serial": "0000001"}
        self.assertEqual(codes(label({}, sscc=parts)), ["LBL002"])
        parts = {"extension": "X", "company_prefix": "9520000", "serial": "000000001"}
        self.assertEqual(codes(label({}, sscc=parts)), ["LBL002"])

    def test_lbl003(self):
        self.assertIn("LBL003", codes(label({"02": "09520000000012", "37": "1"})))
        self.assertIn("LBL003", codes(label({"410": "9520000000012"})))

    def test_lbl004(self):
        self.assertEqual(codes(label({"02": "09520000000011"})), ["LBL004"])
        self.assertEqual(codes(label({"37": "48"})), ["LBL004"])

    def test_lbl009(self):
        self.assertEqual(codes(label({}, x_dim_mm=0.4)), ["LBL009"])
        self.assertEqual(codes(label({}, bar_height_mm=30)), ["LBL009"])
        self.assertEqual(codes(label({}, x_dim_mm=0.5, bar_height_mm=31.75)), [])

    def test_lbl011(self):
        self.assertEqual(codes(label({"15": "271231", "17": "271231"})), ["LBL011"])


if __name__ == "__main__":
    unittest.main()
