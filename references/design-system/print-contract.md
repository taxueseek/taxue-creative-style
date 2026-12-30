# 印刷设计系统词表契约（同库内置）

踏雪印刷模式（胶印 / 专色 / Riso / 单色与双色印刷 / 版画封面 / 主题结构海报）的唯一正源已内置于本库：

`references/print-mode.md`

- **启用条件**：仅在用户点名胶印 / 专色 / Riso / 单色 / 双色印刷 / 版画封面 / 主题结构海报时 opt-in 启用，不套用或改写 F2 / F8 / F13 等通用家族模板。
- **词表关系**：同目录 6 个 JSON（`colors.json` / `compositions.json` / `rhythm.json` / `typography.json` / `processes.json` / `imperfections.json`）为 `references/print-mode.md` 的可选结构化词表。只读当前决策所需条目；禁止把 JSON 字段名或 HEX 写进生图 prompt；冲突时以 `references/print-mode.md` 为准。
- **机械门禁**：出图前执行 `python3 scripts/taxue_check.py prompt <提示词文件|-> --print`，词表一致性由 `python3 scripts/taxue_check.py all` 校验。
