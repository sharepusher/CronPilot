# 四项修复复审与 Bugbot（2026-11-20）

> HTML 版：[four-findings-repair-review-2026-11-20.html](four-findings-repair-review-2026-11-20.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 四项修复复审与 Bugbot

rev.1 · 2026-11-20（Asia/Shanghai）· 只审查、不修复、不commit。范围为已确认[设计rev.1](../design/four-findings-repair-design-2026-11-20.html)对应的四项修复及[验收证据](four-findings-repair-delivery-2026-11-20.html)，不代表整个未提交工作区审查。

## 版本记录

rev.1：独立复审及一次Bugbot审查；110项定向回归通过，新增安全探针确认3项P2；原验收记录保留，不把已有PASS解释为所有边界均已覆盖。

## 结论

**发现3项P2，尚不能确认“没有遗漏和回归”。**Bugbot独立确认清理重试问题；主审确认日志与SIGTERM问题。本轮没有修改实现、现有测试或契约，没有commit。原四项主要修复有效，现有必需场景确实通过，但日志隔离和Docker异常闭环仍有缺口。

| 级别/编号 | 位置 | 问题与影响 |
| --- | --- | --- |
| P2 / R1 | scripts/smoke\_routes.py:230 | 只替换setup\_logging，没有隔离已安装的root日志处理器；同进程已经创建过开发app时，smoke请求会追加进既有文件日志。 |
| P2 / R2 | scripts/backend\_test\_resources.py:453–460 | rm已删除容器而首次缺席查询超时后，状态仍为created；再次close先inspect已不存在容器，无法重新核对终态和释放私有配置。 |
| P2 / R3 | scripts/verify\_backend\_create\_recovery.py:135–136（清理段108–123） | CLI未接管SIGTERM；默认进程终止跳过finally，已分配容器及配置可能遗留，结果文件也未生成，本进程所有权能力随退出丢失。 |

## R1 · smoke日志隔离缺口

**触发与根因：**先安装一个文件日志处理器，再调用真实\_run\_internal\_smoke。create\_app局部跳过setup\_logging只避免新增或关闭处理器，日志仍沿既有root处理器传播；app/logging\_config.py:149–208明确把开发info/error文件处理器安装到root。设计§4.1明确承诺本次smoke不写开发日志，因此只恢复处理器列表不足以满足契约。

**复现：**使用本进程拥有的临时FileHandler，43个场景通过、0失败，但处理器收到6387字节、44条request.completed记录，处理器身份仍保留。未配置或读取开发日志。见[安全探针](evidence/four-findings-repair-review-2026-11-20/probe_smoke_logging.py)及[结果](evidence/four-findings-repair-review-2026-11-20/smoke-logging.json)。

**测试漏洞与验收建议：**现有隔离用例检查处理器列表相同，没有检查既有输出目标零新增。后续修复应在smoke作用域阻止测试日志流入外部处理器，并保持原处理器对象、状态及退出后正常日志能力；正向/失败路径都断言自有哨兵文件字节不变。不能以关闭原处理器达到零写入。

## R2 · Docker清理重试无法闭环

**触发与根因：**docker rm实际成功，紧随其后的\_id\_present查询暂时超时。状态改为removed发生在查询之后，故异常保留created。下一次close执行assert\_identity，对不存在的容器inspect必然失败，无法到达缺席确认、卷核验和私有目录清理。设计§4.2第6项承诺未知清理保留同进程能力供再次核对，此路径未兑现。

**独立Bugbot复现：**真实类逻辑配合状态替身，且全局禁止真实subprocess。三次close依次TimeoutExpired、ResourceError、ResourceError；容器始终不存在，creation\_state仍为created、closed=false、私有配置保留，rm仅执行一次。探针退出时自行清理拥有的临时文件。见[探针](evidence/four-findings-repair-review-2026-11-20/probe_cleanup_retry.py)及[结果及源码指纹](evidence/four-findings-repair-review-2026-11-20/cleanup-retry.json)。

**测试漏洞与验收建议：**tests/test\_backend\_test\_resources.py:274的替身在删除后仍返回有效inspect身份，掩盖真实Docker行为。后续必须覆盖“rm成功→首次查询异常→查询恢复→再次close成功”，替身在删除后拒绝inspect。重核仍须绑定原daemon/精确ID/本进程能力，不能转为按名称删除或跨run接管。

## R3 · 验收CLI未处理SIGTERM

**触发与根因：**执行新Docker验证CLI期间，终端管理器或CI向父Python进程发送SIGTERM。脚本只有try/except BaseException/finally，没有安装信号处理器；默认SIGTERM直接终止进程，不转成Python异常，不会执行owners清理。设计排除了SIGKILL，却明确要求可捕获取消同样进入清理；SIGTERM属于可处理信号。

**复现：**在子进程运行真实verify控制流，全部Docker操作用替身替代，在create已产生模拟外部资源后向自身发送真实SIGTERM。退出码-15；模拟资源仍在、私有配置保留、创建意图已落盘、result.json不存在。父进程最后移除全部自有模拟资源，未使用Docker、数据库或开发凭据。见[探针](evidence/four-findings-repair-review-2026-11-20/probe_sigterm.py)及[结果](evidence/four-findings-repair-review-2026-11-20/sigterm.json)。

**测试漏洞与验收建议：**抛KeyboardInterrupt仅覆盖Python异常，不能替代真实进程信号。后续验收须在create等待和已创建阶段向拥有的子进程发送SIGTERM，验证有界取消、错误结果、精确清理和信号处理器恢复；清理本身未确认时仍须ERROR和保留配置，不能宣称PASS。SIGKILL仍不属于可保证清理范围。

## 契约与证据核对

- 当前fixture文件SHA与verify\_request\_id\_acceptance的pin一致。对照旧fixture，变更仍仅目标模板SHA和4处行定位，caller/表达式/route未减少。19项相关定向用例包括模板字节变异拒绝及下线权限矩阵。未将旧B8 runtime重新签成当前运行。
- 图片冻结元数据检查只对referenced\_by采用增长规则；现有实际图片校验仍被复用。25项专项用例本轮再次通过，包含旧引用删除、元数据篡改、非法新增引用等否定路径；两项实际门禁本轮另行执行，结果见文档检查证据。
- 上轮真实Docker六场景、四主体最终导航、完整统一门禁归档可读取，摘要与原始结果对应。指纹核对：511个既有非文档文件中501个一致；变化的10个均为规则、hook或AGENTS指南，详[逐文件核对](evidence/four-findings-repair-review-2026-11-20/source-audit.json)。应用、脚本、测试、fixture与上轮签收指纹一致；这些治理文件变化不冒充本轮代码修改或重新验收。
- 上轮1528项发现/执行、1504普通成功、24可选skip及JS6/HTTP11/浏览器14场景仍是历史执行事实，本轮没有重复运行全量或真实Docker。新发现的三个边界未包含于原必需用例，故不能用历史PASS否定新问题。原始归档哈希、成员结果与边界见[证据核查](evidence/four-findings-repair-review-2026-11-20/evidence-audit.json)。

## 本轮验证与限制

实际命令：`.venv-py311/bin/python -m unittest tests.test_smoke_resource_isolation tests.test_ui_test_contract tests.test_backend_test_resources tests.test_backend_mysql_contracts tests.test_backend_redis_contracts tests.test_request_id_acceptance tests.test_retire_button_permissions tests.test_doc_debt_reconciliation -v`。**110项、零failure/error、OK。**原始输出末尾出现backend矩阵FAIL是拒绝路径用例产生的预期CLI输出，整体unittest退出0；不把该子输出写成新的真实后端验收。[逐项原始日志](evidence/four-findings-repair-review-2026-11-20/targeted-tests.log)。

审查方式：主审直接阅读实现/测试/设计与归档，按review-bugbot技能执行恰好一个独立审查子代理。当前工具没有专用bugbot类型，使用通用审查代理承担Bugbot任务，未冒称运行外部GitHub Bugbot服务。本轮探针仅使用拥有的临时资源，没有连接开发DB、运行真实Docker或重启原5001服务；开发库事后表清单与文档HTTP验证见[最终检查记录](evidence/four-findings-repair-review-2026-11-20/document-checks.json)。历史开发库字节完整性仍沿用上轮已披露限制。

后续应先补充正式修复设计与验收矩阵，待用户明确确认后实施这三个缺口；本轮不自动修复。当前结果为“复审完成，存在待修复问题”，不是无缺陷签收。

[Markdown 版](four-findings-repair-review-2026-11-20.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
