"""紫微斗数 4x4 宫位盘 SVG 排版。"""

from __future__ import annotations

import re

_LAYOUT = [
    ["巳", "午", "未", "申"],
    ["辰", None, None, "酉"],
    ["卯", None, None, "戌"],
    ["寅", "丑", "子", "亥"],
]
_CELL_W, _CELL_H = 215, 235
_PAD = 20
_W = _CELL_W * 4 + _PAD * 2
_H = _CELL_H * 4 + _PAD * 2


def _parse(text: str) -> tuple[dict, dict, str]:
    info, palaces = {}, {}
    for raw in text.splitlines():
        s = raw.strip()
        if not s:
            continue
        if s.startswith(("公历：", "命宫：", "命主：", "四柱：", "命造：", "命格：")):
            for part in s.split("｜"):
                if "：" in part:
                    k, v = part.split("：", 1)
                    info[k] = v
        elif s.startswith("生年四化："):
            info["四化"] = s[5:]
        elif "宫·" in s:
            m = re.match(r"(.)宫·([^：]+)：(.*)", s)
            if not m:
                continue
            branch, name, rest = m.groups()
            parts = rest.split("｜")
            stars = [] if parts[0].strip() in ("—", "") else [
                x.strip() for x in parts[0].split("、") if x.strip()
            ]
            data = {"branch": branch, "name": name, "stars": stars, "aux": [], "adj": [], "daxian": "", "gan": "", "cs": "", "shensha": "", "ages": "", "is_body": False, "is_original": False}
            for p in parts[1:]:
                p = p.strip()
                if p.startswith("辅星 "):
                    for x in p[3:].split("、"):
                        x = x.strip()
                        if x.startswith("辅星 "):
                            x = x[3:].strip()
                        if x:
                            data["aux"].append(x)
                elif p.startswith("大限 "):
                    data["daxian"] = p[3:].strip()
                elif p.startswith("宫干 "):
                    data["gan"] = p[3:].strip()
                elif p.startswith("长生 "):
                    data["cs"] = p[3:].strip()
                elif p.startswith("神煞 "):
                    data["shensha"] = p[3:].strip()
                elif p.startswith("杂曜 "):
                    data["adj"] = [x.strip() for x in p[3:].split("、") if x.strip()]
                elif p.startswith("小限 "):
                    data["ages"] = p[3:].strip()
                elif p == "身宫":
                    data["is_body"] = True
                elif p == "来因宫":
                    data["is_original"] = True
            palaces[branch] = data
        elif s.startswith("生年四化："):
            info["四化"] = s[5:]
    return info, palaces, info.get("四化", "")


def ziwei_svg(text: str) -> str:
    info, palaces, sihua_text = _parse(text)
    sihua: dict[str, str] = {}
    for m in re.finditer(r"(\S+?)化([禄权科忌])", sihua_text):
        sihua[m.group(1)] = m.group(2)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{_W}" height="{_H}" '
        f'viewBox="0 0 {_W} {_H}" style="display:block;max-width:100%;height:auto" '
        'role="img" aria-label="紫微斗数命盘" '
        'font-family="PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif">',
        f'<rect width="{_W}" height="{_H}" rx="16" fill="#0b1628"/>',
    ]
    for r, row in enumerate(_LAYOUT):
        for c, branch in enumerate(row):
            if branch is None:
                continue
            x, y = _PAD + c * _CELL_W, _PAD + r * _CELL_H
            p = palaces.get(branch, {})
            parts.append(
                f'<rect x="{x}" y="{y}" width="{_CELL_W}" height="{_CELL_H}" '
                f'fill="#10233a" stroke="#c5a469" stroke-width="1.4"/>'
            )
            parts.append(
                f'<text x="{x + 10}" y="{y + 24}" fill="#ffda91" font-size="16" '
                f'font-weight="700">{p.get("name", "")}</text>'
            )
            parts.append(
                f'<text x="{x + _CELL_W - 10}" y="{y + 24}" fill="#9db8d1" '
                f'font-size="14" text-anchor="end">{p.get("gan", "")}{branch}</text>'
            )
            sy = y + 50
            for star in p.get("stars", [])[:4]:
                label = star + (f"化{sihua[star]}" if star in sihua else "")
                parts.append(
                    f'<text x="{x + 10}" y="{sy}" fill="#ff9d9d" font-size="15" '
                    f'font-weight="600">{label}</text>'
                )
                sy += 21
            if p.get("aux"):
                aux_text = " ".join(p["aux"][:4])
                parts.append(
                    f'<text x="{x + 10}" y="{sy + 2}" fill="#9fd6b0" font-size="11">辅 {aux_text}</text>'
                )
                sy += 19
            if p.get("adj"):
                adj_text = " ".join(p["adj"][:6])
                parts.append(
                    f'<text x="{x + 10}" y="{sy + 2}" fill="#c8b6e8" font-size="10">杂 {adj_text}</text>'
                )
                sy += 18
            if p.get("ages"):
                parts.append(
                    f'<text x="{x + 10}" y="{y + _CELL_H - 80}" fill="#8fb6d8" font-size="10.5">'
                    f'小限 {p["ages"]}</text>'
                )
            if p.get("shensha"):
                parts.append(
                    f'<text x="{x + 10}" y="{y + _CELL_H - 62}" fill="#b9a7d9" font-size="11">'
                    f'神煞 {p["shensha"]}</text>'
                )
            if p.get("is_body"):
                parts.append(
                    f'<text x="{x + _CELL_W - 10}" y="{y + 48}" fill="#8fd3ff" font-size="12" '
                    f'text-anchor="end" font-weight="700">身宫</text>'
                )
            if p.get("is_original"):
                parts.append(
                    f'<text x="{x + _CELL_W - 10}" y="{y + 66}" fill="#ffb3c7" font-size="12" '
                    f'text-anchor="end" font-weight="700">来因</text>'
                )
            parts.append(
                f'<text x="{x + 10}" y="{y + _CELL_H - 42}" fill="#c9d8ea" font-size="12">'
                f'大限 {p.get("daxian", "—")}</text>'
            )
            parts.append(
                f'<text x="{x + 10}" y="{y + _CELL_H - 20}" fill="#8fa9c4" font-size="12">'
                f'长生 {p.get("cs", "—")}</text>'
            )

    # 中央信息区
    cx, cy = _PAD + _CELL_W, _PAD + _CELL_H
    cw, ch = _CELL_W * 2, _CELL_H * 2
    parts.append(
        f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" fill="#081426" '
        f'stroke="#8c7446" stroke-width="1.4"/>'
    )
    parts.append(
        f'<text x="{cx + cw/2}" y="{cy + 42}" fill="#ffda91" font-size="26" '
        f'text-anchor="middle" font-weight="700">紫微斗数命盘</text>'
    )
    lines = [
        f'公历：{info.get("公历", "")}　{info.get("性别", "")}',
        f'农历：{info.get("农历", "")}',
        f'五行局：{info.get("五行局", "")}',
        f'命宫：{info.get("命宫", "")}　身宫：{info.get("身宫", "")}',
        f'命主：{info.get("命主", "")}　身主：{info.get("身主", "")}',
        f'四柱：{info.get("四柱", "")}',
        f'{info.get("命造", "")}',
        f'命格：{info.get("命格", "")}',
    ]
    if sihua_text:
        items = sihua_text.split("、")
        for i in range(0, len(items), 2):
            prefix = "生年四化：" if i == 0 else "　　　　　"
            lines.append(prefix + "、".join(items[i : i + 2]))
    else:
        lines.append("生年四化：—")
    wrapped = []
    for line in lines:
        if line.startswith("命格：") and "、" in line:
            items = line[3:].split("、")
            for i in range(0, len(items), 3):
                wrapped.append(("命格：" if i == 0 else "　　　") + "、".join(items[i : i + 3]))
        else:
            wrapped.append(line)
    lines = wrapped
    ly = cy + 90
    for line in lines:
        # 简单按宽度折行
        chunks = [line[i:i + 26] for i in range(0, len(line), 26)]
        for chk in chunks:
            parts.append(
                f'<text x="{cx + cw/2}" y="{ly}" fill="#d7e6f5" font-size="14" '
                f'text-anchor="middle">{chk}</text>'
            )
            ly += 24
        ly += 6
    parts.append("</svg>")
    return "".join(parts)
