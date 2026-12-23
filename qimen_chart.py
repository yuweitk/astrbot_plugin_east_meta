"""奇门遁甲九宫 SVG 示意图。"""

from __future__ import annotations

import re

_PALACE = {
    "巽4宫": (0, 0), "离9宫": (0, 1), "坤2宫": (0, 2),
    "震3宫": (1, 0), "中5宫": (1, 1), "兑7宫": (1, 2),
    "艮8宫": (2, 0), "坎1宫": (2, 1), "乾6宫": (2, 2),
}
_ORDER = [["巽4宫", "离9宫", "坤2宫"], ["震3宫", "中5宫", "兑7宫"], ["艮8宫", "坎1宫", "乾6宫"]]
_CELL = 232
_W = _CELL * 3 + 24
_HEADER = 190
_H = _HEADER + _CELL * 3 + 24


def _parse(text: str):
    info = {}
    cells = {}
    for raw in text.splitlines():
        s = raw.strip()
        if "：" in s and not s.startswith(("▍",)):
            k, v = s.split("：", 1)
            if k in ("时间", "农历", "节气", "时干支", "值符", "值使", "日干支", "旬首", "时旬空"):
                info[k] = v
        for m in re.finditer(
            r"(巽4宫|离9宫|坤2宫|震3宫|中5宫|兑7宫|艮8宫|坎1宫|乾6宫)\[(.*?)\]", s
        ):
            cells[m.group(1)] = m.group(2)
    return info, cells


def _split_cell(content: str):
    parts = content.split()
    gan = parts[0] if parts else "—"
    star = door = god = ""
    for p in parts[1:]:
        if p.endswith("门"):
            door = p
        elif p in ("值符", "腾蛇", "螣蛇", "太阴", "六合", "白虎", "玄武", "九地", "九天"):
            god = p
        elif "寄" in p:
            star = (star + " " + p).strip()
        else:
            star = (star + " " + p).strip()
    return gan, star, door, god


def qimen_svg(text: str) -> str:
    info, cells = _parse(text)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{_W}" height="{_H}" '
        f'viewBox="0 0 {_W} {_H}" style="display:block;max-width:100%;height:auto" '
        'role="img" aria-label="奇门遁甲九宫盘" '
        'font-family="PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif">',
        f'<rect width="{_W}" height="{_H}" rx="16" fill="#081426"/>',
        f'<text x="24" y="42" fill="#ffda91" font-size="28" font-weight="700">奇门遁甲 · 时家拆补法</text>',
        f'<text x="24" y="76" fill="#cfe2f5" font-size="15">{info.get("时间", "")}　{info.get("农历", "")}</text>',
        f'<text x="24" y="104" fill="#ffda91" font-size="17" font-weight="600">{info.get("节气", "")}</text>',
        f'<text x="24" y="132" fill="#cfe2f5" font-size="15">日干支：{info.get("日干支", "")}　时干支：{info.get("时干支", "")}</text>',
        f'<text x="24" y="160" fill="#9fd6b0" font-size="15">{info.get("值符", "")}　{info.get("值使", "")}</text>',
        '<line x1="20" y1="178" x2="' + str(_W - 20) + '" y2="178" stroke="#344e6c"/>',
    ]
    for r, row in enumerate(_ORDER):
        for c, palace in enumerate(row):
            x, y = 12 + c * _CELL, _HEADER + r * _CELL
            content = cells.get(palace, "")
            gan, star, door, god = _split_cell(content)
            is_center = palace == "中5宫"
            border = "#8c7446" if is_center else "#c5a469"
            parts.append(
                f'<rect x="{x}" y="{y}" width="{_CELL}" height="{_CELL}" '
                f'fill="{"#111f36" if is_center else "#10233a"}" stroke="{border}" stroke-width="1.5"/>'
            )
            parts.append(
                f'<text x="{x + 12}" y="{y + 30}" fill="#ffda91" font-size="20" '
                f'font-weight="700">{palace[0]}宫</text>'
            )
            parts.append(
                f'<text x="{x + _CELL - 12}" y="{y + 30}" fill="#9db8d1" font-size="14" '
                f'text-anchor="end">{palace[1]}</text>'
            )
            if is_center and "寄" in content:
                bits = content.split()
                parts.append(
                    f'<text x="{x + _CELL/2}" y="{y + 100}" fill="#ffda91" font-size="22" '
                    f'text-anchor="middle" font-weight="700">{bits[0]}</text>'
                )
                parts.append(
                    f'<text x="{x + _CELL/2}" y="{y + 142}" fill="#9db8d1" font-size="15" '
                    f'text-anchor="middle">{" ".join(bits[1:])}</text>'
                )
                continue
            # 四行信息：天盘干/地盘干、九星、八门、八神，分行避免挤在一起
            parts.append(
                f'<text x="{x + 12}" y="{y + 72}" fill="#eaf4ff" font-size="20" '
                f'font-weight="700">{gan}</text>'
            )
            parts.append(
                f'<text x="{x + 12}" y="{y + 108}" fill="#ffd67e" font-size="18">{star}</text>'
            )
            parts.append(
                f'<text x="{x + 12}" y="{y + 148}" fill="#8fd3ff" font-size="20" '
                f'font-weight="600">{door}</text>'
            )
            parts.append(
                f'<text x="{x + 12}" y="{y + 188}" fill="#9fd6b0" font-size="16">{god}</text>'
            )
    parts.append("</svg>")
    return "".join(parts)
