# Request ID B0/B1 完成部分准确性与合理性复审

> HTML 版：[request-id-b1-completed-work-review-2026-11-06.html](request-id-b1-completed-work-review-2026-11-06.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID B0/B1 完成部分准确性与合理性复审

日期：2026-11-06 · rev.3 · 本页保留原复审及修复前证据；当前复审/批次状态统一见[计划§7](../design/request-id-implementation-plan-2026-11-05.html#tracking)。下文原复审未改实现；F1后续修复由用户另行明确授权，见最新链接。

## 版本记录

rev.3：回写[P2实施验收](../design/request-id-p2-guard-status-fix-2026-11-06.html)定位，原F1/F2/F3现象、旧版“仍开放”说明作为历史保留；生产风险只按现行计划登记，不由历史正文推断完成。

rev.2：回写F1/P1修复结果，[专业评估、实现、47项测试及复盘](../design/request-id-b1-final-response-fix-2026-11-06.html)；修复前发现/探针/输出作为历史证据原样保留。其余事项未关闭。

rev.1：按当前工作区源码、冻结基线和新增故障注入复审；区分正常路径、实现缺陷、门禁缺陷、状态文档缺陷及既有部署风险。该结论更新上一轮“B1已验收完成”的充分性判断。

## 交付契约矩阵

| 对象 | 方法/认证边界 | 唯一性/失败行为 | 关联及交付 |
| --- | --- | --- | --- |
| B0库存与B1实现 | 源码对照、内存工厂测试；不访问真实业务写接口 | 核对合法T不重建、非法输入安全替换、异常收尾是否仍同T | 本报告HTML/MD、源码指纹、可重复故障探针 |
| 日志多进程风险 | 两个独立Python进程，仅临时日志文件 | 人工控制同一轮转边界，区分风险复现与真实生产事故 | 保留/丢失记录清单；不声称生产已发生 |
| 本地文档 | /docs/公开静态文档；本轮不需要登录或改配置 | HTTP可达及浏览器打开确认 | 完整HTML/MD URL；双索引登记 |

## 1. 原复审结论（历史）

**技术方向合理、主体实现准确，仍不应把B1视作已充分验收关闭。**本轮发现1项P1实现缺陷、2项P2交付质量问题，以及1项已有生产日志风险。统一入口、UUID4、合法T承接、ContextVar恢复、资源豁免和零DB结构变更均成立；需要修正的是“最终响应”的捕获时点和验证证据的充分性。没有发现需要新增操作表、幂等表或完整追踪平台的理由。

B0库存成果依然有价值；B1主要路径已经落地。尚未实施的B2～B8（URL过滤/浏览器传播/执行及外部链路/部署验证）不是本轮实现Bug，也不能被现有测试算作已完成。新复审没有推翻上一轮实际跑通的测试，揭示了测试之外的失败分支。

## 2. 应处理的具体发现

### F1 · P1 · after\_request过早记“完成”，收尾失败时日志与响应脱节

**位置：**`app/request_tracking.py:111–139`，尤其114–116行。after\_request先把completed设为True，写Header并记录200；但Flask随后才保存Session和发送request\_finished。若保存失败，Flask重新形成500并再次调用响应hook，completed分支提前返回，导致新500无Request ID、无本批缓存头，日志仍只有200。

| 隔离场景 | 实际响应 | 响应ID | 摘要 | 上下文恢复 |
| --- | --- | --- | --- | --- |
| 普通请求 | 200 | 同输入T | 1条，200 | 正常 |
| Session保存首次抛异常，第二次成功 | 500 | 缺失 | 1条，错误地记录200 | 正常 |
| request\_finished订阅者将状态改为503 | 503 | 同输入T | 1条，仍记录200 | 正常 |

**性质：**故障注入复现当前实现缺陷，不声称业务代码目前会主动抛这些异常。后置改状态场景的信号订阅者只由探针安装，仓库未发现同类生产订阅者；用于验证时点假设。Session保存失败场景仍产生有效Flask 500响应，不能用“未形成响应的WSGI故障不保证摘要”豁免。

**源码/行业依据：**已读安装的Flask 2.3.3 app.py，process\_response先执行after\_request再save\_session；finalize\_request随后发送request\_finished；wsgi\_app才调用最终response。[Flask官方生命周期](https://flask.palletsprojects.com/en/stable/lifecycle/)亦列出这个顺序（在线最新版作为原则，实际复现按本地版本）。

**最小修正方向：**把“为每个实际响应附加Header”和“摘要只发一次”分开；不能因摘要已发而跳过错误响应关联。一次性摘要应观察Session/信号之后的实际头部状态，可评估在已有HTTP作用域内捕获最终WSGI start\_response；不需要更换业务JSON或引入新表。不是简单删掉completed就算修复，否则会留下两条互相矛盾的完成摘要。具体修订仍需设计与实现验收。

**补测要求：**正常/业务异常/Session保存一次失败后恢复/信号后置失败均应最终同T、准确状态、恰好一条摘要；logger故障不改变原响应；没有形成响应的情形明确单列。原500测试只在view里抛异常，发生在完成hook之前，无法覆盖本缺陷。

证据：[probe\_lifecycle.py](evidence/request-id-b1-review-2026-11-06/probe_lifecycle.py) · [lifecycle-results.json](evidence/request-id-b1-review-2026-11-06/lifecycle-results.json)。

### F2 · P2 · B0否定检查缺少失败原因校验，存在假阳性

**位置：**`doc/qa/evidence/request-id-b0-2026-11-05/verify_negative_cases.py:18–24`。run\_case捕获任何AssertionError都输出“目标缺陷被拒绝”；它没有证明失败来自当前注入的变异，也没有先跑未变异的正向对照。

**复现：**当前B1已合法改变app源，B0验证器首先在“B0 must not implement application changes”处失败；三项否定检查均输出PASS。再传入**不修改任何数据的no-op control**，仍输出PASS: rejected。由此不能把这些PASS当成当前caller、batch、hash三个特定防护分支有效的证据。

**边界：**B0验证器因B1源变更而拒绝是预期行为；不能删除该约束或重写冻结SHA来“追绿”。原B0采集时的三项结果也不因此被证明错误；本问题是验证方法缺乏特异性、不能可靠排除无关失败。

**修正方向：**先证明对应冻结输入的正向对照成立；每个变异必须匹配专属错误码/失败位置；前置源漂移应报BLOCKED或不适用，不能报目标防护PASS。保留B0原始快照，必要时在匹配版本环境重放，不把B1源码硬塞进B0成功条件。

证据：[no-op对照探针](evidence/request-id-b1-review-2026-11-06/probe_negative_guard.py) · [具体输出](evidence/request-id-b1-review-2026-11-06/negative-guard-results.json)。

### F3 · P2 · 实施计划的完成状态相互矛盾

**位置：**`doc/design/request-id-implementation-plan-2026-11-05.html:3,5,89`。rev.3文首和B1工作单称B0/B1已完成；§7执行登记仍把“B1～B3”整体列为未开始。由于这是当前登记表，不能视为旧版本历史记录。

**影响：**无法仅凭计划判断B1是否关闭、B2是否可以启动，也会误导后续代理和用户Review。修正应拆开B1和B2～B3，并引用实际验收与本次未修发现；不要再增加多份手工维护的状态副本。本轮记录该问题，未静默将其改成验收通过。

### R1 · 已有部署风险 · 双worker共用轮转文件不能据此承诺日志完整

**依据：**`gun.py:7`使用两个worker；app/logging\_config.py的文件handler仍写共享info.log/error.log，\_SafeRotatingFileHandler只增加异常兜底，没有增加跨进程轮转协调。已读本机Python 3.11.4的doRollover：目标归档存在时会删除再重命名。[Python官方Logging Cookbook](https://docs.python.org/3.11/howto/logging-cookbook.html#logging-to-a-single-file-from-multiple-processes)明确区分线程安全与多进程共写文件支持。

**复现：**两个独立进程打开同一临时日志文件，分别写before记录，再强制进入同一轮转边界；预期4条，最终仅保留after-A/after-B，两条before记录丢失。探针使用秒级轮转便于控制，应用实际为小时/日轮转；复现证明继承的轮转算法缺少进程协调，不代表真实线上已经丢日志。

**归属：**这是原handler的既有风险，不是B1新增回归，不应扩大成本来否定整个Request ID方案。但B1新增每请求摘要依赖这些文件，单进程本地自证不能升级为生产完整性承诺。应列入部署验收，按实际环境选择标准输出交给采集器、单一写入者，或已有可用的进程安全轮转方式；本轮不安装新组件、不更改生产配置。

证据：[双进程轮转探针](evidence/request-id-b1-review-2026-11-06/probe_rotation.py) · [4条预期/2条保留](evidence/request-id-b1-review-2026-11-06/rotation-results.json)。

## 3. 合理且应保留的设计

| 设计点 | 准确性与合理性 | 实际边界 |
| --- | --- | --- |
| 集中入口接收 | 公共hook替换旧hook，合法Header/navigation采用，不按view重复生成；方向正确 | 无上游值时仅得到片段根；B1尚非完整业务链 |
| UUID4及格式约束 | Python uuid4生成；双源规范化比较；非法/重复/全零走安全枚举，避免原值污染摘要 | 36字符、不trim、拒绝nil是本协议选择；接收并非仅限v4；不是认证或幂等凭据。[RFC 9562](https://www.rfc-editor.org/rfc/rfc9562.html)是格式/生成依据 |
| 状态与恢复 | request.environ绑定owner、保存token与g原值、反向恢复、双teardown幂等；共享environ父状态恢复已覆盖 | 适用于已进入hook的作用域；线程/greenlet隔离不等同于自动跨执行传播 |
| 业务ID隔离 | 只读X-Request-Id/\_cp\_trace；不读原request\_id整数业务字段；无DB列/表新增 | 浏览器携带导航值、Q1过滤和业务重试身份仍按后续批次处理 |
| 资源豁免 | 按实际endpoint集合判定；无匹配404/405默认追踪，不按URL前缀误豁免 | 匹配static endpoint后文件不存在的404仍豁免，符合既定合同 |
| 规范日志字段 | request\_id/source与execution\_trace\_id分开；保留旧trace\_id；HTTP耗时不覆盖执行耗时 | 规范执行字段真实写入留B7；B1无法证明调度链已贯通 |
| 日志异常隔离 | 当前文件handler的format/rollover/handle异常兜底及摘要外部handler失败保护合理；stderr固定文案限频 | 不解决慢磁盘阻塞、启动时创建handler失败或R1多进程文件完整性；INFO关闭也无摘要落盘保证 |
| 缓存策略 | 后台动态响应增加private/no-store，静态/文档/探针保留；无需按ID增加Vary，避免缓存键膨胀 | no-store确实限制缓存复用，不是引入Request ID的通用行业强制；缓存与同步日志成本未经生产压测，不能称零成本。[RFC 9111](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2.2.5) |
| OpenAPI | 既有13个operation保持，其中11个业务operation补可选Header和响应Header；无业务body字段新增 | 这是自定义相关性协议；不是自动兼容[W3C traceparent/tracestate](https://www.w3.org/TR/trace-context/)或完整OpenTelemetry链路 |
| 简化范围 | 无新业务表/迁移/重试引擎；三处应用文件承接公共能力，总体没有明显过度设计 | 应优先修正F1和证据质量，避免为这些局部问题引入新平台 |

## 4. 已通过的验证到底证明什么

**本轮重跑：**30项测试通过（新单元16＋新集成2＋既有格式3＋既有import9），Ruff通过；94条HTTP元数据对比通过。新故障探针仍复现F1，这两类结果并不矛盾：正常用例通过，遗漏分支失败。上一轮86条路由冒烟、真实浏览器登录、Header与文件日志相等为历史证据；本轮未改应用源码，指纹一致，但未把这些历史检查冒称本轮全部重新执行。

**94条的证据边界：**主要覆盖GET与拒绝类POST，比较状态码、外层JSON/data/result键、消息及跳转/特定响应头。它不比较完整嵌套payload，不覆盖成功任务写入/审批/凭据修改的DB副作用。采用脱敏元数据保存是合理的；“正常业务完全无回归”的结论仍应靠内存夹具中的明确语义/副作用断言补足，而不是在基线文件保存敏感正文。这是覆盖限制，不等于已发现这些业务功能损坏。

**工作区与冻结边界：**B1三处应用/两处测试的SHA与交付指纹一致；B0原始snapshot SHA不变。本次重放兼容探针按原脚本设计刷新了B1的可重放HTTP输出，另存review副本；没有重写B0冻结稿或修改实现。全部新故障探针不启动服务、调度器或连接真实业务库；轮转探针只使用临时目录。

证据：[版本/命令/源码指纹](evidence/request-id-b1-review-2026-11-06/review-results.json) · [94条复审重放](evidence/request-id-b1-review-2026-11-06/compatibility-replay.json) · [B0原始报告](request-id-b0-assessment-and-baseline-2026-11-05.html) · [B1原实施记录](../design/request-id-b1-implementation-2026-11-05.html)。

## 5. 建议的最小后续工作

1. 先修F1的最终响应关联与摘要时点，用新故障场景反向验收；保持业务JSON/认证/DB不变。
2. 改F2验证方法：正向control＋特定错误断言＋明确不适用状态；保留历史快照。
3. 统一F3实施状态：B1主体已实现、待收尾修复；B2/B3未开始；修复验证后再关闭B1。
4. 将R1及缓存/日志性能列为部署前明确验收项；不把它误算为B1新业务功能，也不承诺生产无损。

以上是评审建议，尚未实施修复；本轮没有新增API、表或依赖。复现脚本退出0表示成功复现所述问题，不表示问题已修复；转为防护测试时必须断言修复后的正确行为。

## 6. 本报告验收

```
TEST_DATABASE_URL=sqlite:///:memory: CRONPILOT_SCHEDULER_ENABLED=false .venv-py311/bin/python -m unittest tests.test_request_tracking tests.test_request_tracking_integration tests.test_logging_format tests.test_import_smoke -q
.venv-py311/bin/python doc/qa/evidence/request-id-b1-review-2026-11-06/probe_lifecycle.py
.venv-py311/bin/python doc/qa/evidence/request-id-b1-review-2026-11-06/probe_negative_guard.py
.venv-py311/bin/python doc/qa/evidence/request-id-b1-review-2026-11-06/probe_rotation.py
.venv-py311/bin/ruff check app/
```

运行结果：30项通过；3个生命周期场景、no-op假阳性、双进程轮转丢记录均按上述描述复现；Ruff All checks passed。文档门禁：check\_doc\_completeness.py --check通过（423 HTML全部登记）；check\_doc\_links.py --check通过（3230引用，0 broken）；tests.test\_check\_doc\_completeness 4项通过；git diff --check通过。HTML/Markdown均HTTP 200；浏览器已打开本报告确认发现与证据可见。html\_docs\_to\_markdown.py --check通过（全部生成稿与源HTML一致）。

[Markdown 版](request-id-b1-completed-work-review-2026-11-06.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
