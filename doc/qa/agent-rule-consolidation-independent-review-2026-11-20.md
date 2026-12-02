# Agent规则治理G1–G4独立审查 rev.1（2026-11-20）

> HTML 版：[agent-rule-consolidation-independent-review-2026-11-20.html](agent-rule-consolidation-independent-review-2026-11-20.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Agent规则治理G1–G4独立审查

rev.1 · 2026-11-20 · 结论：暂不建议无保留通过；4项P2、1项P3。

仅审查与文档归档，不修复规则/实现、不改原验收证据、不commit。规则义务以G1–G4起点快照和已确认rev.1为基准；上一轮PASS不当本轮结论依据。

## 版本记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| rev.1 | 2026-11-20 | 首次独立源对照与隔离反例审查；指出遗漏、台账不一致、残留冲突、证据覆写与重复。 |

## 结论与责任边界

**不能维持“规则义务零遗漏、强制验收未削弱”的无保留结论。**发现一项真实的门禁触发范围遗漏、一项台账去向不完整、一项未消除的既有规则/CI冲突及一项复验覆写历史证据风险；另有完整规范重复。不是声称产品已经发生对应故障。

本次为主审直接从原文、实际规则、迁移记录、Hook与既有UI门禁进行的独立核对，未调用外部Bugbot/安全服务，未复用上一轮40维度/23情景的PASS来证明无缺陷。所有发现均给出具体触发、证据和建议；后续修复仍需用户授权和相应设计范围。

| 重点 | 结论 |
| --- | --- |
| 迁移台账与实际规则 | 结构覆盖存在，但复合源义务不能只指向部分正文；见R2。 |
| 义务遗漏与强制验收 | 原模板语法/渲染链路的全声明smoke触发遗漏；见R1。其它重点安全义务抽查仍在，不由此保证所有条目均正确。 |
| 重复与冲突 | R3为历史冲突本轮未消除；R5为当前同义重复。 |
| G3与验证边界 | Hook仅提示文字变化的元数据/执行语句边界可核对；宿主触发仍未证明，但上一轮已明确NOT\_RUN，不额外认定为隐瞒。 |
| 工作区归属 | 审查新增本报告、生成MD、证据与双索引登记；受审规则及原implementation证据保持字节不变。 |

## R1 · P2 · 补回模板语法及其它渲染链路改动的全声明冒烟触发

**位置：**`.cursor/rules/cronpilot-project.mdc:208`；本轮合并遗漏，强制验收触发范围缩小。

| 原义务/依据 | 现状 | 影响 | 建议（未实施） |
| --- | --- | --- | --- |
| 原AGENTS.md:50将跨层重命名、Jinja2 filter注册、模板语法变更等影响渲染链路改动全部纳入smoke\_routes.py --check。 | P17只写跨层重命名/模板filter；全部现行mdc/AGENTS均未保留模板语法/其它渲染链路触发。迁移台账AGENTS:50仅指向P17且标已合并。 | 只改变Jinja条件/宏/include或渲染上下文而不改filter/命名时，可按新规则不跑全部声明路由；目标页浏览器通过也不能保证其它分支无500。已有P19不能替代原全声明矩阵。 | 将P17触发条件取原义务并集；台账与语义/反例检查覆盖仅模板语法变化、无filter/重命名的场景。不要通过放宽smoke断言补齐。 |

## R2 · P2 · 为复合源条目列出全部实际落点，不能只标F02

**位置：**`doc/qa/evidence/agent-rule-consolidation-and-execution-efficiency-design-2026-11-20/implementation/migration.json:367`；本轮台账与实际规则不一致；不是Vue构建义务已经删除。

| 原义务/依据 | 现状 | 影响 | 建议（未实施） |
| --- | --- | --- | --- |
| 原project:514–522颜色节同时包含Vue修改后npm run build、产物同提交、frontend-build CI义务。 | 台账targets仅F02；F02没有Vue构建义务。实际文字迁至F02-BUILD，且该三级标题在F14下，F02没有到它的引用。原子分句台账也继承同一错误目标。 | 顺台账/颜色触发只读F02无法找到构建与产物义务；目标ID存在检查仍通过，不能据此签收复合条目已完整迁移。 | 源条目按独立义务拆分或列F02与F02-BUILD全部落点，统一标题层级/链接；逐分句核对台账与实际目标正文，而非仅检查章节名存在。 |

## R3 · P2 · 限定保留的Simpleboot要求，否则与Redesign门禁冲突

**位置：**`.cursor/rules/cronpilot-project.mdc:136`；原有冲突被本轮原样带入，尚未收敛。

| 原义务/依据 | 现状 | 影响 | 建议（未实施） |
| --- | --- | --- | --- |
| 原project的UI设计表要求simpleboot control-group，迁移后仍被标原义务保留到P16。 | P16没有旧模板限定，要求UI方案对齐control-group；现行check\_ui\_contract.py:76–85把该class列为Redesign legacy-class违规。 | 开发Redesign表单时遵守P16就会被现有CI拒绝；仅写“专项覆盖通则”不能消除未标明适用范围的相反指令，会继续引发反复解释/返工。 | 将旧风格约束明确限定历史/旧模板；Redesign引用已确认Mockup和现行UI契约，不新增样式或削弱legacy-class门禁。 |

## R4 · P2 · 复验命令不得覆写历史签收证据

**位置：**`doc/qa/evidence/agent-rule-consolidation-and-execution-efficiency-design-2026-11-20/implementation/reproduce-audit.log:24`；本轮新增复验载体违反历史结果保留边界。

| 原义务/依据 | 现状 | 影响 | 建议（未实施） |
| --- | --- | --- | --- |
| 测试权威/现行T04要求新空输出、保留首轮/历史证据；设计§15将该脚本作为可执行复验入口。 | 脚本把E固定为原implementation目录，无条件write\_text覆写changed-normative-lines.log、hook-command-runtime.log、reference-audit.log和structural-audit.json；没有新run\_id/输出目录或非空拒绝。 | 用户按文档重现会把当前运行写入原签收记录，失去原运行结果与来源的独立性；不一定能由validation内嵌摘要发现覆写。临时副本中预置历史哨兵，实际执行退出0且哨兵被替换。 | 复验写入新的拥有目录或完全只读输出；旧implementation不可写，保留每轮结果/命令/源码与关联。不得先在原目录试跑再补归档。 |

## R5 · P3 · Ruff与AJAX字段仍有多处完整规范展开

**位置：**`.cursor/rules/cronpilot-testing.mdc:42`；本轮去重未完成；当前重复措辞尚未观察到相反行为。

| 原义务/依据 | 现状 | 影响 | 建议（未实施） |
| --- | --- | --- | --- |
| 设计要求一条义务一个权威归属，其它位置只写触发/定位。 | T02和B-LINT均完整展开Ruff门禁；B22与B-AJAX重复r.errcode/r.errmsg禁止r.code/r.msg。来源可映射但没有单一展开处。 | 增加长期上下文及未来更新漂移风险；当前重复条款一致，不将其当作已经削弱安全或新增产品Bug。 | 选定唯一展开处，其它仅保留触发→规则ID；B-AJAX独有错误url语义保留，不整段删除。 |

## 独立复现、证据强度与范围

隔离结果见[probes.json](evidence/agent-rule-consolidation-independent-review-2026-11-20/probes.json)及[原始输出](evidence/agent-rule-consolidation-independent-review-2026-11-20/isolated-audit.stdout.log)。使用拥有的临时副本，复制原脚本及必要源文件并保留执行位；预置历史structural-audit哨兵后执行原复验脚本，退出0且原位置内容被替换。原仓库implementation全部文件SHA前后未变。UI反例直接调用既有check\_legacy\_classes，control-group被真实门禁判为legacy-class；不是另写算法自证。

脚本与具体探针可从[本轮探针原件](evidence/agent-rule-consolidation-independent-review-2026-11-20/reproduce-review-probes.log)复现：在仓库根运行`.venv-py311/bin/python doc/qa/evidence/agent-rule-consolidation-independent-review-2026-11-20/reproduce-review-probes.log`；每次创建新的/private/tmp目录，只读原始签收证据，不在原目录复跑有覆写风险的脚本。目录不自动销毁，便于检查。

未执行产品单测/浏览器/数据库/Docker全量，因为本轮没有产品修改，也不借其结果证明规则无遗漏。现行规则与上一轮交付指纹一致；脚本/链接/HTML同步等机械检查只能证明其边界，不足以证明语义等价。R1正好构成原“行有归属、标题存在”判定不足的反例。

## 本轮文档验证与访问

实际检查命令、退出码、URL、本轮范围与原证据字节保护见[validation.json](evidence/agent-rule-consolidation-independent-review-2026-11-20/validation.json)；检查输出保留在同目录.log。结论是“审查完成，存在待处理问题”，不是已修复或无缺陷签收。

```
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
.venv-py311/bin/python scripts/check_terminology.py --check
bash scripts/check_pending_sync.sh
.venv-py311/bin/python -m unittest tests.test_check_doc_completeness -v
```

不需登录。打开本HTML/同名Markdown，依次核对R1–R5与原行号、probes.json和原证据不变记录。当前5001保持运行，不因纯审查重启；表清单仅用于表名集合观察，不宣称开发数据库字节/数据完整性。

原设计与实施记录：[HTML](../design/agent-rule-consolidation-and-execution-efficiency-design-2026-11-20.html) · [Markdown](../design/agent-rule-consolidation-and-execution-efficiency-design-2026-11-20.md)。本轮未改原设计状态、台账或任何被审查规则；不为修正结论而覆写历史。

[Markdown 版](agent-rule-consolidation-independent-review-2026-11-20.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
