"""小六壬六神落宫 SVG 示意图。"""

from __future__ import annotations

import math
import re

from .changes import XLR_MEANING

_SEQ = ["大安", "留连", "速喜", "赤口", "小吉", "空亡"]
_W = 760
_H = 860
_CX = _CY = 380
_R = 252


def _parse(text: str) -> tuple[str, str, str, str]:
    month = day = hour = result = ""
    m = re.search(r"月宫：(\S+)\s*日宫：(\S+)\s*时宫：(\S+)", text)
    if m:
        month, day, hour = m.groups()
    m = re.search(r"落宫：(\S+)", text)
    if m:
        result = m.group(1)
    return month, day, hour, result or hour


def xiaoliuren_svg(text: str) -> str:
    month, day, hour, result = _parse(text)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{_W}" height="{_H}" '
        f'viewBox="0 0 {_W} {_H}" style="display:block;max-width:100%;height:auto" '
        'role="img" aria-label="小六壬六神落宫" '
        'font-family="PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif" text-anchor="middle">',
        f'<rect width="{_W}" height="{_H}" rx="18" fill="#081426"/>',
        f'<circle cx="{_CX}" cy="{_CY}" r="{_R - 46}" fill="none" stroke="#233e5c" '
        'stroke-width="2" stroke-dasharray="6 8"/>',
    ]
    positions = []
    for i, name in enumerate(_SEQ):
        angle = math.radians(-90 + i * 60)
        x = _CX + math.cos(angle) * _R
        y = _CY + math.sin(angle) * _R
        positions.append((x, y))

    # 顺时针箭头
    for i in range(6):
        x1, y1 = positions[i]
        x2, y2 = positions[(i + 1) % 6]
        # 缩短到节点边缘之间
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        sx, sy = x1 + dx / length * 82, y1 + dy / length * 42
        ex, ey = x2 - dx / length * 82, y2 - dy / length * 42
        parts.append(
            f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" '
            'stroke="#3d5f82" stroke-width="2"/>'
        )

    for i, (name, (x, y)) in enumerate(zip(_SEQ, positions)):
        roles = []
        if name == month:
            roles.append(("月", "#ffda91"))
        if name == day:
            roles.append(("日", "#8fd3ff"))
        if name == hour:
            roles.append(("时", "#9fd6b0"))
        is_result = name == result
        fill = "#16395c" if is_result else "#0e2238"
        stroke = "#ffda91" if is_result else "#5e7c9c"
        width = 3 if is_result else 1.5
        parts.append(
            f'<rect x="{x - 72:.1f}" y="{y - 42:.1f}" width="144" height="84" rx="14" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'
        )
        parts.append(
            f'<text x="{x:.1f}" y="{y - 4:.1f}" fill="#eef6ff" font-size="26" '
            f'font-weight="700">{name}</text>'
        )
        parts.append(
            f'<text x="{x:.1f}" y="{y + 24:.1f}" fill="#88a4c0" font-size="13">'
            f'第 {i + 1} 宫</text>'
        )
        if roles:
            badge = " ".join(f"{label}" for label, _ in roles)
            colors = " / ".join(color for _, color in roles)
            parts.append(
                f'<text x="{x:.1f}" y="{y - 52:.1f}" fill="{roles[0][1]}" font-size="15" '
                f'font-weight="700">{badge}宫</text>'
            )

    # 中央落宫
    parts.extend([
        f'<circle cx="{_CX}" cy="{_CY}" r="104" fill="#0c2037" stroke="#ffda91" stroke-width="2"/>',
        f'<text x="{_CX}" y="{_CY - 46}" fill="#9db8d1" font-size="15">小六壬 · 落宫</text>',
        f'<text x="{_CX}" y="{_CY + 6}" fill="#ffda91" font-size="44" font-weight="700">{result}</text>',
        f'<text x="{_CX}" y="{_CY + 44}" fill="#cfe2f5" font-size="15">'
        f'{month} → {day} → {hour}</text>',
        f'<text x="{_CX}" y="{_CY + 68}" fill="#7f9ab5" font-size="13">月 → 日 → 时</text>',
        f'<rect x="60" y="748" width="640" height="86" rx="12" fill="#0c2037" stroke="#2c4766"/>',
        f'<text x="80" y="778" fill="#ffda91" font-size="16" font-weight="700">落宫简释</text>',
        f'<text x="80" y="808" fill="#cfe2f5" font-size="15">{XLR_MEANING.get(result, "")[:28]}</text>',
        f'<text x="80" y="830" fill="#cfe2f5" font-size="15">{XLR_MEANING.get(result, "")[28:]}</text>',
        "</svg>",
    ])
    return "".join(parts)
