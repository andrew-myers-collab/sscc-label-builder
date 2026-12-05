import unittest

from ssccl import code128, elemstr
from ssccl.elemstr import GS

ROUND_TRIP = [
    "(00)095200000000000011",
    "(00)095200000000000011(10)LOT-A1",
    "(02)09520000000011(37)48",
    "(02)09520000000011(15)271231(3301)012345(37)48(10)LOT-A1",
    "(10)A1",
    "(10)A12345(37)7",
    "(400)PO-DEMO-77(420)12345",
    "(410)9520000000011(420)AB-1",
    "(11)270101(17)271231(10)x_y/z%&'*+,-.:;<=>?",
    "(3305)000001(400)1234567890ABCDEFGHIJ1234567890",
]


class ElemstrTest(unittest.TestCase):
    def test_parse_parentheses(self):
        self.assertEqual(elemstr.parse("(02)09520000000011(37)48"),
                         [("02", "09520000000011"), ("37", "48")])
        with self.assertRaises(elemstr.ParseError):
            elemstr.parse("02)0952")

    def test_fnc1_after_variable(self):
        self.assertEqual(elemstr.build([("10", "LOT"), ("37", "5")]), "10LOT" + GS + "375")

    def test_no_fnc1_after_last(self):
        self.assertEqual(elemstr.build([("02", "09520000000011"), ("10", "LOT")]), "0209520000000011" + "10LOT")

    def test_fixed_first_order(self):
        pairs = [("10", "L"), ("37", "4"), ("02", "09520000000011"), ("15", "271231")]
        self.assertEqual([a for a, _ in elemstr.order(pairs)], ["02", "15", "10", "37"])

    def test_unknown_ai(self):
        self.assertEqual([f.code for f in elemstr.check(elemstr.parse("(99)ABC"))], ["LBL007"])

    def test_empty_value(self):
        self.assertEqual([f.code for f in elemstr.check(elemstr.parse("(10)"))], ["LBL006"])


class Code128Test(unittest.TestCase):
    def test_fixed_patterns(self):
        fixed = {0: "212222", 99: "113141", 100: "114131", 102: "411131", 104: "211214", 105: "211232"}
        for v, p in fixed.items():
            self.assertEqual(code128.PATTERNS[v], p, v)
        self.assertEqual(code128.STOP, "2331112")

    def test_width_sums(self):
        for p in code128.PATTERNS:
            self.assertEqual(sum(map(int, p)), 11, p)
        self.assertEqual(sum(map(int, code128.STOP)), 13)

    def test_107_distinct(self):
        self.assertEqual(len(set(code128.PATTERNS) | {code128.STOP}), 107)

    def test_hand_worked_check(self):
        self.assertEqual(code128.encode("10A1"), ([105, 102, 10, 100, 33, 17], 23))

    def test_odd_run_in_b(self):
        values, _ = code128.encode("10A12345")
        self.assertEqual(values, [105, 102, 10, 100, 33, 17, 99, 23, 45])

    def test_switch_c_to_b_and_back(self):
        values, _ = code128.encode("10AB1234")
        self.assertEqual(values, [105, 102, 10, 100, 33, 34, 99, 12, 34])

    def test_short_run_stays_in_b(self):
        values, _ = code128.encode("10AB123")
        self.assertEqual(values, [105, 102, 10, 100, 33, 34, 17, 18, 19])

    def test_fnc1_102_in_b(self):
        values, _ = code128.encode("10AB" + GS + "3748")
        self.assertEqual(values, [105, 102, 10, 100, 33, 34, 102, 99, 37, 48])

    def test_round_trip(self):
        for text in ROUND_TRIP:
            pairs = elemstr.order(elemstr.parse(text))
            self.assertEqual(elemstr.check_pairs(pairs), [], text)
            data = elemstr.build(pairs)
            values, check = code128.encode(data)
            decoded = code128.decode(code128.modules(values, check))
            self.assertEqual(decoded, data, text)
            self.assertEqual(elemstr.parse_raw(decoded), pairs, text)

    def test_decode_bad_check(self):
        values, check = code128.encode("10A1")
        with self.assertRaises(ValueError):
            code128.decode(code128.modules(values, (check + 1) % 103))

    def test_modules_layout(self):
        values, check = code128.encode("10A1")
        m = code128.modules(values, check)
        self.assertTrue(m.startswith("211232411131"))
        self.assertTrue(m.endswith(code128.PATTERNS[23] + "2331112"))


if __name__ == "__main__":
    unittest.main()
