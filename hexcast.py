"""三钱六爻：内部爻序均为初至上，仅在显示卦盘时倒序。"""

from __future__ import annotations

import random
import re
import unicodedata
from datetime import datetime

from .east_calc import (
    GONG_MAP,
    TRIGRAM_BY_BITS,
    TRIGRAMS,
    ZHI_WUXING,
    _extract_date,
    _extract_time,
    _hex_name,
    _line_symbol,
    _liu_shen,
    _najia_lines,
    _wuxing_rel,
    parse_datetime_with_notes,
    to_lunar,
)

_POSITIONS = ("初爻", "二爻", "三爻", "四爻", "五爻", "上爻")
# 统一为 3 个全角宽度，保证六爻黑条从同一列开始。
_VALUES = {6: "老阴×", 7: "少阳　", 8: "少阴　", 9: "老阳○"}
_MANUAL = re.compile(r"[6-9]{6}|[6-9](?:(?:\s*[,、]\s*|\s+)[6-9]){5}")
_USAGE = "示例：678989 | 2024-02-10 12:00（初爻至上爻）；留空则三钱随机起卦。"


def _parse_input(text: str) -> tuple[list[int], datetime, list[str], str]:
    raw, sep, when = unicodedata.normalize("NFKC", text).partition("|")
    raw, when = raw.strip(), when.strip()
    if raw and not _MANUAL.fullmatch(raw):
        raise ValueError("爻码须为六个数字，每个只能是 6、7、8、9。" + _USAGE)
    if sep:
        if not when or "|" in when:
            raise ValueError("请在一个 | 后指定日期时间。" + _USAGE)
        dt, notes = parse_datetime_with_notes(when)
        # 通用解析器允许夹带其他字段；本命令不允许剩余文字或第二组日期时间。
        _, rest = _extract_date(when, [])
        _, rest = _extract_time(rest, [])
        if rest.strip():
            raise ValueError(f"日期时间含未识别内容：{rest.strip()}。" + _USAGE)
    else:
        dt, notes = datetime.now(), []

    if raw:
        values = [int(c) for c in raw if c.isdigit()]
        return values, dt, notes, "手动输入"
    values = [sum(random.choice((2, 3)) for _ in range(3)) for _ in range(6)]
    return values, dt, notes, "三钱随机"


def _relatives(bits: list[int], element: str) -> list[tuple[str, str]]:
    """本卦、变卦、伏神都以本卦宫五行为我。"""
    rows = []
    for gz, _ in _najia_lines(bits):
        wx = ZHI_WUXING[gz[1]]
        rows.append((_wuxing_rel(element, wx), gz + wx))
    return rows


def calc_liuyao(text: str = "") -> str:
    """无爻码时掷三钱六次；可用「678989 | 日期时间」复算。"""
    values, dt, notes, mode = _parse_input(text)
    lunar = to_lunar(dt)
    month = lunar.getMonthInGanZhiExact()
    day = lunar.getDayInGanZhi()
    spirits = _liu_shen(day[0])

    original = [v % 2 for v in values]
    moving = [i for i, v in enumerate(values) if v in (6, 9)]
    changed = original.copy()
    for i in moving:
        changed[i] ^= 1
    mutual = original[1:4] + original[2:5]
    lower = TRIGRAM_BY_BITS[tuple(original[:3])]
    upper = TRIGRAM_BY_BITS[tuple(original[3:])]
    gong = GONG_MAP[upper, lower]
    palace, element = gong["palace"], gong["element"]
    shi, ying = gong["shi"], gong["ying"]
    marks = {shi: "（世）", ying: "（应）"}
    base = _relatives(original, element)
    target = _relatives(changed, element)

    code = "".join(map(str, values))
    stamp = dt.isoformat(sep=" ", timespec="seconds" if dt.second else "minutes")
    moves = "、".join(_POSITIONS[i] for i in moving) or "无（静卦）"
    week = "一二三四五六日"[dt.weekday()]
    jie = lunar.getPrevJie()
    qi = lunar.getPrevQi()
    jie_txt = f"{jie.getName()}{jie.getSolar().getMonth()}月{jie.getSolar().getDay()}日" if jie else "—"
    qi_txt = f"{qi.getName()}{qi.getSolar().getMonth()}月{qi.getSolar().getDay()}日" if qi else "—"
    gan_year = lunar.getYearInGanZhiExact()
    gan_month = lunar.getMonthInGanZhiExact()
    gan_time = lunar.getTimeInGanZhi()
    yima = {"申": "寅", "子": "寅", "辰": "寅", "寅": "申", "午": "申", "戌": "申",
            "巳": "亥", "酉": "亥", "丑": "亥", "亥": "巳", "卯": "巳", "未": "巳"}.get(day[1], "")
    taohua = {"申": "酉", "子": "酉", "辰": "酉", "寅": "卯", "午": "卯", "戌": "卯",
              "巳": "午", "酉": "午", "丑": "午", "亥": "子", "卯": "子", "未": "子"}.get(day[1], "")
    guiren = {"甲": "丑未", "戊": "丑未", "庚": "丑未", "乙": "子申", "己": "子申",
              "丙": "亥酉", "丁": "亥酉", "壬": "卯巳", "癸": "卯巳", "辛": "寅午"}.get(day[0], "")
    out = [
        "【六爻排盘】",
        f"起卦方式：{mode}　占类：未指定",
        f"公历：{dt:%Y-%m-%d %H:%M}（{lunar.toString()}）星期{week}",
        f"节气：{jie_txt} ~ {qi_txt}",
        f"干支：{gan_year} {gan_month} {day} {gan_time}　旬空：{lunar.getDayXunKong()}",
        f"神煞：驿马—{yima or '—'}　桃花—{taohua or '—'}　贵人—{guiren or '—'}",
        *(f"提示：{note}" for note in notes),
        f"原始六码：{code}（初爻至上爻）　复算：{code} | {stamp}",
        "▍卦象",
        f"本卦：{_hex_name(original)}（{palace}宫）　变卦：{_hex_name(changed)}",
        f"互卦：{_hex_name(mutual)}　动爻：{moves}",
        f"世爻：{shi}　应爻：{ying}",
        "▍六神 · 本卦 · 变卦",
    ]

    def _w(text: str) -> int:
        return sum(2 if ord(ch) > 127 else 1 for ch in text)

    def _pad(text: str, width: int) -> str:
        return text + " " * max(0, width - _w(text))

    out.append(_pad("六神", 6) + _pad("本卦（六亲干支五行）", 34) + "变卦")
    for i in reversed(range(6)):
        kin, stem_branch = base[i]
        new_kin, new_stem_branch = target[i]
        mark = "世" if i + 1 == shi else "应" if i + 1 == ying else "　"
        move_mark = "Ⅹ" if values[i] == 6 else "○" if values[i] == 9 else "　"
        left = f"{kin}{stem_branch} {_line_symbol(original[i])}{move_mark}{mark}"
        right = f"{new_kin}{new_stem_branch} {_line_symbol(changed[i])}"
        out.append(_pad(spirits[i], 6) + _pad(left, 34) + right)

    # 只从本宫纯卦取本卦缺少的六亲，按纯卦原爻位伏于飞神之下。
    present = {kin for kin, _ in base}
    pure = _relatives(list(TRIGRAMS[palace]) * 2, element)
    hidden = [
        f"{_POSITIONS[i]}：{kin}{gz}（飞神：{base[i][0]}{base[i][1]}）"
        for i, (kin, gz) in enumerate(pure) if kin not in present
    ]
    out.append("▍伏神")
    out.extend(hidden or ["无（六亲俱全）"])
    return "\n".join(out)
