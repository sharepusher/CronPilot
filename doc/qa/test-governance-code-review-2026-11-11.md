# CronPilot全仓测试与文档代码审查 · 2026-11-11

> HTML 版：[test-governance-code-review-2026-11-11.html](test-governance-code-review-2026-11-11.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 全仓测试与文档代码审查

rev.1 · 2026-11-11 · 审查启动于2026-11-10，覆盖当前工作树（含未提交实现）。状态：审查报告；规范改进方案待用户确认。

后续实施（2026-11-11）：测试治理B1/B2已获用户授权实施并形成[专用验收与复盘](test-governance-b1-b2-delivery-2026-11-11.html)。以下保留原审查基线和历史运行记录，不反向改写为当前源码的新验收。

## 版本记录

rev.1：全量建立测试/验证脚本/HTML文档清单，代码对照、检查器反例校准、隔离执行及治理方案。当前验证结果以第6节实际输出为准。

## 审查交付契约

| 对象 | 证据和责任边界 |
| --- | --- |
| 源码/测试/文档 | 以source-manifest记录HEAD及文件SHA；HTML为源，Markdown为镜像。归档证据不得冒称当前运行。 |
| 认证和资源 | 审查用隔离副本、CI内存配置、已安装运行时；默认禁用自动探测HTTP测试。不使用用户开发库作数据夹具。 |
| 结论 | 确认问题须有源码定位/触发/影响；风险候选和未运行能力单独标记。无覆盖率实测，不给虚构百分比。 |
| 交付物 | 本报告、完整机器清单、运行日志、反例、待确认设计；文档入口无需业务登录。业务/CI/生效规则未修改。 |

## 1. 结论

**测试体系有较强的业务回归基础，但“测试通过”与“具备交付保证”之间仍有明确缺口；优先修正判定器与CI接入，再治理文档及夹具。**权限矩阵、会话撤销、局部编辑、零DML/Token/认证版本副作用、提交未知、历史文案兼容及请求关联协议值得保留。没有证据支持批量删减测试，也不建议为了专业化全面迁移pytest。

准确性：发现可复现的错误放行和测试对象脱离生产。合理性：Mock与静态门禁有合适用途，但不能替代真实边界。必要性：按业务不变量、故障历史和消费边界保留，按唯一断言价值决定合并。专业性：需完善独立基线、正反校准、环境隔离、跳过统计、契约溯源及证据时效。

## 2. 覆盖范围与审查深度

清点104个Python测试文件，AST与实际discover均为1289个方法；未发现重复加载的测试定义。另有4份JS测试、57份脚本入口/验证库、439份既有HTML源文档，其中307份匹配测试相关引用/名称；54份文档目录中的Python归档探针单独列账。HTML和Markdown不算两套测试。本轮新增文档不反向加入启动基线统计。

**深度分级：**所有Python测试已扫描AST、断言、依赖、夹具/跳过模式并进行隔离执行；所有HTML做引用扫描。高风险与现行入口人工追踪，结果列于下节。逐方法的每项业务预期、所有历史设计全文、所有外部后端/浏览器组合尚未逐项独立验证。全量清单覆盖不等于全量语义证明；“保留”是必要性处置，非全部正确背书。表中重点关联标记是后续核查维度，并非每个模块都已确认对应缺陷。

原始清单：[逐文件](evidence/test-governance-audit-2026-11-10/test-files.json) · [逐方法及断言调用](evidence/test-governance-audit-2026-11-10/test-methods.json) · [实际加载ID](evidence/test-governance-audit-2026-11-10/discovery.json) · [脚本](evidence/test-governance-audit-2026-11-10/script-inventory.json) · [全部HTML](evidence/test-governance-audit-2026-11-10/document-inventory.json) · [归档探针](evidence/test-governance-audit-2026-11-10/archived-probe-inventory.json) · [源码基线](evidence/test-governance-audit-2026-11-10/source-manifest.json)。

## 3. 确认发现与处置

P1：可能系统性削弱关键门禁，优先实施；P2：确定的局部盲区/表达或维护问题。这里的级别评估测试保证风险，不等于已确认同级线上业务事故。

### F01 · P1 · 视觉基线在待测版本上自动重建，比较失去独立参考

**定位：**`.github/workflows/visual-regression.yml:61`；当前 `tests/visual_regression/baseline/.platform` 为 stale。

**事实与影响：**CI 对非 linux 标记先执行当前源码截图，再与当前页面比较。本次改坏页面也可能成为本次基线。缺失/跨平台基线需要明确审批和独立生成，不能在阻断任务中静默接受。

**证据边界：**源码确认；未运行云端 Actions。

**处置：**保留视觉比较，拆出受控基线更新；基线记录环境与提交，PR 比较只读。

### F02 · P1 · 正向 HTTP 用例接受 403，不能证明携有效令牌后通过保护层

**定位：**`tests/test_cron_ops_integration.py:194`；`tests/test_cron_ops_integration.py:234`

**事实与影响：**两条用例允许 200/400/403，仅在 200 时检查正文。本轮给两条真实测试方法注入 403，均正常返回。CSRF 错误契约应从真实实现读取；不能用允许任意拒绝替代正向成功。

**证据边界：**最小反例已复现；不是本轮向真实业务服务发送请求。

**处置：**验证登录身份、目标可见性与精确业务结果；分别覆盖缺/错/有效令牌，拒绝路径断言目标未写入且执行器未调用。

### F03 · P2 · 视觉脚本缺页面身份断言，且部分截图和尺寸变化可能被放行

**定位：**`scripts/capture_visual_baseline.py:117`；`scripts/compare_visual_regression.py:52`

**事实与影响：**截图前未要求响应状态、最终URL和业务标记；默认种子 admin 访问 /cron\_add 按权限应被拒，仍可截下错误页。捕获脚本 1/12 页成功即返回成功；图像比较裁到共有区域，新增底部黑色区域反例差异为0。

**证据边界：**部分成功与尺寸裁剪两项反例已复现；错误页风险由代码/角色契约确认，未重跑真实视觉矩阵。

**处置：**预置合适角色和确定性数据；逐页验证身份/状态/标记；完整场景集；尺寸变化独立失败，不裁掉内容。

### F04 · P1 · 自动发现覆盖 Python，未覆盖 JS 行为及大部分真实浏览器/后端专项

**定位：**`.github/workflows/unit-tests.yml:61`；`.github/workflows/frontend-build.yml:35`

**事实与影响：**四份 tests/js/\*.cjs 未被 workflow 调用；visual workflow 路径也不含 app/static/js。HTTP 两模块在无服务的 CI 中按环境跳过；MySQL、Redis 真服务能力没有从 unit discover 获得保证。前端构建验证产物新鲜度，不能代表行为测试。

**证据边界：**检查全部 workflow 与主验收入口；未读取远程必需检查配置，不能断言 GitHub 分支保护实际已配置。

**处置：**保留 discovery；加入 JS 自动命令、明确 HTTP/浏览器专用 job、双后端与 Redis 按变更风险要求执行；可选任务与必需任务分开。

### F05 · P2 · 孤儿冲突复现被转为 skip，缺陷演示混入回归门禁

**定位：**`tests/test_cron_persistence.py:228`

**事实与影响：**测试先直接删除模型并断言残留关系，再在复现冲突后 skip；用 assertRaises(Exception) 接受任意异常。该路径不等同当前产品下线入口，不能据此宣称产品下线存在同一缺陷，也不能把 skip 当作已防护。

**证据边界：**首轮运行已实际得到该 skip。

**处置：**明确测试目的：旧结构缺陷演示移到有日期的证据；当前回归经支持的产品入口检查关系/历史保留契约。若测试模型语义，使用精确 IntegrityError 并陈述预期。

### F06 · P2 · NoOp 兜底用例测试的是测试文件内复制的类

**定位：**`tests/test_metrics.py:57`；`app/metrics.py:99`

**事实与影响：**测试内重新定义 \_NoOp 后调用，生产兜底类即使损坏仍不影响这些用例。对无异常调用的导入兼容测试本身是合理的；问题在于被测对象不是生产实现。

**证据边界：**逐行对照生产和测试，无产品代码变更。

**处置：**保留兼容性意图，在子进程中强制依赖缺失并实际加载生产模块，检查各导出对象链式调用；隔离指标注册与环境变量。

### F07 · P2 · 冒烟的必需正文检查对空正文失效

**定位：**`scripts/smoke_routes.py:294`

**事实与影响：**当要求标记但 body 为空，分支不会失败。最小反例 \_check\_result(200,(200,),空串,必需标记,...) 返回通过。宽松状态集合可服务于无500冒烟，但不能被称为业务写入或认证成功验收。

**证据边界：**最小反例已复现；路由现有86项通过只证明其当前断言。

**处置：**空正文与缺标记一律失败；为检查器提供正控及错误状态/空内容/错误页面的否定校准。

### F08 · P2 · 现行测试入口与指南漂移，且文档完整性检查不验证可执行命令

**定位：**`tests/README.md:26`；`scripts/verify_all.sh:102`；`.cursor/rules/cronpilot-project.mdc:180`

**事实与影响：**README仍写旧框架与删除任务流程，并指向不存在的 doc 根层旧路径；主入口帮助称P0；规范称浏览器测试缺失，已有自动化浏览器脚本。发布资产已实施设计引用不存在的 tests.test\_extract\_release\_notes，实际在 test\_release\_asset。缺模块引用清单中另有未实施设计和历史建议，不能全按缺陷修。

**证据边界：**全部HTML引用扫描；现行入口/测试指南/相关设计人工核对。

**处置：**当前测试手册统一入口；历史记录保留时间；计划中的命令标 planned；检查现行可执行文档引用的模块/类/方法可发现。

### F09 · P2 · 测试隔离规则与现有持久化用例冲突，分层设计存在技术误因

**定位：**`AGENTS.md:90`；`doc/design/集成测试分层策略-2026-09.html:41`

**事实与影响：**禁止连接开发库的目标正确，但一概内存库与已有临时文件库/MySQL专项不一致。内存SQLite也能复现行ID复用、唯一约束和ALTER；本轮反例已证明复用和补列。文件库的必要性应建立在跨连接/重开、WAL、锁及持久化边界，而非把内存库视为不真实的引擎。

**证据边界：**内存最小反例与夹具代码核对。

**处置：**内存保持默认；为确需文件/真服务的场景设置受控资源所有权、连接前断言、清理和允许边界。与已有编辑契约源规范对齐，未经确认不推广其待实施部分。

### F10 · P2 · 总验收脚本清理外部进程，且跳过被计入通过

**定位：**`scripts/verify_all.sh:44`；`scripts/verify_all.sh:134`

**事实与影响：**清理会停止本地服务并执行 docker compose down，即使并非本次创建、即使 local-only；黄金路径因端口受限跳过仍计为ok。此次未执行总脚本，以免影响用户环境。

**证据边界：**源码审查；未触发清理动作。

**处置：**运行清单记录资源所有权，仅清理本次创建资源；PASS/FAIL/SKIP/NOT\_RUN/ERROR独立统计，必需验证跳过不能满足交付。

### F11 · P2 · 测试名称及夹具边界可能被误读为真实认证、并发或端到端能力

**定位：**`tests/test_api_scope_e2e.py:57`；`tests/test_cron_run_now.py:67`；`scripts/verify_request_id_browser.py:23`

**事实与影响：**scope\_e2e直接设置请求Scope并调用服务、patch调度器，属于服务/DB集成。手工Flask注册蓝图的用例没有经过工厂认证钩子；部分旧会话夹具也缺user\_id/auth\_version。多数并发用例是顺序模拟并发值或注入异常，能锁定逻辑但不证明真实双连接锁。Request ID部分browser脚本默认读取归档而非控制浏览器；另有真实Playwright脚本，不能概称没有E2E。

**证据边界：**核对调用链/夹具/真实工厂新增用例及浏览器工具。

**处置：**保留有价值的低层测试，给其声明真实边界；安全路径补工厂级缺键/错版本/角色/Scope；锁能力用真实独立连接并校准探针。

五项检查器反例见 [结果](evidence/test-governance-audit-2026-11-10/negative-probes.json)及[复现实验](evidence/test-governance-audit-2026-11-10/negative-probes.py)。SQLite反例见[输出](evidence/test-governance-audit-2026-11-10/memory-counterexample.json)。反例是有意构造的验证器输入，不是本轮对生产端进行故障注入。

## 4. 应保留的有效实践与不能误判的事项

- 会话缺auth\_version、版本不匹配、一次性bump幂等已有明确用例；不重复提为“完全缺失”。
- 用户编辑检查关系DML、认证版本、Token、缓存及审计；不是只验证最终字段值。测试锁探针已有否定校准，可作为其他验证器参考。
- Request ID真实工厂用例设置内存连接守卫、禁止外联/调度器启动，显式关闭CSRF旁路；证据工具验证错误原因和主体，并覆盖优化Python运行。应复用原则，不复制特定批次业务。
- import与NoOp兼容性以“无异常”为预期，方法体没有直接assert并不自动等于无效。38项无直接断言候选含辅助方法断言、生产调用无异常契约；不可按静态计数删除。
- 静态颜色/架构/API路径/表单名称门禁成本低且目的清楚；保留并限定其保证。Fake Redis能验证分支和Token比较，但其set忽略EX，不能证明真实TTL/Lua/跨进程互斥。
- 历史设计标待确认、命令拟新增，模块不存在可以是合理状态；静态检测12处缺模块引用已逐项分类：7处计划、4处历史预防建议、1处现行漂移，详见[分类清单](evidence/test-governance-audit-2026-11-10/document-reference-candidates.json)。已实施发布设计的旧命令则可确认漂移，实际覆盖位于test\_release\_asset。
- 局部编辑/调度状态机尚待确认设计不因本轮审查而变成已实施；引用其验收目标时须保持原状态。

## 5. 逐文件必要性与后续动作

每项保留独立契约；后续合并须证明输入分区、边界、否定路径与失败诊断不丢失。下表包含全部Python测试文件，方法明细在机器清单；未建议无证据删除。

| 文件/实际目的 | 方法 | 测试边界 | 必要性及处置 | 重点关联 |
| --- | --- | --- | --- | --- |
| `tests/test_ajax_form_guard.py` 静态门禁：Redesign js-ajax-form 必须配对 js-ajax-submit。 | 4 | 结构/架构静态契约 | 成本低且有明确架构约束，保留；禁止作为DOM运行或完整功能证据 | F07 / F11 |
| `tests/test_api_path_guard.py` 静态门禁：模板中硬编码的 /api/ 路径必须在实际路由中存在。 | 1 | 结构/架构静态契约 | 成本低且有明确架构约束，保留；禁止作为DOM运行或完整功能证据 | F07 / F11 |
| `tests/test_api_scope_e2e.py` L2 persistent-DB integration tests for API /api/cron scope persistence. | 5 | 认证授权/安全策略 | 必要；保留正反路径。鉴权工厂、DB状态、拒绝副作用须单列，不仅检查200 | F02 / F08 / F11 |
| `tests/test_api_scope_min.py` API 层最小 Scope 止损（见 doc/RBAC与群组权限管理评审报告.html）。 | 13 | 认证授权/安全策略 | 必要；保留正反路径。鉴权工厂、DB状态、拒绝副作用须单列，不仅检查200 | F02 / F08 / F11 |
| `tests/test_api_scope_s6.py` S6：用户级 API Token + 自动过期 + Scope 隔离。 | 53 | 认证授权/安全策略 | 必要；保留正反路径。鉴权工厂、DB状态、拒绝副作用须单列，不仅检查200 | F02 / F08 / F11 |
| `tests/test_b1_execution_status.py` B1 执行状态机单元测试（OPT-P1-01 Phase B1）。 | 39 | 触发执行/调度安全 | 必要；保留状态与失败路径。Mock边界外的HTTP/JobStore/Redis行为需专项 | F04 / F11 |
| `tests/test_b2_timeout_config.py` B2 per-task timeout\_sec 配置单元测试 | 14 | 超时配置/校验 | 保留类型与范围边界；与触发传输测试共同覆盖配置可达，不以静态属性代替消费 | F08 / F11 |
| `tests/test_check_conf_production.py` 契约入口：test\_rejects\_memory\_sqlite、test\_accepts\_file\_sqlite | 4 | 交付/文档/配置门禁 | 保留；输入正控、否定原因、执行环境前置条件独立验证；静态存在性不是运行效果 | F08 / F10 |
| `tests/test_check_doc_completeness.py` Regression tests for the doc index structure gate. | 4 | 交付/文档/配置门禁 | 保留；输入正控、否定原因、执行环境前置条件独立验证；静态存在性不是运行效果 | F08 / F10 |
| `tests/test_check_terminology.py` Regression tests for the business terminology gate. | 13 | 交付/文档/配置门禁 | 保留；输入正控、否定原因、执行环境前置条件独立验证；静态存在性不是运行效果 | F08 / F10 |
| `tests/test_check_ui_contract.py` Unit tests for scripts/check\_ui\_contract.py | 33 | 交付/文档/配置门禁 | 保留；输入正控、否定原因、执行环境前置条件独立验证；静态存在性不是运行效果 | F08 / F10 |
| `tests/test_codex_runtime.py` 契约入口：test\_shell\_syntax、test\_offline\_check\_does\_not\_require\_network | 3 | 交付/文档/配置门禁 | 保留；输入正控、否定原因、执行环境前置条件独立验证；静态存在性不是运行效果 | F08 / F10 |
| `tests/test_config_keys.py` Guard tests: conf.ini.example keys must actually reach runtime config. | 2 | 交付/文档/配置门禁 | 保留；输入正控、否定原因、执行环境前置条件独立验证；静态存在性不是运行效果 | F08 / F10 |
| `tests/test_cron_edit_apply.py` 契约入口：test\_success\_does\_not\_query\_jobstore、test\_uncertain\_exception\_queries\_and\_accepts\_confirmed\_target | 15 | 编辑/事务/并发 | 高价值保留；保护有效差异、范围外数据、提交未知与副作用；锁保证另验真连接 | F09 / F11 |
| `tests/test_cron_edit_baseline.py` Exercise the actual baseline command and detect injected observable regressions. | 6 | 编辑/事务/并发 | 高价值保留；保护有效差异、范围外数据、提交未知与副作用；锁保证另验真连接 | F09 / F11 |
| `tests/test_cron_edit_concurrency.py` 并发编辑契约：有效差异、原始基线与数据库版本条件。 | 22 | 编辑/事务/并发 | 高价值保留；保护有效差异、范围外数据、提交未知与副作用；锁保证另验真连接 | F09 / F11 |
| `tests/test_cron_edit_noop.py` 验证无变更的实际 SQL/事务/外部副作用，以及真实变化不被误吞。 | 18 | 编辑/事务/并发 | 高价值保留；保护有效差异、范围外数据、提交未知与副作用；锁保证另验真连接 | F09 / F11 |
| `tests/test_cron_edit_status.py` 编辑任务不得默认把暂停态改成运行中。 | 2 | 编辑/事务/并发 | 高价值保留；保护有效差异、范围外数据、提交未知与副作用；锁保证另验真连接 | F09 / F11 |
| `tests/test_cron_execution_transport.py` Task trigger transport contract: a first-hop redirect is a failed run. | 3 | 触发执行/调度安全 | 必要；保留状态与失败路径。Mock边界外的HTTP/JobStore/Redis行为需专项 | F04 / F11 |
| `tests/test_cron_ops_integration.py` Redesign Dashboard 任务操作全链路集成测试。 | 7 | 真实HTTP操作/CSRF | 必要；优先收紧正向断言、确认身份与响应；创建任务后遵守隔离资源清理 | F02 / F04 / F10 |
| `tests/test_cron_persistence.py` L2 persistent-DB integration tests for cron CRUD lifecycle. | 5 | 持久化集成 | 保留真实持久化契约；把孤儿冲突skip分离为明确目的的场景 | F05 / F09 |
| `tests/test_cron_run_now.py` 任务列表「立即执行」接口。 | 11 | 触发执行/调度安全 | 必要；保留状态与失败路径。Mock边界外的HTTP/JobStore/Redis行为需专项 | F04 / F11 |
| `tests/test_cron_schedule_display.py` 契约入口：test\_every\_five\_minutes、test\_seconds\_expression\_is\_preserved | 9 | 触发执行/调度安全 | 必要；保留状态与失败路径。Mock边界外的HTTP/JobStore/Redis行为需专项 | F04 / F11 |
| `tests/test_cron_status_apply_d2.py` 真实 JobStore 下验证启停结果、同目标重试和版本冲突。 | 6 | 编辑/事务/并发 | 高价值保留；保护有效差异、范围外数据、提交未知与副作用；锁保证另验真连接 | F09 / F11 |
| `tests/test_cron_status_logging_d2.py` 日志故障不能反向撤销已完成的真实调度操作。 | 1 | 编辑/事务/并发 | 高价值保留；保护有效差异、范围外数据、提交未知与副作用；锁保证另验真连接 | F09 / F11 |
| `tests/test_cron_timeout_types.py` 共享规范化必须接受真实 Schema 的 int 输出，拒绝非法类型而非截断。 | 5 | 触发执行/调度安全 | 必要；保留状态与失败路径。Mock边界外的HTTP/JobStore/Redis行为需专项 | F04 / F11 |
| `tests/test_cronpilot_sign.py` 签名函数测试：直接加载模块，避免 import app 触发 Flask/APScheduler 初始化。 | 2 | 触发执行/调度安全 | 必要；保留状态与失败路径。Mock边界外的HTTP/JobStore/Redis行为需专项 | F04 / F11 |
| `tests/test_csrf.py` OPT-P0-11 CSRF unit tests (bypass disabled). | 8 | 认证授权/安全策略 | 必要；保留正反路径。鉴权工厂、DB状态、拒绝副作用须单列，不仅检查200 | F02 / F08 / F11 |
| `tests/test_csrf_integration.py` CSRF 全链路集成测试（requests.Session，不依赖浏览器）。 | 4 | 认证授权/安全策略 | 必要；保留正反路径。鉴权工厂、DB状态、拒绝副作用须单列，不仅检查200 | F02 / F08 / F11 |
| `tests/test_dashboard_next_run.py` 下次执行 / 有效 crontab 与 APScheduler CronTrigger 对齐。 | 6 | 展示/查询/工具逻辑 | 保留；验证边界值、空值、旧数据、Scope与结果语义。按消费链补充高层验证 | F08 / F11 |
| `tests/test_dashboard_partial.py` OPT-P1-17: Test AJAX partial refresh for v2 dashboard filters. | 4 | 展示/查询/工具逻辑 | 保留；验证边界值、空值、旧数据、Scope与结果语义。按消费链补充高层验证 | F08 / F11 |
| `tests/test_dashboard_stats_stability.py` Tests: Dashboard stats should NOT vary with display filters. | 5 | 展示/查询/工具逻辑 | 保留；验证边界值、空值、旧数据、Scope与结果语义。按消费链补充高层验证 | F08 / F11 |
| `tests/test_doc_image_assets.py` 契约入口：test\_valid\_content\_addressed\_asset\_passes、test\_real\_data\_uri\_fails\_but\_explanatory\_text\_does\_not | 3 | 交付/文档/配置门禁 | 保留；输入正控、否定原因、执行环境前置条件独立验证；静态存在性不是运行效果 | F08 / F10 |
| `tests/test_ensure_business_tables.py` 契约入口：test\_backend\_detection、test\_alter\_ddl\_is\_sqlite\_and\_mysql\_compatible | 13 | 数据库迁移/兼容 | 必要；已有内存补列和Fake SQL捕获保留，MySQL语法与真实事务另行验证 | F04 / F09 |
| `tests/test_exec_logs_partial.py` OPT-P1-18: Test AJAX partial refresh for v2 execution logs filters. | 6 | 展示/查询/工具逻辑 | 保留；验证边界值、空值、旧数据、Scope与结果语义。按消费链补充高层验证 | F08 / F11 |
| `tests/test_execution_context_executor.py` 契约入口：test\_passes\_current\_run\_time\_to\_worker\_only | 1 | 触发执行/调度安全 | 必要；保留状态与失败路径。Mock边界外的HTTP/JobStore/Redis行为需专项 | F04 / F11 |
| `tests/test_execution_observability_contract.py` B0 / R3 observability contract gate. | 11 | 触发执行/调度安全 | 必要；保留状态与失败路径。Mock边界外的HTTP/JobStore/Redis行为需专项 | F04 / F11 |
| `tests/test_execution_tracer.py` 契约入口：test\_emits\_epoch\_millisecond\_event\_with\_incrementing\_sequence、test\_emits\_run\_id\_for\_strong\_parent\_link | 4 | 触发执行/调度安全 | 必要；保留状态与失败路径。Mock边界外的HTTP/JobStore/Redis行为需专项 | F04 / F11 |
| `tests/test_form_name_guard.py` 静态门禁：cron\_add/cron\_edit 表单的 name 属性必须与 CronFormValidator.vue 的选择器一致。 | 2 | 结构/架构静态契约 | 成本低且有明确架构约束，保留；禁止作为DOM运行或完整功能证据 | F07 / F11 |
| `tests/test_ghost_job_cleanup.py` Tests for OPT-P0-20: ghost job cleanup and retire flow hardening. | 10 | 触发执行/调度安全 | 必要；保留状态与失败路径。Mock边界外的HTTP/JobStore/Redis行为需专项 | F04 / F11 |
| `tests/test_id_autoincrement.py` Database-owned ID allocation regression tests (OPT-P0-21). | 3 | 数据库ID分配 | 保留数据库自分配契约；结合显式残留/ID复用场景，避免把内存限制当引擎差异 | F05 / F09 |
| `tests/test_id_generator.py` tests/test\_id\_generator.py — 50-bit ID 生成器测试（OPT-P0-21）。 | 10 | ID编码/唯一性 | 保留生成器位宽与边界契约；算法单元不替代跨进程/持久化唯一性 | F11 |
| `tests/test_import_smoke.py` Import 冒烟测试：确保所有 Blueprint 路由模块可成功 import。 | 9 | 生产模块导入兼容 | 必要且低成本；无异常即该用例契约，不按缺assert删除 | F11 |
| `tests/test_job_health.py` OPT-P2-13 job\_health 写路径单测。 | 12 | 展示/查询/工具逻辑 | 保留；验证边界值、空值、旧数据、Scope与结果语义。按消费链补充高层验证 | F08 / F11 |
| `tests/test_job_log_detail_integration.py` 执行记录详情页端到端渲染测试。 | 13 | 展示/查询/工具逻辑 | 保留；验证边界值、空值、旧数据、Scope与结果语义。按消费链补充高层验证 | F08 / F11 |
| `tests/test_job_log_display.py` 契约入口：test\_status\_from\_http\_code、test\_status\_from\_error\_content | 5 | 展示/查询/工具逻辑 | 保留；验证边界值、空值、旧数据、Scope与结果语义。按消费链补充高层验证 | F08 / F11 |
| `tests/test_job_log_id.py` 执行记录 trace\_id 必填（与触发请求 / add\_log 可追溯）。 | 3 | 展示/查询/工具逻辑 | 保留；验证边界值、空值、旧数据、Scope与结果语义。按消费链补充高层验证 | F08 / F11 |
| `tests/test_job_log_outcome.py` 契约入口：test\_http\_502\_default\_fail、test\_http\_502\_disabled | 19 | 展示/查询/工具逻辑 | 保留；验证边界值、空值、旧数据、Scope与结果语义。按消费链补充高层验证 | F08 / F11 |
| `tests/test_job_log_outcome_filter.py` OPT-P1-01c outcome 筛选。 | 9 | 展示/查询/工具逻辑 | 保留；验证边界值、空值、旧数据、Scope与结果语义。按消费链补充高层验证 | F08 / F11 |
| `tests/test_job_log_retention.py` 契约入口：test\_legacy\_delete\_entry\_points\_are\_non\_destructive | 1 | 展示/查询/工具逻辑 | 保留；验证边界值、空值、旧数据、Scope与结果语义。按消费链补充高层验证 | F08 / F11 |
| `tests/test_lifecycle_logging.py` 任务链路日志完整性 — 新增字段与日志覆盖验证。 | 21 | 执行链路日志契约 | 保留运行字段与生命周期；静态检查与真实执行结果分层 | F11 |
| `tests/test_logging_format.py` 日志格式契约测试：验证 JSON 字段与 timestamp ISO-8601 合规性。 | 3 | 日志序列化契约 | 保留JSON和时间格式；与脱敏及真实sink输出分别验证 | F11 |
| `tests/test_login_limiter.py` OPT-P0-13: 登录防暴破限流器单元测试。 | 9 | 认证授权/安全策略 | 必要；保留正反路径。鉴权工厂、DB状态、拒绝副作用须单列，不仅检查200 | F02 / F08 / F11 |
| `tests/test_logout_csrf.py` Tests for logout CSRF protection (S1 + S2 security fix). | 2 | 认证授权/安全策略 | 必要；保留正反路径。鉴权工厂、DB状态、拒绝副作用须单列，不仅检查200 | F02 / F08 / F11 |
| `tests/test_mapped_model_guard.py` Phase D2：datas/model 须使用 Mapped / mapped\_column（SA 2.0 声明式）。 | 1 | 结构/架构静态契约 | 成本低且有明确架构约束，保留；禁止作为DOM运行或完整功能证据 | F07 / F11 |
| `tests/test_metrics.py` Tests for app/metrics.py — Prometheus metric declarations. | 11 | 可观测性 | 保留导入兼容；替换复制类自测，补真实兜底与指标输出断言 | F06 |
| `tests/test_operation_log.py` 契约入口：test\_action\_label、test\_build\_cron\_diff | 15 | 操作审计归属/数据 | 必要；保持操作者、成功/失败和数据写入观察；提交后失败另层验证 | F11 |
| `tests/test_oplog_audit_partial.py` OPT-P1-19: Test AJAX partial refresh for v2 operation log and audit logs. | 10 | 展示/查询/工具逻辑 | 保留；验证边界值、空值、旧数据、Scope与结果语义。按消费链补充高层验证 | F08 / F11 |
| `tests/test_orm_legacy_guard.py` 静态门禁：禁止 app/ 回潮 ORM Legacy API（Phase C）。 | 8 | 结构/架构静态契约 | 成本低且有明确架构约束，保留；禁止作为DOM运行或完整功能证据 | F07 / F11 |
| `tests/test_overdue_detection.py` Unit tests for \_compute\_overdue\_map() overdue detection logic. | 12 | 展示/查询/工具逻辑 | 保留；验证边界值、空值、旧数据、Scope与结果语义。按消费链补充高层验证 | F08 / F11 |
| `tests/test_p0_phase_a.py` Phase A (P0) 回归测试：不依赖真实 MySQL，使用内存/SQLite。 | 41 | 触发执行/调度安全 | 必要；保留状态与失败路径。Mock边界外的HTTP/JobStore/Redis行为需专项 | F04 / F11 |
| `tests/test_pagination.py` Phase A0：Query Contract（PageQuery / PaginationResult / paginate\_select）。 | 13 | 展示/查询/工具逻辑 | 保留；验证边界值、空值、旧数据、Scope与结果语义。按消费链补充高层验证 | F08 / F11 |
| `tests/test_qa_image_migration.py` 契约入口：test\_preserved\_mapping\_passes、test\_missing\_mapping\_fails | 5 | 交付/文档/配置门禁 | 保留；输入正控、否定原因、执行环境前置条件独立验证；静态存在性不是运行效果 | F08 / F10 |
| `tests/test_rbac_global_scope_assignment.py` RBAC 全局 Scope、批量反馈与审批列表读取边界测试（S0 / B0 / R2-0）。 | 81 | 认证授权/安全策略 | 必要；保留正反路径。鉴权工厂、DB状态、拒绝副作用须单列，不仅检查200 | F02 / F08 / F11 |
| `tests/test_rbac_phase.py` 契约入口：test\_login\_get\_renders、test\_seed\_admin\_login\_redirects\_to\_next | 64 | 认证授权/安全策略 | 必要；保留正反路径。鉴权工厂、DB状态、拒绝副作用须单列，不仅检查200 | F02 / F08 / F11 |
| `tests/test_rbac_postcommit_boundary.py` Real commit, default expiration, and real scope cache fault regressions. | 5 | 编辑/事务/并发 | 高价值保留；保护有效差异、范围外数据、提交未知与副作用；锁保证另验真连接 | F09 / F11 |
| `tests/test_rbac_scope.py` OPT-P2-12 Resource Scope 单测。 | 31 | 认证授权/安全策略 | 必要；保留正反路径。鉴权工厂、DB状态、拒绝副作用须单列，不仅检查200 | F02 / F08 / F11 |
| `tests/test_redesign_sidebar.py` OPT-P1-16 Redesign Sidebar — 角色权限导航回归测试。 | 12 | 认证授权/安全策略 | 必要；保留正反路径。鉴权工厂、DB状态、拒绝副作用须单列，不仅检查200 | F02 / F08 / F11 |
| `tests/test_registration.py` OPT-P1-07 用户注册审批单元测试。 | 80 | 认证授权/安全策略 | 必要；保留正反路径。鉴权工厂、DB状态、拒绝副作用须单列，不仅检查200 | F02 / F08 / F11 |
| `tests/test_registration_dual_write.py` 契约入口：test\_concrete\_groups\_write\_normalized\_csv\_and\_relations、test\_global\_request\_has\_marker\_and\_zero\_relations | 4 | 认证授权/安全策略 | 必要；保留正反路径。鉴权工厂、DB状态、拒绝副作用须单列，不仅检查200 | F02 / F08 / F11 |
| `tests/test_registration_request_groups.py` 契约入口：test\_concrete\_groups\_are\_trimmed\_sorted\_and\_deduplicated、test\_global\_requires\_admin\_and\_cannot\_mix\_specific\_groups | 14 | 认证授权/安全策略 | 必要；保留正反路径。鉴权工厂、DB状态、拒绝副作用须单列，不仅检查200 | F02 / F08 / F11 |
| `tests/test_registration_scope_benchmark.py` R2-2E2 隔离性能验收脚本的防护性自测。 | 4 | 性能验证器自测 | 保留专用资源拒绝、真值矩阵与计划检查；性能阈值不替代功能契约 | F09 / F10 |
| `tests/test_release_asset.py` 契约入口：test\_build\_is\_deterministic\_rewrites\_links\_and\_validates、test\_runtime\_files\_preserve\_git\_bytes\_and\_pagination\_renders | 11 | 交付/文档/配置门禁 | 保留；输入正控、否定原因、执行环境前置条件独立验证；静态存在性不是运行效果 | F08 / F10 |
| `tests/test_release_publish_workflow.py` Execute the actual privileged publish shell against a stateful fake GitHub CLI. | 16 | 交付/文档/配置门禁 | 保留；输入正控、否定原因、执行环境前置条件独立验证；静态存在性不是运行效果 | F08 / F10 |
| `tests/test_repositories_phase_b.py` Phase B：views 列表路径不得直接调用 paginate\_select（须经 Repository）。 | 1 | 结构/架构静态契约 | 成本低且有明确架构约束，保留；禁止作为DOM运行或完整功能证据 | F07 / F11 |
| `tests/test_request_id_evidence_guards.py` Real guard causality and CLI semantics; no app, database or scheduler imports. | 18 | 请求关联协议/传输 | 保留；工厂/纯函数/JS/浏览器证据各自分层，补CI接入与范围声明 | F04 / F11 |
| `tests/test_request_trace_auth.py` B4b real-factory authentication chains; memory-only DB and no outbound I/O. | 9 | 请求关联协议/传输 | 保留；工厂/纯函数/JS/浏览器证据各自分层，补CI接入与范围声明 | F04 / F11 |
| `tests/test_request_trace_b4a.py` B4a real route/service tests with the existing memory-only fixture guard. | 9 | 请求关联协议/传输 | 保留；工厂/纯函数/JS/浏览器证据各自分层，补CI接入与范围声明 | F04 / F11 |
| `tests/test_request_trace_forms.py` B3 real routes and service writes, isolated memory DB and inert scheduler seam. | 6 | 请求关联协议/传输 | 保留；工厂/纯函数/JS/浏览器证据各自分层，补CI接入与范围声明 | F04 / F11 |
| `tests/test_request_trace_run_now.py` B5a real HTTP factory/auth/scope with a labeled, non-network execution boundary. | 5 | 请求关联协议/传输 | 保留；工厂/纯函数/JS/浏览器证据各自分层，补CI接入与范围声明 | F04 / F11 |
| `tests/test_request_tracking.py` B1 protocol/lifetime/fault contract. No development database or scheduler. | 16 | 请求关联协议/传输 | 保留；工厂/纯函数/JS/浏览器证据各自分层，补CI接入与范围声明 | F04 / F11 |
| `tests/test_request_tracking_final_response.py` Final-header regression tests; isolated Flask, no DB/network/scheduler. | 15 | 请求关联协议/传输 | 保留；工厂/纯函数/JS/浏览器证据各自分层，补CI接入与范围声明 | F04 / F11 |
| `tests/test_request_tracking_integration.py` Real factory/auth/CSRF/schema/spec checks with a memory-only connection guard. | 4 | 请求关联协议/传输 | 保留；工厂/纯函数/JS/浏览器证据各自分层，补CI接入与范围声明 | F04 / F11 |
| `tests/test_request_tracking_urls.py` B2 transport helpers; Flask contexts only, no database or scheduler. | 14 | 请求关联协议/传输 | 保留；工厂/纯函数/JS/浏览器证据各自分层，补CI接入与范围声明 | F04 / F11 |
| `tests/test_request_tracking_urls_integration.py` B2 actual factory routes, memory-only database and forbidden scheduler/network. | 4 | 请求关联协议/传输 | 保留；工厂/纯函数/JS/浏览器证据各自分层，补CI接入与范围声明 | F04 / F11 |
| `tests/test_requirements_timezone_contract.py` 契约入口：test\_pytz\_pin\_matches\_and\_satisfies\_croniter\_6\_floor | 1 | 交付/文档/配置门禁 | 保留；输入正控、否定原因、执行环境前置条件独立验证；静态存在性不是运行效果 | F08 / F10 |
| `tests/test_run_inspector_presenter.py` 契约入口：test\_url\_display\_redacts\_every\_query\_value\_and\_userinfo、test\_viewer\_url\_strips\_query\_entirely | 13 | 展示/查询/工具逻辑 | 保留；验证边界值、空值、旧数据、Scope与结果语义。按消费链补充高层验证 | F08 / F11 |
| `tests/test_safe_redirect.py` Tests for app.rbac.safe\_redirect — open redirect prevention (P0-2). | 11 | 认证授权/安全策略 | 必要；保留正反路径。鉴权工厂、DB状态、拒绝副作用须单列，不仅检查200 | F02 / F08 / F11 |
| `tests/test_scheduler_db.py` Tier 3 前置：scheduler\_db / 去 records。 | 3 | 触发执行/调度安全 | 必要；保留状态与失败路径。Mock边界外的HTTP/JobStore/Redis行为需专项 | F04 / F11 |
| `tests/test_secret_key.py` OPT-P0-10: production SECRET\_KEY fail-fast. | 5 | 认证授权/安全策略 | 必要；保留正反路径。鉴权工厂、DB状态、拒绝副作用须单列，不仅检查200 | F02 / F08 / F11 |
| `tests/test_single_task_lock.py` OPT-P0-09: Redis task lock acquire/release (atomic SET NX EX + token Lua). | 5 | 触发执行/调度安全 | 必要；保留状态与失败路径。Mock边界外的HTTP/JobStore/Redis行为需专项 | F04 / F11 |
| `tests/test_status_postcommit_snapshot.py` Status retry snapshots must not read expired ORM state after commit. | 11 | 编辑/事务/并发 | 高价值保留；保护有效差异、范围外数据、提交未知与副作用；锁保证另验真连接 | F09 / F11 |
| `tests/test_tag_scope.py` Tests for tag CRUD scope enforcement (S3 security fix). | 9 | 认证授权/安全策略 | 必要；保留正反路径。鉴权工厂、DB状态、拒绝副作用须单列，不仅检查200 | F02 / F08 / F11 |
| `tests/test_task_groups.py` OPT-P1-11：task\_groups / tags / task\_tags 数据模型与迁移测试。 | 12 | 关系模型/迁移 | 保留唯一性和关系持久化；模型与Scope服务各自边界明确 | F09 / F11 |
| `tests/test_timestamp_utils.py` tests/test\_timestamp\_utils.py — datas/utils/times.py 百毫秒 BIGINT 工具函数测试。 | 46 | 展示/查询/工具逻辑 | 保留；验证边界值、空值、旧数据、Scope与结果语义。按消费链补充高层验证 | F08 / F11 |
| `tests/test_ui_mode.py` Tests for ui\_mode context processor (OPT-P2-14 S0). | 11 | 展示/查询/工具逻辑 | 保留；验证边界值、空值、旧数据、Scope与结果语义。按消费链补充高层验证 | F08 / F11 |
| `tests/test_user_edit_browser_harness_guard.py` Negative guards for the isolated browser verifier (all DBs in memory). | 11 | 编辑/事务/并发 | 高价值保留；保护有效差异、范围外数据、提交未知与副作用；锁保证另验真连接 | F09 / F11 |
| `tests/test_user_edit_change_set.py` RBAC 用户编辑 U1：签名快照、规范化与写前意图契约。 | 39 | 编辑/事务/并发 | 高价值保留；保护有效差异、范围外数据、提交未知与副作用；锁保证另验真连接 | F09 / F11 |
| `tests/test_user_edit_lock_release_guard.py` Lock-release observations must precede framework cleanup; SQLite is not a lock oracle. | 16 | 编辑/事务/并发 | 高价值保留；保护有效差异、范围外数据、提交未知与副作用；锁保证另验真连接 | F09 / F11 |
| `tests/test_user_edit_mysql_guard.py` P1-B: reject unsafe resources before any DDL or fixture writes. | 9 | 编辑/事务/并发 | 高价值保留；保护有效差异、范围外数据、提交未知与副作用；锁保证另验真连接 | F09 / F11 |
| `tests/test_user_edit_scope_projection.py` R5: partial form values must never replace full user authorization. | 10 | 编辑/事务/并发 | 高价值保留；保护有效差异、范围外数据、提交未知与副作用；锁保证另验真连接 | F09 / F11 |
| `tests/test_user_edit_sqlite_boundary.py` Memory-only guards for SQLite request-owned write admission and failure phases. | 14 | 编辑/事务/并发 | 高价值保留；保护有效差异、范围外数据、提交未知与副作用；锁保证另验真连接 | F09 / F11 |
| `tests/test_user_reactivation.py` OPT-P0-22：停用用户同名覆盖启用 — B1 回归测试（内存库）。 | 19 | 会话撤销/重新激活 | 高价值保留缺版本键、错版本、一次性bump与身份保持；维持旧Cookie否定夹具 | F09 / F11 |
| `tests/test_version_consistency.py` Regression tests for version and published-release-note consistency. | 9 | 版本与发布文档门禁 | 保留版本/Unreleased一致性；与实际发布资产/命令可达分层 | F08 |

## 6. 实际执行与限制

**最终隔离全量：**退出0；1289项，1264通过、25跳过，零失败/错误，514.412秒。见[完整日志](evidence/test-governance-audit-2026-11-10/full-final.log)、[结构化摘要](evidence/test-governance-audit-2026-11-10/full-summary.json)及[逐项跳过](evidence/test-governance-audit-2026-11-10/skipped-tests.json)。

```
SKIP_INTEGRATION=1 /Users/summer/projects/opensource/CronPilot/.venv-py311/bin/python -m unittest discover -s tests -p 'test_*.py' -v
# cwd: /private/tmp/cronpilot-test-governance-audit-20261110
# Ran 1289 tests in 514.412s
# OK (skipped=25)
```

跳过来源：11条显式禁用实时HTTP，13条缺少jq的发布shell，1条孤儿冲突演示。完整运行未覆盖这些能力。对其余实际执行测试的通过结论限定当前断言，不抵消本报告确认的检查器盲区。

应用、测试、脚本、规则和workflow与审查启动指纹一致，见[源码稳定性](evidence/test-governance-audit-2026-11-10/review-source-stability.json)。JS重跑原始输出见[命令/退出码/日志索引](evidence/test-governance-audit-2026-11-10/js-results.json)。

首次隔离运行：1289项，2失败、6错误、25跳过；[原始日志](evidence/test-governance-audit-2026-11-10/full-initial.log)保留。6错误来自副本未复制Git元数据；1失败来自副本无venv而触发安装联网；1失败来自新增JSON清单原样技术标识触发术语门禁。已补齐只读依赖/复制Git快照并保持JSON解码内容不变；这些不是产品缺陷，不能抹去首轮结果。技术标识JSON转义仅改变序列化，解码后方法ID保持一致；未扩大术语门禁豁免。

86条路由冒烟通过，见[日志](evidence/test-governance-audit-2026-11-10/routes.log)；全部4份JS测试通过，覆盖10组请求上下文、4组模态、1组资料取消、5组立即执行。没有实际浏览器I/O，不能加称20个E2E用例。

未运行真实MySQL/Redis、Docker发布/安装、完整真实浏览器矩阵、线覆盖率或大规模mutation测试。明确设置SKIP\_INTEGRATION=1，因此11条实时HTTP用例未运行；不把跳过计入通过。不为审查调用会停止其他服务的verify\_all。

## 7. 规范与流程方案

完整候选规范、角色责任、分批验收与回滚见[测试质量规范与流程治理设计](../design/test-governance-process-design-2026-11-11.html)。先修门禁判定，再接入JS/HTTP，随后按高风险边界增强；保留unittest和现有隔离保障，禁止单纯增加规范条目而不提供验证落点。

## 8. 审查准备调整复盘

**定位：**本轮审查副本缺Git/venv及生成清单的术语误报。**根因：**复制环境只考虑应用数据隔离，未把源码对象查询与运行时选择纳入前置条件。**测试漏洞：**启动全量前未跑环境前置探针。**修正：**仅补齐临时副本依赖元数据；技术标识使用等价JSON转义且验证解码前后一致，无业务或CI改动。**防护验证：**最终重新discover执行，保留首轮与最终日志；新前置探针已在实际隔离根运行通过，见[输出](evidence/test-governance-audit-2026-11-10/environment-preflight.log)。**同类排查：**检查归档输出、源码路径、JS/路由调用边界。**预防方案：**新增审查专用前置探针 `doc/qa/evidence/test-governance-audit-2026-11-10/environment-preflight.py`，在拟运行的副本根执行 `.venv-py311/bin/python doc/qa/evidence/test-governance-audit-2026-11-10/environment-preflight.py` 校验Git对象、版本与已安装依赖；此探针只读且不创建环境。资源目标和CI自动接入仍由治理设计B1/B3实施，不将本次证据工具称为已上线门禁。

## 9. 参考依据与复验入口

标准库discover通过导入模块收集用例，skip独立记录，参见[Python 3.11 unittest官方文档](https://docs.python.org/3.11/library/unittest.html)。视觉基线应在可比较环境独立维护，自动等待的页面断言有助于避免截图早于就绪，参见[Playwright视觉比较](https://playwright.dev/docs/test-snapshots)和[断言文档](https://playwright.dev/docs/test-assertions)。这些原则不要求迁移现有Python Playwright至JS runner。

本次HTML↔Markdown、HTML索引登记、跨文档链接、索引结构4项回归、术语、pending-sync和git diff --check已通过；实际输出见[门禁记录](evidence/test-governance-audit-2026-11-10/document-gates.json)。审查与方案HTML已通过真实浏览器打开，四个HTML/Markdown URL均HTTP200。纯文档交付不重启业务进程，保持原服务；文档无需登录。

```
http://127.0.0.1:5001/docs/qa/test-governance-code-review-2026-11-11.html
http://127.0.0.1:5001/docs/qa/test-governance-code-review-2026-11-11.md
http://127.0.0.1:5001/docs/design/test-governance-process-design-2026-11-11.html
http://127.0.0.1:5001/docs/design/test-governance-process-design-2026-11-11.md
```

复验：打开报告§3查看源码定位/反例，§5查看全部模块，§6核对实际与跳过；打开设计§3审阅候选条款，§5–6审阅分批和验收。期望：能区分“审查已交付”和“规范方案待确认”，不会读成治理已实施。

Agent自证：最终全量退出0；源码稳定性非文档变化为空；开发库表清单仍有18张表；登录入口200。没有向现有服务发送业务写入、重置用户密码或启动现有调度任务。

[Markdown版](test-governance-code-review-2026-11-11.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
