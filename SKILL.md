---
name: taxue-creative-style
description: "踏雪影像风格引擎：开放风格库出图（水墨/剪纸/皮影/青花瓷/年画/建筑/写实/海报）、胶印/专色/Riso 印刷、东西方艺术门类、图片反推、甲方黑话中译中、民国漫画、个人 IP 与提示词优化。触发：踏雪风格、上美影、节气海报、Riso 印刷、国画、敦煌、浮世绘、帮我画、出图、图片反推、中译中。跨模型设计系统编译交 taxue-prompt-compiler。"
---

# Taxue Creative Style — 踏雪创意风格

> **核心契约**：输入任意视觉创作意图，经「意图识别 × 风格/模块模板 × 参数化约束 × 机械门禁」输出模型可精确执行的提示词与成图。**极速单步流（默认）**：先跑 `python3 scripts/taxue_check.py brief "<主题/意图>"` 一次拿到路由、生效偏好与命中变体卡（替代 6–8 次串行读盘），再写提示词并跑 `python3 scripts/taxue_check.py prompt -`（印刷模式加 `--print`）。

## 0. 本质与模式路由

**体系分层（治理视角，对外介绍见 `references/taxonomy.md`）**：①资产层 = 14 家族 78 变体（开放注册，独立判定见 `references/style-independence.md`）；②组合层 = 参考模板与内置模块（印刷模式 / 技法包 / 人物场面 / 反推 / 中译中 / 民国漫画 / 个人 IP / 万象变体）；③方法层 = 三条管线 + 出图封装与门禁；④治理层 = 台账 + 偏好 + 检查器；⑤生态层 = 外部子技能。

**加载协议（先读本文件，再按需并行读命中文件，禁止一次全读）**：

| 场景 | 必读文件 |
|------|---------|
| 模式一按家族出图 | 对应家族文件（§1 末列）+ `references/imagegen-routing.md` + `references/prompt-craft.md` |
| 模式二提示词优化 | `references/optimize-pipeline.md`（七维诊断 + 十二类矛盾扫描 + 修复块表） |
| 模式三元提示词创作 | `references/create-pipeline.md` |
| 封面 / 头图 / banner | `references/cover-constraints.md` |
| 出图前封装与选宿主 | `references/imagegen-routing.md` + `references/prompt-craft.md` |
| 出图后技术核对 / 三态记录 | `references/readback-check.md`（脚本核对 + 读回 blocker 清单 + 三态分离） |
| 含动作 / 交互 / 因果（静帧或视频） | `references/state-continuity.md` |
| 胶印 / 专色 / Riso / 单双色印刷封面 | `references/print-mode.md`（内置模块，配合 `references/design-system/print-contract.md` 词表；不改写家族模板） |
| 正宗艺术门类（国画/岩画/雕塑/脸谱/油画/现代艺术/影视游戏/老商标/世界艺术） | `references/artist-mode.md`（内置模块，原 `taxue-artist`，按需只读 `references/artist-library/` 对应门类范式段） |
| 任务类型 / 锁定清单 / 多参考角色 | `references/task-constraints.md` |
| 跨模型方言 / 视频关键帧 | `references/model-dialect.md` |
| 妖兽 / 神兽 / 异兽母题 | `references/beast-myth.md` |
| 刺绣 · 混合媒介技法 | `references/embroidery-illustration.md` |
| 人物一致性 / 角色锁定卡 | `references/character-lock-sheet.md` |
| 人物场面 / 雅士仕女 / 背影 / 倚栏 / 时装 | `references/character-scene.md` |
| C4D 陶瓷素材 / 中式纹样素材 | `references/motif-ceramic-asset.md` |
| 错视 / 破框 / 拼脸 / 空间缝合 / 图底互生 | `references/visual-deception.md`（点名才用） |
| 凹凸 / 钢印 / 按压 / 压印 | `references/pressed-relief.md`（点名才用） |
| 图片反推 / 截图转提示词 / 复刻两件套 | `references/image-reverse.md`（内置模块，原 `taxue-image-reverse`） |
| 甲方黑话 / 五彩斑斓的黑 / 面向领导 | `references/client-jargon.md`（内置模块，原 `taxue-zhongyizhong`） |
| 民国漫画 / 月份牌 / 鲁迅排版 / 苏式海报 | `references/minguo-comic.md`（内置模块，原 `taxue-minguo-comic`；单张月份牌优先 `F5-MP`） |
| 个人 IP 插画 / 卡通形象配图 | `references/ip-illustration.md`（内置模块，原 `taxue-ip-illustration`） |
| 一图多风格 / 七轴变体 / 极限视角 | `references/variant-matrix.md`（内置模块，原 `taxue-vanxiang`） |
| 交付后记录 / 状态回填 | `references/memory-protocol.md` + `references/verification-ledger.md` |
| 场景推荐 / 主题未指定风格 | `references/scenario-pack.md` + `references/theme-router.md` |
| 批量系列 / 品牌手册 / 彩虹色相 | `references/brand-manual-visual.md` |
| 独立判定 / 对外介绍 / 旧编号 | `references/style-independence.md` / `references/taxonomy.md` / `references/legacy-migration.md` |

**家族文件读取**：先读「变体索引」选定变体，再只读选中变体段，禁止通读整文件。

**四种模式（MECE，可串联；封面是叠在任一家族上的约束档 `references/cover-constraints.md`）**：
- **一：风格出图**（主题 + 家族 → 完整提示词 + 成图）；**二：提示词优化**（已有提示词 → 优化版 + 变更说明）；**三：元提示词创作**（一句话需求无风格指定 → 完整提示词 + 成图）；**四：学习记忆**（交付后静默归档 + 偏好更新）。
- **出图档位**：模式一默认快速出图（命中主题或点名家族直出，交付附一行默认说明）；模式二/三与抽象命题走深度推理。**一次出成品**，仅 blocker 允许一次定向修，禁止为对比多出。

**路由决策顺序**：
1. 读 `memory/user-preferences.md`（不存在则按 `references/user-preferences.template.md` 新建），忽略带「（示例）」的行。
2. 判断模式；封面只加约束档。
3. **子技能路由（先于家族匹配）**：印刷模式（`references/print-mode.md`）、艺术门类全书（`references/artist-mode.md`）、图片反推（`references/image-reverse.md`）、甲方黑话中译中（`references/client-jargon.md`）、民国漫画（`references/minguo-comic.md`）、个人 IP 插画（`references/ip-illustration.md`）与万象七轴变体（`references/variant-matrix.md`）均已内置本库，直接按上表加载执行。
   - **活跃外部子技能（本机已安装）**：
     - **设计系统母版长句 / 抽骨换槽众产 / GPT Image 2.5 或 Seedream 5.0 Pro 可粘贴词** → `taxue-prompt-compiler`（需踏雪风时先取本库家族模板再交其编方言）
   - **冷归档可选扩展（默认未安装，直接走下方本库落地方案，不悬空跳转）**：
     - 1:1 媒介头像 → 冷归档 `taxue-avatar-studio`；本库直接用 `references/print-mode.md`（1:1 头像档）或对应家族 + `references/character-lock-sheet.md`
     - 年画缩样 / 老美术出版封面 → 冷归档 `taxue-printworks`；本库直接用 `F14-YZ` / `references/minguo-comic.md` / `references/print-mode.md`
     - 静帧转视频 / 活照片 → 冷归档 `taxue-photo-studio`；本库先出首帧，再按 `references/state-continuity.md` + `references/model-dialect.md` 编运动
     - 完整节气推演全书 → 冷归档 `taxue-solar-polaroid`；本库直接用 `F13-AR` / `F13-PL` 档案快照
   - 命中的子技能本机未安装时，按上述本库方案直接出稿，交付末尾仅在用户显式追问完整扩展时说明「完整能力需安装 `子技能名`」，不中断、不假装已调用。
4. 模式一 → §1 家族匹配（未点名风格先读 `references/theme-router.md`）；模式二 → `references/optimize-pipeline.md`；模式三 → `references/create-pipeline.md`。
5. 封装（`references/prompt-craft.md`）→ 机械门禁（`scripts/taxue_check.py prompt`）→ 出图（`references/imagegen-routing.md`）→ 读回核对（`references/readback-check.md`）→ 记录（`references/memory-protocol.md`）。

---

## 1. 风格库（14 家族，78 个变体）

状态列：✅ 已验证（可默认）｜无标注 = 默认变体（已固化可默认，对外不得自称已验证）｜⚠️ 实验、🔶 测试中（点名才用，禁止默认路由）。单一真源 = `references/verification-ledger.md`；状态变更须四处同步。

| 家族 | 适用主题 | 变体 | 默认比例 | 文件 |
|------|---------|------|---------|------|
| F1 笔意水墨 | 孤寂人物、水墨美女、文人雅士、水墨背影、猫、线舞猫、实验混搭、宋画、飞天、赛博国潮、写意油画微景观、墨迹微缩世界、极枯古物、踏雪寻仙、赛博东方（静谧） | A、P、Q1、Q2、W、Y✅、Z⚠️、AA⚠️、AE🔶、AF、AG、F1-AH🔶、F1-TX、F1-CO、F1-YS、F1-BY | 竖 3:4（F1-TX 例外 2:3） | style-library/F1-ink-wash.md |
| F2 留白海报 | 节日、概念、书法字、隐喻、国潮、信息图、欧普线描、叠纸文字、3D书法、篆刻印章 | B、E、F、H、I、F2-K⚠️、AB⚠️、F2-OP✅、F2-AC🔶、F2-3D、F2-JS | 竖 3:4（F2-OP 2:3 / F2-3D 16:9 / F2-JS 1:1 例外） | style-library/F2-blank-poster.md |
| F3 城市建筑 | 城市卡、纸雕大场景、层叠城市地标 | C、O、F3-LC | 横 4:3（LC 水墨版 3:4、夜景版 16:9） | style-library/F3-city.md |
| F4 治愈插画 | 日常小物、动物、温馨场景、儿童绘本手账、橡皮章版画 | G、J、R、K、F4-RB | 方 1:1 | style-library/F4-healing.md |
| F5 东方古典 | 仕女、倚栏闲立、琴案雅集、剪纸、复古杂志、仙侠、日式时尚插画、仿真绣、彩锦绣、多层剪纸景深、绢本工笔仕女、民国月份牌 | L、M1、M2、M3、M4、N、AC⚠️、AD、F5-AE🔶、F5-AF🔶、F5-DC、F5-DY、F5-MP、F5-YL、F5-QS | 竖 3:4 | style-library/F5-oriental.md |
| F6 氛围实验 | 黑暗行者、符号雕塑 | D、X | 竖 3:4 | style-library/F6-atmosphere.md |
| F7 写实摄影 | 纪实、胶片、CCD、影棚、环境编辑人像、高速运动、非遗器物微距、器物禅意静物 | S、T、U、V、H、F7-AE🔶、F7-QW、F7-ED | 按变体 | style-library/F7-photography.md |
| F8 概念海报 | 文字/词语/短句的视觉化、词义隐喻、高级概念海报 | V8✅ | 横 5:2 | style-library/F8-concept-poster.md |
| F9 照片转艺术 | 日常照片/废片 → 诗意手绘/抽象编辑/涂鸦/赛璐璐/皮影 | R1、R2、R3、R4、R5 | 竖 3:4 | style-library/F9-photo-art.md |
| F10 剪纸纸艺 | 染色剪纸、窗花透光（与 F5 剪纸旧卡分工见家族文件） | F10-ST、F10-WH | 竖 3:4 | style-library/F10-papercut.md |
| F11 皮影偶戏 | 皮影戏台、木偶定格（点名皮影禁止再走 F5-M1 混卡） | F11-PY、F11-MU | 横 16:9（MU 4:3） | style-library/F11-puppetry.md |
| F12 釉面器物 | 青花釉面、器物组字 | F12-QH、F12-BX | 竖 3:4 | style-library/F12-glaze.md |
| F13 纸本档案 | 物证档案卡、即时成像物证（全书属冷归档扩展） | F13-AR、F13-PL | 竖 3:4 | style-library/F13-archive.md |
| F14 美术片媒介 | 木版年画、折纸构造、赛璐璐原创、赛璐璐重彩（照片转赛璐璐走 F9-R4） | F14-YZ、F14-ZZ、F14-SM、F14-SC🔶 | 按变体 | style-library/F14-animation.md |

**编号纪律**：F2-H（招聘海报）≠ F7-H（高速运动）；F2-K（国潮连字）≠ F4-K（绘本手账）。未点名风格按 `references/theme-router.md` 路由，不设全局默认家族；**禁止把 ⚠️/🔶 变体当默认**。

**通用 DNA 原则**（浅底家族默认；深底/灯屏/釉面/年画/摄影按家族豁免留白百分比）：①留白第一；②克制；③文字即设计；④纸感优先；⑤概念深度；⑥受限色板；⑦文字纯净（含指定文字须用自然语言声明「画面中除[指定文字]外不出现任何其他文字与标点，原样呈现不加标点，无水印、日期、签名」）。

---

## 2. 硬约束清单（交付前逐项核对，缺一即不合格）

1. **比例建议必带**：缺比例建议禁止交付（`references/prompt-craft.md`）。
2. **交付完整性 7 项**：优化版提示词 / 建议比例 / 变更说明 / 矛盾扫描结果 / 归档+偏好双写 / 出图或降级说明 / 出图后技术核对与助手自查 blocker 清单。
3. **五查 + 矛盾扫描 + 机械核对**：交付前跑 `scripts/taxue_check.py prompt`（印刷模式加 `--print`）；原句保留率 ≥90%（打磨）/ ≥80%（补全），严重矛盾直接修。
4. **一次出图**：blocker 规格前置进 prompt；仅 blocker 允许一次定向修，同一 blocker 修一次仍失败即停。
5. **实验/测试变体门**：⚠️/🔶 变体点名才用，禁止默认路由与场景包推荐。
6. **无工具如实说明**：要图但无生图工具时末尾附一行原因，禁止假装已出图。
7. **归档 + 偏好双写 + 四处同步**：交付写本地归档，有新偏好更新 `memory/user-preferences.md`，验证后同步四处状态。
8. **模板保护与语言守恒**：已验证变体禁止以优化名义稀释约束；优化 ≠ 重写，能改词不改句。
9. **枚举与内部词禁进正文**：MECE 枚举不进正文；禁止把「踏雪审美 / 踏雪 DNA / 踏雪留白 / 踏雪纸感 / 踏雪化」或设计系统 JSON 字段名写进 prompt。
10. **色板按风格选择**：无单一全局色板，按家族/场景选色；通用家族写具体 HEX，**印刷模式（`references/print-mode.md`）禁写 HEX 进正文**。
11. **状态连续性**：含动作/交互须写清起始态 → 过程 → 终态，按接触顺序写，全程同一称呼。
12. **安全确认边界**：写本地提示词与归档可直接推进；对外发布公开仓或 `git push` 须用户明确确认。

## Gotchas

| What happened | Rule |
|---|---|
| 成图斑驳做旧，而用户要现代洁净摄影或当代印刷 | 先锁定完成度定位，不默认注入做旧/发黄 |
| 跳过硬约束或路由到已冷归档外部技能 | 交付前跑 `scripts/taxue_check.py prompt`，不跳未安装外部技能 |
| 把单个风格改动泛化到全部场景 | 新风格只在局部变体/模块验证，不改写已验证家族模板 |

## References & Scripts

| 文件 | 用途 |
|------|------|
| `references/print-mode.md` | 内置印刷模式正源（胶印/专色/Riso/单双色印刷，opt-in） |
| `references/artist-mode.md` | 内置传统与世界艺术门类全书总入口（14 份门类规则在 `references/artist-library/`） |
| `references/design-system/print-contract.md` | 印刷设计系统 6 份 JSON 词表契约（同库零外部依赖） |
| `references/style-combination-matrix.md` | 风格组合优化矩阵（A 已验证 / B 高潜力 / C 探索 / D 禁止） |
| `references/geometric-monument-poster.md` | 金融隐喻/纪念碑海报定稿参考模板（≤5 色特例） |
| `references/user-preferences.template.md` | 用户偏好档案初始化模板 |
| `scripts/taxue_check.py` | 极速引擎（`brief <意图>` 单步路由简报；`all [--no-cache]` 指纹缓存全检；`prompt <文件\|-> [--print]` 单条全检） |
| `scripts/readback_check.py` / `scripts/prompt-lint.py` / `scripts/prompt-conflict-scan.py` / `scripts/state-continuity-check.py` / `scripts/consistency-check.py` / `scripts/test_theme_router.py` / `scripts/validate_design_system.py` | 上述引擎的独立兼容入口（配合 `scripts/conflict-cases.json`） |
| `scripts/export-public.sh` | 公开版脱敏导出脚本（发布前须人工确认） |
