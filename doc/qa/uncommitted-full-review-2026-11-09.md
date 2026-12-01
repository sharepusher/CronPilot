# 未提交代码与文档全面审查及Bugbot（2026-11-09）

> HTML 版：[uncommitted-full-review-2026-11-09.html](uncommitted-full-review-2026-11-09.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 未提交代码与文档全面审查及Bugbot

2026-11-09 · rev.2 · 当前结论：F1组件边界已复现，但真实用户路径未复现，可用环境也未证明bfcache命中，产品可达性未证实；不作为已确认产品P2阻断。未改业务、未commit。

## 版本记录

rev.2：按用户要求进行真实路径论证，[实验结果与口径校准复盘](request-id-restore-reachability-2026-11-09.html)记录正常返回、慢联想返回和缓存能力对照；原P2降为组件边界候选，保留以下原始源码分析及合成证据，不将本次未复现当作跨浏览器无问题证明。

rev.1：重新审查B1/B2及新增B3、测试、验收脚本和文档；独立运行一次Bugbot，当时将组件窗口标为P2。此前[11月6日审查](uncommitted-full-review-2026-11-06.html#current-review)保留其当时范围和结论，不替代本轮新增B3的审查结果。

## 审查契约与结论

主代理和独立Bugbot复现了同一组件窗口；后续真实用户路径及对照见新增实验报告，当前仅作为防御性边界候选。以下分析和验证结果保留原审查版本的范围，不认证后续工作区更新。未确认且未实施的调度状态机草案仅保留原设计建议，不作为当前实现阻断；已修P3不重复报告。

## F1 · 组件边界候选（原标P2）· 等待恢复轮换时仍接受新请求

**当前处置：**正常返回操作应支持；本次真实浏览器取消了旧fetch并重新GET表单，新查询使用新ID。因缓存能力对照也未命中，跨浏览器可达性仍待证实；暂不改业务、不阻断交付。详见[实测结论](request-id-restore-reachability-2026-11-09.html#conclusion)。

**位置：**`app/static/js/request-trace.js:89–93`，关联80–86、95–99、120–121行。`rotate`在busy非零时只设置pending；`capture`没有识别pending，仍用state.ctx创建快照并递增busy。

**复现前提：**表单恢复时仍有一个未释放的旧发送持有，例如标签联想；pageshow.persisted要求轮换到新动作上下文，但旧持有延迟结束。在此期间，用户再次联想或提交。实际页面的标签fetch和公共Ajax提交都直接调用capture；公共Ajax的按钮loading只防其自身重复提交，不会因为标签fetch未结束而阻止首次提交。

1. 初始化表单种子T，调用held=capture(form)，模拟尚未完成的旧发送。
2. 触发合成pageshow.persisted：轮换被推迟，pending=true。
3. 旧发送尚未释放时调用fresh=capture(form)：fresh.ctx.id仍是T，生成数为0；POST Header和结果URL继续为T。
4. held.finish后也不轮换，因为fresh增加了busy。直到fresh.finish才生成U；fresh的发送/结果导航快照已经固定为旧T。

**影响：**恢复后的新动作可与恢复前操作合并为同一追踪片段，违背恢复轮换及独立动作隔离合同。连续新联想还可进一步推迟轮换。该缺陷影响相关性元数据，不表示权限绕过、重复业务写入或业务幂等失效。

**证据边界：**主代理与Bugbot均独立执行了真实生产JS模块，使用现有测试的fake DOM与合成恢复事件复现。尚未证明真实浏览器发生“带未完成请求的bfcache命中”，不得将本结论描述为已观察到的真实缓存事故。现有浏览器验收已声明真实返回路径发生新GET，恢复事件另为合成；本报告保留该准确区分。

**测试遗漏：**现有7组JS中的恢复测试只覆盖“恢复→释放全部旧持有→再次capture”。它断言旧快照不变，却没有在pending窗口新增capture，因此全绿不排除此问题。原浏览器生命周期fixture同样先held.finish再检查新种子。

**修正方向：**明确pending期间新发送的准入策略，或将新动作ctx与旧发送快照独立管理；旧请求仍用原T，新动作必须拿到U或等待安全轮换。不能只让capture返回null，因为当前公共Ajax遇到null仍会继续降级发送，原action也可能仍带T。需补“旧持有未释放→恢复→新联想/提交→旧持有结束→新提交结果导航”的测试及相应浏览器事件级验收。此处只建议，不实现。

### 可复现命令

```
node doc/qa/evidence/uncommitted-review-2026-11-09/probe_pending_restore.cjs
# FINDING_REPRODUCED
# capture_after_restore: oldId=T, newCaptureId=T, generated=0
# old_request_finished: seed=T, generated=0
# new_request_finished: seed=U, generated=1, frozenNewCaptureId=T
```

[复现脚本](evidence/uncommitted-review-2026-11-09/probe_pending_restore.cjs) · [观察结果与源码SHA](evidence/uncommitted-review-2026-11-09/pending-restore.json)。脚本退出0表示成功复现问题，不是修复验收通过；不访问浏览器、数据库或网络。

## 2. 全面审查覆盖

- B1请求ID解析、双载体冲突、HTTP/执行字段隔离、ContextVar恢复、最终WSGI头部与摘要、缓存及日志故障隔离。
- B2 URL同源/端口/相对路径/资源与签名边界、七个Q1副本映射、原业务ID和CSRF保留、认证装饰器及各登录next分支。
- B3服务器表单种子、模板作用域、jQuery同步/defer顺序、WeakMap逐表单上下文、data-action缓存、POST/GET载体、标签fetch、preflight/防重/结果事件、快照与恢复轮换。
- Python/实际JS模块测试、内存浏览器fixture、HTTP和文件日志验收器、六类专属原因反例、源码指纹、发布说明、主设计/计划/新B3设计与已有QA记录。
- 同批次当前状态与历史证据的适用范围：B4～B8未实施、无JS原生POST返回原JSON、真实返回GET和合成pageshow区别、scheduler接缝与真实外部执行区别。

## 3. 本轮实际验证

```
.venv-py311/bin/python -m unittest tests.test_request_trace_forms tests.test_request_tracking tests.test_request_tracking_final_response tests.test_request_tracking_integration tests.test_request_tracking_urls tests.test_request_tracking_urls_integration tests.test_safe_redirect tests.test_request_id_evidence_guards tests.test_logging_format tests.test_import_smoke tests.test_ajax_form_guard tests.test_check_doc_completeness -q
# 108 tests, OK；故障注入中的错误日志为预期输出
node tests/js/test_request_trace.cjs
# 7 production JS invariant groups PASS
TEST_DATABASE_URL=sqlite:///:memory: CRONPILOT_SCHEDULER_ENABLED=false .venv-py311/bin/python scripts/smoke_routes.py --check
# 86 routes, 86 passed, 0 failed
.venv-py311/bin/ruff check app/ scripts/verify_request_id_browser.py scripts/verify_request_id_evidence.py tests/test_request_trace_forms.py
# All checks passed!
.venv-py311/bin/python scripts/verify_request_id_browser.py --scenario all --output-dir doc/qa/evidence/request-id-b3-2026-11-06/browser
# PASS；12 observations；离线重放原证据，不是新浏览器操作
.venv-py311/bin/python doc/qa/evidence/request-id-b3-2026-11-06/verify_negative_controls.py
# PASS: 6 cause-specific controls against real B3 evidence
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
bash scripts/check_pending_sync.sh
git diff --check
# 本轮文档门禁通过；新增报告后再次执行
```

Bugbot独立执行同类108项Python测试、7组JS、Ruff及文档门禁，并确认F1；重复运行不叠加计为更多独立测试。通过的现有检查与F1缺失场景可同时成立，不能只凭通过数量关闭该发现。

## 4. 限制与交付边界

本轮没有重新驱动真实浏览器任务写链；重放归档证据和组件级合成事件不等同于新E2E或真实bfcache命中。没有运行全量业务测试、Docker/MySQL集成、黄金路径或真实代理/合作方验收。既有多worker日志轮转和open\_session覆盖边界保留原说明，不重复报为新缺陷。不重启或停止用户服务。F1尚未修复，也未擅自把B3原交付记录改成修复后验收。

[Markdown 版](uncommitted-full-review-2026-11-09.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
