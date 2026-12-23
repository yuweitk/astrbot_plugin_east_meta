"""东玄排盘计算核心：只返回计算结果，不做吉凶解读。"""

from __future__ import annotations

import math
import random
import re
import unicodedata
from datetime import date, datetime, timedelta
from typing import Any

try:
    from lunar_python import Solar, Lunar
except Exception:  # pragma: no cover
    Solar = Lunar = None

# ---------- 基础常量 ----------

TIANGAN = list("甲乙丙丁戊己庚辛壬癸")
DIZHI = list("子丑寅卯辰巳午未申酉戌亥")
GAN_WUXING = dict(zip(TIANGAN, list("木木火火土土金金水水")))
ZHI_WUXING = dict(zip(DIZHI, list("水土木木土火火土金金土水")))
WUXING_SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
WUXING_KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}

TRIGRAMS = {
    "乾": (1, 1, 1), "兑": (1, 1, 0), "离": (1, 0, 1), "震": (1, 0, 0),
    "巽": (0, 1, 1), "坎": (0, 1, 0), "艮": (0, 0, 1), "坤": (0, 0, 0),
}
TRIGRAM_BY_BITS = {v: k for k, v in TRIGRAMS.items()}
TRIGRAM_WUXING = {"乾": "金", "兑": "金", "离": "火", "震": "木", "巽": "木", "坎": "水", "艮": "土", "坤": "土"}
GUA64 = {
    ("乾", "乾"): "乾为天", ("乾", "兑"): "天泽履", ("乾", "离"): "天火同人", ("乾", "震"): "天雷无妄",
    ("乾", "巽"): "天风姤", ("乾", "坎"): "天水讼", ("乾", "艮"): "天山遁", ("乾", "坤"): "天地否",
    ("兑", "乾"): "泽天夬", ("兑", "兑"): "兑为泽", ("兑", "离"): "泽火革", ("兑", "震"): "泽雷随",
    ("兑", "巽"): "泽风大过", ("兑", "坎"): "泽水困", ("兑", "艮"): "泽山咸", ("兑", "坤"): "泽地萃",
    ("离", "乾"): "火天大有", ("离", "兑"): "火泽睽", ("离", "离"): "离为火", ("离", "震"): "火雷噬嗑",
    ("离", "巽"): "火风鼎", ("离", "坎"): "火水未济", ("离", "艮"): "火山旅", ("离", "坤"): "火地晋",
    ("震", "乾"): "雷天大壮", ("震", "兑"): "雷泽归妹", ("震", "离"): "雷火丰", ("震", "震"): "震为雷",
    ("震", "巽"): "雷风恒", ("震", "坎"): "雷水解", ("震", "艮"): "雷山小过", ("震", "坤"): "雷地豫",
    ("巽", "乾"): "风天小畜", ("巽", "兑"): "风泽中孚", ("巽", "离"): "风火家人", ("巽", "震"): "风雷益",
    ("巽", "巽"): "巽为风", ("巽", "坎"): "风水涣", ("巽", "艮"): "风山渐", ("巽", "坤"): "风地观",
    ("坎", "乾"): "水天需", ("坎", "兑"): "水泽节", ("坎", "离"): "水火既济", ("坎", "震"): "水雷屯",
    ("坎", "巽"): "水风井", ("坎", "坎"): "坎为水", ("坎", "艮"): "水山蹇", ("坎", "坤"): "水地比",
    ("艮", "乾"): "山天大畜", ("艮", "兑"): "山泽损", ("艮", "离"): "山火贲", ("艮", "震"): "山雷颐",
    ("艮", "巽"): "山风蛊", ("艮", "坎"): "山水蒙", ("艮", "艮"): "艮为山", ("艮", "坤"): "山地剥",
    ("坤", "乾"): "地天泰", ("坤", "兑"): "地泽临", ("坤", "离"): "地火明夷", ("坤", "震"): "地雷复",
    ("坤", "巽"): "地风升", ("坤", "坎"): "地水师", ("坤", "艮"): "地山谦", ("坤", "坤"): "坤为地",
}
# 八宫卦序：本宫、一世、二世、三世、四世、五世、游魂、归魂
BA_GONG_FLIPS = [
    (),
    (0,),
    (0, 1),
    (0, 1, 2),
    (0, 1, 2, 3),
    (0, 1, 2, 3, 4),
    (0, 1, 2, 4),
    (4,),
]
SHI_POS_BY_STEP = [6, 1, 2, 3, 4, 5, 4, 3]
NAJIA = {
    "乾": (["甲子", "甲寅", "甲辰"], ["壬午", "壬申", "壬戌"]),
    "坤": (["乙未", "乙巳", "乙卯"], ["癸丑", "癸亥", "癸酉"]),
    "震": (["庚子", "庚寅", "庚辰"], ["庚午", "庚申", "庚戌"]),
    "巽": (["辛丑", "辛亥", "辛酉"], ["辛未", "辛巳", "辛卯"]),
    "坎": (["戊寅", "戊辰", "戊午"], ["戊申", "戊戌", "戊子"]),
    "离": (["己卯", "己丑", "己亥"], ["己酉", "己未", "己巳"]),
    "艮": (["丙辰", "丙午", "丙申"], ["丙戌", "丙子", "丙寅"]),
    "兑": (["丁巳", "丁卯", "丁丑"], ["丁亥", "丁酉", "丁未"]),
}


def _build_gong_map():
    mapping = {}
    for trig in ["乾", "兑", "离", "震", "巽", "坎", "艮", "坤"]:
        base = list(TRIGRAMS[trig]) * 2
        for step, flips in enumerate(BA_GONG_FLIPS):
            lines = base[:]
            for idx in flips:
                lines[idx] ^= 1
            upper = TRIGRAM_BY_BITS[tuple(lines[3:6])]
            lower = TRIGRAM_BY_BITS[tuple(lines[0:3])]
            shi = SHI_POS_BY_STEP[step]
            ying = shi + 3 if shi + 3 <= 6 else shi - 3
            mapping[(upper, lower)] = {
                "palace": trig,
                "element": TRIGRAM_WUXING[trig],
                "step": step,
                "shi": shi,
                "ying": ying,
            }
    return mapping


GONG_MAP = _build_gong_map()


def _wuxing_rel(a: str, b: str) -> str:
    """以 a 为我，b 为对方，返回六亲关系。"""
    if a == b:
        return "兄弟"
    if WUXING_SHENG.get(a) == b:
        return "子孙"
    if WUXING_SHENG.get(b) == a:
        return "父母"
    if WUXING_KE.get(a) == b:
        return "妻财"
    if WUXING_KE.get(b) == a:
        return "官鬼"
    return ""


# ---------- 输入解析 ----------

_PARSE_DATE_HINT = (
    "日期格式示例：1990-01-01、1990/1/1、1990.1.1、1990年1月1日、19900101、"
    "31/01/1990、01/31/1990（月/日有歧义时默认按中国习惯 day-first 解释）"
)
_LAST_PARSE_NOTES: list[str] = []

_AMPM_AM = ("上午", "早上", "早晨", "清晨", "凌晨")
_AMPM_PM = ("下午", "午后", "傍晚", "晚上", "夜晚", "夜里", "晚间", "中午")
_AMPM_PATTERN = "|".join(_AMPM_AM + _AMPM_PM)

_RE_DATE = re.compile(
    r"(?<!\d)(\d{4})\s*[-/.年]\s*(\d{1,2})\s*[-/.月]\s*(\d{1,2})(?:\s*[日号]|(?!\d))"
)
_RE_DATE_COMPACT = re.compile(r"(?<!\d)(\d{4})(\d{2})(\d{2})(?!\d)")
_RE_DATE_DMY = re.compile(
    r"(?<!\d)(\d{1,2})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{4})(?!\d)"
)
_RE_TIME = re.compile(
    rf"(?P<ampm>{_AMPM_PATTERN})?\s*(?<!\d)(?P<h>\d{{1,2}})\s*[:时点]\s*"
    rf"(?P<mi>\d{{1,2}}|半|一刻|三刻)(?:\s*[:分]\s*(?P<s>\d{{1,2}}))?\s*分?(?!\d)"
)
_RE_TIME_HOUR_ONLY = re.compile(
    rf"(?P<ampm>{_AMPM_PATTERN})?\s*(?<!\d)(?P<h>\d{{1,2}})\s*[点时](?!\d)"
)
_RE_SHICHEN = re.compile(r"(晚子时|早子时|[子丑寅卯辰巳午未申酉戌亥]时)")
_RE_TIME_COMPACT = re.compile(r"(?<!\d)([01]?\d|2[0-4])([0-5]\d)(?!\d)")
_RE_TIME_HOUR = re.compile(r"(?<![\d/.-])([01]?\d|2[0-3])(?!\d|\s*[-/.]\s*\d)")
_RE_TWO_DIGIT_YEAR = re.compile(
    r"(?<!\d)\d{1,2}\s*[-/.]\s*\d{1,2}\s*[-/.]\s*\d{2}(?!\d)"
)

# 时辰取区间中点：子时 23:00-01:00 -> 00:00，卯时 05:00-07:00 -> 06:00
_SHICHEN_HOURS = {
    "子": 0, "丑": 2, "寅": 4, "卯": 6, "辰": 8, "巳": 10,
    "午": 12, "未": 14, "申": 16, "酉": 18, "戌": 20, "亥": 22,
}


def _normalize_text(text: str) -> str:
    s = unicodedata.normalize("NFKC", str(text or ""))
    table = str.maketrans({
        "，": " ", "、": " ", "；": ";", "：": ":", "　": " ",
        "（": " ", "）": " ", "＝": "=", "／": "/",
    })
    s = s.translate(table).strip()
    # 允许“1990 1 1 12点”这种纯空格分隔日期，不用输入横线或斜杠。
    s = re.sub(r"(?<!\d)(\d{4})\s+(\d{1,2})\s+(\d{1,2})(?!\d)", r"\1-\2-\3", s)
    return s


def _add_note(notes: list[str], message: str) -> None:
    notes.append(message)


def get_last_parse_notes() -> list[str]:
    """返回最近一次 parse_datetime 的解析提示（如 24:00、日期纠正、月日歧义）。"""
    return list(_LAST_PARSE_NOTES)


def _try_date(y: int, mo: int, d: int) -> date | None:
    try:
        return date(y, mo, d)
    except ValueError:
        return None


def _resolve_year_first(y: int, mo: int, d: int, raw: str, notes: list[str]) -> date:
    direct = _try_date(y, mo, d)
    if direct is not None:
        return direct
    # 明显的月/日错序（如 1990-31-01）尝试纠正，并明确记录
    swapped = _try_date(y, d, mo)
    if swapped is not None:
        _add_note(notes, f"日期 {raw} 月/日顺序疑似写反，已纠正为 {swapped.isoformat()}")
        return swapped
    raise ValueError(
        f"日期无效或数值越界：{raw}（年={y}，月={mo}，日={d}；月应为 1-12，日应为 1-31）"
    )


def _resolve_year_last(a: int, b: int, y: int, raw: str, notes: list[str]) -> date:
    day_first = _try_date(y, b, a)    # D/M/YYYY
    month_first = _try_date(y, a, b)  # M/D/YYYY
    if day_first is not None and month_first is not None:
        if day_first == month_first:
            _add_note(notes, f"日期 {raw} 已按日/月/年解释为 {day_first.isoformat()}")
        else:
            _add_note(
                notes,
                f"日期 {raw} 存在日/月歧义，已按中国习惯 day-first 按日/月/年解释为 "
                f"{day_first.isoformat()}；若原意为月/日/年则为 {month_first.isoformat()}，"
                "可用 YYYY-MM-DD 明确指定",
            )
        return day_first
    if day_first is not None:
        _add_note(
            notes,
            f"日期 {raw} 已按日/月/年解释并纠正为 {day_first.isoformat()}",
        )
        return day_first
    if month_first is not None:
        _add_note(
            notes,
            f"日期 {raw} 仅符合月/日/年格式，已按 M/D/YYYY 解释为 {month_first.isoformat()}",
        )
        return month_first
    raise ValueError(
        f"日期无效或数值越界：{raw}（年={y}，第一数={a}，第二数={b}；月应为 1-12，日应为 1-31）"
    )


def _extract_date(text: str, notes: list[str]) -> tuple[date | None, str]:
    m = _RE_DATE.search(text)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        raw = m.group(0).strip()
        resolved = _resolve_year_first(y, mo, d, raw, notes)
        return resolved, text[: m.start()] + " " + text[m.end() :]
    m = _RE_DATE_COMPACT.search(text)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        raw = m.group(0).strip()
        resolved = _resolve_year_first(y, mo, d, raw, notes)
        return resolved, text[: m.start()] + " " + text[m.end() :]
    m = _RE_DATE_DMY.search(text)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        raw = m.group(0).strip()
        resolved = _resolve_year_last(a, b, y, raw, notes)
        return resolved, text[: m.start()] + " " + text[m.end() :]
    return None, text


def _resolve_time(
    h: int, mi: int, s: int, ampm: str | None, raw: str, notes: list[str]
) -> tuple[int, int, int, int]:
    """返回 (时, 分, 秒, 跨日天数)。"""
    if mi > 59 or s > 59:
        raise ValueError(
            f"时间无效或超出范围：{raw}（分/秒应为 0-59）。"
            "示例：12:00、下午3:20、上午8点半、卯时、24:00（按次日 00:00 处理）"
        )
    if h == 24:
        if ampm:
            raise ValueError(f"12 小时制时间无效：{raw}（上午/下午时间小时应为 1-12）")
        if mi != 0 or s != 0:
            raise ValueError(
                f"时间无效或超出范围：{raw}（仅 24:00 有效，并按次日 00:00 处理）"
            )
        detail = "" if "24:00" in raw else "（即 24:00）"
        _add_note(notes, f"时间 {raw}{detail} 已按次日 00:00 处理")
        return 0, 0, 0, 1
    if h > 23:
        raise ValueError(
            f"时间无效或超出范围：{raw}（小时应为 0-23，24:00 按次日 00:00 处理）。"
            "示例：12:00、下午3:20、上午8点半、卯时"
        )
    if ampm:
        if not (1 <= h <= 12):
            raise ValueError(
                f"12 小时制时间无效：{raw}（{ampm}时间小时应为 1-12）。"
                "示例：上午8点半、下午3:20"
            )
        if ampm in _AMPM_AM:
            if h == 12:
                h = 0
        else:
            if h != 12:
                h += 12
    return h, mi, s, 0


def _extract_time(
    text: str, notes: list[str]
) -> tuple[tuple[int, int, int, int] | None, str]:
    m = _RE_TIME.search(text)
    if m:
        ampm = m.group("ampm")
        h = int(m.group("h"))
        mi_raw = m.group("mi")
        if mi_raw == "半":
            mi = 30
        elif mi_raw == "一刻":
            mi = 15
        elif mi_raw == "三刻":
            mi = 45
        else:
            mi = int(mi_raw)
        s = int(m.group("s") or 0)
        resolved = _resolve_time(h, mi, s, ampm, m.group(0).strip(), notes)
        return resolved, text[: m.start()] + " " + text[m.end() :]
    m = _RE_TIME_HOUR_ONLY.search(text)
    if m:
        resolved = _resolve_time(
            int(m.group("h")), 0, 0, m.group("ampm"), m.group(0).strip(), notes
        )
        return resolved, text[: m.start()] + " " + text[m.end() :]
    m = _RE_SHICHEN.search(text)
    if m:
        token = m.group(1)
        if token == "晚子时":
            h = 23
        elif token == "早子时":
            h = 0
        else:
            h = _SHICHEN_HOURS[token[0]]
        return (h, 0, 0, 0), text[: m.start()] + " " + text[m.end() :]
    m = _RE_TIME_COMPACT.search(text)
    if m:
        h, mi = int(m.group(1)), int(m.group(2))
        resolved = _resolve_time(h, mi, 0, None, m.group(0), notes)
        return resolved, text[: m.start()] + " " + text[m.end() :]
    m = _RE_TIME_HOUR.search(text)
    if m:
        h = int(m.group(1))
        resolved = _resolve_time(h, 0, 0, None, m.group(0), notes)
        return resolved, text[: m.start()] + " " + text[m.end() :]
    return None, text


def parse_datetime(
    text: str, default_hour: int = 12, notes: list[str] | None = None
) -> datetime:
    """解析东玄输入中的日期时间。

    支持：
    - 日期：YYYY-MM-DD、YYYY/M/D、YYYY.M.D、YYYY年M月D日、YYYYMMDD、
      D/M/YYYY、M/D/YYYY（D/M 与 M/D 都合理时默认中国 day-first，并给出提示）
    - 时间：24 小时制、上午/下午等中文时段、8点半/8点一刻、卯时等时辰、晚子时
    - 24:00 按次日 00:00 处理并记录提示；其余超范围时间报错
    - 日期后可附带“男/女”性别字段及空格、顿号、逗号等分隔符

    notes 可选传入列表，用于接收解析提示；也可通过 get_last_parse_notes() 获取。
    """
    if not (0 <= int(default_hour) <= 23):
        raise ValueError(f"默认小时超出范围：{default_hour}（应为 0-23）")

    normalized = _normalize_text(text)
    # 支持“今天/昨天/明天”，不用输入具体日期。
    for word, delta in (("今天", 0), ("今日", 0), ("昨天", -1), ("昨日", -1), ("明天", 1), ("明日", 1)):
        if word in normalized:
            day = date.today() + timedelta(days=delta)
            normalized = normalized.replace(word, day.strftime("%Y-%m-%d"))

    # 中文数字时间：十点、十二点半、下午三点十分。
    def _cn_num(text: str) -> int:
        digits = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
                  "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
        if text.isdigit():
            return int(text)
        if "十" in text:
            left, _, right = text.partition("十")
            return (digits.get(left, 1) if left else 1) * 10 + (digits.get(right, 0) if right else 0)
        return digits.get(text, 0)

    def _cn_time(m: re.Match) -> str:
        h = _cn_num(m.group("h"))
        mi = m.group("mi")
        if mi:
            return f" {h}点{_cn_num(mi)}分"
        return f" {h}点"

    normalized = re.sub(
        r"(?P<h>[一二三四五六七八九十两]{1,3})点(?:\s*(?P<mi>[一二三四五六七八九十]{1,3})\s*分?)?",
        _cn_time,
        normalized,
    )
    local_notes: list[str] = []
    _LAST_PARSE_NOTES.clear()

    d, rest = _extract_date(normalized, local_notes)
    if d is None:
        if _RE_TWO_DIGIT_YEAR.search(normalized):
            raise ValueError(
                f"日期存在歧义：{text!r} 使用了两位年份，无法判断世纪。"
                f"{_PARSE_DATE_HINT}"
            )
        raise ValueError(f"无法解析日期：{text!r}。{_PARSE_DATE_HINT}")

    t, rest = _extract_time(rest, local_notes)
    if t is None:
        h, mi, s, day_offset = int(default_hour), 0, 0, 0
    else:
        h, mi, s, day_offset = t

    base = datetime(d.year, d.month, d.day)
    dt = base + timedelta(days=day_offset, hours=h, minutes=mi, seconds=s)

    _LAST_PARSE_NOTES.extend(local_notes)
    if notes is not None:
        notes.extend(local_notes)
    return dt


def parse_datetime_with_notes(
    text: str, default_hour: int = 12
) -> tuple[datetime, list[str]]:
    """解析日期时间并同时返回解析提示。"""
    notes: list[str] = []
    dt = parse_datetime(text, default_hour=default_hour, notes=notes)
    return dt, notes


def parse_gender(text: str = "") -> int:
    """返回 1 男 / 0 女。日期解析不会受性别字段影响。"""
    t = str(text or "")
    tl = t.lower()
    if "女" in t or re.search(r"(?<![a-z])(female|f)(?![a-z])", tl):
        return 0
    if "男" in t or re.search(r"(?<![a-z])(male|m)(?![a-z])", tl):
        return 1
    return 1


def _require_lunar():
    if Solar is None:
        raise RuntimeError("缺少 lunar_python 依赖，请安装 requirements.txt")


def to_lunar(dt: datetime):
    _require_lunar()
    return Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0).getLunar()


# ---------- 八字 ----------

def calc_bazi(text: str, *, year_boundary: str = "lichun", late_zi: str = "next_day", yun_sect: int = 1) -> str:
    """八字年柱固定以立春为界；晚子时只控制日柱，sect 控制起运算法。"""
    boundary = str(year_boundary).lower()
    if boundary not in ("lichun", "立春", "normal", "exact"):
        raise ValueError("八字年界固定为立春；year_boundary 须为 lichun/立春")
    late = str(late_zi).lower()
    if late not in ("next_day", "current", "次日", "当日"):
        raise ValueError("八字晚子时须为 next_day 或 current")
    if isinstance(yun_sect, bool) or yun_sect not in (1, 2):
        raise ValueError("起运 sect 须为 1 或 2")
    next_day = late in ("next_day", "次日")
    parse_notes: list[str] = []
    dt = parse_datetime(text, notes=parse_notes)
    gender = parse_gender(text)
    if not re.search(r"(?:男|女|(?<![a-z])(?:male|female|m|f)(?![a-z]))", text, re.I):
        parse_notes.append("未提供性别，按男命排大运；可补充男/女切换顺逆")
    if dt.hour == 23:
        parse_notes.append(f"晚子时日界口径：{'归次日' if next_day else '归当日'}")
    lunar = to_lunar(dt)
    ec = lunar.getEightChar()
    ec.setSect(1 if next_day else 2)
    pillars = [
        ("年柱", ec.getYear(), ec.getYearShiShenGan(), ec.getYearHideGan(), ec.getYearNaYin(), ec.getYearDiShi(), ec.getYearXunKong(), ec.getYearShiShenZhi()),
        ("月柱", ec.getMonth(), ec.getMonthShiShenGan(), ec.getMonthHideGan(), ec.getMonthNaYin(), ec.getMonthDiShi(), ec.getMonthXunKong(), ec.getMonthShiShenZhi()),
        ("日柱", ec.getDay(), ec.getDayShiShenGan(), ec.getDayHideGan(), ec.getDayNaYin(), ec.getDayDiShi(), ec.getDayXunKong(), ec.getDayShiShenZhi()),
        ("时柱", ec.getTime(), ec.getTimeShiShenGan(), ec.getTimeHideGan(), ec.getTimeNaYin(), ec.getTimeDiShi(), ec.getTimeXunKong(), ec.getTimeShiShenZhi()),
    ]
    lines = ["【八字排盘】", f"公历：{dt:%Y-%m-%d %H:%M} 性别：{'男' if gender else '女'}"]
    lines.extend(f"提示：{note}" for note in parse_notes)
    lines.extend([
        f"农历：{lunar.toString()}", f"年柱：{ec.getYear()}（立春年界）",
        f"月柱：{ec.getMonth()}（按节气）", f"日柱：{ec.getDay()}（{'23点换日' if next_day else '0点换日'}）",
        f"时柱：{ec.getTime()}", "────────────────", "四柱",
    ])
    for label, gz, sg, hg, ny, ds, xk, ssz in pillars:
        hide = "、".join(f"{h}({s})" for h, s in zip(hg, ssz)) if hg else "—"
        lines.append(f"{label}：{gz}｜天干十神 {sg}｜藏干 {hide}｜纳音 {ny}｜长生 {ds}｜旬空 {xk}")
    elements = {k: 0 for k in "金木水火土"}
    for ch in ec.getYear() + ec.getMonth() + ec.getDay() + ec.getTime():
        if ch in GAN_WUXING:
            elements[GAN_WUXING[ch]] += 1
        elif ch in ZHI_WUXING:
            elements[ZHI_WUXING[ch]] += 1
    lines.extend(["五行(干支计数)：" + "、".join(f"{k}{v}" for k, v in elements.items()), "────────────────"])
    yun = ec.getYun(gender, sect=yun_sect)
    da_yun = yun.getDaYun(8)
    lines.append(f"起运：{yun.getStartYear()}年{yun.getStartMonth()}个月{yun.getStartDay()}天｜{'顺行' if yun.isForward() else '逆行'}｜sect {yun_sect}")
    yun_items = [f"{item.getStartAge()}岁 {item.getGanZhi()}" for item in da_yun if item.getGanZhi()]
    lines.append("大运：" + "、".join(yun_items))
    lines.append("────────────────")
    from .bazi_extra import detail_lines
    lines.extend(detail_lines(ec, dt, gender, yun))
    return "\n".join(lines)


# ---------- 紫微斗数（参考 Renhuai123/ziwei-doushu 与 iztro 口径的简化本地实现） ----------

ZIWEI_PALACES = ["命宫", "兄弟", "夫妻", "子女", "财帛", "疾厄", "迁移", "交友", "官禄", "田宅", "福德", "父母"]
ZIWEI_FIVE = {"水": 2, "木": 3, "金": 4, "土": 5, "火": 6}
SIHUA_TABLE = {
    "甲": {"禄": "廉贞", "权": "破军", "科": "武曲", "忌": "太阳"},
    "乙": {"禄": "天机", "权": "天梁", "科": "紫微", "忌": "太阴"},
    "丙": {"禄": "天同", "权": "天机", "科": "文昌", "忌": "廉贞"},
    "丁": {"禄": "太阴", "权": "天同", "科": "天机", "忌": "巨门"},
    "戊": {"禄": "贪狼", "权": "太阴", "科": "右弼", "忌": "天机"},
    "己": {"禄": "武曲", "权": "贪狼", "科": "天梁", "忌": "文曲"},
    "庚": {"禄": "太阳", "权": "武曲", "科": "太阴", "忌": "天同"},
    "辛": {"禄": "巨门", "权": "太阳", "科": "文曲", "忌": "文昌"},
    "壬": {"禄": "天梁", "权": "紫微", "科": "左辅", "忌": "武曲"},
    "癸": {"禄": "破军", "权": "巨门", "科": "太阴", "忌": "贪狼"},
}
MINGZHU_BY_ZHI = {"子": "贪狼", "丑": "巨门", "寅": "禄存", "卯": "文曲", "辰": "廉贞", "巳": "武曲",
                   "午": "破军", "未": "武曲", "申": "廉贞", "酉": "文曲", "戌": "禄存", "亥": "巨门"}
SHENZHU_BY_ZHI = {"子": "火星", "丑": "天相", "寅": "天梁", "卯": "天同", "辰": "文昌", "巳": "天机",
                   "午": "火星", "未": "天相", "申": "天梁", "酉": "天同", "戌": "文昌", "亥": "天机"}
_ZIWEI_POS_TABLE = {2: {1: 1, 2: 2, 3: 2, 4: 3, 5: 3, 6: 4, 7: 4, 8: 5, 9: 5, 10: 6, 11: 6, 12: 7, 13: 7, 14: 8, 15: 8, 16: 9, 17: 9, 18: 10, 19: 10, 20: 11, 21: 11, 22: 0, 23: 0, 24: 1, 25: 1, 26: 2, 27: 2, 28: 3, 29: 3, 30: 4}, 3: {1: 4, 2: 1, 3: 2, 4: 5, 5: 2, 6: 3, 7: 6, 8: 3, 9: 4, 10: 7, 11: 4, 12: 5, 13: 8, 14: 5, 15: 6, 16: 9, 17: 6, 18: 7, 19: 10, 20: 7, 21: 8, 22: 11, 23: 8, 24: 9, 25: 0, 26: 9, 27: 10, 28: 1, 29: 10, 30: 11}, 4: {1: 11, 2: 4, 3: 1, 4: 2, 5: 0, 6: 5, 7: 2, 8: 3, 9: 1, 10: 6, 11: 3, 12: 4, 13: 2, 14: 7, 15: 4, 16: 5, 17: 3, 18: 8, 19: 5, 20: 6, 21: 4, 22: 9, 23: 6, 24: 7, 25: 5, 26: 10, 27: 7, 28: 8, 29: 6, 30: 11}, 5: {1: 6, 2: 11, 3: 4, 4: 1, 5: 2, 6: 7, 7: 0, 8: 5, 9: 2, 10: 3, 11: 8, 12: 1, 13: 6, 14: 3, 15: 4, 16: 9, 17: 2, 18: 7, 19: 4, 20: 5, 21: 10, 22: 3, 23: 8, 24: 5, 25: 6, 26: 11, 27: 4, 28: 9, 29: 6, 30: 7}, 6: {1: 9, 2: 6, 3: 11, 4: 4, 5: 1, 6: 2, 7: 10, 8: 7, 9: 0, 10: 5, 11: 2, 12: 3, 13: 11, 14: 8, 15: 1, 16: 6, 17: 3, 18: 4, 19: 0, 20: 9, 21: 2, 22: 7, 23: 4, 24: 5, 25: 1, 26: 10, 27: 3, 28: 8, 29: 5, 30: 6}}


def _ziwei_position(ju: int, day: int) -> int:
    """五行局数 + 农历生日 -> 紫微所在支序（子=0），与 iztro / 紫微斗数通行表核对。"""
    return _ZIWEI_POS_TABLE.get(ju, {}).get(day, 0)


def _ziwei_nayin_ju(gz: str) -> int:
    """由命宫干支纳音取五行局。"""
    # 六十甲子纳音五行简化表
    nayin = {
        "甲子": "金", "乙丑": "金", "丙寅": "火", "丁卯": "火", "戊辰": "木", "己巳": "木", "庚午": "土", "辛未": "土", "壬申": "金", "癸酉": "金",
        "甲戌": "火", "乙亥": "火", "丙子": "水", "丁丑": "水", "戊寅": "土", "己卯": "土", "庚辰": "金", "辛巳": "金", "壬午": "木", "癸未": "木",
        "甲申": "水", "乙酉": "水", "丙戌": "土", "丁亥": "土", "戊子": "火", "己丑": "火", "庚寅": "木", "辛卯": "木", "壬辰": "水", "癸巳": "水",
        "甲午": "金", "乙未": "金", "丙申": "火", "丁酉": "火", "戊戌": "木", "己亥": "木", "庚子": "土", "辛丑": "土", "壬寅": "金", "癸卯": "金",
        "甲辰": "火", "乙巳": "火", "丙午": "水", "丁未": "水", "戊申": "土", "己酉": "土", "庚戌": "金", "辛亥": "金", "壬子": "木", "癸丑": "木",
        "甲寅": "水", "乙卯": "水", "丙辰": "土", "丁巳": "土", "戊午": "火", "己未": "火", "庚申": "木", "辛酉": "木", "壬戌": "水", "癸亥": "水",
    }
    el = nayin.get(gz, "水")
    return ZIWEI_FIVE[el]


def calc_ziwei(text: str, *, school: str = "default", year_divide: str = "normal", late_zi: str = "forward", leap_month: str = "split", astro_type: str = "heaven", geng: str | None = None) -> str:
    """用 x-iztro 排盘，支持五套庚年四化，并保留输入对应的原始农历日期。"""
    parse_notes: list[str] = []
    dt = parse_datetime(text, notes=parse_notes)
    gender = parse_gender(text)
    if not re.search(r"(?:男|女|(?<![a-z])(?:male|female|m|f)(?![a-z]))", text, re.I):
        parse_notes.append("未提供性别，按男命排大限；可补充女切换顺逆")
    year_key = str(year_divide).lower()
    if year_key not in ("normal", "exact", "春节", "立春", "newyear", "lichun"):
        raise ValueError("紫微年界须为 normal/春节 或 exact/立春")
    late_key = str(late_zi).lower()
    if late_key not in ("forward", "current", "次日", "当日"):
        raise ValueError("晚子时须为 forward/次日 或 current/当日")
    leap_key = str(leap_month).lower()
    leap_aliases = {"split": "split", "半月": "split", "next-month": "next-month", "下月": "next-month", "prev-month": "prev-month", "origin": "origin", "origin-month": "origin", "本月": "origin"}
    if leap_key not in leap_aliases:
        raise ValueError("闰月口径须为 split/next-month/prev-month/origin")
    leap_mode = leap_aliases[leap_key]
    astro_key = str(astro_type).lower()
    if astro_key not in ("heaven", "earth", "human"):
        raise ValueError("盘型须为 heaven/earth/human")
    school_key = str(school).lower()
    school_alias = {"default": "default", "zhongzhou": "zhongzhou", "中州": "zhongzhou", "zz": "zhongzhou", "gywyt": "GYWYT", "gywty": "GYWTY", "gywft": "GYWFT", "gywfx": "GYWFX", "gywtx": "GYWTX"}
    if school_key not in school_alias:
        raise ValueError("流派须为 default/zhongzhou 或 GYWYT/GYWTY/GYWFT/GYWFX/GYWTX")
    selected_school = school_alias[school_key]
    if geng and str(geng).upper() in ("GYWYT", "GYWTY", "GYWFT", "GYWFX", "GYWTX"):
        selected_school = str(geng).upper()
    elif geng:
        raise ValueError("庚干四化须为 GYWYT/GYWTY/GYWFT/GYWFX/GYWTX")
    try:
        from x_iztro import Astro, ChartConfig
    except Exception as exc:
        raise RuntimeError("紫微完整引擎 x-iztro 不可用，请安装 requirements.txt") from exc

    time_index = 12 if dt.hour == 23 else ((dt.hour + 1) // 2) % 12
    gender_key = "male" if gender else "female"
    algorithm = "zhongzhou" if selected_school == "zhongzhou" else "default"
    geng_variants = {
        "GYWYT": ["taiyangMaj", "wuquMaj", "taiyinMaj", "tiantongMaj"],
        "GYWTY": ["taiyangMaj", "wuquMaj", "tiantongMaj", "taiyinMaj"],
        "GYWFT": ["taiyangMaj", "wuquMaj", "tai fuMaj", "tiantongMaj"],
        "GYWFX": ["taiyangMaj", "wuquMaj", "tai fuMaj", "tianxiangMaj"],
        "GYWTX": ["taiyangMaj", "wuquMaj", "taiyinMaj", "tianxiangMaj"],
    }
    # GYWFT / GYWFX 用引擎实际稳定星键。
    geng_variants["GYWFT"][2] = "tianfuMaj"
    geng_variants["GYWFX"][2] = "tianfuMaj"
    mutagens = {"gengHeavenly": geng_variants[selected_school]} if selected_school in geng_variants else None
    geng_key = selected_school if selected_school in geng_variants else None
    cfg = ChartConfig(
        year_divide="exact" if year_key in ("立春", "lichun", "exact") else "normal",
        day_divide="current" if late_key in ("current", "当日") else "forward",
        algorithm=algorithm,
        astro_type=astro_key,
        mutagens=mutagens,
    )
    lunar_in = to_lunar(dt)
    raw_lunar = lunar_in.toString()
    raw_month = lunar_in.getMonth()
    is_leap = raw_month < 0
    if leap_mode == "next-month" and is_leap:
        month = abs(raw_month) + 1
        year = lunar_in.getYear() + (1 if month > 12 else 0)
        month = 1 if month > 12 else month
        chart = Astro().by_lunar(f"{year}-{month}-{lunar_in.getDay()}", time_index, gender_key, is_leap_month=False, fix_leap=True, config=cfg)
    elif leap_mode in ("origin", "prev-month"):
        chart = Astro().by_solar(f"{dt.year}-{dt.month}-{dt.day}", time_index, gender_key, fix_leap=False, config=cfg)
    else:
        chart = Astro().by_solar(f"{dt.year}-{dt.month}-{dt.day}", time_index, gender_key, fix_leap=True, config=cfg)
    palace_by_branch = {palace.earthly_branch: palace for palace in chart.palaces}
    ming_branch = chart.earthly_branch_of_soul_palace
    mingzhu = MINGZHU_BY_ZHI.get(ming_branch)
    if mingzhu is None:
        raise ValueError(f"未知命宫地支：{ming_branch}")
    lines = ["【紫微斗数排盘】", f"公历：{dt:%Y-%m-%d %H:%M}｜性别：{'男' if gender else '女'}｜农历：{raw_lunar}"]
    lines.extend(f"提示：{note}" for note in parse_notes)
    ec_zw = lunar_in.getEightChar()
    ec_zw.setSect(1)
    year_stem = ec_zw.getYear()[0]
    yin_yang = "阳" if year_stem in "甲丙戊庚壬" else "阴"
    try:
        pattern_names = list(dict.fromkeys(p.name for p in chart.patterns() if getattr(p, "name", None)))
    except Exception:
        pattern_names = []
    lines.extend([
        f"口径：{'中州派' if algorithm == 'zhongzhou' else (('庚干四化 ' + geng_key) if geng_key else '主流默认')}｜年界：{'立春' if cfg.year_divide == 'exact' else '正月初一'}｜晚子时：{'视作次日' if cfg.day_divide == 'forward' else '视作当日'}｜闰月：{leap_mode}｜盘型：{cfg.astro_type}",
        f"命宫：{chart.earthly_branch_of_soul_palace}｜身宫：{chart.earthly_branch_of_body_palace}｜五行局：{chart.five_elements_class}",
        f"命主：{mingzhu}｜身主：{chart.body}",
        f"四柱：{ec_zw.getYear()} {ec_zw.getMonth()} {ec_zw.getDay()} {ec_zw.getTime()}",
        f"命造：{yin_yang}{'男' if gender else '女'}｜生肖：{chart.zodiac}｜星座：{chart.sign}",
        f"命格：{'、'.join(pattern_names) or '—'}",
        "────────────────",
    ])
    branch_order = "寅卯辰巳午未申酉戌亥子丑"
    for branch in branch_order:
        palace = palace_by_branch[branch]
        major = "、".join(f"{star.name}({star.brightness})" if star.brightness else star.name for star in palace.major_stars) or "—"
        minor = "、".join(f"辅星 {star.name}" + (f"({star.brightness})" if star.brightness else "") for star in palace.minor_stars)
        decadal = f"大限 {palace.decadal.range[0]}-{palace.decadal.range[1]}" if palace.decadal else ""
        shensha = f"神煞 {palace.boshi12}、{palace.jiangqian12}、{palace.suiqian12}"
        adj = "、".join(star.name for star in palace.adjective_stars)
        ages = f"小限 {' '.join(str(a) for a in (palace.ages or [])[:8])}"
        extras = [part for part in (minor, f"杂曜 {adj}" if adj else "", decadal, f"宫干 {palace.heavenly_stem}", f"长生 {palace.changsheng12}", shensha, ages, "身宫" if palace.is_body_palace else "", "来因宫" if palace.is_original_palace else "") if part]
        lines.append(f"{branch}宫·{palace.name}：{major}" + ("｜" + "｜".join(extras) if extras else ""))
    lines.append("────────────────")
    transformations = []
    for palace in chart.palaces:
        for star in palace.major_stars + palace.minor_stars:
            if star.mutagen:
                transformations.append(f"{star.name}化{star.mutagen}落{palace.earthly_branch}宫·{palace.name}")
    lines.append("生年四化：" + "、".join(transformations) if transformations else "生年四化：未返回")
    lines.append("注：只展示排盘结构，不含吉凶解读。")
    return "\n".join(lines)



def di_gong(*args, **kwargs):
    return ""


# ---------- 六爻 ----------

def _hex_name(lines: list[int]) -> str:
    lower = TRIGRAM_BY_BITS[tuple(lines[:3])]
    upper = TRIGRAM_BY_BITS[tuple(lines[3:])]
    return GUA64.get((upper, lower), f"{upper}上{lower}下")


def _line_symbol(yang: int, moving: bool = False) -> str:
    return ("▅▅▅▅▅" if yang else "▅▅　▅▅") + (" ○" if moving else "")


def _najia_lines(lines: list[int]) -> list[tuple[str, str]]:
    lower = TRIGRAM_BY_BITS[tuple(lines[:3])]
    upper = TRIGRAM_BY_BITS[tuple(lines[3:])]
    return [(NAJIA[lower][0][i], NAJIA[upper][1][i]) for i in range(3)] if False else [
        (NAJIA[lower][0][0], lower), (NAJIA[lower][0][1], lower), (NAJIA[lower][0][2], lower),
        (NAJIA[upper][1][0], upper), (NAJIA[upper][1][1], upper), (NAJIA[upper][1][2], upper),
    ]


def _liu_shen(day_gan: str) -> list[str]:
    order = ["青龙", "朱雀", "勾陈", "腾蛇", "白虎", "玄武"]
    start = {"甲": 0, "乙": 0, "丙": 1, "丁": 1, "戊": 2, "己": 3, "庚": 4, "辛": 4, "壬": 5, "癸": 5}.get(day_gan, 0)
    return [order[(start + i) % 6] for i in range(6)]


def calc_liuyao(text: str = "") -> str:
    lunar = to_lunar(datetime.now())
    day_gz = lunar.getDayInGanZhi()
    day_gan = day_gz[0]
    lines: list[int] = []
    moves: list[int] = []
    records = []
    for i in range(6):
        coins = [random.choice([2, 3]) for _ in range(3)]  # 3阳/2阴
        s = sum(coins)
        if s == 6:
            yang, moving, note = 0, True, "三阴 · 老阴（动）"
        elif s == 7:
            yang, moving, note = 1, False, "两阴一阳 · 少阳"
        elif s == 8:
            yang, moving, note = 0, False, "两阳一阴 · 少阴"
        else:
            yang, moving, note = 1, True, "三阳 · 老阳（动）"
        lines.append(yang)
        if moving:
            moves.append(i)
        records.append(f"{['初爻','二爻','三爻','四爻','五爻','上爻'][i]} {note}")
    changed = [(1 - lines[i]) if i in moves else lines[i] for i in range(6)]
    # 互卦
    hu = [lines[1], lines[2], lines[3], lines[2], lines[3], lines[4]]
    lower = TRIGRAM_BY_BITS[tuple(lines[:3])]
    upper = TRIGRAM_BY_BITS[tuple(lines[3:])]
    ginfo = GONG_MAP.get((upper, lower), {})
    palace_el = ginfo.get("element", "木")
    shi = ginfo.get("shi", 0)
    ying = ginfo.get("ying", 0)
    # 纳甲六亲
    nj_lower = NAJIA[lower][0]
    nj_upper = NAJIA[upper][0] if upper in ("乾", "坤") else NAJIA[upper][0]
    # 上下卦纳甲区分内外
    pairs = [(NAJIA[lower][0][j], lower) for j in range(3)] + [(NAJIA[upper][1][j], upper) for j in range(3)]
    liuqin = []
    for gz, _ in pairs:
        branch = gz[1]
        liuqin.append(_wuxing_rel(palace_el, ZHI_WUXING.get(branch, "")))
    ls = _liu_shen(day_gan)
    out = [
        "【六爻排盘】",
        "起卦：三枚铜钱，自下而上六次",
        *["　" + r for r in records],
        f"日辰：{day_gz}　六神：{'、'.join(ls)}",
        "────────────────",
        "本卦：" + _hex_name(lines),
        "变卦：" + _hex_name(changed),
        "互卦：" + _hex_name(hu),
        "动爻：" + ("、".join(["初爻", "二爻", "三爻", "四爻", "五爻", "上爻"][i] for i in moves) if moves else "无"),
        f"卦宫：{ginfo.get('palace','—')}宫（{palace_el}）　世爻：{shi}　应爻：{ying}",
        "────────────────",
        "爻位  六神  本卦        纳甲   六亲    变爻",
    ]
    for i in range(5, -1, -1):
        pos = ["初爻", "二爻", "三爻", "四爻", "五爻", "上爻"][i]
        mark = "○" if i in moves else " "
        changed_sym = "→" + ("▅▅▅▅▅" if changed[i] else "▅▅　▅▅") if i in moves else ""
        out.append(f"{pos} {ls[i]}  {_line_symbol(lines[i])} {pairs[i][0]} {liuqin[i]:<3} {changed_sym}")
    return "\n".join(out)


# ---------- 梅花易数 ----------

def _num_to_trigram(n: int) -> str:
    order = ["乾", "兑", "离", "震", "巽", "坎", "艮", "坤"]
    return order[(n - 1) % 8]


def calc_meihua(text: str = "") -> str:
    nums = [int(x) for x in re.findall(r"-?\d+", text or "")]
    if len(nums) >= 2:
        n1, n2 = abs(nums[0]), abs(nums[1])
        src = f"数字起卦：{n1} / {n2}"
    elif len(nums) == 1:
        n1 = n2 = abs(nums[0])
        src = f"单数起卦：{n1}"
    else:
        lunar = to_lunar(datetime.now())
        n1 = lunar.getMonth()
        n2 = lunar.getDay()
        src = f"当前农历时间起卦：{lunar.getMonth()}月{lunar.getDay()}日"
    upper_t = _num_to_trigram(n1)
    lower_t = _num_to_trigram(n2)
    upper_bits = TRIGRAMS[upper_t]
    lower_bits = TRIGRAMS[lower_t]
    lines = list(lower_bits) + list(upper_bits)
    move = ((n1 + n2) % 6) or 6
    changed = lines[:]
    changed[move - 1] ^= 1
    hu = [lines[1], lines[2], lines[3], lines[2], lines[3], lines[4]]
    # 体用：动爻所在卦为用，另一卦为体
    if move <= 3:
        ti_t, yong_t = upper_t, lower_t
    else:
        ti_t, yong_t = lower_t, upper_t
    rel = ""
    a, b = TRIGRAM_WUXING[ti_t], TRIGRAM_WUXING[yong_t]
    if a == b:
        rel = "体用比和"
    elif WUXING_SHENG.get(b) == a:
        rel = "用生体"
    elif WUXING_SHENG.get(a) == b:
        rel = "体生用"
    elif WUXING_KE.get(b) == a:
        rel = "用克体"
    elif WUXING_KE.get(a) == b:
        rel = "体克用"
    return "\n".join([
        "【梅花易数排盘】",
        src,
        f"上卦：{upper_t}　下卦：{lower_t}　动爻：第{move}爻",
        f"本卦：{GUA64.get((upper_t, lower_t), '')}",
        f"互卦：{_hex_name(hu)}",
        f"变卦：{_hex_name(changed)}",
        f"体卦：{ti_t}（{a}）　用卦：{yong_t}（{b}）　关系：{rel}",
        "────────────────",
        "卦象：",
        "\n".join(_line_symbol(lines[i], i == move - 1) for i in range(5, -1, -1)),
    ])


# ---------- 小六壬 ----------

XLR = ["大安", "留连", "速喜", "赤口", "小吉", "空亡"]


def calc_xiaoliuren(text: str = "") -> str:
    nums = [int(x) for x in re.findall(r"\d+", text or "")]
    if len(nums) >= 3:
        m, d, h = nums[0], nums[1], nums[2]
        src = f"数字起课：{m}/{d}/{h}"
    else:
        lunar = to_lunar(datetime.now())
        m, d = lunar.getMonth(), lunar.getDay()
        h = DIZHI.index(lunar.getTimeZhi()) + 1
        src = f"当前农历时间：{m}月{d}日{h}时辰"
    # 月日时顺数，从大安起
    idx = (m + d + h - 3) % 6
    return "\n".join([
        "【小六壬排盘】",
        src,
        f"月：{m}　日：{d}　时：{h}",
        f"落宫：{XLR[idx]}（{XLR[idx]}）",
    ])


# ---------- 奇门遁甲（简化时家拆补法） ----------

QIMEN_JU = {
    "冬至": (1, 7, 4), "惊蛰": (1, 7, 4), "小寒": (2, 8, 5), "大寒": (3, 9, 6), "春分": (3, 9, 6),
    "立春": (8, 5, 2), "雨水": (9, 6, 3), "清明": (4, 1, 7), "立夏": (4, 1, 7), "谷雨": (5, 2, 8),
    "小满": (5, 2, 8), "芒种": (6, 3, 9),
    "夏至": (9, 3, 6), "白露": (9, 3, 6), "小暑": (8, 2, 5), "大暑": (7, 1, 4), "秋分": (7, 1, 4),
    "立秋": (2, 5, 8), "处暑": (1, 4, 7), "寒露": (6, 9, 3), "立冬": (6, 9, 3), "霜降": (5, 8, 2),
    "小雪": (5, 8, 2), "大雪": (4, 7, 1),
}
JIANG_QIMEN = {"冬至", "小寒", "大寒", "立春", "雨水", "惊蛰", "春分", "清明", "谷雨", "立夏", "小满", "芒种"}
SANQI_LIUYI = ["戊", "己", "庚", "辛", "壬", "癸", "丁", "丙", "乙"]
PALACE_NUM = {1: "坎", 2: "坤", 3: "震", 4: "巽", 5: "中", 6: "乾", 7: "兑", 8: "艮", 9: "离"}
STAR_BY_PALACE = {1: "天蓬", 2: "天芮", 3: "天冲", 4: "天辅", 5: "天禽", 6: "天心", 7: "天柱", 8: "天任", 9: "天英"}
DOOR_BY_PALACE = {1: "休门", 2: "死门", 3: "伤门", 4: "杜门", 5: "中门", 6: "开门", 7: "惊门", 8: "生门", 9: "景门"}


def _latest_jieqi(lunar) -> str:
    table = lunar.getJieQiTable() or {}
    now_solar = lunar.getSolar()
    now_key = (now_solar.getYear(), now_solar.getMonth(), now_solar.getDay(), now_solar.getHour())
    best = ("冬至", (0, 0, 0, 0))
    for name, sol in table.items():
        if not re.fullmatch(r"[\u4e00-\u9fff]{2}", str(name)):
            continue
        key = (sol.getYear(), sol.getMonth(), sol.getDay(), sol.getHour())
        if key <= now_key and key >= best[1]:
            best = (name, key)
    return best[0]


def calc_qimen(text: str = "") -> str:
    parse_notes: list[str] = []
    dt = parse_datetime(text, notes=parse_notes) if text.strip() and re.search(r"\d{4}", text) else datetime.now()
    lunar = to_lunar(dt)
    jq = _latest_jieqi(lunar)
    day_zhi = lunar.getDayZhi()
    yuan_idx = 0 if day_zhi in "子午卯酉" else 1 if day_zhi in "寅申巳亥" else 2
    yuan_name = ["上元", "中元", "下元"][yuan_idx]
    ju = QIMEN_JU.get(jq, (1, 7, 4))[yuan_idx]
    yang = jq in JIANG_QIMEN
    # 地盘三奇六仪
    earth = {}
    pos = ju
    for i, qiyi in enumerate(SANQI_LIUYI):
        earth[pos] = qiyi
        pos = pos + 1 if yang else pos - 1
        if pos > 9: pos = 1
        if pos < 1: pos = 9
    # 旬首与时干支
    time_gz = lunar.getTimeInGanZhi() if hasattr(lunar, "getTimeInGanZhi") else ""
    if not time_gz:
        time_gz = lunar.getEightChar().getTime() if hasattr(lunar, "getEightChar") else ""
    hour_gan = time_gz[0] if len(time_gz) >= 2 else "甲"
    # 旬首：找甲旬首对应的六仪
    xun_shou = "戊"
    if time_gz:
        try:
            idx60 = (TIANGAN.index(time_gz[0]) - DIZHI.index(time_gz[1])) % 10  # 简化
        except Exception:
            idx60 = 0
        # 用六十甲子表定位旬首
        jz = []
        for i in range(60):
            jz.append(TIANGAN[i % 10] + DIZHI[i % 12])
        if time_gz in jz:
            head = jz[(jz.index(time_gz) // 10) * 10]
            xun_shou = {"甲子": "戊", "甲戌": "己", "甲申": "庚", "甲午": "辛", "甲辰": "壬", "甲寅": "癸"}.get(head, "戊")
    zhi_fu_pos = next((p for p, q in earth.items() if q == xun_shou), 5)
    zhi_fu_star = STAR_BY_PALACE.get(zhi_fu_pos, "天禽")
    zhi_shi_door = DOOR_BY_PALACE.get(zhi_fu_pos, "中门")
    # 九宫简易展示：4 9 2 / 3 5 7 / 8 1 6
    grid = [[4, 9, 2], [3, 5, 7], [8, 1, 6]]
    lines = [
        "【奇门遁甲排盘·时家拆补法】",
        f"时间：{dt:%Y-%m-%d %H:%M}　农历：{lunar.toString()}",
        *[f"提示：{n}" for n in parse_notes],
        f"节气：{jq}　{yuan_name}　{'阳遁' if yang else '阴遁'}{ju}局",
        f"时干支：{time_gz or '—'}　旬首：{xun_shou}（{zhi_fu_pos}宫）",
        f"值符：{zhi_fu_star}　值使：{zhi_shi_door}",
        "────────────────",
        "九宫地盘三奇六仪：",
    ]
    for row in grid:
        cells = []
        for p in row:
            q = earth.get(p, "—")
            cells.append(f"{PALACE_NUM[p]}{p}宫[{q}]")
        lines.append("　".join(cells))
    lines.append("────────────────")
    lines.append("九星固定宫：" + " ".join(f"{STAR_BY_PALACE[p]}({PALACE_NUM[p]}{p})" for p in range(1, 10)))
    lines.append("八门固定宫：" + " ".join(f"{DOOR_BY_PALACE[p]}({PALACE_NUM[p]}{p})" for p in range(1, 9)))
    return "\n".join(lines)


# ---------- 大六壬（基础天地盘/四课/三传） ----------

MID_QI_JIANG = {
    "雨水": "亥", "春分": "戌", "谷雨": "酉", "小满": "申", "夏至": "未", "大暑": "午",
    "处暑": "巳", "秋分": "辰", "霜降": "卯", "小雪": "寅", "冬至": "丑", "大寒": "子",
}
JIGONG = {"甲": "寅", "乙": "辰", "丙": "巳", "丁": "未", "戊": "巳", "己": "未", "庚": "申", "辛": "戌", "壬": "亥", "癸": "丑"}
JIANG_ORDER = ["贵人", "螣蛇", "朱雀", "六合", "勾陈", "青龙", "天空", "白虎", "太常", "玄武", "太阴", "天后"]
GUI_REN = {
    "甲": ("丑", "未"), "戊": ("丑", "未"), "庚": ("丑", "未"),
    "乙": ("子", "申"), "己": ("子", "申"),
    "丙": ("亥", "酉"), "丁": ("亥", "酉"),
    "壬": ("巳", "卯"), "癸": ("巳", "卯"),
    "辛": ("午", "寅"),
}


def _zhongqi_jjiang(lunar) -> str:
    table = lunar.getJieQiTable() or {}
    now_solar = lunar.getSolar()
    now_key = (now_solar.getYear(), now_solar.getMonth(), now_solar.getDay(), now_solar.getHour())
    best = ("冬至", (0, 0, 0, 0))
    for name, sol in table.items():
        if name not in MID_QI_JIANG:
            continue
        key = (sol.getYear(), sol.getMonth(), sol.getDay(), sol.getHour())
        if key <= now_key and key >= best[1]:
            best = (name, key)
    return MID_QI_JIANG.get(best[0], "丑")


def calc_liuren(text: str = "") -> str:
    parse_notes: list[str] = []
    dt = parse_datetime(text, notes=parse_notes) if text.strip() and re.search(r"\d{4}", text) else datetime.now()
    lunar = to_lunar(dt)
    day_gz = lunar.getDayInGanZhi()
    day_gan, day_zhi = day_gz[0], day_gz[1]
    hour_zhi = lunar.getTimeZhi()
    jiang = _zhongqi_jjiang(lunar)
    # 天盘：月将加时
    sky = {}
    for i, z in enumerate(DIZHI):
        sky[z] = DIZHI[(DIZHI.index(jiang) + i - DIZHI.index(hour_zhi)) % 12]
    # 四课
    ji = JIGONG.get(day_gan, "子")
    ke1_l, ke1_u = ji, sky[ji]
    ke2_l, ke2_u = ke1_u, sky[ke1_u]
    ke3_l, ke3_u = day_zhi, sky[day_zhi]
    ke4_l, ke4_u = ke3_u, sky[ke3_u]
    lessons = [(ke1_l, ke1_u), (ke2_l, ke2_u), (ke3_l, ke3_u), (ke4_l, ke4_u)]
    # 三传：贼克法简化
    chuan = None
    for mode in ("zei", "ke"):
        for lo, up in lessons:
            wl, wu = ZHI_WUXING[lo], ZHI_WUXING[up]
            if mode == "zei" and WUXING_KE.get(wl) == wu:
                chuan = up; break
            if mode == "ke" and WUXING_KE.get(wu) == wl:
                chuan = up; break
        if chuan:
            break
    if not chuan:
        chuan = day_zhi
    c1 = chuan
    c2 = sky.get(c1, c1)
    c3 = sky.get(c2, c2)
    # 天将：贵人顺逆
    daynight_day = hour_zhi in "卯辰巳午未申"
    gui = GUI_REN.get(day_gan, ("丑", "未"))[0 if daynight_day else 1]
    sky_at_gui = sky.get(gui, gui)
    # 贵人临亥子丑寅卯辰顺行，巳午未申酉戌逆行
    forward = gui in "亥子丑寅卯辰"
    jiang_map = {}
    for i, z in enumerate(DIZHI):
        if forward:
            jiang_map[z] = JIANG_ORDER[(i - DIZHI.index(gui)) % 12]
        else:
            jiang_map[z] = JIANG_ORDER[(DIZHI.index(gui) - i) % 12]
    lines = [
        "【大六壬排盘·基础法】",
        f"时间：{dt:%Y-%m-%d %H:%M}　农历：{lunar.toString()}",
        *[f"提示：{n}" for n in parse_notes],
        f"日干支：{day_gz}　时支：{hour_zhi}　月将：{jiang}（{ {v:k for k,v in MID_QI_JIANG.items()}.get(jiang,'') }）",
        "────────────────",
        "天地盘：",
    ]
    for z in DIZHI:
        lines.append(f"{z} → {sky[z]}（{jiang_map.get(sky[z],'')}）", )
    lines.append("────────────────")
    lines.append(f"四课：{ke1_l}/{ke1_u}　{ke2_l}/{ke2_u}　{ke3_l}/{ke3_u}　{ke4_l}/{ke4_u}")
    lines.append(f"三传：初传 {c1} → 中传 {c2} → 末传 {c3}")
    lines.append(f"贵人：{gui}（{'昼贵' if daynight_day else '夜贵'}）　贵人临：{sky_at_gui}　{'顺行' if forward else '逆行'}")
    return "\n".join(lines)


# ---------- 黄历 ----------

def calc_huangli(text: str = "") -> str:
    parse_notes: list[str] = []
    dt = parse_datetime(text, default_hour=12, notes=parse_notes) if text.strip() and re.search(r"\d{4}", text) else datetime.now()
    lunar = to_lunar(dt)
    def call(name, default="—"):
        fn = getattr(lunar, name, None)
        if not callable(fn):
            return default
        try:
            v = fn()
            if isinstance(v, (list, tuple)):
                return "、".join(str(x) for x in v) or default
            return str(v) or default
        except Exception:
            return default
    lines = [
        "【黄历/择日信息】",
        f"公历：{dt:%Y-%m-%d %H:%M}　农历：{lunar.toString()}",
        *[f"提示：{n}" for n in parse_notes],
        f"年柱：{call('getYearInGanZhiExact')}　月柱：{call('getMonthInGanZhiExact')}　日柱：{call('getDayInGanZhi')}　时柱：{lunar.getTimeInGanZhi() if hasattr(lunar,'getTimeInGanZhi') else call('getTimeZhi')}",
        f"节气：{call('getJieQi')}　月相：{call('getYueXiang')}",
        f"冲煞：{call('getDayChongDesc')}　煞方：{call('getDaySha')}",
        f"彭祖百忌：{call('getPengZuGan')} {call('getPengZuZhi')}",
        f"宜：{call('getDayYi')}",
        f"忌：{call('getDayJi')}",
        f"吉神：{call('getDayJiShen')}",
        f"凶煞：{call('getDayXiongSha')}",
        f"值日星：{call('getDayTianShen')} / {call('getDayTianShenType')} / {call('getDayTianShenLuck')}",
    ]
    return "\n".join(lines)


# ---------- 玄空飞星（年/月紫白九宫） ----------

FLY_GRID = [[4, 9, 2], [3, 5, 7], [8, 1, 6]]
STAR_NAMES = {1: "一白贪狼", 2: "二黑巨门", 3: "三碧禄存", 4: "四绿文曲", 5: "五黄廉贞", 6: "六白武曲", 7: "七赤破军", 8: "八白左辅", 9: "九紫右弼"}


def _annual_star(year: int) -> int:
    return ((9 - (year - 2000)) % 9) or 9


def _month_star(year: int, month: int) -> int:
    # 简化：以年支起月紫白（仅展示常用流月飞星）
    yz = DIZHI[(year - 4) % 12]
    # 子午卯酉年：正月八白；辰戌丑未年：正月五黄；寅申巳亥年：正月二黑，逆数
    base = {"子": 8, "午": 8, "卯": 8, "酉": 8, "辰": 5, "戌": 5, "丑": 5, "未": 5, "寅": 2, "申": 2, "巳": 2, "亥": 2}.get(yz, 8)
    return ((base - (month - 1) - 1) % 9) + 1


def _fly_palace(center: int) -> dict[int, int]:
    # 洛书轨迹 1→2→3→4→5→6→7→8→9? 年飞星顺飞按洛书顺序
    order = [1, 2, 3, 4, 5, 6, 7, 8, 9]  # 实际：中->乾->兑->艮->离->坎->坤->震->巽，需按宫位序列
    seq = [5, 6, 7, 8, 9, 1, 2, 3, 4]
    # 使用洛书宫位顺序（中、乾、兑、艮、离、坎、坤、震、巽）
    palace_order = [5, 6, 7, 8, 9, 1, 2, 3, 4]
    start = palace_order.index(center) if center in palace_order else 0
    res = {}
    cur = center
    # 更稳妥：中宫起 center，按 洛书 5→6→7→8→9→1→2→3→4 宫顺布
    porder = [5, 6, 7, 8, 9, 1, 2, 3, 4]
    for i, p in enumerate(porder):
        res[p] = ((center - 1 + i) % 9) + 1
    return res


def calc_feixing(text: str = "") -> str:
    parse_notes: list[str] = []
    dt = parse_datetime(text, notes=parse_notes) if text.strip() and re.search(r"\d{4}", text) else datetime.now()
    ystar = _annual_star(dt.year)
    mstar = _month_star(dt.year, dt.month)
    def grid_text(center):
        vals = _fly_palace(center)
        rows = []
        for row in FLY_GRID:
            rows.append("　".join(f"{STAR_NAMES[vals[p]].split(' ')[0]}({p})" for p in row))
        return "\n".join(rows)
    return "\n".join([
        "【玄空飞星·紫白流年流月】",
        f"时间：{dt:%Y年%m月%d日}",
        *[f"提示：{n}" for n in parse_notes],
        f"流年入中：{STAR_NAMES[ystar]}",
        "年飞星九宫（4-9-2 / 3-5-7 / 8-1-6）：",
        grid_text(ystar),
        "────────────────",
        f"流月入中：{STAR_NAMES[mstar]}",
        "月飞星九宫：",
        grid_text(mstar),
        "说明：仅展示年/月紫白飞星九宫，不代替专业风水罗盘与立极。",
    ])
