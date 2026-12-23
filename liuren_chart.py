"""大六壬排盘 SVG：四课、三传、天地盘、神煞。"""

from __future__ import annotations

import re

_W, _H = 820, 840
_DIZHI = list("子丑寅卯辰巳午未申酉戌亥")
_GAN_WX = dict(zip("甲乙丙丁戊己庚辛壬癸", "木木火火土土金金水水"))
_ZHI_WX = dict(zip(_DIZHI, "水土木木土火火土金金土水"))
_SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
_KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
_YIMA = {"申": "寅", "子": "寅", "辰": "寅", "寅": "申", "午": "申", "戌": "申",
         "巳": "亥", "酉": "亥", "丑": "亥", "亥": "巳", "卯": "巳", "未": "巳"}
_TAOHUA = {"申": "酉", "子": "酉", "辰": "酉", "寅": "卯", "午": "卯", "戌": "卯",
           "巳": "午", "酉": "午", "丑": "午", "亥": "子", "卯": "子", "未": "子"}
_HUAGAI = {"申": "辰", "子": "辰", "辰": "辰", "寅": "戌", "午": "戌", "戌": "戌",
           "巳": "丑", "酉": "丑", "丑": "丑", "亥": "未", "卯": "未", "未": "未"}
_TIANYI = {"甲": "丑未", "戊": "丑未", "庚": "丑未", "乙": "子申", "己": "子申",
           "丙": "亥酉", "丁": "亥酉", "壬": "卯巳", "癸": "卯巳", "辛": "寅午"}
_TIANDE = {"寅": "丁", "卯": "申", "辰": "壬", "巳": "辛", "午": "亥", "未": "甲",
           "申": "癸", "酉": "寅", "戌": "丙", "亥": "乙", "子": "巳", "丑": "庚"}
_YUEDE = {"寅": "丙", "午": "丙", "戌": "丙", "申": "壬", "子": "壬", "辰": "壬",
          "亥": "甲", "卯": "甲", "未": "甲", "巳": "庚", "酉": "庚", "丑": "庚"}


def _liuqin(day_gan: str, zhi: str) -> str:
    me, other = _GAN_WX[day_gan], _ZHI_WX[zhi]
    if me == other:
        return "兄弟"
    if _SHENG[me] == other:
        return "子孙"
    if _SHENG[other] == me:
        return "父母"
    if _KE[me] == other:
        return "妻财"
    if _KE[other] == me:
        return "官鬼"
    return ""


def _parse(text: str) -> dict:
    data = {"sky": {}, "ke": [], "chuan": [], "method": ""}
    for raw in text.splitlines():
        s = raw.strip()
        if s.startswith("时间："):
            data["time"] = s.split("　")[0]
            mm = re.search(r"农历：(\S+)", s)
            if mm:
                data["lunar"] = mm.group(1)
        elif s.startswith("农历："):
            data["lunar"] = s.split("农历：", 1)[1].strip()
        elif s.startswith("日干支："):
            for part in s.split("　"):
                if part.startswith("日干支："):
                    data["day"] = part[4:]
                elif part.startswith("时支："):
                    data["hour"] = part[3:]
                elif part.startswith("月将："):
                    data["jiang"] = part[3:].split("（")[0]
                elif part.startswith("日旬空："):
                    data["xunkong"] = part[5:]
        if "日旬空：" in s and "xunkong" not in data:
            data["xunkong"] = s.split("日旬空：", 1)[1].strip()
        elif s.startswith("贵人："):
            data["guiren"] = s[3:].split("（")[0]
        elif s.startswith("四课："):
            content = s[3:].split("（")[0]
            for item in content.split("　"):
                if "/" in item:
                    lo, up = item.split("/", 1)
                    data["ke"].append((lo, up))
        elif s.startswith("三传："):
            m = re.search(r"初传\s*(\S).*?中传\s*(\S).*?末传\s*(\S)", s)
            if m:
                data["chuan"] = list(m.groups())
            mm = re.search(r"（([^）]+)）", s)
            if mm:
                data["method"] = mm.group(1)
        elif "→" in s and "（" in s:
            for m in re.finditer(r"(.)→(.)（([^）]+)）", s):
                data["sky"][m.group(1)] = (m.group(2), m.group(3))
    return data


def liuren_svg(text: str) -> str:
    d = _parse(text)
    day = d.get("day", "")
    day_gan, day_zhi = (day[:1], day[1:2]) if len(day) >= 2 else ("", "")
    chuan = d.get("chuan", [])
    sky = d.get("sky", {})
    method = d.get("method", "")
    # 天将按天盘支映射
    general_by_sky = {v[0]: v[1] for v in sky.values()}
    month_zhi = ""
    m = re.search(r"月将：.*?（([^）]+)）", text)
    if m:
        month_zhi = m.group(1)
    # 神煞
    shensha = []
    if day_zhi:
        shensha.append(f"驿马 {_YIMA.get(day_zhi, '—')}")
        shensha.append(f"桃花 {_TAOHUA.get(day_zhi, '—')}")
        shensha.append(f"华盖 {_HUAGAI.get(day_zhi, '—')}")
    if day_gan:
        shensha.append(f"天乙贵人 {_TIANYI.get(day_gan, '—')}")
    if month_zhi in (*_TIANDE.keys(),):
        shensha.append(f"天德 {_TIANDE.get(month_zhi, '—')}")
    if month_zhi in _YUEDE:
        shensha.append(f"月德 {_YUEDE.get(month_zhi, '—')}")

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{_W}" height="{_H}" '
        f'viewBox="0 0 {_W} {_H}" style="display:block;max-width:100%;height:auto" '
        'role="img" aria-label="大六壬排盘" '
        'font-family="PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif">',
        f'<rect width="{_W}" height="{_H}" rx="18" fill="#081426"/>',
        '<text x="26" y="46" fill="#ffda91" font-size="28" font-weight="700">大六壬 · 起课排盘</text>',
        f'<text x="26" y="78" fill="#cfe2f5" font-size="15">{d.get("time", "")}　{d.get("lunar", "")}</text>',
        '<text x="26" y="110" fill="#ffda91" font-size="17">'
        f'日干支 {day}　时支 {d.get("hour", "")}　月将 {d.get("jiang", "")}　贵人 {d.get("guiren", "")}</text>',
        f'<text x="26" y="140" fill="#9fd6b0" font-size="16">课体 {method}　旬空 {d.get("xunkong", "")}</text>',
        f'<line x1="20" y1="158" x2="{_W - 20}" y2="158" stroke="#344e6c"/>',
    ]

    # 三传表（左上）
    tx, ty = 24, 178
    parts.append(f'<rect x="{tx}" y="{ty}" width="350" height="210" rx="10" fill="#0e2238" stroke="#3c5a7a"/>')
    parts.append(f'<text x="{tx + 16}" y="{ty + 30}" fill="#ffda91" font-size="17" font-weight="700">三传</text>')
    hdr = ["", "六亲", "三传", "天将"]
    colx = [tx + 80, tx + 126, tx + 186, tx + 250]
    for x, label in zip(colx, hdr):
        parts.append(f'<text x="{x}" y="{ty + 54}" fill="#8fa9c4" font-size="13">{label}</text>')
    names = ["初", "中", "末"]
    for i, branch in enumerate(chuan[:3]):
        y = ty + 88 + i * 44
        parts.append(f'<text x="{tx + 36}" y="{y}" fill="#cfe2f5" font-size="18">{names[i]}</text>')
        parts.append(f'<text x="{colx[1]}" y="{y}" fill="#cfe2f5" font-size="18">{_liuqin(day_gan, branch)}</text>')
        parts.append(f'<text x="{colx[2]}" y="{y}" fill="#ffda91" font-size="26" font-weight="700">{branch}</text>')
        parts.append(f'<text x="{colx[3]}" y="{y}" fill="#9fd6b0" font-size="18">{general_by_sky.get(branch, "—")}</text>')
        if i < 2:
            parts.append(f'<line x1="{tx + 14}" y1="{y + 14}" x2="{tx + 336}" y2="{y + 14}" stroke="#1e344e"/>')

    # 四课表（右上）
    kx, ky = 392, 178
    parts.append(f'<rect x="{kx}" y="{ky}" width="404" height="210" rx="10" fill="#0e2238" stroke="#3c5a7a"/>')
    parts.append(f'<text x="{kx + 16}" y="{ky + 30}" fill="#ffda91" font-size="17" font-weight="700">四课</text>')
    ke = d.get("ke", [])
    # 显示顺序：四课 三课 二课 一课
    cols = [("四课", ke[3] if len(ke) > 3 else ("", "")),
            ("三课", ke[2] if len(ke) > 2 else ("", "")),
            ("二课", ke[1] if len(ke) > 1 else ("", "")),
            ("一课", ke[0] if len(ke) > 0 else ("", ""))]
    for i, (label, (lo, up)) in enumerate(cols):
        cx = kx + 66 + i * 86
        parts.append(f'<text x="{cx}" y="{ky + 58}" fill="#8fa9c4" font-size="14">{label}</text>')
        parts.append(f'<text x="{cx}" y="{ky + 96}" fill="#9fd6b0" font-size="13">{general_by_sky.get(up, "—")}</text>')
        parts.append(f'<text x="{cx}" y="{ky + 134}" fill="#eef6ff" font-size="26" font-weight="700">{up}</text>')
        parts.append(f'<text x="{cx}" y="{ky + 178}" fill="#cfe2f5" font-size="20">{lo}</text>')
    for y, label in ((ky + 96, "天将"), (ky + 134, "上神"), (ky + 178, "下神")):
        parts.append(f'<text x="{kx + 14}" y="{y}" fill="#6f8ba6" font-size="12">{label}</text>')

    # 天地盘网格
    dy = 418
    parts.append(f'<text x="26" y="{dy}" fill="#ffda91" font-size="17" font-weight="700">天地盘（地盘 → 天盘 · 天将）</text>')
    cell_w, cell_h = 122, 62
    for i, branch in enumerate(_DIZHI):
        r, c = divmod(i, 4)
        x = 24 + c * (cell_w + 6)
        y = dy + 22 + r * (cell_h + 8)
        up, gen = sky.get(branch, ("—", "—"))
        parts.append(f'<rect x="{x}" y="{y}" width="{cell_w}" height="{cell_h}" rx="8" fill="#0e2238" stroke="#2c4766"/>')
        parts.append(f'<text x="{x + 10}" y="{y + 26}" fill="#8fa9c4" font-size="14">地{branch}</text>')
        parts.append(f'<text x="{x + 52}" y="{y + 30}" fill="#ffda91" font-size="24" font-weight="700">{up}</text>')
        parts.append(f'<text x="{x + 10}" y="{y + 50}" fill="#9fd6b0" font-size="13">{gen}</text>')

    # 神煞与说明
    sy = dy + 22 + 3 * (cell_h + 8) + 22
    parts.append(f'<text x="26" y="{sy}" fill="#ffda91" font-size="16">神煞</text>')
    parts.append(f'<text x="72" y="{sy}" fill="#cfe2f5" font-size="15">{"　".join(shensha) or "—"}</text>')
    parts.append(f'<line x1="20" y1="{sy + 18}" x2="{_W - 20}" y2="{sy + 18}" stroke="#344e6c"/>')
    parts.append(f'<text x="26" y="{sy + 46}" fill="#8fa9c4" font-size="14">取传：{method or "九宗门"}</text>')
    parts.append(f'<text x="26" y="{sy + 72}" fill="#6f8ba6" font-size="13">天地盘、四课、三传、十二天将 · 仅排盘不解读</text>')
    parts.append("</svg>")
    return "".join(parts)
