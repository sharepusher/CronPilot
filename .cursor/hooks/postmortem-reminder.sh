#!/bin/bash
# L1-Enhanced: Post-file-edit hook — MANDATORY postmortem gate
# Fires after every StrReplace/Write/EditNotebook
# 
# This is the PRIMARY enforcement mechanism (proven 100% trigger rate).
# L2 (stop hook) is a best-effort safety net.
#
# History: Created 2026-08-11 after 3+ failures of text-only rules.
# Enhanced same day after RELEASE_NOTES sync was missed.

# Read stdin (tool output JSON)
cat > /dev/null

# Inject comprehensive checklist
cat <<'EOF'
{
  "additional_context": "POSTMORTEM GATE — follow project P09 and documentation D09. First classify this edit as CREATION or FIX; creation alone must not invent a Bug. Any correction (including self-discovered, review, CI, text/doc or rule discrepancy) requires a same-turn response with all seven elements: Bug定位, 根因, 测试漏洞, 修复, 防护测试（真实结果）, 同类排查, 预防方案（新增可验证措施＋路径＋命令）. Before AskQuestion/next-step options or finishing, check those elements and their persistence. Use the corresponding doc/design or doc/rfc HTML; if none, use doc/postmortem HTML. Generate same-name Markdown, register required indexes and pass HTML/Markdown checks. A repair outline can precede validation; complete actual results before delivery, never fabricate PASS. Record user-perceptible changes in RELEASE_NOTES per D09, not every internal rule/code edit; the separate pre-commit script still has its existing independent conditions and is unchanged. Sync rules and AGENTS entry points when prevention changes guidance. If there is a gap, complete only the missing items; do not repeat valid verification without changed dependencies. Configuration presence does not prove this host fired the Hook."
}
EOF
exit 0
