"""东玄工具：传统术数排盘计算，只输出盘面与结果，不做解读。"""

from __future__ import annotations

import asyncio
import re
from typing import Any

from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.star import Context, Star, register
from astrbot.api.message_components import Image, Plain

from .buttons import is_own_button, resolve_wake_prefix, send_with_buttons, supports_keyboard
from .card_render import render_chart_card
from .image_hosting import CosImageHosting, from_plugin_config
from .qq_media import delete_qq_image, image_markdown, upload_image
from .east_calc import calc_bazi, calc_ziwei
from .ziwei_chart import ziwei_svg
from .qimen_chart import qimen_svg
from .xiaoliuren_chart import xiaoliuren_svg
from .liuren_chart import liuren_svg
from .seasonal import calc_feixing, calc_huangli, calc_liuren, calc_qimen
from .hexcast import calc_liuyao
from .changes import calc_meihua, calc_xiaoliuren

PRIVACY_TIP = "⚠️ 出生日期/时间等属于隐私信息，建议在私聊中使用东玄工具，避免在群聊泄露。"
CALLBACK_PREFIX = "eastmeta"

MENU_BUTTONS = [
    {"id":"bazi","label":"八字","action":"input","value":"东玄八字 ","style":"primary","row":0},
    {"id":"ziwei","label":"紫微","action":"input","value":"东玄紫微 ","style":"primary","row":0},
    {"id":"liuyao","label":"六爻","action":"input","value":"东玄六爻","style":"default","row":0},
    {"id":"meihua","label":"梅花","action":"input","value":"东玄梅花 ","style":"default","row":0},
    {"id":"qimen","label":"奇门","action":"input","value":"东玄奇门 ","style":"default","row":1},
    {"id":"liuren","label":"大六壬","action":"input","value":"东玄大六壬 ","style":"default","row":1},
    {"id":"xiaoliuren","label":"小六壬","action":"input","value":"东玄小六壬 ","style":"default","row":1},
    {"id":"huangli","label":"黄历","action":"input","value":"东玄黄历 ","style":"default","row":1},
    {"id":"help","label":"帮助","action":"input","value":"东玄帮助","style":"success","row":1},
]

def _md(text: str) -> str:
    return text.replace("\\", "\\\\").replace("|", "\\|").replace("`", "\\`").replace("<", "&lt;").replace(">", "&gt;")


HELP_TEXT = """【东玄工具】

不用记符号，像聊天一样发就行。

▍常用命令
八字　东玄八字 1999年2月18日 下午1点 男
　　　四柱、十神、藏干、纳音、神煞、大运、流年
紫微　东玄紫微 1999年2月18日 下午1点 女
　　　十二宫、主星、四化、五行局、大限
六爻　东玄六爻
　　　铜钱起卦：本卦、变卦、互卦、六亲、世应
梅花　东玄梅花 12 25
　　　数字或时间起卦
奇门　东玄奇门 今天 10点
　　　节气、阴阳遁、局数、九宫、值符值使
大六壬　东玄大六壬 今天 10点
　　　天地盘、四课、三传、十二天将
小六壬　东玄小六壬 1 2 3
　　　月日时三数起课
黄历　东玄黄历 今天
　　　农历、干支、建除、冲煞、宜忌、神煞
飞星　东玄飞星 今天
　　　年月紫白飞星九宫

▍日期时间怎么写都行
日期：1999年2月18日、1999-2-18、1999.2.18、19990218、1999 2 18
时间：下午1点、中午12点、3点半、10点、12:00、1200
也可以直接写：今天、明天
不写时间默认中午12点；八字/紫微不写性别默认男

▍懒人写法
东玄 八字 1999年2月18日 13点 男
东玄 六壬 今天 10点
直接点下面的按钮，再补资料也可以。

▍提醒
出生日期、时间等属于个人隐私，建议私聊使用。"""


@register(
    "astrbot_plugin_east_meta",
    "雨爲",
    "东玄工具：八字/紫微/六爻/梅花/奇门/大六壬/小六壬/黄历/飞星排盘计算",
    "v1.0.0",
)
class EastMetaPlugin(Star):
    def __init__(self, context: Context, config: AstrBotConfig | None = None):
        super().__init__(context)
        self.config = config if config is not None else {}
        self.max_chars = int(self.config.get("max_message_chars", 2800) or 2800)
        self._hosting = CosImageHosting(from_plugin_config(self.config), tag="east")

    @staticmethod
    def _is_group(event: AstrMessageEvent) -> bool:
        try:
            return bool(event.get_group_id())
        except Exception:
            return False

    @staticmethod
    def _extract_arg(event: AstrMessageEvent, text: str = "") -> str:
        text = (text or "").strip()
        raw = (getattr(event, "message_str", "") or "").strip()
        parts = raw.split(maxsplit=1)
        if len(parts) == 2:
            candidate = parts[1].strip()
            if not text or candidate.startswith(text):
                text = candidate
        return text.strip()

    def _split(self, text: str) -> list[str]:
        limit = max(500, min(4500, self.max_chars))
        chunks: list[str] = []
        cur: list[str] = []
        cur_len = 0
        for line in str(text).split("\n"):
            while len(line) > limit:
                if cur:
                    chunks.append("\n".join(cur))
                    cur, cur_len = [], 0
                chunks.append(line[:limit])
                line = line[limit:]
            if cur and cur_len + len(line) + 1 > limit:
                chunks.append("\n".join(cur))
                cur, cur_len = [], 0
            cur.append(line)
            cur_len += len(line) + 1
        if cur:
            chunks.append("\n".join(cur))
        return chunks or [""]

    async def _send(self, event: AstrMessageEvent, text: str, *, privacy: bool = False, buttons=None, image_path: str | None = None):
        if privacy and self._is_group(event):
            text = PRIVACY_TIP + "\n\n" + text
        native = supports_keyboard(event)
        if native and image_path:
            image_id = ""
            try:
                url, image_id = await upload_image(
                    event, getattr(self, "_hosting", None), image_path, "东玄"
                )
                # 图片已包含盘面全部内容，markdown 不再重复文字；
                # 完整文字只在图片发送失败时回退。
                caption = " "
                if privacy and self._is_group(event):
                    caption = _md(PRIVACY_TIP)
                sent = await send_with_buttons(
                    event, caption, buttons if buttons is not None else MENU_BUTTONS,
                    callback_prefix=CALLBACK_PREFIX, fallback=MENU_BUTTONS,
                    log=logger.warning, wake_prefix=resolve_wake_prefix(self.context, event),
                    image_url=image_markdown(url, image_path),
                )
                if sent:
                    if image_id:
                        asyncio.create_task(delete_qq_image(event, image_id, "东玄"))
                    self._schedule_image_cleanup(image_path)
                    return
            except Exception as exc:
                logger.warning(f"[东玄工具] 图文合并发送失败，回退：{exc}")
            if image_id:
                asyncio.create_task(delete_qq_image(event, image_id, "东玄"))
        if native:
            try:
                sent = await send_with_buttons(
                    event, _md(text), buttons if buttons is not None else MENU_BUTTONS,
                    callback_prefix=CALLBACK_PREFIX, fallback=MENU_BUTTONS,
                    log=logger.warning, wake_prefix=resolve_wake_prefix(self.context, event),
                )
                if sent:
                    return
            except Exception as exc:
                logger.warning(f"[东玄工具] QQ 按钮发送失败，回退文本：{exc}")
        if image_path and native:
            try:
                await event.send(event.chain_result([Image.fromFileSystem(image_path)]))
                self._schedule_image_cleanup(image_path)
            except Exception as exc:
                logger.warning(f"[东玄工具] QQ 图片发送失败，回退文本：{exc}")
        else:
            try:
                from pathlib import Path
                if image_path:
                    Path(image_path).unlink(missing_ok=True)
            except OSError:
                pass
        await event.send(event.chain_result([Plain(chunk) for chunk in self._split(text)]))

    @staticmethod
    def _schedule_image_cleanup(path: str):
        async def cleanup():
            import asyncio, os
            await asyncio.sleep(300)
            try: os.remove(path)
            except OSError: pass
        import asyncio
        asyncio.create_task(cleanup())

    async def _render_result(self, raw: str, *, title: str, subtitle: str = "") -> str | None:
        sections = []
        grid = None
        grid_rows = []
        in_grid = False
        if "▍四柱细盘" in raw:
            for line in raw.splitlines():
                s = line.strip()
                if s.startswith("▍四柱细盘"):
                    in_grid = True
                    continue
                if in_grid:
                    if not s or s.startswith("▍"):
                        in_grid = False
                    elif "：" in s:
                        k, v = s.split("：", 1)
                        grid_rows.append([k, *v.split("｜")])
                if not in_grid and grid_rows:
                    break
            if grid_rows:
                grid = [["", "年柱", "月柱", "日柱", "时柱"], *grid_rows]
        current_title, current = "盘面结果", []
        skip_grid = False
        for line in raw.splitlines():
            s = line.strip()
            if s.startswith("▍四柱细盘"):
                skip_grid = True
                continue
            if skip_grid:
                if not s or s.startswith("▍"):
                    skip_grid = False
                else:
                    continue
            if not s or set(s) <= {"─", "━", "="}:
                continue
            if s.startswith("【") and s.endswith("】"):
                current_title = s[1:-1]
            elif s.startswith(("▍", "##", "━━")):
                if current:
                    sections.append((current_title, current)); current = []
                current_title = s.lstrip("▍# ").strip()
            else:
                current.append(s)
        if current:
            sections.append((current_title, current))
        return await render_chart_card(self, title, subtitle, sections, grid=grid)

    async def _send_chart(self, event: AstrMessageEvent, text: str, *, title: str, privacy: bool = False, svg: str | None = None):
        image_path = None
        try:
            if svg:
                image_path = await render_chart_card(
                    self, title, "确定性计算结果 · 仅排盘不解读", [], wheel_svg=svg
                )
            else:
                image_path = await self._render_result(text, title=title)
        except Exception as exc:
            logger.warning(f"[东玄工具] 图片渲染不可用，回退文本：{exc}")
        await self._send(event, text, privacy=privacy, buttons=MENU_BUTTONS, image_path=image_path)

    async def _run(self, event: AstrMessageEvent, cmd: str, arg: str, func: Any, usage: str, *, privacy: bool = True):
        try:
            arg = self._extract_arg(event, arg)
            if not arg and cmd not in ("东玄六爻", "东玄小六壬"):
                await self._send(event, usage + "\n也可以直接点下面的按钮，再补资料。", privacy=False, buttons=MENU_BUTTONS)
                return
            opts = {k.lower().replace("-", "_"): v for k, v in re.findall(r"--([a-zA-Z_-]+)=([\\w-]+)", arg)}
            allowed = {"东玄紫微":{"school":{"default","zhongzhou"},"year":{"normal","exact"},"late":{"forward","current"},"leap":{"split","next-month","prev-month","origin"},"chart":{"heaven","earth","human"},"geng":{"GYWYT","GYWTY","GYWFT","GYWFX","GYWTX"}},"东玄八字":{"year":{"lichun"},"late":{"next_day","current"},"yun":{"1","2"}},"东玄梅花":{"method":{"auto","number","time","datetime","split","three"},"add_hour":{"true","false"}}}
            for key in opts:
                if key not in allowed.get(cmd, {}): raise ValueError(f"不支持参数 --{key}；请使用东玄帮助查看可用口径")
                if opts[key] not in allowed[cmd][key]: raise ValueError(f"参数 --{key}={opts[key]} 无效；可选：{'/'.join(sorted(allowed[cmd][key]))}")
            arg = re.sub(r"--[a-zA-Z_-]+=[\w-]+", " ", arg).strip()
            if func is calc_ziwei:
                text = func(arg, school=opts.get("school", "default"), year_divide=opts.get("year", "normal"), late_zi=opts.get("late", "forward"), leap_month=opts.get("leap", "split"), astro_type=opts.get("chart", "heaven"), geng=opts.get("geng", "GYWYT"))
            elif func is calc_bazi:
                text = func(arg, year_boundary="lichun", late_zi=opts.get("late", "next_day"), yun_sect=int(opts.get("yun", "1")))
            elif func is calc_meihua:
                text = func(arg, method=opts.get("method", "auto"), add_hour=opts.get("add_hour", "false") == "true")
            else:
                text = func(arg) if arg else func()
            chart_funcs = {calc_bazi, calc_ziwei, calc_liuyao, calc_meihua, calc_qimen, calc_liuren, calc_huangli, calc_feixing}
            if func in chart_funcs:
                svg = None
                if func is calc_ziwei:
                    try:
                        svg = ziwei_svg(text)
                    except Exception as exc:
                        logger.warning(f"[东玄工具] 紫微盘图生成失败，改发文字卡片：{exc}")
                elif func is calc_qimen:
                    try:
                        svg = qimen_svg(text)
                    except Exception as exc:
                        logger.warning(f"[东玄工具] 奇门盘图生成失败，改发文字卡片：{exc}")
                elif func is calc_xiaoliuren:
                    try:
                        svg = xiaoliuren_svg(text)
                    except Exception as exc:
                        logger.warning(f"[东玄工具] 小六壬图生成失败，改发文字卡片：{exc}")
                elif func is calc_liuren:
                    try:
                        svg = liuren_svg(text)
                    except Exception as exc:
                        logger.warning(f"[东玄工具] 大六壬图生成失败，改发文字卡片：{exc}")
                await self._send_chart(event, text, title=cmd, privacy=privacy, svg=svg)
            else:
                await self._send(event, text, privacy=privacy)
        except Exception as exc:
            logger.error(f"[东玄工具] {cmd} 计算失败：{exc}")
            await self._send(event, f"参数或计算错误：{exc}\n{usage}", privacy=False, buttons=MENU_BUTTONS)

    @filter.command("东玄帮助")
    async def cmd_help(self, event: AstrMessageEvent):
        event.stop_event()
        await self._send(event, HELP_TEXT, buttons=MENU_BUTTONS)

    @filter.button_action()
    async def on_button(self, event: AstrMessageEvent):
        interaction = event.get_button_interaction()
        if interaction is None or not is_own_button(interaction.action_id, CALLBACK_PREFIX):
            return
        event.stop_event()
        command = str((interaction.data or {}).get("c", "")).strip()
        if command:
            # 直接复用已注册的标准命令 handler，让参数解析和错误提示一致。
            commands = {"东玄": self.cmd_dispatch, "东玄帮助": self.cmd_help}
            parts = command.split(maxsplit=1)
            handler = commands.get(parts[0])
            if handler:
                await handler(event, parts[1] if len(parts) > 1 else "")

    @filter.command("东玄")
    async def cmd_dispatch(self, event: AstrMessageEvent, text: str = ""):
        event.stop_event()
        arg = self._extract_arg(event, text)
        if not arg:
            await self._send(event, HELP_TEXT, buttons=MENU_BUTTONS)
            return
        parts = arg.split(maxsplit=1)
        sub = parts[0]
        rest = parts[1].strip() if len(parts) > 1 else ""
        mapping = {
            "八字": (calc_bazi, "用法：东玄八字 1999年2月18日 下午1点 男\n不写时间按中午12点，不写性别按男命；年界按立春"),
            "紫微": (calc_ziwei, "用法：东玄紫微 1999年2月18日 下午1点 女\n不写时间按中午12点，不写性别按男命"),
            "六爻": (calc_liuyao, "用法：东玄六爻\n直接发就行，不用填日期"),
            "梅花": (calc_meihua, "用法：东玄梅花 12 25\n也可以：东玄梅花 今天 10点 或 东玄梅花 12 25 34"),
            "奇门": (calc_qimen, "用法：东玄奇门 今天 10点\n例：东玄奇门 2026年12月23日 10点"),
            "大六壬": (calc_liuren, "用法：东玄大六壬 今天 10点\n例：东玄大六壬 2026年12月23日 10点"),
            "六壬": (calc_liuren, "用法：东玄大六壬 今天 10点\n例：东玄大六壬 2026年12月23日 10点"),
            "小六壬": (calc_xiaoliuren, "用法：东玄小六壬 1 2 3\n三个数字用空格分开"),
            "黄历": (calc_huangli, "用法：东玄黄历 今天\n例：东玄黄历 2026年12月23日"),
            "飞星": (calc_feixing, "用法：东玄飞星 今天\n例：东玄飞星 2026年12月23日"),
        }
        item = mapping.get(sub)
        if not item:
            await self._send(event, f"未知子命令：{sub}\n\n{HELP_TEXT}")
            return
        func, usage = item
        await self._run(event, f"东玄{sub}", rest, func, usage, privacy=sub in ("八字", "紫微", "奇门", "六壬", "大六壬"))

    @filter.command("东玄八字")
    async def cmd_bazi(self, event: AstrMessageEvent, text: str = ""):
        event.stop_event()
        await self._run(event, "东玄八字", text, calc_bazi, "用法：东玄八字 1999年2月18日 下午1点 男\n不写时间按中午12点，不写性别按男命；年界按立春", privacy=True)

    @filter.command("东玄紫微")
    async def cmd_ziwei(self, event: AstrMessageEvent, text: str = ""):
        event.stop_event()
        await self._run(event, "东玄紫微", text, calc_ziwei, "用法：东玄紫微 1999年2月18日 下午1点 女\n不写时间按中午12点，不写性别按男命", privacy=True)

    @filter.command("东玄紫薇")
    async def cmd_ziwei_alias(self, event: AstrMessageEvent, text: str = ""):
        """兼容把“紫微”写成“紫薇”的输入。"""
        event.stop_event()
        await self._run(event, "东玄紫微", text, calc_ziwei, "用法：东玄紫微 1999年2月18日 下午1点 女\n不写时间按中午12点，不写性别按男命", privacy=True)

    @filter.command("东玄六爻")
    async def cmd_liuyao(self, event: AstrMessageEvent, text: str = ""):
        event.stop_event()
        await self._run(event, "东玄六爻", text, calc_liuyao, "用法：东玄六爻\n直接发就行，不用填日期", privacy=False)

    @filter.command("东玄梅花")
    async def cmd_meihua(self, event: AstrMessageEvent, text: str = ""):
        event.stop_event()
        await self._run(event, "东玄梅花", text, calc_meihua, "用法：东玄梅花 12 25\n也可以：东玄梅花 今天 10点 或 东玄梅花 12 25 34", privacy=False)

    @filter.command("东玄奇门")
    async def cmd_qimen(self, event: AstrMessageEvent, text: str = ""):
        event.stop_event()
        await self._run(event, "东玄奇门", text, calc_qimen, "用法：东玄奇门 今天 10点\n例：东玄奇门 2026年12月23日 10点", privacy=True)

    @filter.command("东玄六壬")
    async def cmd_liuren(self, event: AstrMessageEvent, text: str = ""):
        event.stop_event()
        await self._run(event, "东玄六壬", text, calc_liuren, "用法：东玄大六壬 今天 10点\n例：东玄大六壬 2026年12月23日 10点", privacy=True)

    @filter.command("东玄大六壬")
    async def cmd_daliuren(self, event: AstrMessageEvent, text: str = ""):
        event.stop_event()
        await self._run(event, "东玄大六壬", text, calc_liuren, "用法：东玄大六壬 今天 10点\n例：东玄大六壬 2026年12月23日 10点", privacy=True)

    @filter.command("东玄小六壬")
    async def cmd_xiaoliuren(self, event: AstrMessageEvent, text: str = ""):
        event.stop_event()
        await self._run(event, "东玄小六壬", text, calc_xiaoliuren, "用法：东玄小六壬 1 2 3\n三个数字用空格分开", privacy=False)

    @filter.command("东玄黄历")
    async def cmd_huangli(self, event: AstrMessageEvent, text: str = ""):
        event.stop_event()
        await self._run(event, "东玄黄历", text, calc_huangli, "用法：东玄黄历 今天\n例：东玄黄历 2026年12月23日", privacy=False)

    @filter.command("东玄飞星")
    async def cmd_feixing(self, event: AstrMessageEvent, text: str = ""):
        event.stop_event()
        await self._run(event, "东玄飞星", text, calc_feixing, "用法：东玄飞星 今天\n例：东玄飞星 2026年12月23日", privacy=False)

    async def terminate(self):
        logger.info("[东玄工具] 插件已停止")
