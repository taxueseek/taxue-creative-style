#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""taxue-creative-style 极速引擎：单步简报(brief) + 统一机械检查(prompt/all)（零第三方依赖）。
用法：taxue_check.py brief <主题> [--variant ID] [--category 类] [--cover]
     taxue_check.py prompt <文件|-> [--image 图] [--continuity] [--print]
     taxue_check.py all [--no-cache] | <consistency|router|design|lint|conflict|readback|continuity>
"""
from __future__ import annotations
from functools import cache, cached_property
import contextlib, io, json, os, re, sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT, EVALS_DIR, CACHE_PATH = SCRIPTS_DIR.parent, SCRIPTS_DIR.parent / "evals", SCRIPTS_DIR / "__pycache__" / "taxue_check.cache.json"
INTERNAL_TERMS = ("踏雪审美", "踏雪DNA", "踏雪 DNA", "踏雪留白", "踏雪 留白", "踏雪纸感", "踏雪 纸感", "踏雪化", "踏雪参考色板")
ASPECT_RATIOS = ("1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "2:1", "1:2", "20:9", "21:9", "5:2", "1:3", "3:1")
AXES, STATUS_ICONS = ("PRE", "TRA", "RES", "CON", "LED", "REN", "DET"), ("✅", "⚠️", "🔶")
CATEGORY_NAMES = ("符号文字", "节气物候", "生肖民俗", "神话戏文", "城市地标", "器物工艺", "日常治愈", "人物形象", "旧照改造")

_alt = lambda xs: re.compile("|".join(re.escape(x) for x in xs))  # noqa: E731
_load_json = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731
read_input_text = lambda arg: sys.stdin.read() if arg == "-" else Path(arg).read_text(encoding="utf-8")  # noqa: E731
_table_rows = lambda sec: [c for ln in sec.splitlines() if ln.startswith("|") and (c := [x.strip() for x in ln.strip("|").split("|")]) and not set(c[0]) <= set("-: ")]  # noqa: E731
def _strip_status(tok: str) -> tuple[str, str]:
    t = tok.strip()
    return next(((t[:-len(s)].strip(), s) for s in STATUS_ICONS if t.endswith(s)), (t, ""))

def _scan_mds(directory: str, recursive: bool) -> list[str]:
    out, stack = [], [directory]
    while stack:
        with os.scandir(stack.pop()) as it:
            for e in it:
                if e.is_dir(follow_symlinks=False):
                    if recursive: stack.append(e.path)
                elif e.name.endswith(".md"): out.append(e.path)
    return sorted(out)

# ==================== 1. 懒编译正则分组 ====================
@cache
def _rx_prompt():
    cf = {w: f for f, ws in (("黑", "黑 墨黑 黑白 墨"), ("白", "白 米白 钛白 灰白 米色"), ("灰", "灰"), ("红", "红 赤 朱砂 朱砂赤 朱砂红 朱红 洋红 胭脂 朱磦 赭石 桃色 樱粉 藕粉 绛红"), ("绿", "绿 青翠 藤蔓绿"), ("蓝", "蓝 湖蓝"), ("青", "青 石青"), ("黄", "黄"), ("橙", "橙"), ("紫", "紫"), ("金", "金"), ("银", "银")) for w in ws.split()}
    c_ex, p_no = "灰阶 飞白 墨色 水墨 赤足 留白 青烟 红利 金石 银杏 红尘 黄昏 紫禁城 旁白".split(), "左上角 右上角 左下角 右下角 角落 四角 圆角 一角 边角 视角 角色 角度 刀马旦".split()
    return {
        "meta": re.compile(r"(?m)^\s*(?:建议比例|建议画幅|比例|画幅|模式|母版|槽位|风格族|锁|换|条数)[^\n]*$"), "ratio": re.compile(r"(?<!\d)(?:" + "|".join(re.escape(r) for r in ASPECT_RATIOS) + r")(?!\d)"),
        "jargon": _alt(INTERNAL_TERMS), "label": _alt(("用户输入内容", "用户输入", "输入内容")), "filler": _alt(("8K", "8k", "masterpiece", "Masterpiece", "杰作", "超写实", "高质量", "最好质量", "best quality")),
        "quotes": tuple(re.compile(re.escape(a) + r"([^" + re.escape(b) + r"]{1,12})" + re.escape(b)) for a, b in (("「", "」"), ("『", "』"), ("“", "”"), ("‘", "’"), ('"', '"'), ("'", "'"))),
        "text_decl": re.compile(r"(?:题字|标题|指定文字|主标题)\s*(?:写|为|是|只有|：|:)\s*(?!什|为|何|怎)([^\s，。；、]{1,12})"),
        "theme_line": re.compile(r"(?m)^主题[：:]\s*(\S.{0,30})$"), "theme_q": re.compile(r"主题词\s*[「『“\"]([^」』”\"]{1,12})[」』”\"]"), "theme_d": re.compile(r"主题词\s*(?:为|写|是|：|:)\s*(?!什|为|何|怎)([^\s，。；、]{1,12})"),
        "bad_punct": set("、；：！？“”‘’「」『』（）【】《》〈〉—…·％#@&*+=<>/\\|~`^$"), "year": re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)"), "non_text_hints": "主题 画面 背景 构图 风格 媒介 比例 留白 色彩 光影 质感 元素 主体 变体 家族 模板 槽位".split(), "non_text_sep": re.compile(r"[/、，。；]"),
        "neg": re.compile("不要|避免|拒绝|禁止|不添加|不加|勿|无任何|无|不含|严禁|不出现|没有|禁"), "inline_neg": re.compile(r"(?:而非|而不是|并非)[^\s，。；、：）]{1,10}"),
        "transform": re.compile(r"(?:把|将).{0,12}照片.{0,8}(?:转|重绘|演绎)|照片(?:转|重绘|复活)"), "bracket": re.compile(r"\[[^\]]*\]"), "color_fam": cf, "color_strip": _alt(c_ex + p_no), "pos_noise": _alt(p_no), "color_name": _alt(sorted(cf, key=len, reverse=True)),
        "proper": _alt("宫崎骏 新海诚 细田守 久石让 穆夏 莫奈 梵高 达利 埃舍尔 克里姆特 吴冠中 齐白石 张大千 韦斯安德森 韦斯·安德森 王家卫 诺兰 是枝裕和 吉卜力".split()),
        "text_pos": _alt(("logo", "签名", "吊牌", "文字", "标题", "题字")), "text_skip": re.compile(r"(?:代替|替代|无需|不靠|不依赖)[^\s，。；]{0,4}文字"),
        "text_neg_bare": re.compile(r"不出现任何文字|无任何文字|不要文字|无文字"), "text_neg_exc": re.compile(r"除[^。；]*?外不出现任何(?:其他)?文字|除指定[^。；]*?外"),
        "counts": (re.compile(r"(?:≤|<=|不多于|不超过|最多)\s*(\d{1,2})\s*(?:件|个|种|条|张|幅|只|处)"), re.compile(r"(?:一共|共计|总共)\s*(\d{1,2})\s*(?:件|个|种|条|张|幅|只|处)"), re.compile(r"(\d{1,2})\s*(?:件|个|种|条|张|幅|只|处)\s*(?:以内|之内)")),
        "quoted": re.compile(r"[「『]([^「」『』]{1,20})[」』]"), "hex": re.compile(r"#[0-9A-Fa-f]{6}\b"), "exc_mark": re.compile(r"(?:例外|geometric-monument|基座同色系)"),
    }
@cache
def _rx_cont():
    return {
        "pre": _alt("直立 装着 关着 空的 满的 半壶 半杯 原本 本来 起始 尚未 还没 平放 合着 闭着 贴在 铺在 摆在 挂在 坐在 站在 躺在 停在 压着 盖着 扣着 张着 朝上 朝下 空着 翘起 压平 四角 两角 握着 捏着 搭在 扣住".split()),
        "tra": _alt("倾斜 落入 升起 推开 拉开 移动 抬起 落下 倒入 流出 走向 转身 伸手 握住 松开 打开 合上 撞击 碎裂 扩散 蔓延 飘落 掠过 穿过 越过 贴近 离开 抵达 靠近 远离 鼓起 贴回 抖动 轻颤 递出 收回 插进 撑开 压住 上升 下降 旋转 滑动 滚动 滴落 飞溅 涌出 渗出 融化 散开 聚拢 堆叠 塌下 裂开 折断 卷起 翻起 晃动 摆动 摇曳 飘动 流动 推进 拉远 跟随 环绕 透出 照入 吹过 进来".split()),
        "res": _alt("静止 落定 停住 稳定 回正 断开 消失 平息 归于 保持 停在 留在 结束 定格 恢复 沉下 落满 铺满 满了 空了 合上 关上 松开 落地 停稳 不再 平静 停下 贴平 收拢 归位 静止下来 风停后 结束时 重新贴平 还在轻颤 已有 涟漪 半杯 一半 正在 一道缝 半开 虚掩 开着".split()),
        "con": _alt("接触 碰到 触到 贴上 抵住 握住 握牢 抓住 松开 松手 释放 落入 落在 压住 托住 支撑 承托 贴合 撞击 撞上 插入 送入 取出 抽出 搭在 扣住 捏着 撑开 插进 递出 收回 杯柄 把手 封口 杯口 杯壁 液面 支撑面 桌面 门把 门缝 纸面 信纸".split()),
        "vague": _alt("然后 接着 差不多 大约 一些 似乎 仿佛 好像 稍微 略微 有点 比较 优雅地 慢慢地 缓缓地 渐渐地 轻轻地".split()),
        "inter": _alt("握住 握牢 递出 松开 松手 放下 拿起 插入 取出 撞击 推开 拉开 搭在 扣住 捏着 压住 撑开 插进 托住 承托 递交 递给 放进 打开 合上 关上".split()),
        "led": re.compile(r"到[^，。；]{1,6}时|已经|仍是|依然|还在|不变|同一|全程|结束时|握牢后|风停后|回正后|此刻|已有|之后|后，"),
        "anchor": re.compile(r"半壶|半杯|七分满|三分满|一半|到[^，。；]{1,6}时|第[一二三四五六七八九十\d]+秒|前半程|后半程|一次|两下|三块|两层|四角|两角|一道缝|一扇|一只|一张|一只手|四十五度|三步"), "sent": re.compile(r"[。！？；\n]+"),
    }
@cache
def _rx_print():
    return {"hex": _rx_prompt()["hex"], "ds_hex": re.compile(r"^#[0-9A-F]{6}$"), "json_id": re.compile(r"\b(?:palette_[a-z0-9_]+|substrate_[a-z0-9_]+|composition_[a-z0-9_]+|focal_[a-z0-9_]+|type_[a-z0-9_]+|process_[a-z0-9_]+|controlled_two_ink|pure_one_ink|contemporary_print)\b"), "vintage": re.compile(r"(yellowed\s+paper|sepia|distressed\s+border|旧报发黄|旧报微黄|纸面发黄|自动发黄|做旧斑驳)", re.I), "neg_pre": re.compile(r"(?:禁止|避免|不要|不得|无|非|不出现|不带|切忌|勿)[^。；\n]{0,18}$"), "en_slogan": re.compile(r"\b(Still\s+Open|field\s+note(?:\s+\d+)?|English\s+display)\b", re.I), "ratio": re.compile(r"(?<!\d)(\d{1,2})\s*[:：]\s*(\d{1,2})(?!\d)")}
@cache
def _rx_repo():
    ab = "taxue-poster-studio taxue-artist taxue-image-reverse taxue-zhongyizhong taxue-minguo-comic taxue-ip-illustration taxue-vanxiang".split()
    return {
        "sec_split": re.compile(r"(?m)^(?=## )"), "sec_var": re.compile(r"^## (?:F\d+-)?([A-Z0-9-]+) — "), "sec_full": re.compile(r"^## (F\d+-[A-Z0-9-]+) — "),
        "fam": re.compile(r"F\d+(?:-[A-Z0-9]+)?"), "absorbed": re.compile(r"\b(?:" + "|".join(re.escape(s) for s in ab) + r")\b"), "hist_mention": re.compile(r"原\s*`?taxue-|合并原|替代原|吸收自|原名"),
        "art_para": re.compile(r"^## 范式[一二三四五六七八九十]+[：:]", re.M), "art_craft": re.compile(r"^\*\*工艺要点\*\*", re.M), "art_quant": re.compile(r"^\*\*量化\*\*", re.M), "art_prompt": re.compile(r"```\n(?:创作)?(一幅|一件|一帧|一张|一份|一座|一尊|一本|一个|一种)[^\n]*"),
        "def_fam": re.compile(r"默认家族[：:]|用(?:偏好档案|记忆里)的默认家族|偏好默认（当前"), "code_blk": re.compile(r"```(.*?)```", re.S), "code_fence": re.compile(r"```\n(.*?)```", re.S), "ph": re.compile(r"\[([^\]]+)\]|\{([^}]+)\}"),
        "ledger_row": re.compile(r"^\| (?:[A-Z0-9][A-Z0-9-]*) \| (?:✅|默认|🔶|⚠️)", re.M), "ledger_split": re.compile(r"(?m)^(?=### )"), "ledger_hdr": re.compile(r"^### (F\d+ [^\n（]+)（(\d+)）"), "ledger_use": re.compile(r"^> 用途：(\d+) 个变体", re.M),
        "skill_hdr": re.compile(r"^## 1\. 风格库（(\d+) 家族，(\d+) 个变体）", re.M), "sum_num": re.compile(r"家族 (\d+) 变体|(\d+) 变体口径|^(?!.*名单).*?(\d+) 变体验证台账", re.M), "history": re.compile(r"^\| 20\d\d-|^## 使用历史", re.M), "user_input": re.compile(r"^用户输入内容", re.M),
        "prompt_tail": re.compile(r"^(?:主题|照片|主体|参考图)：", re.M), "iso": re.compile(r"(?:色温|ISO)\s*3200"), "le5": re.compile(r"≤5\s*[色种]"), "anchor5": re.compile(r"锚点参考：[^。]*≤5 色"), "gated_line": re.compile(r"(?m)^.*(?:禁止|点名才用|不适用).*$"),
        "load_proto": re.compile(r"\*\*加载协议[^\n]*\*\*：\s*\n\n((?:\|.*\n)+)"), "theme_map": re.compile(r"^\*\*主题默认映射\*\*", re.M), "arrow_f": re.compile(r"→ F\d"),
    }

# ==================== 2. 仓库缓存与 stat 指纹 ====================
class RepoCache:
    def __init__(self, root: Path = ROOT):
        self.root, self.root_s, self._texts, self._families = root, str(root), {}, {}
    def read(self, p: str) -> str:
        full = p if os.path.isabs(p) else os.path.join(self.root_s, p)
        if (text := self._texts.get(full)) is None:
            with open(full, encoding="utf-8") as f: text = self._texts[full] = f.read()
        return text
    skill = cached_property(lambda self: self.read("SKILL.md"))
    ref_mds = cached_property(lambda self: _scan_mds(os.path.join(self.root_s, "references"), True))
    ref_top_mds = cached_property(lambda self: _scan_mds(os.path.join(self.root_s, "references"), False))
    family_files = cached_property(lambda self: {m.group(1): p for p in _scan_mds(os.path.join(self.root_s, "references", "style-library"), False) if (m := re.match(r"(F\d+)-", os.path.basename(p)))})
    @cached_property
    def speed(self) -> dict[str, list[tuple[str, str]]]:
        m = re.search(r"\| 家族 \| 适用主题 \| 变体 \| 默认比例 \| 文件 \|(.*?)\*\*编号纪律\*\*", self.skill, re.S)
        if m is None: raise SystemExit("FAIL: SKILL.md 速查表锚点失配")
        return {r[0].split()[0]: [_strip_status(t) for t in r[2].split("、")] for r in _table_rows(m.group(1)) if len(r) >= 5 and r[0].startswith("F")}
    gated_variants = lambda self: {(v if v.startswith("F") else f"{f}-{v}") for f, vs in self.speed.items() for v, s in vs if s in ("⚠️", "🔶")}
    def family(self, fam: str) -> tuple[list[tuple[str, str]], dict[str, str], str]:
        if fam not in self._families:
            rx, text = _rx_repo(), self.read(self.family_files[fam])
            if (pos := text.find("**变体索引**")) < 0: raise SystemExit(f"FAIL: {os.path.basename(self.family_files[fam])} 缺「**变体索引**」")
            end = text.find("\n## ", pos)
            idx = [(t, st or next((s for s in STATUS_ICONS if s in r[-1]), "")) for r in _table_rows(text[pos:end] if end > 0 else text[pos:]) if len(r) >= 3 and r[0] != "变体" for t, st in (_strip_status(r[0]),)]
            secs = {m.group(1): ch for ch in rx["sec_split"].split(text[end:] if end > 0 else text) if ch.startswith("## ") for k in ("sec_var", "sec_full") if (m := rx[k].match(ch))}
            self._families[fam] = (idx, secs, text)
        return self._families[fam]

def _repo_fingerprint(root: Path = ROOT) -> str:
    items, rlen = [], len(str(root)) + 1
    for p in (root / "SKILL.md", root / "scripts/taxue_check.py", root / "scripts/readback_check.py", root / "scripts/conflict-cases.json", root / "memory/user-preferences.md", root / "memory/history.md", root.parent / "taxue-prompt-compiler/SKILL.md"):
        items.append(f"{p.name}:{st.st_mtime_ns}:{st.st_size}" if (st := os.stat(p) if p.exists() else None) else f"{p.name}:-")
    stack = [str(root / "references"), str(root / "evals")]
    while stack:
        with os.scandir(stack.pop()) as it:
            for e in it:
                if e.is_dir(follow_symlinks=False):
                    if e.name not in ("gallery", "__pycache__"): stack.append(e.path)
                elif e.name.endswith((".md", ".json")):
                    st = e.stat(follow_symlinks=False); items.append(f"{e.path[rlen:]}:{st.st_mtime_ns}:{st.st_size}")
    return "|".join(sorted(items))
def _cached_run(key: str, no_cache: bool, fn) -> int:
    fp = _repo_fingerprint() if not no_cache else None
    if fp and CACHE_PATH.is_file():
        try:
            if (db := _load_json(CACHE_PATH)).get("fp") == fp and (hit := db.get(key)): sys.stdout.write(hit); return 0
        except (OSError, ValueError): pass
    rc, out = fn(); out and sys.stdout.write(out)
    if rc == 0 and fp:
        try:
            db = _load_json(CACHE_PATH) if CACHE_PATH.is_file() else {}
            db = {"fp": fp} if db.get("fp") != fp else db; db[key] = out
            CACHE_PATH.parent.mkdir(exist_ok=True); CACHE_PATH.write_text(json.dumps(db, ensure_ascii=False), encoding="utf-8")
        except OSError: pass
    return rc

# ==================== 3. 提示词五项机械检查 ====================
body_of = lambda text: _rx_prompt()["meta"].sub("", str(text))  # noqa: E731
split_negation = lambda text: ((text[:m.start()], text[m.start():]) if (m := _rx_prompt()["neg"].search(text)) else (text, ""))  # noqa: E731

def lint(text: str) -> list[dict[str, str]]:
    rx, hits, body = _rx_prompt(), [], body_of(text)
    for k, rule, fmt in (("label", "LABEL", "出现标签「{}」"), ("jargon", "JARGON", "正文出现内部术语「{}」"), ("filler", "FILLER", "正文出现低信号填充词「{}」")):
        if m := rx[k].search(text if k != "filler" else body): hits.append({"rule": rule, "detail": fmt.format(m.group(0))})
    if len(ratios := sorted(set(rx["ratio"].findall(body)))) >= 2: hits.append({"rule": "RATIO", "detail": f"正文出现多个画幅比例 {'×'.join(ratios)}"})
    for cand in [s for q in rx["quotes"] for s in q.findall(body)] + rx["text_decl"].findall(body):
        s = cand.strip()
        if not s or len(s) > 12 or any(h in s for h in rx["non_text_hints"]) or rx["non_text_sep"].search(s): continue
        if bad := sorted({c for c in cand if c in rx["bad_punct"]}): hits.append({"rule": "PUNCT", "detail": f"画面内文字「{cand}」含禁用标点 {''.join(bad)}"}); break
        if rx["year"].search(cand): hits.append({"rule": "PUNCT", "detail": f"画面内文字「{cand}」含年份"}); break
    if tm := rx["theme_line"].search(body):
        theme = tm.group(1).strip()
        for tw in rx["theme_q"].findall(body) + rx["theme_d"].findall(body):
            if theme and tw != theme: hits.append({"rule": "TEXT", "detail": f"主题词「{tw}」与结尾输入行「{theme}」不一致"}); break
    return hits

def scan_conflicts(text: str) -> list[dict[str, str]]:
    rx, hits = _rx_prompt(), []
    pos, neg = split_negation(text); pos = rx["inline_neg"].sub("", pos)
    t, is_tf, p3, p7 = pos.lower(), bool(rx["transform"].search(text)), rx["pos_noise"].sub("", pos), pos
    for w in ("中近景全身", "半身全身", "近景全身", "特写全身", "中景全身"):
        if w in p7: hits.append({"rule": "景别互斥", "pair": w, "severity": "严重候选", "detail": "复合景别词自相矛盾"}); p7 = p7.replace(w, "")
    for src, pairs, rule, sev, det in (
        (t, (("水墨", "丙烯"), ("油画", "水彩"), ("照片", "插画"), ("写实照片", "手绘"), ("3d渲染", "手绘"), ("3d渲染", "水墨"), ("胶片", "矢量")), "媒介互斥", "严重候选", "两个物理逻辑相反的媒介并存"),
        (p3, (("马", "角"), ("马", "鹿角"), ("牛", "翅膀"), ("鱼", "腿"), ("鱼", "羽毛"), ("鸟", "鳞"), ("猫", "角"), ("人", "四条腿"), ("蛇", "腿")), "主体矛盾", "严重候选", "物种自带特征误配"),
        (text, (("粗黑描边", "细线勾勒"), ("粗黑描边", "单线勾勒"), ("哑光", "强烈高光"), ("平面", "体积光"), ("平面", "立体渲染")), "工艺互斥", "候选（交关卡定级）", "技法描述互相否定或共存"),
        (p7, (("特写", "全身"), ("特写", "远景"), ("特写", "全景"), ("近景", "全身"), ("近景", "远景"), ("半身", "全身")), "景别互斥", "严重候选", "互斥景别并列"),
    ):
        hits.extend({"rule": rule, "pair": f"{a}×{b}", "severity": sev, "detail": det} for a, b in pairs if a in src and b in src and not (rule == "媒介互斥" and is_tf and "照片" in (a, b)))
    if len(fams := {rx["color_fam"][m] for m in rx["color_name"].findall(rx["color_strip"].sub("", rx["bracket"].sub("", pos)))}) > 4:
        hits.append({"rule": "色彩超载", "detail": f"色族 {','.join(sorted(fams))} 共 {len(fams)} 个 > 4", "severity": "严重候选"})
    if rx["text_pos"].search(rx["text_skip"].sub("", pos)) and rx["text_neg_bare"].search(text) and not rx["text_neg_exc"].search(text):
        hits.append({"rule": "正负互斥", "severity": "严重候选", "detail": "正向指定文字但负向无差别禁文字"})
    if len(names := sorted(set(rx["proper"].findall(text)))) >= 2: hits.append({"rule": "专名堆砌", "pair": "×".join(names), "severity": "候选（交关卡定级）", "detail": f"{len(names)} 个专名并列"})
    if len(ratios := sorted(set(rx["ratio"].findall(text)))) >= 2: hits.append({"rule": "比例多处冲突", "pair": "×".join(ratios), "severity": "严重候选", "detail": "正文出现多个画幅比例"})
    hits.extend({"rule": "正负重叠", "pair": w, "severity": "候选（交关卡定级）", "detail": f"特征词「{w}」正负冲突候选"} for w in ("颗粒", "噪点", "暗角", "虚化", "飞白", "毛边", "纸感") if w in pos and w in neg and not any(s in neg[max(0, (i := neg.find(w)) - 6):i + len(w) + 6] for s in ("过重", "过度", "轻微", "太多", "过量")))
    return hits

def readback(text: str) -> list[tuple[str, str, str]]:
    rx, body = _rx_prompt(), body_of(text)
    ratios, hexes = sorted(set(rx["ratio"].findall(body))), rx["hex"].findall(body)
    counts, spans, jm = sorted({n for cr in rx["counts"] for n in cr.findall(body)}), rx["quoted"].findall(body), rx["jargon"].search(text)
    return [
        ("RATIO", "fail", f"正文出现多个画幅比例 {'×'.join(ratios)}") if len(ratios) >= 2 else ("RATIO", "pass", f"画幅唯一（{ratios[0]}）" if ratios else "正文无画幅数字"),
        ("COLOR", "fail", f"HEX 色值 {len(hexes)} 个超 ≤4 色：{' '.join(hexes[:6])}") if len(hexes) >= 5 and not rx["exc_mark"].search(body) else ("COLOR", "pass", f"色数预算 pass（HEX ×{len(hexes)}）"),
        ("COUNT", "manual", f"元素上限待核对（{'、'.join(counts)}）") if counts else ("COUNT", "pass", "无元素数量上限声明"),
        ("TEXT", "manual", f"指定文字待核对（{'、'.join('「' + s + '」' for s in spans)}）") if spans else ("TEXT", "pass", "无「」包裹的指定文字"),
        ("JARGON", "fail", f"正文出现内部术语「{jm.group(0)}」") if jm else ("JARGON", "pass", "无内部术语泄漏"),
    ]

def score_continuity(text: str) -> tuple[dict[str, int], dict[str, object]]:
    rx = _rx_cont(); con = set(rx["con"].findall(text))
    over = [(s, acts) for s in (x.strip() for x in rx["sent"].split(text)) if s and len(acts := set(rx["tra"].findall(s))) > 2]
    vague = rx["vague"].findall(text)
    return {"PRE": int(bool(rx["pre"].search(text))), "TRA": int(bool(rx["tra"].search(text))), "RES": int(bool(rx["res"].search(text))), "CON": int(len(con) >= 2 or not rx["inter"].search(text)), "LED": int(bool(rx["led"].search(text))), "REN": int(not over), "DET": int(not vague and bool(rx["anchor"].search(text)))}, {"CON": sorted(con), "REN_over": over, "VAGUE": vague}

def print_lint(text: str) -> list[dict[str, str]]:
    rx, hits = _rx_print(), []
    for k, rule, msg in (("hex", "PRINT_HEX_LEAK", "印刷模式正文禁写 HEX：{}"), ("json_id", "PRINT_JSON_ID_LEAK", "禁止泄漏 JSON ID：{}"), ("en_slogan", "PRINT_DEFAULT_EN_SLOGAN", "禁止默认英文标语：{}")):
        if m := rx[k].findall(text): hits.append({"rule": rule, "detail": msg.format(sorted(set(m)))})
    if vp := [vm.group(0) for vm in rx["vintage"].finditer(text) if not rx["neg_pre"].search(text[max(0, vm.start() - 24):vm.start()])]:
        hits.append({"rule": "PRINT_AUTO_VINTAGE", "detail": f"当代印刷禁止自动发黄/做旧：{sorted(set(vp))}"})
    if len(ratios := list(dict.fromkeys(f"{a}:{b}" for a, b in rx["ratio"].findall(text) if 1 <= int(a) <= 21 and 1 <= int(b) <= 21))) > 1: hits.append({"rule": "PRINT_MULTI_RATIO", "detail": f"同一 prompt 多个画幅比例：{ratios}"})
    return hits

def run_eval_suite(kind: str, ids: list[str] | None = None, verbose: bool = True) -> tuple[int, int, list[str]]:
    path = (SCRIPTS_DIR / "conflict-cases.json") if kind == "conflict" else (EVALS_DIR / f"{kind}.json")
    if not path.exists(): return 0, 0, [f"[ERROR] 用例文件缺失：{path}"]
    by_id = {c["id"]: c for c in _load_json(path)["cases"]}
    tids, passed, fails = (list(by_id) if not ids or ids == ["all"] else ids), 0, []
    for cid in tids:
        if (case := by_id.get(cid)) is None:
            msg = f"[ERROR] {cid} 不存在，可用：{list(by_id)}"; fails.append(msg); verbose and print(msg); continue
        if kind in ("prompt-lint", "conflict", "print-mode"):
            hits = {"prompt-lint": lint, "conflict": scan_conflicts, "print-mode": print_lint}[kind](case["prompt"])
            exp = case.get("expect_rules" if kind == "print-mode" else "expect", [])
            ok = ({h["rule"] for h in hits} == set(exp)) if exp else (not hits)
            line, extra = f"[{'PASS' if ok else 'FAIL'}] {cid} {case['name']}  期望:{exp} 实际:{[h['rule'] for h in hits]}", ([f"      → {h.get('severity', h['rule'])} {h['rule']} {h.get('pair', '')} {h['detail']}" for h in hits] if kind != "print-mode" else [])
        elif kind == "readback":
            res = readback(case["prompt"]); rf, rm = {r for r, s, _ in res if s == "fail"}, {r for r, s, _ in res if s == "manual"}
            ef, em = set(case.get("expect_fail", [])), set(case.get("expect_manual", []))
            ok, line, extra = (rf == ef and rm == em), f"[{'PASS' if rf == ef and rm == em else 'FAIL'}] {cid} {case['name']}  期望 fail:{sorted(ef)} manual:{sorted(em)}  实际 fail:{sorted(rf)} manual:{sorted(rm)}", ([] if rf == ef and rm == em else [f"      → {r} {s}：{d}" for r, s, d in res])
        else:
            b, t = score_continuity(case["baseline"])[0], score_continuity(case["treatment"])[0]; tb, tt = sum(b.values()), sum(t.values())
            ok = tt > tb and tt >= case.get("treatment_min", 6)
            line, extra = f"[{'PASS' if ok else 'FAIL'}] {cid} {case.get('domain', '')} {case.get('topic', '')}  baseline={tb}/7  treatment={tt}/7", ([] if ok else ["    baseline : " + " ".join(f"{a}={b[a]}" for a in AXES), "    treatment: " + " ".join(f"{a}={t[a]}" for a in AXES)])
        passed += int(ok)
        if not ok: fails.append("\n".join([line, *extra]))
        if verbose: print(line); [print(e) for e in extra]
    return passed, len(tids), fails

run_print_mode_evals = lambda verbose=False: run_eval_suite("print-mode", verbose=verbose)  # noqa: E731

# ==================== 4. 仓库校验（设计系统 / 艺术全书 / 一致性） ====================
DS_EXPECTED = {"colors.json", "compositions.json", "rhythm.json", "typography.json", "processes.json", "imperfections.json"}

def validate_design_system(root: Path = ROOT, cache: RepoCache | None = None) -> tuple[bool, str]:
    sdir, ds_hex, err = root / "references/design-system", _rx_print()["ds_hex"], lambda m: (False, f"design-system validation failed: {m}")
    def uids(xs: list, lbl: str) -> set[str]:
        ids = [x.get("id") for x in xs]
        if any(not isinstance(i, str) or not i for i in ids) or len(ids) != len(set(ids)): raise ValueError(f"{lbl} ids must be non-empty and unique")
        return set(ids)
    try:
        if (found := {e.name for e in os.scandir(sdir) if e.name.endswith(".json")}) != DS_EXPECTED: return err(f"expected {sorted(DS_EXPECTED)}, found {sorted(found)}")
        d = {n[:-5]: _load_json(sdir / n) for n in DS_EXPECTED}
        if bad := [n for n, v in d.items() if v.get("schema_version") != 1]: return err(f"{bad[0]}.json must use schema_version 1")
        col, comps, rhy, typ, prc, imp = (d[k] for k in ("colors", "compositions", "rhythm", "typography", "processes", "imperfections"))
        sub_ids, ink_ids, pal_ids, comp_ids = uids(col.get("substrates", []), "substrate"), uids(col.get("inks", []), "ink"), uids(col.get("palettes", []), "palette"), uids(comps.get("compositions", []), "composition")
        t_ids, f_ids, rz_ids, proc_ids = uids(rhy.get("tensions", []), "tension"), uids(rhy.get("focal_events", []), "focal_event"), uids(rhy.get("release_zones", []), "release_zone"), uids(prc.get("processes", []), "process")
        uids(typ.get("voices", []), "voice"); uids(typ.get("hierarchies", []), "hierarchy"); uids(imp.get("effects", []), "effect")
    except (OSError, ValueError) as e: return err(str(e))
    cd, rd, td = col.get("defaults", {}), rhy.get("defaults", {}), typ.get("defaults", {})
    if bad := next((m for ok, m in (
        (len(sub_ids) >= 4 and len(ink_ids) >= 6, "insufficient substrates/inks"), (all(ds_hex.fullmatch(s.get("hex", "")) and s.get("counts_as_ink") is False and s.get("use_for") for s in col["substrates"]), "invalid substrate"),
        (all(ds_hex.fullmatch(i.get("hex", "")) for i in col["inks"]), "ink hex must be uppercase"), (cd.get("substrate_id") in sub_ids and cd.get("palette_id") in pal_ids and cd.get("style_direction") == "contemporary_print", "invalid color defaults"),
        (all(all(i in ink_ids for i in p.get("ink_ids", [])) and len(p.get("ink_ids", [])) == (1 if p.get("mode") == "pure_one_ink" else 2) for p in col["palettes"]), "invalid palette inks"),
        (len(comp_ids) >= 8 and all(isinstance(c.get("empty_paper_percent"), list) and len(c["empty_paper_percent"]) == 2 and c["empty_paper_percent"][0] <= c["empty_paper_percent"][1] and c.get("manual_gesture_limit") == 1 for c in comps["compositions"]), "invalid compositions"),
        (rd.get("tension_id") in t_ids and rd.get("focal_event_id") in f_ids and rd.get("release_zone_id") in rz_ids and "focal_evidence_crossing" in f_ids, "invalid rhythm"),
        (td.get("invented_text_language") == "zh" and td.get("max_voices") == 3, "invalid typography defaults"), ("process_photography" in proc_ids and prc.get("defaults", {}).get("contemporary_not_vintage") is True, "invalid processes"),
        ("yellowed paper" in imp.get("defaults", {}).get("never_without_request", []), "yellowed paper must stay in never_without_request"),
    ) if not ok), None): return err(bad)
    read = cache.read if cache else lambda rel: (root / rel).read_text(encoding="utf-8")
    if miss_f := next((rel for rel in ("references/design-system/print-contract.md", "references/print-mode.md", "evals/evals.json") if not (root / rel).is_file()), None): return err(f"missing {miss_f}")
    ct, sot, cases = read("references/design-system/print-contract.md"), read("references/print-mode.md"), _load_json(root / "evals/evals.json").get("evals", [])
    if "references/print-mode.md" not in ct or "taxue-poster-studio" in ct: return err("print-contract.md must point to built-in references/print-mode.md without taxue-poster-studio")
    if miss := [r for r in ("## 一、密度", "## 二、主体锁", "## 四、工艺与墨色", "## 五、画幅", "## 八、机械门禁与出门门槛", "taxue_check.py prompt") if r not in sot]: return err(f"references/print-mode.md missing: {miss[0]}")
    if len(cases) < 8 or any(not c.get("expected_recipe") or not c.get("must_not") for c in cases): return err("evals/evals.json needs >=8 valid cases")
    return True, f"OK: design-system {len(sub_ids)} substrates / {len(ink_ids)} inks / {len(pal_ids)} palettes / {len(comp_ids)} compositions / {len(cases)} evals; built-in print SoT: references/print-mode.md"

def validate_artist_library(root: Path = ROOT, cache: RepoCache | None = None) -> tuple[bool, str]:
    rx, mode_p, lib_d = _rx_repo(), root / "references/artist-mode.md", root / "references/artist-library"
    if not mode_p.is_file() or not lib_d.is_dir(): return False, "artist-library 校验失败：缺少目录或入口"
    read = cache.read if cache else lambda p: Path(p).read_text(encoding="utf-8")
    indexed, actual = set(re.findall(r"references/artist-library/([\w-]+\.md)", read(str(mode_p)))), {e.name for e in os.scandir(lib_d) if e.name.endswith(".md")}
    if indexed != actual: return False, f"artist-mode 索引与目录不一致：缺 {sorted(indexed - actual)} / 多 {sorted(actual - indexed)}"
    errs, pcount = [], 0
    for name in sorted(actual):
        t = read(str(lib_d / name)); blocks = [b for b in rx["sec_split"].split(t) if rx["art_para"].match(b)]
        if blocks and "**范式速查**" not in t: errs.append(f"{name}: 缺「**范式速查**」段")
        for blk in blocks:
            pcount += 1; title = blk.splitlines()[0].strip()
            if not rx["art_craft"].search(blk): errs.append(f"{name} {title}: 缺工艺要点")
            if not rx["art_quant"].search(blk): errs.append(f"{name} {title}: 缺量化行")
            if not (m := rx["art_prompt"].search(blk)): errs.append(f"{name} {title}: 缺元提示词代码块")
            elif (pr := blk[m.start() + 3:blk.find("```", m.start() + 3)]).count("[") != pr.count("]") or pr.count("[") == 0: errs.append(f"{name} {title}: 占位符不成对")
        if blocks and "可直接用" not in t: errs.append(f"{name}: 缺「可直接用」定制示例")
    axes_rows = [r for r in _table_rows(read(str(root / "references/variant-matrix.md"))) if len(r) >= 2 and r[0] in ("视角轴", "极限视角轴")]
    if len(axes_rows) == 2 and (dup := {x.strip() for x in re.split(r"[/、]", axes_rows[0][1])} & {x.strip() for x in re.split(r"[/、]", axes_rows[1][1])}): errs.append(f"variant-matrix 视角轴重复：{sorted(dup)}")
    return (False, "artist-library 校验失败：\n  " + "\n  ".join(errs[:15])) if errs else (True, f"OK: artist-library {len(actual)} 门类 / {pcount} 范式三件套同步，variant-matrix 七轴 MECE 通过")

CANARIES = {
    "SKILL.md": (("交付完整性 7 项", "矛盾扫描结果 /", "brand-manual-visual.md", "state-continuity.md", "references/print-mode.md", "references/artist-mode.md"), ("taxue-poster-studio",)),
    "references/create-pipeline.md": (("禁止向这类模板注入留白百分比", "唯一例外 = geometric-monument-poster.md"), ("留白强制：凡非写实家族",)),
    "references/prompt-craft.md": (("一次出图预飞", "7a. 通用写法纪律", "readback_check.py", "prompt-lint.py"), ("规格留在自检、不进 prompt", "出图对比后再加下一个")),
    "references/scenario-pack.md": (("只推荐已验证 / 默认变体与已固化参考模板", "不要求本体系复验"), ()),
    "references/memory-protocol.md": (("archive/YYYY-MM.md",), ("每次交付前查一次档案", "三处不一致")),
    "references/imagegen-routing.md": (("2048x816", "一次出图纪律"), ("禁止只交提示词",)),
    "references/optimize-pipeline.md": (("✅ 矛盾扫描结果", "readback_check.py", "助手自查 blocker 清单"), ()),
    "references/readback-check.md": (("readback_check.py", "三态"), ()), "references/design-system/print-contract.md": (("references/print-mode.md",), ("taxue-poster-studio",)),
    "references/print-mode.md": (("taxue_check.py prompt",), ()), "references/artist-mode.md": (("references/artist-library/", "taxue_check.py prompt"), ()),
    "references/verification-ledger.md": (("## 三态分离", "## 样本级状态", "## 依赖与工具清单", "参考模板台账", "brand-manual-visual.md", "黑底错版复古文化海报"), ("非 61 家族变体", "核对三处计数")),
    "references/image-reverse.md": (("14 家族 78 变体",), ("9 家族体系",)), "references/client-jargon.md": (("五彩斑斓的黑",), ("留白 ≥40%（非写实）",)),
    "references/minguo-comic.md": (("鲁迅式书籍装帧",), ()), "references/ip-illustration.md": (("F11-PY",), ()),
    "references/variant-matrix.md": (("换轴不换核",), ("量化留在自检，不进 prompt",)),
}
TR_REQUIRED = ("人生隐喻", "F14-SM", "F14-ZZ", "F12-BX", "F13-PL", "visual-deception", "pressed-relief", "F2-JS", "F4-K", "print-mode.md", "artist-mode.md")

def check_consistency(cache: RepoCache | None = None) -> tuple[bool, str, list[str]]:
    c, rx, prx = cache or RepoCache(), _rx_repo(), _rx_prompt()
    errors, speed = [], c.speed; total = sum(len(v) for v in speed.values())
    if set(speed) != set(c.family_files): errors.append(f"SKILL 速查表家族 {sorted(speed)} != style-library 文件 {sorted(c.family_files)}")
    for fam, exp in speed.items():
        if fam not in c.family_files: continue
        actual, secs, ft = c.family(fam); fname = os.path.basename(c.family_files[fam])
        errors.extend(msg for bad, msg in (([v for v, _ in exp] != [v for v, _ in actual], f"{fam} 变体清单漂移"), (dict(exp) != dict(actual), f"{fam} 状态图标漂移"), (bool(rx["iso"].search(ft)), f"{fname} 含色温/ISO 3200"), (bool(rx["le5"].search(ft)), f"{fname} 量化 ≤5 色"), ("除画面外" in ft, f"{fname} 含「除画面外」")) if bad)
        for v, st in actual:
            if (sec := secs.get(v)) is None: errors.append(f"{fam}-{v}: 无「## 标题段」"); continue
            if st in STATUS_ICONS and st not in sec: errors.append(f"{fam}-{v} 正文缺状态图标 {st}")
            if "**量化**" not in sec: errors.append(f"{fam}-{v}: 缺「量化」行")
            elif st not in ("", "默认", *STATUS_ICONS): errors.append(f"{fam}-{v}: 状态非法（{st}）")
            prs = [m.group(1) for m in rx["code_fence"].finditer(sec)] if "```\n" in sec else []
            for pr in prs:
                if pr.count("[") + pr.count("{") != pr.count("]") + pr.count("}"): errors.append(f"{fam}-{v}: 占位符不成对")
                if ("[" in pr or "{" in pr) and not rx["prompt_tail"].search(pr) and "槽位" not in sec and (orph := [p for a, b in rx["ph"].findall(pr) if not any(k in (p := a or b) for k in ("填入", "请在此", "：", "/", "选一"))]):
                    errors.append(f"{fam}-{v}: 占位符 {orph} 无承接")
            if "槽位" in sec and "[" not in (j := "".join(prs)) and "{" not in j and not any(k in next((ln for ln in sec.splitlines() if "槽位" in ln), "") for k in ("替换", "可换", "必填", "唯一", "可替换", "选一", "推演", "填")):
                errors.append(f"{fam}-{v}: 声明了「槽位」但无占位符或替换说明")

    ledger, um, sm, tpl_p = c.read("references/verification-ledger.md"), None, None, c.root / "references/user-preferences.template.md"
    um, sm = rx["ledger_use"].search(ledger), rx["skill_hdr"].search(c.skill)
    fh = {m.group(1).split()[0]: (m.group(1), int(m.group(2)), len(rx["ledger_row"].findall(ch))) for ch in rx["ledger_split"].split(ledger) if (m := rx["ledger_hdr"].match(ch))}
    errors.extend(msg for bad, msg in (
        (len(rx["ledger_row"].findall(ledger)) != total, f"台账行数 != {total}"), (not um or int(um.group(1)) != total, f"台账用途计数失配（实际 {total}）"),
        (not sm or int(sm.group(1)) != len(speed) or int(sm.group(2)) != total, "SKILL §1 标题计数失配"),
        ((c.root / "memory/history.md").exists(), "memory/history.md 复活"), (not tpl_p.exists(), "缺 user-preferences.template.md"),
        (not (c.root / "scripts/readback_check.py").exists(), "缺 scripts/readback_check.py"),
        (bool(rx["anchor5"].search(c.read("references/prompt-craft.md"))), "prompt-craft 量化锚点仍是 ≤5 色"),
        (bool(rx["theme_map"].search(c.skill)) or len(rx["arrow_f"].findall(c.skill)) >= 5, "SKILL 又抄了一份主题映射"),
    ) if bad)
    errors.extend(f"台账 {fam} 计数失配" for fam, vs in speed.items() if fam not in fh or fh[fam][1] != fh[fam][2] or fh[fam][1] != len(vs))
    for name, text in (("SKILL 正文", c.skill), ("taxonomy.md", c.read("references/taxonomy.md"))):
        errors.extend(f"{name} 称 {n} 变体 != {total}" for tup in rx["sum_num"].findall(text) if (n := int(next(x for x in tup if x))) != total)
    errors.extend(f"{rel} 出现使用历史" for rel in ("memory/user-preferences.md", "references/user-preferences.template.md") if (c.root / rel).exists() and rx["history"].search(c.read(rel)))

    gated = c.gated_variants()
    gated_re = re.compile(r"(?<![A-Z0-9-])(?:" + "|".join(re.escape(g) for g in sorted(gated, key=len, reverse=True)) + r")(?![A-Z0-9-])") if gated else None
    skill_p, top_set, plen = os.path.join(c.root_s, "SKILL.md"), {os.path.join(c.root_s, "SKILL.md"), *c.ref_top_mds}, len(c.root_s) + 1
    for p in (skill_p, *c.ref_mds):
        text, rel = c.read(p), p[plen:]
        if "踏雪素材库" in text: errors.append(f"{rel} 写死本机归档目录")
        if "用户输入内容" in text and rx["user_input"].search(text): errors.append(f"{rel} 模板结尾含「用户输入内容」")
        if p != skill_p and "```" in text and prx["jargon"].search(text): errors.extend(f"{rel} 代码块含内部术语「{jm.group(0)}」" for bm in rx["code_blk"].finditer(text) if (jm := prx["jargon"].search(bm.group(1))))
        if gated_re and p in top_set: errors.extend(f"{rel} 抄写受限名单 {sorted(h)}" for m in rx["gated_line"].finditer(text) if len(h := set(gated_re.findall(m.group(0)))) >= 5)
        if rel != "references/legacy-migration.md" and rx["absorbed"].search(text): errors.extend(f"{rel}:{i} 残留旧技能路由 `{am.group(0)}`" for i, ln in enumerate(text.splitlines(), 1) if (am := rx["absorbed"].search(ln)) and not rx["hist_mention"].search(ln))

    for rel, (must, forbid) in CANARIES.items():
        text = c.read(rel) if (c.root / rel).exists() else ""
        errors.extend([*(f"{rel} 缺「{s}」" for s in must if s not in text), *(f"{rel} 残留「{s}」" for s in forbid if s in text)])
    if gated_re: errors.extend(f"scenario-pack 推荐受限变体 {t}" for ln in c.read("references/scenario-pack.md").splitlines() if ln.startswith("|") for t in sorted(set(gated_re.findall(ln))))
    tpl = c.read("references/user-preferences.template.md") if tpl_p.exists() else ""
    errors.extend(f"{n} 设了全局默认家族" for n, t in (("SKILL", c.skill), ("memory-protocol", c.read("references/memory-protocol.md")), ("偏好模板", tpl)) if "回落 F1-A" in t or rx["def_fam"].search(t))
    tr = c.read("references/theme-router.md")
    errors.extend(f"theme-router 缺 {k} 路由" for k in TR_REQUIRED if k not in tr)
    if "古早" in c.skill or "古早" in tr: errors.append("用户自造词「古早美术风」写进公开规则")
    if lm := rx["load_proto"].search(c.skill):
        fs = [r[0] for r in _table_rows(lm.group(1)) if len(r) >= 2 and r[0] != "场景"]
        if dups := sorted({x for x in fs if fs.count(x) > 1}): errors.append(f"SKILL 加载协议表有重复场景行：{dups}")
    errors.extend(f"缺 evals/{n}" for n in ("prompt-lint.json", "routing.json", "readback.json", "state-continuity.json") if not (c.root / "evals" / n).exists())
    for kind in ("prompt-lint", "readback", "state-continuity"):
        if fails := run_eval_suite(kind, verbose=False)[2]: errors.append(f"{kind} 回归未过：\n" + "\n".join(fails))
    if errors: return False, "", errors
    ds_ok, ds_msg = validate_design_system(c.root, c)
    return (False, "", [ds_msg]) if not ds_ok else (True, f"OK: {len(speed)} 家族 / {total} 变体，SKILL 速查表 = 家族索引 = 验证台账；归档单记录通过；受限名单单源 + 可移植路径通过；叙述性数字断言通过；正文状态行同步通过；占位符配平 + 三件套通过；{ds_msg}", [])

# ==================== 5. 主题路由、单步简报(brief)与回归 ====================
NEW_VARIANTS = {"F10": ("F10-ST", "F10-WH"), "F11": ("F11-PY", "F11-MU"), "F12": ("F12-QH", "F12-BX"), "F13": ("F13-AR", "F13-PL"), "F14": ("F14-YZ", "F14-ZZ", "F14-SM"), "F1": ("F1-YS", "F1-BY"), "F5": ("F5-YL", "F5-QS"), "F7": ("F7-ED",)}
_expand_families = lambda s: set(_rx_repo()["fam"].findall(re.sub(r"F(\d+)\s*[–\-—]\s*F(\d+)", lambda m: " ".join(f"F{n}" for n in range(int(m.group(1)), int(m.group(2)) + 1)), s)))  # noqa: E731

def _parse_router(text: str) -> tuple[dict, list[dict], dict[str, set[str]]]:
    fam_re = _rx_repo()["fam"]
    m, m2 = re.search(r"## 主题类型（MECE）(.*?)## 主题对照", text, re.S), re.search(r"## 主题对照（换主题只换槽，风格段不动）(.*)$", text, re.S)
    assert m and m2, "theme-router 缺锚点"
    cats = {r[0]: {"hint": r[1], "main": r[2], "alt": r[3], "avoid": r[4]} for r in _table_rows(m.group(1)) if len(r) >= 5 and r[0] != "类型"}
    assert set(cats) == set(CATEGORY_NAMES), set(cats) ^ set(CATEGORY_NAMES)
    named = []
    for cl in (x.strip() for x in re.split(r"[。；]", "\n".join(ln for ln in re.sub(r"点名媒介或用途的其余速查[^：]*：", "", m.group(1)).splitlines() if not ln.startswith("|")))):
        if not cl or not any(k in cl for k in ("→", "走 ", "一律")): continue
        kws = [p.strip() for q in re.findall(r"「([^」]+)」", cl) for p in re.split(r"[/、]", q) if p.strip()]
        for seg in cl.split("→")[:-1]: kws.extend(p for x in re.split(r"[/、]", re.sub(r"点名|一律|（[^）]*）|「[^」]*」", "", seg.split("，")[-1]).strip(" ：，")) if (p := x.strip()) and not fam_re.fullmatch(p) and not p.endswith(".md"))
        forbid = {v for mm in re.finditer(r"(?:禁止|不走)", cl) for v in fam_re.findall(cl[mm.end():])}
        named.append({"keywords": kws, "must": [v for v in fam_re.findall(cl) if v not in forbid], "forbid": sorted(forbid), "refs": re.findall(r"[\w-]+\.md", cl)})
    return cats, named, {r[0]: set(fam_re.findall(r[1])) for r in _table_rows(m2.group(1)) if len(r) >= 2 and r[0] != "主题"}

def _resolve_route(theme: str, category: str | None, cats: dict, named: list[dict], tables: dict) -> dict:
    rec, avoid, refs = set(tables.get(theme, ())), set(), set()
    for r in named:
        if any(kw and kw in theme for kw in r["keywords"]): rec |= set(r["must"]); avoid |= set(r["forbid"]); refs |= set(r["refs"]); break
    if category in cats: rec |= _expand_families(cats[category]["main"] + " " + cats[category]["alt"]); avoid |= _expand_families(cats[category]["avoid"])
    return {"recommend": rec, "avoid": avoid, "refs": refs}

def build_brief(query: str, variant: str | None = None, category: str | None = None, cover: bool = False, cache: RepoCache | None = None) -> str:
    c = cache or RepoCache(); cats, named, tables = _parse_router(c.read("references/theme-router.md"))
    if not category and not variant:
        category = next((k for k, v in cats.items() if any(w in query for w in (k[:2], k[2:], *re.split(r"[、，/ ]+", v["hint"])) if len(w) >= 2)), None)
    res, gated = _resolve_route(query, category, cats, named, tables), c.gated_variants()
    recs = [variant] if variant else sorted(v for v in res["recommend"] if v not in gated)
    lines = [f"# 踏雪极速简报 | 意图：{query}" + (f" | 类别：{category}" if category else "")]
    if res["refs"]: lines.append(f"- 命中内置模块：{', '.join('references/' + r for r in sorted(res['refs']))}")
    lines.append(f"- 推荐变体：{', '.join(recs)}" + (f" | 禁区：{', '.join(sorted(res['avoid']))}" if res["avoid"] else "") if recs else ("- 未直接命中变体，请指定 `--category` 或 `--variant`" if not res["refs"] else ""))
    if cover: lines.append("- 封面约束档：叠 `references/cover-constraints.md`（横幅 16:9 / 2048x1152）")
    if (c.root / "memory/user-preferences.md").is_file() and (prefs := [ln for ln in c.read("memory/user-preferences.md").splitlines() if ln.startswith("- ") and "（示例）" not in ln and "归档目录" not in ln]): lines.append("\n## 生效偏好（精选）\n" + "\n".join(prefs[:6]))
    for vid in recs[:2]:
        if (fam := vid.split("-")[0]) in c.family_files and (sec := c.family(fam)[1].get(vid if vid in c.family(fam)[1] else (vid.split("-", 1)[1] if "-" in vid else ""))): lines.append("\n" + sec.strip())
    lines.append("\n## 预飞与门禁\n- 交付前必跑：`python3 scripts/taxue_check.py prompt -`" + (" --print" if "print-mode.md" in res["refs"] else ""))
    return "\n".join(x for x in lines if x) + "\n"

def run_theme_router_tests(cache: RepoCache | None = None, include_subchecks: bool = True, verbose: bool = True) -> bool:
    c, rx = cache or RepoCache(), _rx_repo()
    def _golden():
        cats, named, tables = _parse_router(c.read("references/theme-router.md"))
        ms = re.search(r"子技能路由（先于家族匹配）(.*?)\n4\.", c.skill, re.S); assert ms, "SKILL 缺「子技能路由」段"
        subs, fb, gated = set(re.findall(r"`(taxue-[a-z0-9-]+)(?:/[^`]*)?`", ms.group(1))), ("命中的子技能本机未安装时" in ms.group(1)), c.gated_variants()
        data, fails = _load_json(EVALS_DIR / "routing.json"), []
        if miss := sorted(subs - {x.get("subskill") for x in data["cases"] if x.get("subskill")}): fails.append(f"子技能路由缺黄金用例：{miss}")
        for case in data["cases"]:
            if sub := case.get("subskill"):
                if sub not in subs or not fb: fails.append(f"{case['id']} 子技能 {sub} 校验失败")
                elif case.get("archived_extension"):
                    if f"冷归档 `{sub}`" not in ms.group(1): fails.append(f"{case['id']} 冷归档 {sub} 未标注")
                elif not (c.root.parent / sub / "SKILL.md").is_file(): fails.append(f"{case['id']} 活跃子技能 {sub} 未安装")
                continue
            kws = case.get("keywords"); res = _resolve_route(" ".join(kws) if isinstance(kws, list) else (kws or case["theme"]), case.get("category"), cats, named, tables); pool = res["recommend"] | res["refs"]
            if (m := [e for e in case.get("expect", []) if e not in pool]) or (w := [n for n in case.get("not_recommend", []) if n in res["recommend"]]) or (na := [a for a in case.get("must_avoid", []) if a not in res["avoid"]]):
                fails.append(f"{case['id']} 主题「{case['theme']}」 缺推荐={m} 误推荐={w} 缺禁区={na}")
        for anti in data.get("anti_patterns", []):
            if (fv := anti.get("forbid_variant")) and fv not in _resolve_route(anti["theme"], None, cats, named, tables)["avoid"]: fails.append(f"{anti['id']} 未把 {fv} 列入禁区")
            if anti.get("forbid_variants_source") and (leaked := sorted(g for g in gated if g in set().union(*(_expand_families(x["main"] + " " + x["alt"]) for x in cats.values()), *tables.values()))): fails.append(f"{anti['id']} 受限变体 {leaked} 进了路由推荐")
        assert not fails, "路由黄金回归失败：\n  " + "\n  ".join(fails)
        return len(data["cases"]), len(data.get("anti_patterns", []))
    def _chk(cond, msg):
        if not cond: raise AssertionError(msg)
    tests = [
        ("test_family_count_open", lambda: _chk((m := rx["skill_hdr"].search(c.skill)) and int(m.group(1)) >= 14 and len(c.family_files) == int(m.group(1)), "family count")),
        ("test_independence_protocol", lambda: _chk(all(t in c.read("references/style-independence.md") for t in ("媒介", "禁忌", "称呼", "题材", "≥3 分必须独立", "F5-M1", "混卡")), "independence")),
        ("test_theme_router_mece", lambda: _chk(all(t in c.read("references/theme-router.md") for t in (*CATEGORY_NAMES, "点名「皮影」一律 F11-PY", "禁止再走 F5-M1", "禁止两个剪纸变体互相当备选")), "mece")),
        ("test_new_variants_have_trio", lambda: [_chk((b := c.family(fam)[1].get(v)) and "**量化**" in b and "**槽位**" in b and "```" in b, v) for fam, vs in NEW_VARIANTS.items() for v in vs]),
    ] + ([("test_consistency_check", lambda: _chk((r := check_consistency(c))[0] and re.search(r"\d+ 家族 / \d+ 变体", r[1]), "\n".join(r[2]))), ("test_readback_regression", lambda: _chk(not (f := run_eval_suite("readback", verbose=False)[2]), "\n".join(f)))] if include_subchecks else []) + [("test_routing_golden", _golden)]
    ok_all = True
    for name, fn in tests:
        try: r = fn(); verbose and print("PASS", name, f"（{r[0]} 用例 + {r[1]} 反例）" if isinstance(r, tuple) else "")
        except Exception as e: ok_all = False; print("FAIL", name, e)
    return ok_all

# ==================== 6. 零开销 CLI ====================
def _parse_flags(argv: list[str], val_f: set[str], bool_f: set[str]) -> tuple[list[str], dict[str, str | bool]]:
    pos, opts, i = [], {}, 0
    while i < len(argv):
        a = argv[i]
        if a in val_f and i + 1 < len(argv): opts[a], i = argv[i + 1], i + 2
        elif a in bool_f: opts[a], i = True, i + 1
        elif a == "--" or not a.startswith("--"): pos.append(a); i += 1
        else: raise SystemExit(f"[ERROR] 未知参数：{a}")
    return pos, opts
def _read_or_err(arg: str, prefix: str = "[ERROR] 读取失败：") -> str | None:
    try: text = read_input_text(arg)
    except OSError as e: print(f"{prefix}{arg if '不存在' in prefix else e}"); return None
    return text if text.strip() else (print("[ERROR] 输入为空") or None)
def _cli_cases(kind: str, argv: list[str], req: bool = False) -> int:
    if req and len(argv) < 2: return print("用法：--case all | id1,id2") or 2
    p, n, fails = run_eval_suite(kind, argv[1].split(",") if len(argv) > 1 else ["all"])
    if n == 0 or (req and fails and fails[0].startswith("[ERROR]")): return 2
    print(f"\n回归结果: {p}/{n} 通过"); return 0 if not fails else 1
def cli_prompt_all(argv: list[str]) -> int:
    pos, opts = _parse_flags(argv, {"--image"}, {"--continuity", "--print"})
    if not pos or (text := _read_or_err(pos[0])) is None: return (print("用法：taxue_check.py prompt <文件|-> [--image <图>] [--continuity] [--print]") or 2) if not pos else 2
    lh, ch, rb, ph = lint(text), scan_conflicts(text), readback(text), (print_lint(text) if opts.get("--print") else [])
    rbf = [r for r in rb if r[1] == "fail"]
    print(f"[LINT] {'PASS（零命中）' if not lh else f'HIT ×{len(lh)}'}"); [print(f"  - {h['rule']}: {h['detail']}") for h in lh]
    print(f"[CONFLICT] {'PASS（零命中）' if not ch else f'HIT ×{len(ch)}'}"); [print(f"  - {h['severity']}: {h['rule']} {h.get('pair', '')} {h['detail']}") for h in ch]
    print(f"[READBACK] {'fail' if rbf else 'pass'}"); [print(f"  - {r} {s}：{d}") for r, s, d in rb]
    if opts.get("--print"): print(f"[PRINT] {'PASS（零命中）' if not ph else f'HIT ×{len(ph)}'}"); [print(f"  - {h['rule']}: {h['detail']}") for h in ph]
    if img := opts.get("--image"): print(f"  - 成图：{img}（本脚本不读图；主体/媒介/禁忌交模型读回 blocker 清单）")
    cf = False
    if opts.get("--continuity"): sc = score_continuity(text)[0]; tot, cf = sum(sc.values()), sum(sc.values()) < 6; print("[CONTINUITY]", " ".join(f"{a}={sc[a]}" for a in AXES), f"总分 {tot}/7")
    return 1 if (lh or ch or rbf or ph or cf) else 0
def cli_brief(argv: list[str]) -> int:
    pos, opts = _parse_flags(argv, {"--variant", "--category"}, {"--cover"})
    if not pos and not opts.get("--variant"): return print("用法：taxue_check.py brief <主题/意图> [--variant F1-Y] [--category 节气物候] [--cover]") or 2
    sys.stdout.write(build_brief(" ".join(pos) or str(opts["--variant"]), opts.get("--variant"), opts.get("--category"), bool(opts.get("--cover")))); return 0
def cli_lint(argv: list[str]) -> int:
    if argv and argv[0] == "--case": return _cli_cases("prompt-lint", argv)
    if not argv or (text := _read_or_err(argv[0])) is None: return (print("用法：prompt-lint.py <文件> | - | --case all") or 2) if not argv else 2
    return (1 if [print(f"{h['rule']}: {h['detail']}") for h in hits] else 0) if (hits := lint(text)) else (print("零命中：未发现 7a 写法规则漂移") or 0)
def cli_conflict(argv: list[str]) -> int:
    if argv and argv[0] == "--case": return _cli_cases("conflict", argv)
    if not argv: return print('用法：prompt-conflict-scan.py "提示词文本" | --case all') or 2
    return (1 if [print(f"{h['severity']}: {h['rule']} {h.get('pair', '')} {h.get('detail', '')}") for h in hits] else 0) if (hits := scan_conflicts(" ".join(argv))) else (print("零命中：未发现机械层矛盾候选") or 0)
def cli_readback(argv: list[str]) -> int:
    if argv and argv[0] == "--case": return _cli_cases("readback", argv)
    _, opts = _parse_flags(argv, {"--prompt", "--image"}, {"--contract"})
    if not opts.get("--prompt") or (text := _read_or_err(str(opts["--prompt"]), "[ERROR] 提示词文件不存在：")) is None: return 2
    res = readback(text); fails = [r for r in res if r[1] == "fail"]
    print("技术核对：" + ("fail" if fails else "pass")); [print(f" - {r} {s}：{d}") for r, s, d in res]
    if img := opts.get("--image"): print(f" - 成图：{img}（本脚本不读图；主体/媒介/禁忌交模型读回 blocker 清单）")
    return print(" - 说明：manual 项须人工对照成图核对；技术通过 ≠ 助手自查通过 ≠ 用户认可") or (1 if fails else 0)
def cli_continuity(argv: list[str]) -> int:
    if argv and argv[0] == "--case": return _cli_cases("state-continuity", argv, req=True)
    if not argv or (text := _read_or_err(argv[0], "文件不存在：")) is None: return (print("用法：state-continuity-check.py <文件> | - | --case all") or 2) if not argv else 2
    sc = score_continuity(text)[0]; tot = sum(sc.values()); print(" ".join(f"{a}={sc[a]}" for a in AXES), f"总分 {tot}/7"); return 0 if tot >= 6 else 1
cli_consistency = lambda argv=None: _cached_run("consistency", bool(argv and "--no-cache" in argv), lambda: ((0, r[1] + "\n") if (r := check_consistency())[0] else (1, "FAIL\n" + "\n".join(f" - {e}" for e in r[2]) + "\n")))  # noqa: E731
cli_design = lambda: (print((r := validate_design_system())[1], file=sys.stdout if r[0] else sys.stderr) or (0 if r[0] else 1))  # noqa: E731
def cli_all(argv: list[str] | None = None) -> int:
    def _run():
        c, buf = RepoCache(), io.StringIO()
        ok, summary, errs = check_consistency(c)
        if not ok: return 1, "FAIL consistency\n" + "\n".join(f" - {e}" for e in errs) + "\n"
        buf.write(summary + "\n")
        for lbl, kind in (("conflict-cases", "conflict"), ("print-mode", "print-mode")):
            p, n, fails = run_eval_suite(kind, verbose=False)
            if fails: return 1, f"FAIL {lbl}:\n" + "\n".join(fails) + "\n"
            buf.write(f"OK: {lbl} {p}/{n} 通过\n")
        a_ok, a_msg = validate_artist_library(c.root, c)
        if not a_ok: return 1, "FAIL " + a_msg + "\n"
        buf.write(a_msg + "\n")
        with contextlib.redirect_stdout(buf): rok = run_theme_router_tests(c, include_subchecks=False, verbose=True)
        return (0 if rok else 1), buf.getvalue()
    return _cached_run("all", bool(argv and "--no-cache" in argv), _run)
DISPATCH = {"all": cli_all, "brief": cli_brief, "prompt": cli_prompt_all, "consistency": cli_consistency, "router": lambda _: 0 if run_theme_router_tests() else 1, "design": lambda _: cli_design(), "lint": cli_lint, "conflict": cli_conflict, "readback": cli_readback, "continuity": cli_continuity}
main = lambda argv=None: (DISPATCH[a[0]](a[1:]) if (a := sys.argv[1:] if argv is None else argv) and a[0] in DISPATCH else (print(__doc__.strip()) or 2))  # noqa: E731
if __name__ == "__main__": sys.exit(main())
