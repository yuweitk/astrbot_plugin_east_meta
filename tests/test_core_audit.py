import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from east_calc import ZHI_WUXING, calc_ziwei, parse_datetime, parse_gender

class CoreAuditTests(unittest.TestCase):
    def test_branch_elements(self):
        self.assertEqual(ZHI_WUXING['戌'], '土')
        self.assertEqual(ZHI_WUXING['亥'], '水')

    def test_input_hour_only(self):
        self.assertEqual(parse_datetime('1990-01-01 8').hour, 8)

    def test_gender_from_full_text(self):
        self.assertEqual(parse_gender('1990-01-01 12:00 female'), 0)
        self.assertEqual(parse_gender('1990-01-01 12:00 F'), 0)

    def test_ziwei_school_switches_are_visible(self):
        normal = calc_ziwei('1990-01-01 12:00 女', year_divide='normal')
        exact = calc_ziwei('1990-01-01 12:00 女', year_divide='exact', school='zhongzhou', astro_type='human')
        self.assertIn('年界：正月初一', normal)
        self.assertIn('中州派', exact)
        self.assertIn('盘型：human', exact)

if __name__ == '__main__': unittest.main()
