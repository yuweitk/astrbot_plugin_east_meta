"""梅花易数、小六壬排盘。日期按 UTC+8 民用时间，报数不从自由文本中抽取。"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from datetime import datetime, timedelta, timezone

from .east_calc import (
    DIZHI, TRIGRAMS, TRIGRAM_WUXING, WUXING_KE, WUXING_SHENG, XLR,
    _RE_DATE_DMY, _extract_date, _extract_time, _hex_name, _num_to_trigram, to_lunar,
)

__all__ = ["calc_meihua", "calc_xiaoliuren"]

XLR_MEANING = {
    "大安": "主安稳、平顺。事情缓慢但稳定，宜守成、按部就班，不宜急躁。",
    "留连": "主拖延、反复。事情容易久拖不决，宜耐心等待、补充条件，忌催促强求。",
    "速喜": "主喜讯、快速。事情有转机或好消息，宜及时行动、主动把握。",
    "赤口": "主口舌、争执、阻隔。注意沟通方式，避免冲突；事情易因言语或外力卡住。",
    "小吉": "主小有收获、贵人相助。事情可成，但会有波折，宜稳中求进。",
    "空亡": "主落空、无果、心不安。事情可能暂难落实，宜等待时机或换一种做法。",
}

_CST = timezone(timedelta(hours=8))
_METHODS = ("auto", "number", "time", "datetime", "split", "three")
_COUNTS = {"split": 1, "number": 2, "three": 3}
_NUMBERS = re.compile(r"[0-9]+(?:(?:\s*[,、]\s*|\s+)[0-9]+){0,2}")
_YIJING = None


def _yijing_texts() -> dict:
    global _YIJING
    if _YIJING is None:
        path = Path(__file__).with_name("yijing_texts.json")
        try:
            _YIJING = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _YIJING = {}
    return _YIJING


def _hex_text_section(title: str, name: str, moving: int = 0) -> list[str]:
    data = _yijing_texts().get(name)
    if not data:
        return [f"▍{title} · {name}", "（未收录经文）"]
    lines = [f"▍{title} · {name}", f"卦辞：{data['g']}"]
    for i, (pos, content) in enumerate(data.get("y", [])):
        mark = "　← 动爻" if moving == i + 1 else ""
        lines.append(f"{pos}：{content}{mark}")
    return lines


def _parse(text: str) -> tuple[datetime | None, list[str]]:
    if not isinstance(text, str):
        raise ValueError("输入须为日期时间或报数文本")
    raw = unicodedata.normalize("NFKC", text).strip()
    if not raw:
        return None, []

    # 先识别日期，包括 YYYYMMDD；即使日期无效也不回退到拆数。
    notes = []
    day, rest = _extract_date(raw, notes)
    if day is not None:
        # 年在前时，核心解析器仅在自动交换月日时产生提示；此处不接受自动交换。
        if notes and not _RE_DATE_DMY.match(raw):
            raise ValueError("年月日顺序有误，请按 YYYY-MM-DD 输入")
        clock, rest = _extract_time(rest, notes)
        if rest.strip():
            raise ValueError("日期外只能附一个时间，例如 2026-12-23 10:00")
        h, m, s, offset = clock or (12, 0, 0, 0)
        dt = datetime(day.year, day.month, day.day, h, m, s, tzinfo=_CST)
        return dt + timedelta(days=offset), []

    if not _NUMBERS.fullmatch(raw):
        raise ValueError("请输入完整公历日期或一至三个正整数，以空格或逗号分隔")
    parts = re.findall(r"[0-9]+", raw)
    if any(int(p) == 0 for p in parts):
        raise ValueError("报数须为正整数")
    return None, parts


def _calendar(dt: datetime) -> tuple[int, int, int, int, list[str]]:
    lunar = to_lunar(dt)
    year_zhi, hour_zhi = lunar.getYearZhi(), lunar.getTimeZhi()
    year, hour = DIZHI.index(year_zhi) + 1, DIZHI.index(hour_zhi) + 1
    month, day = abs(lunar.getMonth()), lunar.getDay()
    return year, month, day, hour, [
        f"公历：{dt:%Y-%m-%d %H:%M:%S} UTC+8　农历：{lunar.toString()}",
        f"年支：{year_zhi}{year}　月：{month}　日：{day}　时支：{hour_zhi}{hour}",
        "正月初一换年，零点换日，闰月按本月，地支子一至亥十二；日期未写时间取正午。",
    ]


def _numbers(parts: list[str], method: str, add_hour: bool) -> tuple[int, int, int, list[str]]:
    if len(parts) != _COUNTS[method]:
        raise ValueError(f"{method} 需要恰好 {_COUNTS[method]} 个正整数，不能使用日期")
    if method == "three":
        a, b, c = map(int, parts)
        return a, b, c, ["三数起卦：前两数取上下卦，第三数单独定动爻（不累加）"]
    if method == "split":
        digits = parts[0]
        mid = len(digits) // 2
        if not mid:
            raise ValueError("单数拆分至少需要两位数字")
        a, b = int(digits[:mid]), int(digits[mid:])
        source = [f"单数拆分：{digits} → {a}、{b}（前上后下，奇数位前短后长）"]
    else:
        a, b = map(int, parts)
        source = ["两数起卦：第一数取上，第二数取下"]
    total = a + b
    formula = f"动爻取数：{a}+{b}"
    if add_hour:
        now = datetime.now(_CST)
        hour = (now.hour + 1) // 2 % 12 + 1
        source.append(f"{now:%Y-%m-%d %H:%M} UTC+8　时支：{DIZHI[hour-1]}{hour}（仅动爻加时）")
        total += hour
        formula += f"+{hour}"
    source.append(f"{formula}={total}")
    return a, b, total, source


def _relation(body: str, use: str) -> str:
    if body == use:
        return "体用比和"
    if WUXING_SHENG[body] == use:
        return "体生用"
    if WUXING_SHENG[use] == body:
        return "用生体"
    return "体克用" if WUXING_KE[body] == use else "用克体"


def calc_meihua(text: str = "", *, method: str = "auto", add_hour: bool = False) -> str:
    """auto：空输入取当前时间，日期按年月日时，一、二、三数分别用 split、number、three。"""
    if method not in _METHODS:
        raise ValueError("method 仅支持 " + "、".join(_METHODS))
    if not isinstance(add_hour, bool):
        raise ValueError("add_hour 必须为布尔值")
    dt, parts = _parse(text)
    if method == "auto":
        method = "datetime" if dt else ("time", "split", "number", "three")[len(parts)]
    if add_hour and method != "number":
        raise ValueError("add_hour 仅适用于两数起卦")
    if method in ("time", "datetime"):
        if method == "time":
            if dt or parts:
                raise ValueError("time 仅取当前时间，请留空；指定日期请用 datetime")
            dt = datetime.now(_CST)
        if dt is None:
            raise ValueError("datetime 需要完整公历日期，可附时间")
        y, m, d, h, source = _calendar(dt)
        a = y + m + d
        b = moving = a + h
        source.extend([
            f"年月日时法：年支数+农历月+日取上：{y}+{m}+{d}={a}",
            f"加时支数取下卦及动爻：{a}+{h}={b}",
        ])
    else:
        a, b, moving, source = _numbers(parts, method, add_hour)

    upper, lower = _num_to_trigram(a), _num_to_trigram(b)
    move = moving % 6 or 6
    lines = list(TRIGRAMS[lower] + TRIGRAMS[upper])  # 初爻至上爻
    mutual = lines[1:4] + lines[2:5]
    changed = lines.copy()
    changed[move - 1] ^= 1
    body, use = (upper, lower) if move <= 3 else (lower, upper)
    be, ue = TRIGRAM_WUXING[body], TRIGRAM_WUXING[use]
    out = [
        "【梅花易数排盘】", f"▍起卦 · {method}", *source,
        "▍取数 · 先天卦数除八，动爻除六，余零取八或六",
        f"上卦数：{a}　下卦数：{b}　动爻数：{moving}",
        f"上卦：{upper}　下卦：{lower}　动爻：第{move}爻（自下而上）",
        "▍卦象",
        f"本卦：{_hex_name(lines)}（{upper}上{lower}下）",
        f"互卦：{_hex_name(mutual)}　变卦：{_hex_name(changed)}",
        f"错卦：{_hex_name([v ^ 1 for v in lines])}　综卦：{_hex_name(lines[::-1])}",
        "▍体用 · 动爻所在卦为用，静卦为体",
        f"体卦：{body}（{be}）　用卦：{use}（{ue}）　关系：{_relation(be, ue)}",
    ]
    out.extend(_hex_text_section("本卦经文", _hex_name(lines), move))
    out.extend(_hex_text_section("互卦经文", _hex_name(mutual)))
    out.extend(_hex_text_section("变卦经文", _hex_name(changed), move))
    return "\n".join(out)


def calc_xiaoliuren(text: str = "") -> str:
    """只接受三个正整数或公历日期时间，不以当前时间兜底。"""
    dt, parts = _parse(text)
    if dt:
        _, m, d, h, source = _calendar(dt)
    elif len(parts) == 3:
        m, d, h = map(int, parts)
        source = [f"三数起课：{m}、{d}、{h}（依次代月、日、时，按报数顺数）"]
    else:
        raise ValueError("小六壬需要恰好三个正整数或完整公历日期，可附时间")
    month = (m - 1) % 6
    day = (month + d - 1) % 6
    hour = (day + h - 1) % 6
    return "\n".join([
        "【小六壬排盘】", "▍起课", *source,
        "▍顺数 · 大安起月，月上起日，日上起时，各以本宫为一",
        " → ".join(XLR),
        f"月宫：{XLR[month]}　日宫：{XLR[day]}　时宫：{XLR[hour]}",
        f"落宫：{XLR[hour]}",
        "▍简释",
        f"{XLR[hour]}：{XLR_MEANING[XLR[hour]]}",
    ])
