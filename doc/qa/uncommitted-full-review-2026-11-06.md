# 未提交代码与文档全面审查（2026-11-06）

> HTML 版：[uncommitted-full-review-2026-11-06.html](uncommitted-full-review-2026-11-06.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 未提交代码与文档全面审查

日期：2026-11-06（Asia/Shanghai） · rev.3 · 当前：新一轮全面审查及独立Bugbot均未发现可确认的新缺陷，当前结论与验证见[§5](#current-review)。F2/P3已修正，F1仅为未确认、未实施调度草案的设计建议，不是当前实现缺陷或阻断项；未commit。范围为本轮开始时全部未提交代码和文档，包括未跟踪文件；不扩展成全仓历史业务审计。

## 版本记录

rev.3：用户要求重新全面review并进行Bugbot；独立运行一次Bugbot，覆盖新增B2 URL/Q1/next、B1、测试、证据及文档，未发现新finding。新增§5记录本轮实际98项相关测试、86条路由及全仓文档门禁结果，保留§1～4历史记录。

rev.2：根据用户澄清，明确F1属于未确认调度草案建议；按“评估并修复P3”要求回写F2处理结果。修正范围、预防检查与七项复盘见[计划§8](../design/request-id-implementation-plan-2026-11-05.html#p3-correction)，原始问题描述与原审查验证保留。

rev.1：审查Request ID公共实现、测试、证据工具、发布说明、设计与调度架构文档；包含独立Bugbot子代理审查与主代理复核。当时记录1项P2设计问题、1项P3文档问题，未发现可确认的当前运行时代码缺陷。

## 交付契约

只读审查现有业务实现；新增本报告及索引登记，不改变源码、认证、数据库配置或原始证据。运行测试使用隔离内存数据库，不重启或停止用户服务。本报告不表示生产代理、合作方、多进程轮转或后续浏览器传播已验收。

## 1. 原审查发现及当前处理状态

### F1 · 未确认草案的设计建议（原标P2）· 策略漂移后未决调度操作没有安全退出路径

**位置：**[调度操作设计§6.5](../design/scheduling-operation-state-machine-2026-11-04.html#technical-operations)，HTML第193行；关联第170、177–178行。这是尚未实施设计中的矛盾，不是已发生的线上故障。

**触发顺序：**周期任务保存调度目标后，应用明确失败，原写已安全结束，实际Job不匹配原目标；随后时区或调度策略变化。§6.5禁止按原快照补做，要求改用新ID提交新目标；但§6.2禁止存在未解决记录时提交新调度目标，§6.3又只允许一次性自然终态执行close。

**后果：**verify无法确认不匹配的旧目标，retry因策略漂移不能补做，record无成功依据，close因周期任务不符合条件，新ID又被未解决记录拒绝。该任务即使没有旧写风险，也无法继续修改配置或下线。当前稿没有规定“明确失败且安全结束”本身会解除准入，不能靠推测某个失败状态自动终结填补这一缺口。

**建议：**在旧写已确定结束、原目标未达成的条件下，定义可审计的失败终结或被新目标替代规则，保留历史失败事实，并写清哪些新动作可进入。补充“周期任务应用失败→策略漂移→核实不匹配→明确新目标/下线”的状态迁移及验收；不能仅放宽所有未知写入的close。

### F2 · P3 · 当前验收清单仍混入已失效的历史门禁和测试状态

**当前状态：已修正文档并复验。**计划§5已分开当前入口、拟新增文件和历史门禁；现行测试文件状态已对齐。下文保留修复前问题与复现，不代表当前仍失败；结果及七项复盘见[计划§8](../design/request-id-implementation-plan-2026-11-05.html#p3-correction)。

**位置：**[实施计划§5](../design/request-id-implementation-plan-2026-11-05.html#validation)，HTML第66–74行，关联第84–85行。§7已登记B1验收完成，但§5仍把verify\_rev10\_contract.py列为“本轮可执行”，并称包括tests/test\_request\_tracking.py在内的测试“当前尚未创建”。

**实际复现：**`.venv-py311/bin/python doc/qa/evidence/request-id-coverage-2026-11-05/verify_rev10_contract.py`退出1，首先在第26行的`assert '版本：rev.10' in text`失败；当前主设计已是rev.11。tests/test\_request\_tracking.py实际存在，本轮已成功运行。

**影响与边界：**§5后文已经解释冻结源码预期漂移，因此不把旧工具失败报成协议缺陷，也不认定原历史结果无效。问题在于当前可执行入口仍与历史说明混列，第三方按现行清单复验会立即失败，且文件状态与§7矛盾。此次失败首先是版本断言，不应误记为已验证了源码SHA拒绝分支。

**建议：**将冻结版本命令和原计划文字明确移入历史适用范围，当前验收入口引用现行测试和归档验证器。保留旧脚本/快照，不靠刷新SHA或删除断言追绿。

## 2. 审查覆盖与不重复报告的事项

- 检查app/\_\_init\_\_.py、logging\_config.py、request\_tracking.py的接收协议、UUID规范化、双来源冲突、作用域恢复、最终WSGI头部、摘要、重复Cookie、缓存、OpenAPI及日志故障处理；对照新增四个测试模块和现行设计。
- 检查归档验证器的正向控制、目标原因/对象校验、真实守卫移除、严格源树预检与普通/优化Python行为。默认PASS只认证归档三类守卫，不是当前应用完整回归。
- 核对新增/修改的设计、QA、证据、架构、发布说明及索引；区分历史修复前结果、当前实施结果、未实施方案及后续批次。
- 既有Session保存/完成信号收尾问题已由当前WSGI实现及测试覆盖，不重复报旧F1；旧负例误判已有正式归档入口替代，不把旧脚本作为现行成功门禁。
- B2～B8尚未实施不是本轮Bug；双worker轮转风险已有记录，仍是发布/部署前风险，不作为本轮新发现。
- 调度草案复用X-Request-Id做业务身份与当前纯追踪协议不同，但草案顶部明确独立讨论、未确认实施；本报告不将它误报为当前API行为变化。

## 3. 补测边界与限制

故障注入表明，在Flask的session\_interface.open\_session中抛异常时，可形成500但无Request ID/缓存头/摘要，因为before\_request尚未执行。默认Cookie后端未发现普通请求可触发该异常的路径，故仅记覆盖边界，不列正式缺陷。若将来引入远程Session后端，须补请求上下文创建失败测试，并决定是否扩大入口覆盖范围。

本轮未运行全量业务测试、Docker/MySQL集成、黄金路径、生产代理或真实合作方验证；未重新执行可能覆盖历史输出的HTTP证据脚本，未把旧截图当本轮浏览器结果。现行改动没有前端模板/布局变更，本轮不宣称浏览器整链已经贯通。

## 4. 本轮实际验证命令与结果

```
.venv-py311/bin/python -m unittest tests.test_request_tracking tests.test_request_tracking_final_response tests.test_request_tracking_integration tests.test_request_id_evidence_guards -q
# 53 tests, OK（含刻意注入的收尾异常日志）
.venv-py311/bin/python -m unittest tests.test_logging_format tests.test_import_smoke tests.test_check_doc_completeness -q
# 16 tests, OK；与上组共69项
.venv-py311/bin/python -O -m unittest tests.test_request_id_evidence_guards -q
# 18 tests, OK；是重复优化模式验证，不另计18项独立测试
TEST_DATABASE_URL=sqlite:///:memory: CRONPILOT_SCHEDULER_ENABLED=false .venv-py311/bin/python scripts/smoke_routes.py --check
# 86 routes, 86 passed, 0 failed
.venv-py311/bin/ruff check app/ scripts/verify_request_id_evidence.py tests/test_request_tracking.py tests/test_request_tracking_final_response.py tests/test_request_tracking_integration.py tests/test_request_id_evidence_guards.py
# All checks passed!
.venv-py311/bin/python scripts/verify_request_id_evidence.py
# PASS；archived B0 guards, positive control + 3 negative cases, 133 source objects
sqlite3 datas/job_log.sqlite '.tables'
# 18张开发库表保留
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
bash scripts/check_pending_sync.sh
git diff --check
# 文档登记、链接、HTML/Markdown同步、pending与空白检查通过；新增本报告后再次执行
```

F1为设计规则逐项推演，尚无待实施状态机可供执行；不要把此结论称为运行测试失败。F2命令退出1是审查发现的复现结果，不影响上述69项测试通过事实。最终报告新增后文档门禁结果见本轮聊天工具输出。

**当前处理状态：**F2/P3文档修正与验证见计划§8；F1留待未确认调度方案的后续讨论，不改方案、不作为当前实现阻断项。上述§4保留原审查的实际运行结果，后续文档修正不重写原历史验证；未commit或进行生产操作。

## 5. 当前全面审查与Bugbot结果（rev.3）

**结论：主代理与独立Bugbot本轮均未发现可确认的新缺陷。**本次只审查、追加报告及更新索引摘要，未修复业务代码、修改既有测试/历史证据或commit。已修P3不重复报；未确认调度草案不作为当前实现阻断。下列结果不能表述为“生产无风险”或“全部业务已验收”。

### 5.1 重点覆盖

- B1公共接收/UUID规则、WSGI最终头部、单次摘要、ContextVar恢复、日志故障、缓存及OpenAPI，重新检查现行源码和测试。
- B2 URL工具的scheme/host/有效端口、相对路径与挂载前缀、路由及method匹配、资源豁免、签名显式跳过、非法输入和日志故障；trace\_url仅为显式调用的追踪附加工具，不是任意redirect授权器。
- 七个Q1映射入口：副本过滤、多值/空值、args-first和旧to\_dict首值语义、业务request\_id及CSRF等字段保留、原请求映射不变。
- 三个认证装饰器、登录成功/待审核/限流/错误及CSRF分支：完整next编码、安全目标检查与顶层载体清理；没有误将本批next修正称作B4完整认证链传播。
- 发布说明、主设计、实施计划、B2实施报告及证据相互核对；B2交付汇总中的8个源码/测试SHA与当前文件匹配。设计中的未知/未实施边界和历史故障输出保留，不将它们误当当前失败。
- 计划§8的防漂移检查及3个专属原因反例实际通过。P3当时的并发B2文档缺失只属于历史运行结果；本轮完整文档门禁已经通过，不将它当作仍开放问题。

### 5.2 本轮实际命令与结果

```
.venv-py311/bin/python -m unittest tests.test_request_tracking tests.test_request_tracking_final_response tests.test_request_tracking_integration tests.test_request_id_evidence_guards tests.test_request_tracking_urls tests.test_request_tracking_urls_integration tests.test_logging_format tests.test_import_smoke tests.test_check_doc_completeness -q
# 87 tests, OK
.venv-py311/bin/python -m unittest tests.test_safe_redirect -q
# 11 tests, OK；与上组共98项不同测试
TEST_DATABASE_URL=sqlite:///:memory: CRONPILOT_SCHEDULER_ENABLED=false .venv-py311/bin/python scripts/smoke_routes.py --check
# 86 routes, 86 passed, 0 failed
.venv-py311/bin/ruff check app/ scripts/verify_request_id_evidence.py tests/test_request_tracking*.py tests/test_request_id_evidence_guards.py
# All checks passed!
.venv-py311/bin/python scripts/verify_request_id_evidence.py
# archived B0 guards PASS；133 source objects；不认证当前业务行为
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
bash scripts/check_pending_sync.sh
git diff --check
# 文档登记/链接/同步、pending与空白门禁通过
sqlite3 datas/job_log.sqlite '.tables'
# 18表保留
```

独立Bugbot另行执行82项相关测试全部通过，并检查Ruff与全仓文档门禁；这些重复运行不计入上述98项。故障注入测试输出预期错误日志，但最终unittest为OK。主代理实际重跑的命令与Bugbot分别记录，不把历史截图或对方结果冒称本轮主代理浏览器验收。

### 5.3 剩余边界

本轮未执行全量业务测试、Docker/MySQL集成、黄金路径或真实合作方/代理验收；未新增UI或改动实现，不重启服务。B3～B8仍按计划未实施；多worker文件轮转风险及open\_session故障注入覆盖边界保持前述记录。本轮只审查现行业务代码/文档，不认证生产拓扑及缓存/日志吞吐。审查报告通过本地/docs提供，HTML与Markdown可访问。

[Markdown 版](uncommitted-full-review-2026-11-06.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
