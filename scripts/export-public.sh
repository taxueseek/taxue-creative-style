#!/usr/bin/env bash
# 导出技能到公开仓工作树：排除 memory/、跑全检与隐私扫描，不提交不推送。
set -euo pipefail
SRC="$(cd "$(dirname "$0")/.." && pwd)"; DST="${1:?用法: export-public.sh <公开仓工作树>}"
[[ -d "$DST/.git" ]] || { echo "FAIL: $DST 不是 git 工作树" >&2; exit 1; }
rsync -a --delete --exclude '.git/' --exclude 'memory/' --exclude '.trash/' --exclude '__pycache__/' --exclude '_backup_*' --exclude 'test-prompts.md' --exclude '.DS_Store' --exclude 'README.md' --exclude 'LICENSE' --exclude 'assets/' --exclude 'gallery/' --exclude '.gitignore' "$SRC/" "$DST/"
[[ ! -e "$DST/memory" ]] || { echo "FAIL: 导出结果含 memory/" >&2; exit 1; }
python3 -I "$DST/scripts/taxue_check.py" all --no-cache
if [[ -n "${PRIVACY_GUARD:-}" && -f "$PRIVACY_GUARD/lib/detect.js" ]]; then
  node --input-type=module - "$DST" "$PRIVACY_GUARD/lib/detect.js" <<'JS'
import { readFileSync, readdirSync, statSync } from 'node:fs'; import { join, relative } from 'node:path';
const [root, lib] = process.argv.slice(2); const { scanText } = await import(lib);
const walk = (d) => readdirSync(d).flatMap((n) => n === '.git' ? [] : statSync(join(d, n)).isDirectory() ? walk(join(d, n)) : [join(d, n)]);
let bad = 0;
for (const f of walk(root).filter((p) => /\.(md|py|json|sh|txt|ya?ml)$/.test(p))) {
  const r = scanText(readFileSync(f, 'utf8'));
  if (!r.pass) { bad++; for (const x of r.findings) console.error(`${relative(root, f)}: ${x.kind} ${x.preview}`); }
}
if (bad) { console.error('FAIL: privacy-guard 有命中'); process.exit(1); }
console.log('OK: privacy-guard 通过');
JS
elif grep -rIlE "/Users/[^/\$]+|/home/[^/\$]+|$(id -un)" "$DST" --exclude-dir=.git --exclude=export-public.sh; then
  echo "FAIL: 以上文件含本机路径或用户名" >&2; exit 1
fi
echo "OK: 已导出到 ${DST}（未提交）。git -C \"${DST}\" status 查看改动"
