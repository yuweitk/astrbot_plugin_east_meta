import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

PLUGIN_DIR = Path(__file__).resolve().parents[1]
if str(PLUGIN_DIR.parent) not in sys.path:
    sys.path.insert(0, str(PLUGIN_DIR.parent))

from astrbot_plugin_east_meta import changes  # noqa: E402
from astrbot_plugin_east_meta.changes import calc_meihua, calc_xiaoliuren  # noqa: E402

WHEN = "2026-12-23 10:00"


class MeihuaTests(unittest.TestCase):
    def test_datetime_chart(self):
        result = calc_meihua(WHEN, method="datetime")
        self.assertTrue(result.startswith("【梅花易数排盘】\n▍"))
        for expected in (
            "UTC+8", "7+11+15=33", "33+6=39", "乾上艮下", "动爻：第3爻",
            "本卦：天山遁", "互卦：天风姤", "变卦：天地否", "错卦：地泽临",
            "综卦：雷天大壮", "体卦：乾（金）", "用卦：艮（土）", "用生体",
        ):
            self.assertIn(expected, result)

    def test_auto_dates_are_not_numbers(self):
        expected = calc_meihua(WHEN, method="datetime")
        for raw in (WHEN, "20261223 1000", "23/12/2026 巳时", "2026年12月23日10点"):
            with self.subTest(raw=raw):
                self.assertEqual(calc_meihua(raw), expected)
        self.assertIn("12:00:00 UTC+8", calc_meihua("20261223"))

    def test_now_and_add_hour(self):
        tz = timezone(timedelta(hours=8))
        with patch.object(changes, "datetime", wraps=datetime) as clock:
            clock.now.return_value = datetime(2026, 12, 23, 10, tzinfo=tz)
            self.assertEqual(calc_meihua(), calc_meihua(method="time"))
            self.assertIn("乾上艮下", calc_meihua())
            clock.now.assert_called_with(tz)
            clock.now.return_value = datetime(2026, 12, 23, 23, tzinfo=tz)
            chart = calc_meihua("12 25", method="number", add_hour=True)
            clock.now.assert_called_with(tz)
        self.assertIn("12+25+1=38", chart)
        self.assertIn("震上乾下", chart)
        self.assertIn("动爻：第2爻", chart)
        self.assertIn("动爻：第1爻", calc_meihua("12 25"))

    def test_three_and_zero_remainders(self):
        chart = calc_meihua("８，１６、１２")
        self.assertEqual(chart, calc_meihua("8 16 12", method="three"))
        self.assertIn("第三数单独定动爻", chart)
        self.assertIn("坤上坤下", chart)
        self.assertIn("动爻：第6爻", chart)
        self.assertIn("变卦：山地剥", chart)
        self.assertIn("体卦：艮（土）", calc_meihua("1 7 4"))

    def test_split(self):
        self.assertIn("12、25", calc_meihua("1225", method="split"))
        self.assertIn("1、23", calc_meihua("123"))
        self.assertIn("乾上坤下", calc_meihua("10"))

    def test_method_constraints(self):
        for text, method in (
            ("", "word"), ("", "datetime"), (WHEN, "time"), ("12 25", "time"),
            ("1 2 3", "datetime"), ("1 2 3", "number"), ("1 2", "three"),
            ("1 2", "split"), ("1", "auto"), ("20261223", "split"),
            (WHEN, "number"), ("2026/12/23", "three"), ("", "number"),
        ):
            with self.subTest(text=text, method=method), self.assertRaises(ValueError):
                calc_meihua(text, method=method)
        for text in ("", "123", "1 2 3", WHEN):
            with self.subTest(text=text), self.assertRaises(ValueError):
                calc_meihua(text, add_hour=True)
        with self.assertRaises(ValueError):
            calc_meihua("1 2", add_hour="false")


class InputAndXiaoliurenTests(unittest.TestCase):
    def test_three(self):
        chart = calc_xiaoliuren("1 2 3")
        self.assertTrue(chart.startswith("【小六壬排盘】\n▍"))
        for expected in ("月宫：大安", "日宫：留连", "时宫：赤口", "落宫：赤口"):
            self.assertIn(expected, chart)
        for text in ("", "   ", "1", "12 25", "123"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                calc_xiaoliuren(text)

    def test_date(self):
        chart = calc_xiaoliuren(WHEN)
        self.assertIn("月宫：小吉", chart)
        self.assertIn("日宫：大安", chart)
        self.assertIn("落宫：空亡", chart)
        self.assertEqual(chart, calc_xiaoliuren("20261223 10:00"))

    def test_no_partial_matches(self):
        for fn in (calc_meihua, calc_xiaoliuren):
            for text in (
                "abc", "1 a 2 3", "1 2 3 4", "1,,2,3", "-1 2 3", "1 0 3", "1.5 2 3",
                "20260230", "2026-13-01", "2026-12-23 25:00", WHEN + " 11:00", WHEN + "abc",
            ):
                with self.subTest(fn=fn.__name__, text=text), self.assertRaises(ValueError):
                    fn(text)


if __name__ == "__main__":
    unittest.main()
