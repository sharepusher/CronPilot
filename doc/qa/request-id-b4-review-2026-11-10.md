# Request ID B4A/B4B 深入审查与 Bugbot（2026-11-10）

> HTML 版：[request-id-b4-review-2026-11-10.html](request-id-b4-review-2026-11-10.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID B4A/B4B 深入审查与 Bugbot

2026-11-10 · rev.1 · 审查对象为用户明确指定的 B4A、B4B 当前未提交实现；非指定 commit 审查。本轮不修改业务实现、不提交代码。

## 版本记录

rev.1：对照 B4A/B4B 设计、生产调用链、测试和归档证据完成主审与一次独立 Bugbot，重新执行定向、JS、路由及整仓验证。最终结果见第3节。

## 审查合同

以 [审查源码指纹](evidence/request-id-b4-review-2026-11-10/review-source.json)记录 HEAD 与32份关键文件，范围为独立管理表单推广、认证导航、完成交接、共享 Ajax/模态接入及 B4B 前置兼容修正。B1/B2/B3作为依赖读取；不将 B5～B8 或未确认的调度状态机草案当作已实施功能。只报告有明确触发与影响的新问题。

## 1. 审查结论

**主审与独立 Bugbot 均未发现可确认的新缺陷，无新增 P0～P3 finding。**本结论限定当前工作树和已检查路径，不等于所有浏览器、部署和并发组合都已验证。用户最初称“commit”，经本地历史核实及用户澄清，本次对象实际为 B4A、B4B 未提交文件；不能伪称审查了一个不存在的 B4 commit。

[独立 Bugbot 结果](evidence/request-id-b4-review-2026-11-10/bugbot.txt)：未发现可确认的新缺陷，独立执行29项 Python、10组上下文JS、4组模态JS及1组生产资料模板取消验证；未编辑文件。

## 2. 已逐项核对的行为

- **六个管理表单：**任务编辑/下线、用户新增/编辑、业务组新增/编辑的 seed、action、Header、结果URL及原生分支；错误回显继续当前上下文；no\_change/already\_applied 的当前HTTP与未来表单分开。共享响应工具以端点限制，未借此推广 B5/B6。
- **完成与取消：**本地无变化零POST；公共Ajax仅在明确终态完成；确认继续保留原上下文。CpModal取消按钮、遮罩、Escape幂等；确认关闭不触发取消。complete脱离旧发送者，旧finish或旧取消不能覆盖新绑定；data-action采用当前属性，避免jQuery旧缓存。随机能力不可用时清除诊断载体，业务仍可提交。
- **认证与退出：**登录失败/修正、注册待审、改密成功/失败、资料保存重载、强制补全、失效Session及三种认证装饰器的显式承接。公共顶栏、补全页与动态退出分别拥有独立种子；原生form.submit由action query覆盖，不依赖submit事件补Header。
- **完成位：**仅login/profile GET识别唯一且精确的 \_cp\_form\_new=1；当前响应仍属旧T，未来form采用U。失败登录不携完成位；action与next剥除旧顶层诊断键，不递归改变嵌套业务URL。
- **安全与业务兼容：**next先验证再整体编码，核对外域、协议相对、反斜线与编码歧义路径、重复业务query和fragment；载体不参与认证、授权、CSRF或幂等。B4B缺诊断上下文的兼容修正保留原创建成功结果；冻结证据术语例外按路径、原字节SHA和精确词限定，未放宽整行。
- **文档与证据：**对照 B4A历史四项失败、B4B最终关闭说明、主计划当前状态及发布记录的 API Breaking Change。首轮失败摘要与最终通过摘要分开引用，未把旧失败当最终结果；B4A页首已明确历史性。B4B最终登记的20份文件SHA全部与当前源码匹配；核心浏览器证据早于资料取消补充，该差异已明示。

## 3. 本轮验证与证据

**本轮全量实际结果：**`bash scripts/cronpilot.sh test` 正常退出0；1284项，1259通过、25跳过，零失败/错误，用时478.682秒。见[最终摘要](evidence/request-id-b4-review-2026-11-10/full-summary.txt)及[完整原始输出](evidence/request-id-b4-review-2026-11-10/full-suite.txt)。[结构化结果](evidence/request-id-b4-review-2026-11-10/results.json)记录各层验证范围；结束时32份审查文件指纹全部未变。

```
.venv-py311/bin/python -m unittest tests.test_request_trace_auth tests.test_request_trace_b4a tests.test_request_trace_forms tests.test_request_tracking_urls tests.test_request_tracking_urls_integration tests.test_safe_redirect tests.test_ajax_form_guard tests.test_request_id_evidence_guards -q
# 75 tests, OK
node tests/js/test_request_trace.cjs
# 10 groups PASS
node tests/js/test_request_trace_modal.cjs
# 4 groups PASS
node tests/js/test_request_trace_profile.cjs
# production profile cancel PASS
.venv-py311/bin/python scripts/smoke_routes.py --check
# 86 routes, 86 passed, 0 failed
.venv-py311/bin/ruff check app/
# All checks passed!
```

完整路由输出见[routes.txt](evidence/request-id-b4-review-2026-11-10/routes.txt)。75项为主审定向运行；Bugbot独立29项与其重叠，不叠加成104项独立覆盖。

```
.venv-py311/bin/python scripts/verify_request_id_browser.py --batch b4a --output-dir doc/qa/evidence/request-id-b4a-2026-11-09/browser
# PASS: 6 forms, 29 HTTP observations
.venv-py311/bin/python scripts/verify_request_id_auth_browser.py --output-dir doc/qa/evidence/request-id-b4b-2026-11-09/browser
# PASS: 23 HTTP observations, 8 chains
.venv-py311/bin/python doc/qa/evidence/request-id-b4a-2026-11-09/verify_negative_controls.py
# 5 cause-specific negative controls PASS
.venv-py311/bin/python doc/qa/evidence/request-id-b4b-2026-11-09/verify_negative_controls.py
# 5 cause-specific negative controls PASS
```

以上是本轮重新验证已归档的实际浏览器/文件日志，不是本轮重新操作52次浏览器请求。正控与负控不替代对产品路径的源码审查。[B4A原始证据](../design/request-id-b4a-form-rollout-2026-11-09.html#validation)与[B4B原始证据](../design/request-id-b4b-auth-chain-2026-11-09.html#validation)保持原样。

## 4. 实际边界与非 finding

- 先前的 BFCache pending/capture 组合只有组件级构造证据，真实返回实验没有命中缓存恢复的正控；本轮没有新证据将它升级成产品故障，参见[真实路径结论](request-id-restore-reachability-2026-11-09.html#conclusion)。
- 历史浏览器未完成所有并发冲突、原生终态和真实改密/注册操作；这些由factory及JS用例覆盖，不能把它们宣称为全部真实浏览器端到端验证。资料取消的历史浏览器证据没有检查DOM ID，ID轮换由生产脚本与CpTrace测试证明。
- 未重跑外部代理、生产部署、MySQL兼容和跨浏览器矩阵；本批无schema变更。B5～B8保持原计划范围。本轮没有重新运行黄金路径，不将历史黄金路径结果算作本轮结果。
- 本轮仅新增审查报告、证据记录和索引，没有修复业务问题；因此没有新业务修复复盘。后续如实现新修复，仍需正式设计确认与完整复盘。

## 5. 可复验入口与文档门禁

本地运行中服务登录页HTTP200。审查报告和同名Markdown由/docs直接读取；没有为纯审查重启服务或变更调度配置，没有创建业务演示用户或任务。开发库表清单检查保留18张表。

HTML↔Markdown、434份HTML登记、文档链接、术语、索引结构4项、pending-sync及git diff --check全部通过，见[实际门禁输出](evidence/request-id-b4-review-2026-11-10/document-gates.json)；UI契约与颜色门禁也通过。报告HTML已实际在本地浏览器打开；本页及同名Markdown均HTTP200，无需登录。

[Markdown版](request-id-b4-review-2026-11-10.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
