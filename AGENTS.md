# CronPilot — Agent 指南

## 入口与不可省略边界

- 先读 `.cursor/rules/cronpilot-project.mdc`；修改前按任务风险主动读取下列专项（含跨文件依赖）。不能假定客户端自动加载mdc，也不能只按后缀判断适用。
- 正式设计与明确确认后实施；修复同批七要素复盘；必需验收不能由静态/HTTP或历史证据代签。流程唯一展开处：project P05–P19。
- 不操作开发/生产测试资源，不清理他人工作；不擅自提交。Seed admin不可被任何主体停用，Session缺版本键必须失效，角色/Scope与编辑范围外保护不能因精简规则削弱。
- 所有 Git 远端操作由用户亲自执行，包括只读查询。Agent 每次交接须说明操作理由，并提供准确、可直接执行的命令。权限与交接要求见 project P15-GIT。
- 只处理本轮已授权差量；进度与依赖下一步从权威页读取，不把旧路线或历史首期白名单当新授权。

## 触发→规则定位

- 项目定位、设计七要素/确认/父Demo、API假设、变更纪律、交付与浏览器：`.cursor/rules/cronpilot-project.mdc`。
- 测试/验收、资源/清理、源码与结果、真实边界、证据复用：`.cursor/rules/cronpilot-testing.mdc`；权威 `doc/qa/测试质量与验收规范.html`；现行操作入口 `tests/README.md`。
- 编辑/局部更新：`.cursor/rules/cronpilot-edit-contract.mdc`；权威 `doc/arch/编辑与局部更新开发规范.html`。资料-only零组DML/Token/认证版本副作用；真实MySQL与浏览器义务按源规范。
- Python/模型/枚举/配置/API/安全与D2窄例外：`.cursor/rules/cronpilot-backend.mdc`。先读API/Import实际实现，再写调用；新增枚举须查全部消费点。
- 任意文件最小diff、模板/JS/CSS/表单/弹窗/键盘/DOM/Mockup交互：`.cursor/rules/cronpilot-format-guard.mdc`；Redesign CSS按归属树，jQuery同步加载。
- HTML/MD、索引、Demo落盘、复盘载体、截图/证据与对外交付URL：`.cursor/rules/cronpilot-documentation.mdc`。审查/评估必须doc HTML+生成MD+双索引，不能仅交聊天/Canvas。
- RBAC/Scope/Session、种子保护及侧边栏/受限角色正反回归：`.cursor/rules/rbac.mdc`。login/has_perm/三角色始终启用，禁止rbac_enable旁路。
- v4.3.0已确认Python3.10–3.11支持政策、N3统一入口拒绝、分批验收与唯一状态：`doc/design/v4.3.0-release-blocker-closure-design-2026-12-01.html`；旧3.8/3.9矩阵是历史，不代签当前支持。
- 启动/部署、版本与发布资产：`.cursor/rules/cronpilot-release-deploy.mdc`；API字段变更的Breaking Change义务见backend；不自动发布。

## 执行时读取

- 状态与决定：project P-E1；调查与决策重开：P-E2；一次启动和有界等待：P-E3；验证依赖与失效：testing T04。仅在状态变化更新对应设计中的唯一执行状态，不重复维护第二份台账。
- 当前命令从tests/README、对应专项门禁与安装/部署指南读取；列出本轮义务矩阵再执行，不为清单多处出现重复启动同一验证。
- 进度：`doc/交付状态与路线图.html`；依赖：`doc/deps/依赖升级RFC.html`；编号：`doc/需求编号与缩写规范.html`。写全OPT/Tier/Phase/DEC，不混编号。
- 本次收敛设计、逐项迁移与证据：`doc/design/agent-rule-consolidation-and-execution-efficiency-design-2026-11-20.html`。旧规则义务按迁移台账定位到当前唯一归属；遇到新冲突先确认明确覆盖关系，不按日期自行选弱规则。

- 五项审查修复历史（工具已退役）：`doc/design/agent-rule-five-findings-repair-design-2026-11-20.html`；原台账与implementation/migration-overlay.json仅作历史溯源，原件只读保留。旧reproduce-audit.log禁止在真实仓库执行（会覆写旧证据）；退役依据与源码归档见`doc/design/test-and-gate-rationalization-design-2026-11-16.html#minimal-retirement-checklist`。

- RV1/RV2历史批准范围：`doc/design/agent-rule-revision-rv1-rv2-integration-design-2026-11-23.html`；其revision-plan、固定规范集合及T-EDIT/README后像仅用于该批历史溯源，不再要求当前规则匹配旧pin，也不代签当前批准或验收。现行义务按当前规则与tests/README.md执行。
