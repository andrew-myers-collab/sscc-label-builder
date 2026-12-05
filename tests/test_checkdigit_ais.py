import unittest

from ssccl import checkdigit
from ssccl.ais import check_pairs, check_value, display, full_year, is_real_date


def codes(findings):
    return [f.code for f in findings]


class CheckDigitTest(unittest.TestCase):
    def test_sscc_example(self):
        self.assertEqual(checkdigit.compute("09520000000000001"), 1)
        self.assertEqual(checkdigit.complete("09520000000000001"), "095200000000000011")

    def test_gtin13(self):
        self.assertEqual(checkdigit.compute("400638133393"), 1)

    def test_all_zeros(self):
        self.assertEqual(checkdigit.compute("0" * 17), 0)

    def test_verify_ok_and_bad(self):
        self.assertEqual(checkdigit.verify("095200000000000011"), (1, 1))
        self.assertEqual(checkdigit.verify("095200000000000012"), (1, 2))

    def test_non_digit_error(self):
        with self.assertRaises(ValueError):
            checkdigit.compute("12A4")

    def test_parts_assembly(self):
        self.assertEqual(checkdigit.sscc_from_parts("0", "9520000", "000000001"), "095200000000000011")
        with self.assertRaises(ValueError):
            checkdigit.sscc_from_parts("0", "9520000", "00000001")  # 16 digits


class AisTest(unittest.TestCase):
    def test_fixed_numeric(self):
        self.assertEqual(check_value("02", "09520000000011"), [])
        self.assertEqual(codes(check_value("02", "0952000000001")), ["LBL006"])

    def test_variable_numeric(self):
        self.assertEqual(check_value("37", "48"), [])
        self.assertEqual(codes(check_value("37", "123456789")), ["LBL006"])
        self.assertEqual(codes(check_value("37", "4A")), ["LBL006"])

    def test_variable_alphanumeric_and_empty(self):
        self.assertEqual(check_value("400", "PO-DEMO-77"), [])
        self.assertEqual(codes(check_value("10", "A" * 21)), ["LBL006"])
        self.assertEqual(codes(check_value("10", "")), ["LBL006"])

    def test_set82_rejects_tilde(self):
        self.assertEqual(codes(check_value("10", "LOT~1")), ["LBL006"])
        self.assertEqual(check_value("10", "A-b_/.%&"), [])

    def test_330n_decimals(self):
        self.assertEqual(display("3301", "012345"), "1234.5 kg")
        self.assertEqual(display("3303", "012345"), "12.345 kg")
        self.assertEqual(display("3300", "000120"), "120 kg")
        self.assertEqual(codes(check_value("3306", "012345")), ["LBL007"])

    def test_date_day_00(self):
        self.assertEqual(check_value("15", "271200"), [])
        self.assertEqual(display("15", "271200"), "12.2027")
        self.assertEqual(display("15", "271231"), "31.12.2027")

    def test_feb_29(self):
        self.assertEqual(check_value("17", "280229"), [])
        self.assertEqual(codes(check_value("17", "270229")), ["LBL005"])
        self.assertEqual(codes(check_value("11", "271331")), ["LBL005"])

    def test_century_rule(self):
        self.assertEqual(full_year(49), 2049)
        self.assertEqual(full_year(50), 1950)
        self.assertTrue(is_real_date("000229"))   # 2000 is a leap year
        self.assertFalse(is_real_date("000230"))

    def test_duplicate_ai(self):
        self.assertEqual(codes(check_pairs([("10", "A"), ("10", "B")])), ["LBL007"])

    def test_check_digit_ais(self):
        self.assertEqual(codes(check_value("02", "09520000000012")), ["LBL003"])
        self.assertEqual(codes(check_value("00", "095200000000000012")), ["LBL001"])


if __name__ == "__main__":
    unittest.main()
