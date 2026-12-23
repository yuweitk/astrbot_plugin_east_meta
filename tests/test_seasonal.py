import sys
import unittest
from datetime import datetime
from pathlib import Path

PLUGIN_DIR = Path(__file__).resolve().parents[1]
if str(PLUGIN_DIR.parent) not in sys.path:
    sys.path.insert(0, str(PLUGIN_DIR.parent))

from astrbot_plugin_east_meta.east_calc import Solar, parse_datetime  # noqa: E402
from astrbot_plugin_east_meta.seasonal import (  # noqa: E402
    _term,
    calc_feixing,
    calc_huangli,
    calc_liuren,
    calc_qimen,
)


class SeasonalTests(unittest.TestCase):
    def test_qimen_winter_solstice_and_grid(self):
        result = calc_qimen("2026-12-23 10:00")
        self.assertIn("节气：冬至", result)
        self.assertIn("中元　阳遁7局", result)
        self.assertIn("时干支：癸巳", result)
        self.assertIn("转盘九宫", result)
        self.assertIn("中五寄坤", result)
        self.assertEqual(len(result.splitlines()[-4:-1]), 3)

    def test_liuren_month_general_is_chou(self):
        result = calc_liuren("2026-12-23 10:00")
        self.assertIn("月将：丑（冬至）", result)
        self.assertIn("贵人临：", result)
        self.assertIn("四课：", result)
        self.assertNotIn("初传 子 → 中传 子 → 末传 子", result)

    def test_feixing_uses_li_chun_year(self):
        result = calc_feixing("2026-01-15")
        self.assertIn("年柱：乙巳", result)
        self.assertIn("流年入中：二黑", result)
        self.assertIn("立春换年，交节换月", result)

    def test_huangli_contains_officer_and_void(self):
        result = calc_huangli("2026-12-23 10:00")
        self.assertIn("建除十二神：", result)
        self.assertIn("日旬空：", result)
        self.assertIn("宜：", result)
        self.assertIn("忌：", result)

    def test_jieqi_changes_at_second(self):
        before = Solar.fromYmdHms(2026, 2, 4, 4, 2, 7).getLunar()
        after = Solar.fromYmdHms(2026, 2, 4, 4, 2, 8).getLunar()
        self.assertNotEqual(_term(before)[0], _term(after)[0])
        self.assertEqual(_term(before)[0], "大寒")
        self.assertEqual(_term(after)[0], "立春")

    def test_liuren_nine_methods(self):
        cases = {
            "2026-12-01 02:00": "贼克·下贼上",
            "2026-12-01 00:00": "贼克·上克下",
            "2026-12-02 14:00": "比用·下贼上",
            "2026-12-01 18:00": "涉害·下贼上",
            "2026-12-01 12:00": "涉害·察微·上克下",
            "2026-12-03 00:00": "涉害·见机·上克下",
            "2026-12-20 14:00": "涉害·缀瑕·下贼上",
            "2026-12-01 08:00": "遥克·蒿矢",
            "2026-12-01 06:00": "昴星·冬蛇掩目",
            "2026-12-10 02:00": "别责",
            "2026-12-11 02:00": "八专",
            "2026-12-01 04:00": "伏吟",
            "2026-12-11 16:00": "反吟·井栏射",
            "2026-12-01 16:00": "反吟·贼克·下贼上",
        }
        for when, method in cases.items():
            with self.subTest(when=when):
                result = calc_liuren(when)
                self.assertIn(f"（{method}）", result)
                self.assertNotIn("未算", result)

    def test_liuren_shehai_depth_and_ties(self):
        from astrbot_plugin_east_meta.seasonal import _shehai_depth, _sky
        # 丑将巳时：地盘戌临天盘午，午涉归本家途中受水克。
        sky = _sky("丑", "巳")
        self.assertGreaterEqual(_shehai_depth("午", sky), 1)
        self.assertEqual(_shehai_depth("午", _sky("午", "午")), 0)

    def test_liuren_noble_direction_follows_seat(self):
        result = calc_liuren("2026-12-23 10:00")
        self.assertIn("贵人临：戌", result)
        self.assertIn("逆行", result)

    def test_grid_format_is_three_rows(self):
        for fn in (calc_qimen, calc_liuren, calc_feixing, calc_huangli):
            with self.subTest(fn=fn.__name__):
                output = fn("2026-12-23 10:00")
                self.assertTrue(output.startswith("【"))
                self.assertGreaterEqual(len(output.splitlines()), 8)


if __name__ == "__main__":
    unittest.main()
