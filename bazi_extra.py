"""八字扩展信息：四柱细盘、神煞、干支关系、大运十神、流年、旺相休囚死。"""

from __future__ import annotations

from datetime import datetime

TIANGAN = list("甲乙丙丁戊己庚辛壬癸")
DIZHI = list("子丑寅卯辰巳午未申酉戌亥")
GAN_WX = dict(zip(TIANGAN, "木木火火土土金金水水"))
ZHI_WX = dict(zip(DIZHI, "水土木木土火火土金金土水"))
SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
YINYANG = {g: ("阳" if i % 2 == 0 else "阴") for i, g in enumerate(TIANGAN)}
ZHI_YY = {z: ("阳" if i % 2 == 0 else "阴") for i, z in enumerate(DIZHI)}

# 十二长生：每个天干的长生支与顺逆
CHANGSHENG_START = {
    "甲": ("亥", 1), "乙": ("午", -1), "丙": ("寅", 1), "丁": ("酉", -1),
    "戊": ("寅", 1), "己": ("酉", -1), "庚": ("巳", 1), "辛": ("子", -1),
    "壬": ("申", 1), "癸": ("卯", -1),
}
CS_NAMES = ["长生", "沐浴", "冠带", "临官", "帝旺", "衰", "病", "死", "墓", "绝", "胎", "养"]

# 神煞表
TIANYI = {"甲": "丑未", "戊": "丑未", "庚": "丑未", "乙": "子申", "己": "子申",
          "丙": "亥酉", "丁": "亥酉", "壬": "卯巳", "癸": "卯巳", "辛": "寅午"}
TAIJI = {"甲": "子午", "乙": "子午", "丙": "卯酉", "丁": "卯酉",
         "戊": "辰戌丑未", "己": "辰戌丑未", "庚": "寅亥", "辛": "寅亥", "壬": "巳申", "癸": "巳申"}
WENCHANG = {"甲": "巳", "乙": "午", "丙": "申", "戊": "申", "丁": "酉", "己": "酉",
            "庚": "亥", "辛": "子", "壬": "寅", "癸": "卯"}
LUSHEN = {"甲": "寅", "乙": "卯", "丙": "巳", "戊": "巳", "丁": "午", "己": "午",
          "庚": "申", "辛": "酉", "壬": "亥", "癸": "子"}
YANGREN = {"甲": "卯", "乙": "寅", "丙": "午", "丁": "巳", "戊": "午", "己": "巳",
           "庚": "酉", "辛": "申", "壬": "子", "癸": "亥"}
TAOHUA = {"申": "酉", "子": "酉", "辰": "酉", "寅": "卯", "午": "卯", "戌": "卯",
          "巳": "午", "酉": "午", "丑": "午", "亥": "子", "卯": "子", "未": "子"}
YIMA = {"申": "寅", "子": "寅", "辰": "寅", "寅": "申", "午": "申", "戌": "申",
        "巳": "亥", "酉": "亥", "丑": "亥", "亥": "巳", "卯": "巳", "未": "巳"}
HUAGAI = {"申": "辰", "子": "辰", "辰": "辰", "寅": "戌", "午": "戌", "戌": "戌",
          "巳": "丑", "酉": "丑", "丑": "丑", "亥": "未", "卯": "未", "未": "未"}
JIANGXING = {"申": "子", "子": "子", "辰": "子", "寅": "午", "午": "午", "戌": "午",
             "巳": "酉", "酉": "酉", "丑": "酉", "亥": "卯", "卯": "卯", "未": "卯"}
JIESHA = {"申": "巳", "子": "巳", "辰": "巳", "寅": "亥", "午": "亥", "戌": "亥",
          "巳": "寅", "酉": "寅", "丑": "寅", "亥": "申", "卯": "申", "未": "申"}
WANGSHEN = {"申": "亥", "子": "亥", "辰": "亥", "寅": "巳", "午": "巳", "戌": "巳",
            "巳": "申", "酉": "申", "丑": "申", "亥": "寅", "卯": "寅", "未": "寅"}
YUEDE = {"寅": "丙", "午": "丙", "戌": "丙", "申": "壬", "子": "壬", "辰": "壬",
         "亥": "甲", "卯": "甲", "未": "甲", "巳": "庚", "酉": "庚", "丑": "庚"}
GUOYIN = {"甲": "戌", "乙": "亥", "丙": "丑", "丁": "寅", "戊": "丑", "己": "寅",
          "庚": "辰", "辛": "巳", "壬": "未", "癸": "申"}
JINYU = {"甲": "辰", "乙": "巳", "丙": "未", "丁": "申", "戊": "未", "己": "申",
         "庚": "戌", "辛": "亥", "壬": "丑", "癸": "寅"}
GUASU = {"亥": "戌", "子": "戌", "丑": "戌", "寅": "丑", "卯": "丑", "辰": "丑",
         "巳": "辰", "午": "辰", "未": "辰", "申": "未", "酉": "未", "戌": "未"}
HONGLUAN = {"子": "卯", "丑": "寅", "寅": "丑", "卯": "子", "辰": "亥", "巳": "戌",
            "午": "酉", "未": "申", "申": "未", "酉": "午", "戌": "巳", "亥": "辰"}
TIANYI_MED = {"寅": "丑", "卯": "寅", "辰": "卯", "巳": "辰", "午": "巳", "未": "午",
              "申": "未", "酉": "申", "戌": "酉", "亥": "戌", "子": "亥", "丑": "子"}
TIANDE = {"寅": "丁", "卯": "申", "辰": "壬", "巳": "辛", "午": "亥", "未": "甲",
          "申": "癸", "酉": "寅", "戌": "丙", "亥": "乙", "子": "巳", "丑": "庚"}

LIUCHONG = {"子": "午", "午": "子", "丑": "未", "未": "丑", "寅": "申", "申": "寅",
            "卯": "酉", "酉": "卯", "辰": "戌", "戌": "辰", "巳": "亥", "亥": "巳"}
LIUHE = {"子": "丑", "丑": "子", "寅": "亥", "亥": "寅", "卯": "戌", "戌": "卯",
         "辰": "酉", "酉": "辰", "巳": "申", "申": "巳", "午": "未", "未": "午"}
LIUHAI = {"子": "未", "未": "子", "丑": "午", "午": "丑", "寅": "巳", "巳": "寅",
          "卯": "辰", "辰": "卯", "申": "亥", "亥": "申", "酉": "戌", "戌": "酉"}
ZHIXING = {"子": "卯", "卯": "子", "寅": "巳", "巳": "申", "申": "寅",
           "丑": "戌", "戌": "未", "未": "丑", "辰": "辰", "午": "午", "酉": "酉", "亥": "亥"}
SANHE = [("申", "子", "辰", "水"), ("亥", "卯", "未", "木"), ("寅", "午", "戌", "火"), ("巳", "酉", "丑", "金")]
SANHUI = [("寅", "卯", "辰", "木"), ("巳", "午", "未", "火"), ("申", "酉", "戌", "金"), ("亥", "子", "丑", "水")]
TIANGAN_HE = {"甲": ("己", "土"), "己": ("甲", "土"), "乙": ("庚", "金"), "庚": ("乙", "金"),
              "丙": ("辛", "水"), "辛": ("丙", "水"), "丁": ("壬", "木"), "壬": ("丁", "木"),
              "戊": ("癸", "火"), "癸": ("戊", "火")}


def shishen(day_gan: str, other: str) -> str:
    if other in GAN_WX:
        wx = GAN_WX[other]
        yy = YINYANG[other]
    elif other in ZHI_WX:
        wx = ZHI_WX[other]
        yy = ZHI_YY[other]
    else:
        return ""
    me_wx, me_yy = GAN_WX[day_gan], YINYANG[day_gan]
    same = yy == me_yy
    if wx == me_wx:
        return "比肩" if same else "劫财"
    if SHENG[me_wx] == wx:
        return "食神" if same else "伤官"
    if SHENG[wx] == me_wx:
        return "偏印" if same else "正印"
    if KE[me_wx] == wx:
        return "偏财" if same else "正财"
    if KE[wx] == me_wx:
        return "七杀" if same else "正官"
    return ""


def changsheng(gan: str, zhi: str) -> str:
    start, direction = CHANGSHENG_START[gan]
    offset = (DIZHI.index(zhi) - DIZHI.index(start)) * direction % 12
    return CS_NAMES[offset]


def _hidden(ec, pillar: str) -> list[str]:
    getter = getattr(ec, f"get{pillar}HideGan")
    return list(getter() or [])


def shensha_for(day_gan: str, year_zhi: str, month_zhi: str, zhi: str, gan: str) -> list[str]:
    out = []
    if zhi in TIANYI.get(day_gan, ""):
        out.append("天乙")
    if zhi in TAIJI.get(day_gan, ""):
        out.append("太极")
    if zhi == WENCHANG.get(day_gan):
        out.append("文昌")
    if zhi == LUSHEN.get(day_gan):
        out.append("禄神")
    if zhi == YANGREN.get(day_gan):
        out.append("羊刃")
    if zhi == TAOHUA.get(year_zhi):
        out.append("桃花")
    if zhi == YIMA.get(year_zhi):
        out.append("驿马")
    if zhi == HUAGAI.get(year_zhi):
        out.append("华盖")
    if zhi == JIANGXING.get(year_zhi):
        out.append("将星")
    if zhi == JIESHA.get(year_zhi):
        out.append("劫煞")
    if zhi == WANGSHEN.get(year_zhi):
        out.append("亡神")
    if gan == YUEDE.get(month_zhi):
        out.append("月德")
    if gan == TIANDE.get(month_zhi):
        out.append("天德")
    if zhi == GUOYIN.get(day_gan):
        out.append("国印")
    if zhi == JINYU.get(day_gan):
        out.append("金舆")
    if zhi == GUASU.get(year_zhi):
        out.append("寡宿")
    if zhi == HONGLUAN.get(year_zhi):
        out.append("红鸾")
    if zhi == LIUCHONG.get(HONGLUAN.get(year_zhi, "")):
        out.append("天喜")
    if zhi == TIANYI_MED.get(month_zhi):
        out.append("天医")
    return out


def _relations(stems: list[str], branches: list[str]) -> tuple[list[str], list[str]]:
    stem_rel, branch_rel = [], []
    n = len(set(stems))
    for i in range(4):
        for j in range(i + 1, 4):
            a, b = stems[i], stems[j]
            if a == b:
                continue
            if TIANGAN_HE.get(a, ("",))[0] == b:
                stem_rel.append(f"{a}{b}合化{TIANGAN_HE[a][1]}")
            elif KE[GAN_WX[a]] == GAN_WX[b] or KE[GAN_WX[b]] == GAN_WX[a]:
                stem_rel.append(f"{a}{b}相克")
    for i in range(4):
        for j in range(i + 1, 4):
            a, b = branches[i], branches[j]
            if a == b:
                continue
            if LIUCHONG.get(a) == b:
                branch_rel.append(f"{a}{b}相冲")
            if LIUHE.get(a) == b:
                branch_rel.append(f"{a}{b}六合")
            if LIUHAI.get(a) == b:
                branch_rel.append(f"{a}{b}相害")
            if ZHIXING.get(a) == b or ZHIXING.get(b) == a:
                branch_rel.append(f"{a}{b}相刑")
    for a, b, c, wx in SANHE:
        have = [x for x in (a, b, c) if x in branches]
        if len(have) == 3:
            branch_rel.append(f"{a}{b}{c}三合{wx}局")
        elif len(have) == 2:
            branch_rel.append(f"{''.join(have)}半合{wx}")
    for a, b, c, wx in SANHUI:
        have = [x for x in (a, b, c) if x in branches]
        if len(have) == 3:
            branch_rel.append(f"{a}{b}{c}三会{wx}方")
    return stem_rel, branch_rel


def _wangxiang(month_zhi: str) -> str:
    m = month_zhi
    if m in "寅卯":
        order = ["木", "火", "水", "金", "土"]
    elif m in "巳午":
        order = ["火", "土", "木", "水", "金"]
    elif m in "申酉":
        order = ["金", "水", "土", "火", "木"]
    elif m in "亥子":
        order = ["水", "木", "金", "土", "火"]
    else:
        order = ["土", "金", "火", "木", "水"]
    names = ["旺", "相", "休", "囚", "死"]
    return " ".join(f"{wx}{name}" for wx, name in zip(order, names))


def _zhu_relation(gan: str, zhi: str) -> str:
    g, z = GAN_WX[gan], ZHI_WX[zhi]
    if KE[g] == z:
        return "盖头"
    if KE[z] == g:
        return "截脚"
    if SHENG[g] == z or SHENG[z] == g or g == z:
        return "天地相生" if g != z else "天地同气"
    return ""


def detail_lines(ec, dt: datetime, gender: bool, yun) -> list[str]:
    """生成四柱细盘、神煞、关系、大运十神、流年等扩展信息。"""
    day_gan = ec.getDay()[0]
    pillars = [
        ("年柱", ec.getYear(), ec.getYearShiShenGan(), _hidden(ec, "Year"), ec.getYearShiShenZhi(), ec.getYearDiShi(), ec.getYearXunKong(), ec.getYearNaYin()),
        ("月柱", ec.getMonth(), ec.getMonthShiShenGan(), _hidden(ec, "Month"), ec.getMonthShiShenZhi(), ec.getMonthDiShi(), ec.getMonthXunKong(), ec.getMonthNaYin()),
        ("日柱", ec.getDay(), ec.getDayShiShenGan(), _hidden(ec, "Day"), ec.getDayShiShenZhi(), ec.getDayDiShi(), ec.getDayXunKong(), ec.getDayNaYin()),
        ("时柱", ec.getTime(), ec.getTimeShiShenGan(), _hidden(ec, "Time"), ec.getTimeShiShenZhi(), ec.getTimeDiShi(), ec.getTimeXunKong(), ec.getTimeNaYin()),
    ]
    stems = [p[1][0] for p in pillars]
    branches = [p[1][1] for p in pillars]
    year_zhi, month_zhi = branches[0], branches[1]
    lines = ["▍四柱细盘（年｜月｜日｜时）"]
    lines.append("主星：" + "｜".join(p[2] if p[2] != "日主" else "元" + ("男" if gender else "女") for p in pillars))
    lines.append("天干：" + "｜".join(stems))
    lines.append("地支：" + "｜".join(branches))
    lines.append("藏干：" + "｜".join(" ".join(p[3]) for p in pillars))
    lines.append("副星：" + "｜".join(" ".join(p[4]) for p in pillars))
    lines.append("星运：" + "｜".join(p[5] for p in pillars))
    lines.append("自坐：" + "｜".join(changsheng(p[1][0], p[1][1]) for p in pillars))
    lines.append("空亡：" + "｜".join(p[6] for p in pillars))
    lines.append("纳音：" + "｜".join(p[7] for p in pillars))
    lines.append("神煞：" + "｜".join(
        "、".join(shensha_for(day_gan, year_zhi, month_zhi, p[1][1], p[1][0]) or ["—"]) for p in pillars
    ))
    lines.append("")
    lines.append("▍原局关系")
    stem_rel, branch_rel = _relations(stems, branches)
    lines.append("天干：" + ("、".join(stem_rel) or "无"))
    lines.append("地支：" + ("、".join(branch_rel) or "无"))
    lines.append("整柱：" + ("、".join(f"{p[1]}{_zhu_relation(p[1][0], p[1][1])}" for p in pillars if _zhu_relation(p[1][0], p[1][1])) or "无"))
    lines.append("旺衰：" + _wangxiang(month_zhi))
    lines.append("")
    lines.append("▍大运（含十神）")
    da_yun = yun.getDaYun(11)
    for item in da_yun:
        gz = item.getGanZhi()
        if not gz:
            continue
        g, z = gz[0], gz[1]
        lines.append(
            f"{item.getStartYear()}年 {item.getStartAge()}岁 {gz} "
            f"{shishen(day_gan, g)}/{shishen(day_gan, z)}"
        )
    lines.append("")
    lines.append("▍流年（未来十年）")
    from lunar_python.util import LunarUtil
    base_year = max(datetime.now().year, dt.year)
    for y in range(base_year, base_year + 10):
        # 以该年立春后的干支取年柱（简化取公历年干支）
        gz = LunarUtil.GAN[(y - 4) % 10 + 1] + LunarUtil.ZHI[(y - 4) % 12 + 1]
        lines.append(f"{y}年 {gz} {shishen(day_gan, gz[0])}/{shishen(day_gan, gz[1])}")
    return lines
