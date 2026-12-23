import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PLUGINS_DIR = Path(__file__).resolve().parents[2]
if str(PLUGINS_DIR) not in sys.path:
    sys.path.insert(0, str(PLUGINS_DIR))

from astrbot_plugin_east_meta import hexcast  # noqa: E402


class InputTests(unittest.TestCase):
    def test_six_numbers_and_fullwidth(self):
        expected = hexcast.calc_liuyao("678989 | 2024-02-10 15:20")
        for raw in ("6 7 8 9 8 9", "6, 7,8,9,8,9", "６，７，８，９，８，９", "6、7、8、9、8、9"):
            with self.subTest(raw=raw):
                self.assertEqual(hexcast.calc_liuyao(raw + "｜2024年2月10日 下午3:20"), expected)

    def test_three_coins_six_times_then_replay(self):
        tosses = [2, 2, 2, 2, 2, 3, 2, 3, 3, 3, 3, 3, 3, 2, 3, 3, 3, 3]
        with patch.object(hexcast.random, "choice", side_effect=tosses) as choice:
            result = hexcast.calc_liuyao()
        self.assertEqual(choice.call_count, 18)
        self.assertIn("三钱随机", result)
        self.assertIn("原始六码：678989", result)
        replay = result.split("复算：")[1].splitlines()[0]
        self.assertEqual(hexcast.calc_liuyao(replay), result.replace("三钱随机", "手动输入"))

    def test_random_with_specified_date(self):
        with patch.object(hexcast.random, "choice", return_value=2):
            result = hexcast.calc_liuyao("| 2024-02-10")
        self.assertIn("复算：666666 | 2024-02-10 12:00", result)
        self.assertIn("本卦：坤为地（坤宫）　变卦：乾为天", result)

    def test_invalid_input_never_falls_back_to_random(self):
        with patch.object(hexcast.random, "choice") as choice:
            for raw in (
                "随便", "67898", "6789899", "678985", "6 7 8 9 8 10", "67 89 89",
                "6,,7,8,9,8,9", "678989!", "x678989", "678989 2024-02-10",
                "|", "678989 |", "| 随便", "678989 || 2024-02-10", "678989 | 2024-02-30",
                "678989 | 2024-02-10 25:00", "678989 | 2024-02-10 12:00 多余",
                "| 2024-02-10 12:00 13:00", "| 2024-02-10 2024-02-11", "| 2024-02-10 12:",
            ):
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    hexcast.calc_liuyao(raw)
            choice.assert_not_called()

    def test_parse_notes_and_rollover(self):
        result = hexcast.calc_liuyao("777777 | 2024-02-09 24:00")
        self.assertIn("次日", result)
        self.assertIn("复算：777777 | 2024-02-10 00:00", result)
        self.assertIn("甲辰", result)


class ChartTests(unittest.TestCase):
    def test_qian_static(self):
        result = hexcast.calc_liuyao("777777 | 2024-02-10 12:00")
        self.assertEqual(result.splitlines()[0], "【六爻排盘】")
        self.assertIn("干支：甲辰 丙寅 甲辰", result)
        self.assertIn("旬空：寅卯", result)
        self.assertIn("本卦：乾为天（乾宫）　变卦：乾为天", result)
        self.assertIn("动爻：无", result)
        self.assertIn("世爻：6　应爻：3", result)
        rows = [line for line in result.splitlines() if "▅" in line]
        self.assertEqual([line.split()[0] for line in rows], ["玄武", "白虎", "腾蛇", "勾陈", "朱雀", "青龙"])
        self.assertIn("父母壬戌土", rows[0])
        self.assertIn("兄弟壬申金", rows[1])
        self.assertIn("官鬼壬午火", rows[2])
        self.assertIn("父母甲辰土", rows[3])
        self.assertIn("妻财甲寅木", rows[4])
        self.assertIn("子孙甲子水", rows[5])
        self.assertIn("▍伏神\n无", result)

    def test_all_yang_moving(self):
        result = hexcast.calc_liuyao("999999 | 2024-02-10")
        self.assertIn("本卦：乾为天（乾宫）　变卦：坤为地", result)
        self.assertEqual(result.count("○"), 6)
        self.assertIn("兄弟癸酉金", result)
        self.assertIn("父母乙未土", result)

    def test_mixed_moving_lines_bottom_first(self):
        result = hexcast.calc_liuyao("678989 | 2024-02-10")
        self.assertIn("本卦：火水未济（离宫）　变卦：地泽临", result)
        self.assertIn("互卦：水火既济　动爻：初爻、四爻、上爻", result)
        rows = [line for line in result.splitlines() if "▅" in line]
        self.assertIn("青龙", rows[5])
        self.assertIn("父母戊寅木", rows[5])
        self.assertIn("Ⅹ", rows[5])
        self.assertIn("朱雀", rows[4])
        self.assertIn("子孙戊辰土", rows[4])
        self.assertIn("玄武", rows[0])
        self.assertIn("兄弟己巳火", rows[0])
        self.assertIn("应", rows[0])

    def test_hidden_relative_uses_original_not_changed(self):
        result = hexcast.calc_liuyao("677777 | 2024-02-10")
        self.assertIn("本卦：天风姤（乾宫）　变卦：乾为天", result)
        self.assertIn("▍伏神\n二爻：妻财甲寅木", result)
        self.assertEqual(result.count("飞神："), 1)

    def test_month_changes_at_solar_term(self):
        before = hexcast.calc_liuyao("777777 | 2024-02-04 16:00")
        after = hexcast.calc_liuyao("777777 | 2024-02-04 17:00")
        self.assertIn("乙丑", before)
        self.assertIn("丙寅", after)
        for result in (before, after):
            self.assertIn("旬空：辰巳", result)
            self.assertIn("勾陈", result)


if __name__ == "__main__":
    unittest.main()
