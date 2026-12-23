"""东八区节令排盘。只生成文本，不注册命令；日柱按民用零点换日。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .east_calc import (
    DIZHI, DOOR_BY_PALACE, FLY_GRID, GAN_WUXING, GUI_REN, JIANG_ORDER,
    JIANG_QIMEN, JIGONG, MID_QI_JIANG, PALACE_NUM, QIMEN_JU, SANQI_LIUYI,
    STAR_BY_PALACE, STAR_NAMES, TIANGAN, WUXING_KE, ZHI_WUXING,
    Lunar, Solar, parse_datetime_with_notes, to_lunar,
)

__all__ = ["calc_qimen", "calc_liuren", "calc_huangli", "calc_feixing"]

_CST = timezone(timedelta(hours=8))
_SEP = "　"  # 网格：每行三格，格内不用全角空格


def _start(text: str, title: str) -> tuple[Lunar, list[str]]:
    if text.strip():
        dt, notes = parse_datetime_with_notes(text)
    else:
        dt = datetime.now(_CST).replace(tzinfo=None, microsecond=0)
        notes = []
    # east_calc.to_lunar 固定传 0 秒。非整分时须让历库本身也看到秒，
    # 否则即便单独修正节气，Exact 年月柱及飞星仍可能滞后一分钟。
    if dt.second and Solar is not None:
        lunar = Solar.fromYmdHms(*dt.timetuple()[:6]).getLunar()
    else:
        lunar = to_lunar(dt)
    lines = [
        f"【{title}】",
        f"时间：{dt:%Y-%m-%d %H:%M:%S} UTC+8　农历：{lunar.toString()}",
        *(f"提示：{note}" for note in notes),
    ]
    return lunar, lines


def _term(lunar: Lunar) -> tuple[str, str]:
    # 历库的 Prev 系列按时刻选取 <= 当前的最近一项，并把 DONG_ZHI
    # 等跨年键转换为中文；不能先按中文名去重（同表含两次冬至）。
    term = lunar.getPrevJieQi(False)
    return term.getName(), term.getSolar().toYmdHms()


def _grid(cells: dict[int, str]) -> list[str]:
    return [_SEP.join(cells[p] for p in row) for row in FLY_GRID]


# 时家转盘。八宫沿方位顺时针，九宫飞数则按宫号，两者不可混用。
_RING = (1, 8, 3, 4, 9, 2, 7, 6)
_GODS = ("值符", "螣蛇", "太阴", "六合", "白虎", "玄武", "九地", "九天")


def _futou(day: str) -> tuple[str, int]:
    """回推本五日段的甲/己符头，再以符头地支定三元。"""
    # 六十甲子中每五日一个甲己符头：甲子、己巳、甲戌、己卯……
    index = next(
        i for i in range(60)
        if TIANGAN[i % 10] + DIZHI[i % 12] == day
    )
    head = (index // 5) * 5
    head_gz = TIANGAN[head % 10] + DIZHI[head % 12]
    branch = DIZHI[head % 12]
    yuan = 0 if branch in "子午卯酉" else 1 if branch in "寅申巳亥" else 2
    return head_gz, yuan


def _host(p: int) -> int:
    return 2 if p == 5 else p


def _palace(p: int) -> str:
    return f"{PALACE_NUM[p]}{p}宫"


def calc_qimen(text: str = "") -> str:
    """时家拆补：符随时干，使随时支，天禽与中五干随天芮转。"""
    lunar, lines = _start(text, "奇门遁甲排盘·时家拆补法")
    term, since = _term(lunar)
    day, hour = lunar.getDayInGanZhi(), lunar.getTimeInGanZhi()
    fu, yuan = _futou(day)
    ju = QIMEN_JU[term][yuan]
    step = 1 if term in JIANG_QIMEN else -1
    earth = {(ju - 1 + i * step) % 9 + 1: g for i, g in enumerate(SANQI_LIUYI)}
    position = {g: p for p, g in earth.items()}

    xun = lunar.getTimeXun()
    hidden = dict(zip("子戌申午辰寅", SANQI_LIUYI[:6]))[xun[1]]
    origin = position[hidden]
    base = _host(origin)
    # 甲时取所遁六仪；值使数时从旬首原宫起，数完才把落五寄到坤。
    star_at = _host(position[hidden if hour[0] == "甲" else hour[0]])
    elapsed = TIANGAN.index(hour[0])
    door_at = _host((origin - 1 + step * elapsed) % 9 + 1)
    star_shift = _RING.index(star_at) - _RING.index(base)
    door_shift = _RING.index(door_at) - _RING.index(base)

    cells = {5: f"中5宫[—/{earth[5]} 寄坤2宫]"}
    for i, p in enumerate(_RING):
        source = _RING[(i - star_shift) % 8]
        sky, star = earth[source], STAR_BY_PALACE[source]
        if source == 2:
            sky += "+" + earth[5]
            star += "+" + STAR_BY_PALACE[5]
        door = DOOR_BY_PALACE[_RING[(i - door_shift) % 8]]
        god = _GODS[((i - _RING.index(star_at)) * step) % 8]
        cells[p] = f"{_palace(p)}[{sky}/{earth[p]} {star} {door} {god}]"

    chief = "天禽寄天芮" if origin == 5 else STAR_BY_PALACE[base]
    lines.extend([
        f"节气：{term}　{'上中下'[yuan]}元　{'阳' if step > 0 else '阴'}遁{ju}局",
        f"交节：{since}　日干支：{day}　符头：{fu}",
        f"时干支：{hour}　旬首：{xun}（遁{hidden}，{_palace(origin)}）　时旬空：{lunar.getTimeXunKong()}",
        f"值符：{chief}落{_palace(star_at)}　值使：{DOOR_BY_PALACE[base]}落{_palace(door_at)}",
        "转盘九宫（天盘干/地盘干 九星 八门 八神）：",
        *_grid(cells),
        "中五寄坤，天禽及中五干随天芮转。",
    ])
    return "\n".join(lines)


# 大六壬：sky 的键始终是地盘支，值为其上所临天盘支。
_Lessons = list[tuple[str, str]]
_XING = dict(zip("寅巳申丑戌未子卯辰午酉亥", "巳申寅戌未丑卯子辰午酉亥"))
_GAN_HE = {
    "甲": "己", "己": "甲", "乙": "庚", "庚": "乙", "丙": "辛",
    "辛": "丙", "丁": "壬", "壬": "丁", "戊": "癸", "癸": "戊",
}
_YIMA = {
    z: ma
    for group, ma in (("申子辰", "寅"), ("寅午戌", "申"), ("巳酉丑", "亥"), ("亥卯未", "巳"))
    for z in group
}
# 地盘各宫所寄天干，涉害计数时与地支一并计算。
_JI_GAN: dict[str, list[str]] = {}
for _g, _z in JIGONG.items():
    _JI_GAN.setdefault(_z, []).append(_g)
_MENG = "寅申巳亥"
_ZHONG = "子午卯酉"


def _sky(jiang: str, hour: str) -> dict[str, str]:
    offset = DIZHI.index(jiang) - DIZHI.index(hour)
    return {z: DIZHI[(i + offset) % 12] for i, z in enumerate(DIZHI)}


def _lessons(day: str, sky: dict[str, str]) -> _Lessons:
    gan, zhi = day
    first, third = sky[JIGONG[gan]], sky[zhi]
    # 第一课下神为日干本身（五行取天干），其余三课下神为地支。
    return [(gan, first), (first, sky[first]), (zhi, third), (third, sky[third])]


def _candidates(lessons: _Lessons) -> tuple[str, list[str]]:
    thieves, controls = [], []
    for lower, upper in lessons:
        lo = GAN_WUXING[lower] if lower in GAN_WUXING else ZHI_WUXING[lower]
        hi = ZHI_WUXING[upper]
        if WUXING_KE[lo] == hi:
            thieves.append(upper)
        elif WUXING_KE[hi] == lo:
            controls.append(upper)
    # 先下贼上，后上克下；重课同一上神只计一次。
    return ("下贼上" if thieves else "上克下"), list(dict.fromkeys(thieves or controls))


def _opposite(branch: str) -> str:
    return DIZHI[(DIZHI.index(branch) + 6) % 12]


def _fuyin(lessons: _Lessons, hits: list[str], yang: bool) -> tuple[str, str, str]:
    # 伏吟仅干上可能有克。有克取克，无克阳干阴支；自刑换取另一上神。
    gan, zhi = lessons[0][1], lessons[2][1]
    use_gan = bool(hits) or yang
    first, other = (gan, zhi) if use_gan else (zhi, gan)
    middle = _XING[first]
    if middle == first:
        middle = other
    last = _XING[middle]
    if last in (middle, first):  # 中传自刑或子卯互刑回初，改取中冲
        last = _opposite(middle)
    return first, middle, last


def _seat(upper: str, sky: dict[str, str]) -> str:
    """天盘支 upper 所临的地盘宫位。"""
    return next(z for z in DIZHI if sky[z] == upper)


def _shehai_depth(upper: str, sky: dict[str, str]) -> int:
    """上神由所临地盘涉归本家途中，受地盘支/寄干克的次数。"""
    start, end = DIZHI.index(_seat(upper, sky)), DIZHI.index(upper)
    wx = ZHI_WUXING[upper]
    depth = 0
    i = start
    while True:
        z = DIZHI[i]
        if WUXING_KE[ZHI_WUXING[z]] == wx:
            depth += 1
        for g in _JI_GAN.get(z, ()):
            if WUXING_KE[GAN_WUXING[g]] == wx:
                depth += 1
        if i == end:
            return depth
        i = (i + 1) % 12


def _shehai(
    candidates: list[str], sky: dict[str, str], day: str, lessons: _Lessons
) -> tuple[str, str]:
    """涉害取用：取涉害深者；等深则按孟仲季，复等则阳干上/阴支上。"""
    scores = {z: _shehai_depth(z, sky) for z in candidates}
    best = max(scores.values())
    top = [z for z in candidates if scores[z] == best]
    if len(top) == 1:
        return top[0], "涉害"
    fallback = lessons[0][1] if TIANGAN.index(day[0]) % 2 == 0 else lessons[2][1]
    for label, group in (("见机", _MENG), ("察微", _ZHONG), ("缀瑕", "辰戌丑未")):
        picked = [z for z in top if _seat(z, sky) in group]
        if len(picked) == 1:
            return picked[0], f"涉害·{label}"
        if picked:
            return fallback, "涉害·缀瑕"
    return fallback, "涉害·缀瑕"


def _transmissions(day: str, sky: dict[str, str], lessons: _Lessons) -> tuple[str, tuple[str, str, str] | None]:
    mode, hits = _candidates(lessons)
    parity = TIANGAN.index(day[0]) % 2
    if sky["子"] == "子":
        return "伏吟", _fuyin(lessons, hits, parity == 0)
    reverse = sky["子"] == "午"
    if hits:
        if len(hits) > 1:
            matches = [z for z in hits if DIZHI.index(z) % 2 == parity]
            if len(matches) == 1:
                first, method = matches[0], "比用"
            else:
                # 俱比或俱不比，以涉害深浅取用。
                first, method = _shehai(matches or hits, sky, day, lessons)
        else:
            first, method = hits[0], "贼克"
        middle = sky[first]
        prefix = "反吟·" if reverse else ""
        return f"{prefix}{method}·{mode}", (first, middle, sky[middle])
    if reverse:
        # 反吟无克：井栏射，取驿马为初传，支上神、干上神为中末传。
        return "反吟·井栏射", (_YIMA[day[1]], lessons[2][1], lessons[0][1])
    # 遥克：四课上神克日干为蒿矢，日干克上神为弹射。
    uppers = list(dict.fromkeys(up for _, up in lessons))
    gan_wx = GAN_WUXING[day[0]]
    yao = [z for z in uppers if WUXING_KE[ZHI_WUXING[z]] == gan_wx]
    kind = "蒿矢"
    if not yao:
        yao = [z for z in uppers if WUXING_KE[gan_wx] == ZHI_WUXING[z]]
        kind = "弹射"
    if yao:
        if len(yao) == 1:
            first = yao[0]
        else:
            matches = [z for z in yao if DIZHI.index(z) % 2 == parity]
            pool = matches or yao
            first = pool[0] if len(pool) == 1 else _shehai(pool, sky, day, lessons)[0]
        return f"遥克·{kind}", (first, sky[first], sky[sky[first]])
    # 八专：干支同位，四课只有两课。阳日干上神顺数三神，阴日第四课上神逆数三神。
    if JIGONG[day[0]] == day[1]:
        if parity == 0:
            first = DIZHI[(DIZHI.index(lessons[0][1]) + 2) % 12]
        else:
            first = DIZHI[(DIZHI.index(lessons[3][1]) - 2) % 12]
        return "八专", (first, lessons[0][1], lessons[0][1])
    # 别责：四课不全（三课）。阳日取干合上神，阴日取支前三合；中末皆干上神。
    if len(set(lessons)) == 3:
        if parity == 0:
            first = sky[JIGONG[_GAN_HE[day[0]]]]
        else:
            first = DIZHI[(DIZHI.index(day[1]) - 4) % 12]
        return "别责", (first, lessons[0][1], lessons[0][1])
    # 昴星：四课全备、无克无遥克。阳日取地盘酉上神，阴日取天盘酉下神。
    if parity == 0:
        return "昴星·虎视", (sky["酉"], lessons[2][1], lessons[0][1])
    return "昴星·冬蛇掩目", (_seat("酉", sky), lessons[0][1], lessons[2][1])


def calc_liuren(text: str = "") -> str:
    """中气换将，卯至申为昼；三传按九宗门取用（贼克/比用/涉害/遥克/昴星/别责/八专/伏吟/反吟）。"""
    lunar, lines = _start(text, "大六壬排盘")
    day, hour = lunar.getDayInGanZhi(), lunar.getTimeZhi()
    qi = lunar.getPrevQi(False)
    jiang = MID_QI_JIANG[qi.getName()]
    sky = _sky(jiang, hour)
    daytime = hour in "卯辰巳午未申"
    noble = GUI_REN[day[0]][0 if daytime else 1]
    seat = next(z for z in DIZHI if sky[z] == noble)
    step = 1 if seat in "亥子丑寅卯辰" else -1
    cells = []
    for i, z in enumerate(DIZHI):
        general = JIANG_ORDER[((i - DIZHI.index(seat)) * step) % 12]
        cells.append(f"{z}→{sky[z]}（{general}）")
    lessons = _lessons(day, sky)
    method, result = _transmissions(day, sky, lessons)
    if result is None:
        chuan = f"未算（{method}）"
    else:
        a, b, c = result
        chuan = f"初传 {a} → 中传 {b} → 末传 {c}（{method}）"
    lines.extend([
        f"日干支：{day}　时支：{hour}　月将：{jiang}（{qi.getName()}）",
        f"交中气：{qi.getSolar().toYmdHms()}　日旬空：{lunar.getDayXunKong()}",
        f"贵人：{noble}（{'昼' if daytime else '夜'}贵）　贵人临：{seat}　{'顺' if step > 0 else '逆'}行",
        "天地盘（地→天，括号内为天将）：",
        *(_SEP.join(cells[i:i+3]) for i in range(0, 12, 3)),
        "四课：" + _SEP.join(f"{lo}/{hi}" for lo, hi in lessons) + "（下/上）",
        f"三传：{chuan}",
    ])
    return "\n".join(lines)


def calc_huangli(text: str = "") -> str:
    """黄历依节月取建除、值神及宜忌，不把交节当天整日算入新月。"""
    lunar, lines = _start(text, "黄历/择日信息")
    from lunar_python.util import LunarUtil  # 在 to_lunar 的依赖检查后导入

    term, since = _term(lunar)
    day, month = lunar.getDayInGanZhi(), lunar.getMonthInGanZhiExact()
    m, d = lunar.getMonthZhiIndexExact(), lunar.getDayZhiIndex()
    # getZhiXing/getDayTianShen 等默认使用按日期切换的月支。
    officer = LunarUtil.ZHI_XING[(d - m) % 12 + 1]
    offset = LunarUtil.ZHI_TIAN_SHEN_OFFSET[month[1]]
    spirit = LunarUtil.TIAN_SHEN[(d + offset) % 12 + 1]
    path = LunarUtil.TIAN_SHEN_TYPE[spirit]
    lines.extend([
        f"年柱：{lunar.getYearInGanZhiExact()}　月柱：{month}　日柱：{day}　时柱：{lunar.getTimeInGanZhi()}",
        f"节气：{term}（{since}）　月相：{lunar.getYueXiang()}",
        f"建除十二神：{officer}日　日纳音：{lunar.getDayNaYin()}",
        f"日旬首：{lunar.getDayXun()}　日旬空：{lunar.getDayXunKong()}　时旬空：{lunar.getTimeXunKong()}",
        f"值日星：{spirit} / {path} / {LunarUtil.TIAN_SHEN_TYPE_LUCK[path]}",
        f"冲煞：{lunar.getDayChongDesc()}　煞方：{lunar.getDaySha()}",
        f"彭祖百忌：{lunar.getPengZuGan()} {lunar.getPengZuZhi()}",
        "宜：" + "、".join(lunar.getDayYi(2)),
        "忌：" + "、".join(lunar.getDayJi(2)),
        "吉神：" + "、".join(LunarUtil.getDayJiShen(m, day)),
        "凶煞：" + "、".join(LunarUtil.getDayXiongSha(m, day)),
    ])
    return "\n".join(lines)


def calc_feixing(text: str = "") -> str:
    """立春换年、十二节换月；自中五起沿洛书宫号顺飞。"""
    lunar, lines = _start(text, "玄空飞星·紫白流年流月")
    jie = lunar.getPrevJie(False)
    lines.extend([
        f"年柱：{lunar.getYearInGanZhiExact()}　月柱：{lunar.getMonthInGanZhiExact()}",
        f"交节：{jie.getName()} {jie.getSolar().toYmdHms()}（立春换年，交节换月）",
    ])
    # sect=3 使用精确到交节时刻的年支、月支。NineStar.getIndex() 从 0 起。
    for label, star in (("年", lunar.getYearNineStar(3)), ("月", lunar.getMonthNineStar(3))):
        center = star.getIndex() + 1
        lines.append(f"流{label}入中：{STAR_NAMES[center]}")
        lines.append(f"{label}飞星九宫：")
        cells = {}
        for i, p in enumerate((5, 6, 7, 8, 9, 1, 2, 3, 4)):
            n = (center - 1 + i) % 9 + 1
            cells[p] = f"{_palace(p)}[{STAR_NAMES[n]}]"
        lines.extend(_grid(cells))
    return "\n".join(lines)
