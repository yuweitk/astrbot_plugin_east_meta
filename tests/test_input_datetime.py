import sys
import unittest
from datetime import datetime
from pathlib import Path

PLUGIN_DIR = Path(__file__).resolve().parents[1]
if str(PLUGIN_DIR) not in sys.path:
    sys.path.insert(0, str(PLUGIN_DIR))

from east_calc import (  # noqa: E402
    get_last_parse_notes,
    parse_datetime,
    parse_datetime_with_notes,
    parse_gender,
)


class DateFormatTests(unittest.TestCase):
    def test_common_year_first_formats(self):
        for raw in (
            "1990-01-31 12:00",
            "1990/1/31 12:00",
            "1990.1.31 12:00",
            "1990年1月31日 12:00",
            "19900131 12:00",
        ):
            with self.subTest(raw=raw):
                dt = parse_datetime(raw)
                self.assertEqual(dt, datetime(1990, 1, 31, 12, 0))

    def test_default_hour_and_date_only(self):
        self.assertEqual(parse_datetime("1990-01-31"), datetime(1990, 1, 31, 12, 0))
        self.assertEqual(
            parse_datetime("1990-01-31", default_hour=0),
            datetime(1990, 1, 31, 0, 0),
        )

    def test_year_last_day_first_and_month_first(self):
        for raw in ("31/01/1990 12:00", "31-01-1990 12:00"):
            with self.subTest(raw=raw):
                notes = []
                dt = parse_datetime(raw, notes=notes)
                self.assertEqual(dt.date().isoformat(), "1990-01-31")
                self.assertTrue(any("日/月" in n or "纠正" in n for n in notes), notes)
        dt = parse_datetime("01/31/1990 12:00")
        self.assertEqual(dt.date().isoformat(), "1990-01-31")

    def test_obvious_swap_corrected_with_note(self):
        notes = []
        dt = parse_datetime("1990-31-01 12:00", notes=notes)
        self.assertEqual(dt, datetime(1990, 1, 31, 12, 0))
        self.assertTrue(any("纠正" in n for n in notes), notes)

    def test_ambiguous_day_month_defaults_to_day_first_with_note(self):
        notes = []
        dt = parse_datetime("01/02/1990 12:00", notes=notes)
        self.assertEqual(dt.date().isoformat(), "1990-02-01")
        self.assertTrue(any("歧义" in n and "日/月" in n for n in notes), notes)
        # 歧义提示里应给出另一种解释的示例，而不是悄悄猜测
        self.assertTrue(any("1990-01-02" in n for n in notes), notes)

    def test_out_of_range_dates_raise(self):
        for raw in (
            "32/13/1990 12:00",
            "1990-13-45 12:00",
            "1990-02-30 12:00",
            "1990-00-10 12:00",
        ):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError) as cm:
                    parse_datetime(raw)
                msg = str(cm.exception)
                self.assertTrue("无效" in msg or "越界" in msg, msg)

    def test_ambiguous_or_incomplete_date_raises_with_example(self):
        for raw in ("01/02/90", "12/25", "1990-01", "没有日期"):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError) as cm:
                    parse_datetime(raw)
                self.assertIn("示例", str(cm.exception))


class TimeFormatTests(unittest.TestCase):
    def test_chinese_ampm_with_half(self):
        dt = parse_datetime("1990-01-01 上午8点半")
        self.assertEqual(dt, datetime(1990, 1, 1, 8, 30))

    def test_chinese_pm_colon_time(self):
        dt = parse_datetime("1990-01-01 下午3:20")
        self.assertEqual(dt, datetime(1990, 1, 1, 15, 20))

    def test_chinese_hour_only_and_noon_midnight(self):
        self.assertEqual(parse_datetime("1990-01-01 下午3点"), datetime(1990, 1, 1, 15, 0))
        self.assertEqual(parse_datetime("1990-01-01 下午12点"), datetime(1990, 1, 1, 12, 0))
        self.assertEqual(parse_datetime("1990-01-01 上午12点"), datetime(1990, 1, 1, 0, 0))
        self.assertEqual(parse_datetime("1990-01-01 8点一刻"), datetime(1990, 1, 1, 8, 15))

    def test_24h_colon_time(self):
        self.assertEqual(parse_datetime("1990-01-01 14:30:15"), datetime(1990, 1, 1, 14, 30, 15))

    def test_24_00_rolls_to_next_day_with_note(self):
        notes = []
        dt = parse_datetime("1990-01-01 24:00", notes=notes)
        self.assertEqual(dt, datetime(1990, 1, 2, 0, 0))
        self.assertTrue(any("24:00" in n and "次日" in n for n in notes), notes)
        self.assertTrue(any("次日" in n for n in get_last_parse_notes()))

        dt2 = parse_datetime("1990-01-01 24点")
        self.assertEqual(dt2, datetime(1990, 1, 2, 0, 0))

    def test_invalid_times_raise(self):
        for raw in (
            "1990-01-01 25:00",
            "1990-01-01 12:60",
            "1990-01-01 24:01",
            "1990-01-01 下午13点",
            "1990-01-01 上午13:00",
            "1990-01-01 下午0点",
        ):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError) as cm:
                    parse_datetime(raw)
                msg = str(cm.exception)
                self.assertTrue("无效" in msg or "范围" in msg, msg)


class ShichenTests(unittest.TestCase):
    def test_standard_shichen(self):
        self.assertEqual(parse_datetime("1990-01-01 卯时"), datetime(1990, 1, 1, 6, 0))
        self.assertEqual(parse_datetime("1990-01-01 子时"), datetime(1990, 1, 1, 0, 0))
        self.assertEqual(parse_datetime("1990-01-01 丑时"), datetime(1990, 1, 1, 2, 0))

    def test_late_and_early_zi(self):
        self.assertEqual(parse_datetime("1990-01-01 晚子时"), datetime(1990, 1, 1, 23, 0))
        self.assertEqual(parse_datetime("1990-01-01 早子时"), datetime(1990, 1, 1, 0, 0))


class GenderAndSeparatorTests(unittest.TestCase):
    def test_gender_after_date_does_not_break_parsing(self):
        dt_m = parse_datetime("1990-01-01 12:00 男")
        dt_f = parse_datetime("1990-01-01 12:00 女")
        self.assertEqual(dt_m, dt_f)
        self.assertEqual(parse_gender("1990-01-01 12:00 男"), 1)
        self.assertEqual(parse_gender("1990-01-01 12:00 女"), 0)

    def test_common_separators_with_gender(self):
        dt = parse_datetime("1990年1月1日、女、下午3:20")
        self.assertEqual(dt, datetime(1990, 1, 1, 15, 20))
        self.assertEqual(parse_gender("1990年1月1日、女、下午3:20"), 0)

        dt2 = parse_datetime("1990/1/1，男，上午8点半")
        self.assertEqual(dt2, datetime(1990, 1, 1, 8, 30))
        self.assertEqual(parse_gender("1990/1/1，男，上午8点半"), 1)

        dt3 = parse_datetime("19900101 女 卯时")
        self.assertEqual(dt3, datetime(1990, 1, 1, 6, 0))
        self.assertEqual(parse_gender("19900101 女 卯时"), 0)

    def test_fullwidth_input(self):
        dt = parse_datetime("１９９０年１月１日 下午３：２０ 女")
        self.assertEqual(dt, datetime(1990, 1, 1, 15, 20))

    def test_parse_datetime_with_notes_helper(self):
        dt, notes = parse_datetime_with_notes("1990-01-01 24:00 男")
        self.assertEqual(dt, datetime(1990, 1, 2, 0, 0))
        self.assertTrue(any("次日" in n for n in notes), notes)


if __name__ == "__main__":
    unittest.main()
