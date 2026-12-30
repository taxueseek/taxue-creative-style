# 传统与世界艺术门类全书（内置模块，原 `taxue-artist`）

> **核心契约**：按真实媒介与工艺法则还原东西方正宗艺术门类的视觉语言（工艺要点 × 元提示词 × 量化锚点）。与主库踏雪化家族（F1–F14）互补而不替代：本模块做**正宗门类工艺还原**，主库家族做**踏雪化演绎**。交付前统一通过 `python3 scripts/taxue_check.py prompt <提示词文件|->` 机械门禁。

## 适用边界（Routing Fence）

- **何时用**：用户点名「用 XX 艺术形式/门类画」，包括正宗中国画（写意/工笔/青绿/白描/没骨）、岩画壁画（敦煌/唐卡/永乐宫）、传统雕塑、戏曲脸谱、传统工艺美术（漆器/景泰蓝/青花/刺绣）、民间美术（泥塑/车木/画像石/木刻/年画）、工艺变形人物、西式绘画（古典油画/印象派/水彩/素描）、现代艺术（立体主义/超现实/波普/包豪斯/装饰艺术）、影视与游戏概念/像素风、1950–80 年代中国商业老商标/包装纸、世界艺术（浮世绘/细密画/埃及/玛雅/哥特/伊斯兰/拜占庭/凯尔特等）。
- **何时不用**：踏雪化极简水墨或留白海报走主库 F1/F2；当代 1–2 墨胶印/Riso 印刷封面走 `references/print-mode.md`；照片转艺术走 F9；一图多风格七轴变体走 `references/variant-matrix.md`；设计系统跨模型方言编译交 `taxue-prompt-compiler`。

## 加载协议（速度优先：先选门类，再只读「范式速查」与选中范式段，禁止整文件通读）

| 门类 | 覆盖范式 / 主题 | 必读文件 |
|------|----------------|---------|
| 中国画 | 写意 / 工笔 / 青绿山水 / 白描 / 没骨 | `references/artist-library/chinese-painting.md` |
| 岩画与壁画 | 史前岩画 / 敦煌 / 永乐宫 / 唐卡 | `references/artist-library/rock-art-mural.md` |
| 雕塑 | 石窟石雕 / 青铜器 / 陶俑 / 木雕 / 泥塑 | `references/artist-library/sculpture.md` |
| 脸谱 | 京剧脸谱 / 川剧变脸 / 傩面具 | `references/artist-library/opera-mask.md` |
| 工艺美术 | 青花瓷 / 漆器 / 景泰蓝 / 刺绣 | `references/artist-library/craft.md` |
| 民间美术 | 木版年画 / 泥塑彩绘 / 现代木刻 / 剪纸 / 皮影 / 车木 / 画像石 | `references/artist-library/folk-art.md` |
| 工艺变形人物 | 跨门类十种变形手法 + 四条统一律（与任一门类正交叠加） | `references/artist-library/morph-figures.md` |
| 西式绘画 | 古典油画 / 印象派 / 后印象 / 表现主义 / 水彩 / 素描 | `references/artist-library/western-painting.md` |
| 现代艺术 | 立体主义 / 超现实 / 抽象表现 / 波普 / 包豪斯 / 极简 / 装饰艺术 | `references/artist-library/modern-art.md` |
| 影视与游戏 | 电影剧照 / 胶片帧 / 动画帧 / 游戏概念 / 像素风 | `references/artist-library/cinema-game.md` |
| 海报与印刷 | 电影海报 / 音乐海报 / 报纸 / 杂志刊物 | `references/artist-library/poster-print.md` |
| 商业标签与包装 | 1950–80 年代瓶贴 / 罐标 / 烟标 / 包装纸 / 布标五范式 | `references/artist-library/commercial-label.md` |
| 世界艺术 | 浮世绘 / 细密画 / 非洲 / 玛雅 / 古埃及 / 希腊罗马 / 哥特巴洛克 / 伊斯兰 | `references/artist-library/world-art.md` |
| 装饰文明缺项＋日式双轴 | 亚述 / 庞贝 / 拜占庭 / 奥斯曼 / 凯尔特 / 中世纪 / 文艺复兴 / 伊丽莎白 / 部落 | `references/artist-library/ornament-civilizations.md` |
| 库外门类 | 上表未收录门类的兜底推演 | 下方「通用艺术元提示词」 |

**门类层 × 变形层正交组合**：门类层决定「用什么材料与工艺做」，变形层（`artist-library/morph-figures.md`）决定「人物如何夸张变形」。要画夸张变形人物时先选门类、再叠变形手法，避免只读一层导致「材质无着落」或「画成写实常态」。

## 通用艺术元提示词（库外门类兜底）

```text
以[艺术门类]的媒介与工艺，表现[主题]。材料为[该门类真实材料]，技法遵循[该门类的核心工艺]，色彩遵循[该门类传统色板，≤4 色]，构图遵循[该门类经典范式]，质感保留[材料肌理与岁月痕迹，如风化、氧化、包浆]。整体气质[该门类的历史气质]，克制而不俗。避免[现代渲染感、塑料质感、卡通化、照片写实]。画面中除[指定文字]外不出现任何其他文字、水印、日期或签名。

主题：[请在此填写]
```

## 执行闭环（统一复用主库运行真源，不维护独立 runtime 副本）

1. **门类定位**：按上表命中 1 个门类文件（需夸张人物时加读 `morph-figures.md`）。
2. **范式速查**：读该文件顶部「范式速查」表选定范式，只读选中范式段（工艺要点 + 元提示词 + 量化）。
3. **填槽与封装**：填入主题，将量化规格前置为可画锁定句（按 `references/prompt-craft.md` 一次出图纪律）。
4. **机械门禁**：交付前跑 `python3 scripts/taxue_check.py prompt <提示词文件|->`，确认零写法漂移、零矛盾、画幅比例唯一。
5. **出图与记录**：按 `references/imagegen-routing.md` 出图，按 `references/readback-check.md` 核对，按 `references/memory-protocol.md` 归档双写。
