# Request ID rev.7 深度技术评估

> HTML 版：[request-id-rev7-technical-review-2026-11-05.html](request-id-rev7-technical-review-2026-11-05.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID rev.7 深度技术评估

日期：2026-11-05 · 版本：rev.1 · 状态：独立设计评审完成，整改建议待决策；未修改业务实现或原方案。

## 版本记录

rev.1：针对完整操作链路共用ID的现行设计，重新审查准确性、合理性、专业性及复杂度，不沿用旧版单请求范围作为评价标准。

**结论：架构方向正确，方案具备工程基础，但尚不足以直接进入实现。**“根入口生成一次，下游始终透传”符合分布式上下文传播原则。无需为日志关联新增操作表、业务字段或逐层方法参数。主要不足是动作生命周期仍有歧义、浏览器导航承载的影响面未闭合、清单未等价转化为全业务链验收。建议先补齐这些契约，保留轻量实现；不要求本期引入完整OpenTelemetry平台。

## 1. 范围、证据及结论边界

评估对象：[P0-A-lite rev.7](../design/P0-A-lite-Request-ID协议设计-2026-10.html)；源码基线HEAD：`764a3ad117eb0cff4335eb4bb843144d949937f7`。工作区设计尚未提交，因此以[文件SHA256快照及URL探针结果](evidence/request-id-rev7-review-2026-11-05/probe-result.json)锁定评估输入。路由、日志数量引用[既有路由登记](evidence/request-id-coverage-2026-11-05/coverage-registry.json)与[日志源码清单](evidence/request-id-coverage-2026-11-05/logging-inventory.json)，仅代表该采集配置与源码快照。

本期只评估追踪关联和上下文传播。业务操作持久化、重试ID语义、去重与幂等机制不进入本次设计要求。报告中的“必须补齐”指实现规格或验收证据缺口，不表示存在已上线的rev.7缺陷。新增只读探针不导入项目应用、不访问数据库、不发网络业务请求。

## 2. 与行业实践对照：哪些判断成立

- **一条因果链共享ID，成立。**W3C以不变的trace-id关联一条trace，OpenTelemetry通过上下文注入和提取连接上下游。不能在各接口before\_request无条件换ID。这里的“入口生成”应解释为没有有效上游上下文的根，而非每个HTTP接收点。见[W3C Trace Context](https://www.w3.org/TR/trace-context/)、[OpenTelemetry上下文传播](https://opentelemetry.io/docs/concepts/context-propagation/)。
- **业务动作可跨多个HTTP，成立。**预检→提交→结果导航可以由项目定义为同一条关联链；这不是行业统一规定所有页面跳转都必须同ID。无关分页、下一次动作、定时激活应由明确边界决定，不能无限继承页面ID。
- **UUIDv4适合轻量关联，成立。**安全随机生成并在链路内保留，工程上足够合理。接收格式严格、拒绝全零、错误输入不原样落日志，也具有合理的防污染作用。该36字符自定义协议不是标准traceparent格式，不能直接宣称W3C互通。
- **不新增业务表和大量字段，合理。**本期追踪目标可由Header、受控上下文和文件日志完成。业务数据库现有审计记录并不会因此自动获得可按T检索的能力，方案对此保留边界是正确的。
- **链路ID T与已有执行关联E并存，合理。**保留现有cronpilot\_trace\_id及签名协议，避免追踪接入改变执行日志归属。定时执行建立新根，手动同步执行沿用上游T，也符合实际因果关系。
- **不全局存“当前ID”，合理。**每动作显式持有上下文能避免多标签、并发按钮串链；服务内ContextVar减少逐层参数改造。上下文退出要恢复前值，不能只清空。见[Python ContextVar文档](https://docs.python.org/3.11/library/contextvars.html)。

## 3. 十项发现及处理建议

“高”表示实施前必须消除的合同歧义或关键链路缺口；“中”表示需要明确能力边界、兼容策略或运行约束。以下编号R7-01～R7-10是本次针对rev.7的独立发现，不与历史F01～F10混用。

### R7-01【高】根的创建者和生命周期尚未形成唯一规则

§3同时规定浏览器明确动作调用CpTrace.begin()，以及独立表单GET由服务端建根并带入action。若GET已用T、提交处理又begin生成U，则正好破坏用户要求的整链同ID。多表单预种子、列表页动作另建根的思路合理，但缺少“提交时优先采用已有表单上下文还是创建新上下文”的排他规则。

**建议：**每类动作写出唯一根创建者、已存在上下文的采用规则、何时结束、下一独立动作如何换根。独立表单若GET属于同一操作，提交应采用该表单T；列表按钮启动的新动作由客户端生成，不能采用列表加载ID。缓存恢复、返回上一页、复制标签、表单验证失败重新渲染、页面中多个表单必须各有确定结果。这里讨论因果范围，不规定业务重试语义。

**验收：**分别统计浏览器端和服务端生成次数；整条声明链路总生成一次、下游零次；两个独立动作各有自己的根。不能只在截图里看到某个请求存在Header。

### R7-02【高】\_cp\_trace导航承载可行，但不是低成本的透明改动

原生form和浏览器导航不能任意设置自定义Header，使用保留query是可行的项目取舍；其代价是参与URL、重定向、返回地址、分页、地址栏及可能的Referer。Q1过滤业务字典是必要的一步，但不能覆盖所有URL消费者。不是给七个to\_dict入口加过滤就能保证无业务影响。

**具体证据：**当前app/rbac/decorators.py三个未登录分支把request.full\_path直接拼到login的next值。只读探针输入`/rbac/users?username=alice&_cp_trace=T&page=2`，解析出的next只剩`/rbac/users?username=alice`，\_cp\_trace与page落到了登录页顶层query。该多参数编码问题先于本方案存在；rev.7若新增导航query，必须评估并处理这个集成点，不能称本方案已经引入或已经修复它。探针只证明字符串解析结果，不等价于浏览器登录全过程。

**建议：**统一受控URL构造和过滤边界，覆盖嵌套next/return、Location、JSON url、分页以及签名URL；保留重复业务参数、编码和fragment。只对已声明的链路延续导航追加，不做全站所有链接/302自动改写。同源比较必须明确scheme/host/有效端口，不能依赖前缀匹配；现有safe\_next\_url的安全相对路径判断不是追踪协议的全部URL构造逻辑。

建议保留“Header优先、原生导航限定query”的方案，限制query使用面。地址栏清理只能减少后续传播，不能抹掉已产生的访问日志。UUID不等同认证凭据，不应夸大成令牌泄漏；仍应评估关联元数据外传。规范允许某些同源Referer携带完整路径与query，见[W3C Referrer Policy](https://www.w3.org/TR/referrer-policy/)。无需为此增加业务表或强制所有原生表单改成Ajax。

### R7-03【高】72条路由和8类示例尚不能证明全部业务操作覆盖

63 TRACK/9 EXEMPT是接收面登记，98日志调用点是静态写入位置；它们都不回答“谁发起请求、下一个请求由哪段事件处理器触发、何时释放ctx”。同一endpoint的GET和POST、别名、条件分支、批量内部循环与真正的HTTP上下游也不能混算。

**建议：**将每个实际操作关联到入口、浏览器调用位置、子请求顺序/分支、跳转、终止点和验收用例。8类示例可作为复用模式，但所有操作必须能映射到某个模式，并列出例外。注销/登录失效、审批后跳转、动态form.submit()、无JS、预检失败和并发子请求尤其需要明确。现有库存校验脚本验证的是路由/源码快照一致性，不是运行时传播。

### R7-04【高】跨系统闭环依赖真实合作方和网关，不能仅靠本端承诺

cron\_do发送T、业务方接收后在add\_log回传T，方向准确。现有回传主要依据执行E查找日志；在不建立T与E持久化映射的本期方案里，若合作方不转发T，就不能保证恢复原始HTTP链路T。方案承认这个边界值得保留。

**建议：**明确支持透传的实际触发目标、合作方版本/合同、代理配置及不支持时的能力说明。E仍用于原有执行归属，T不能替代验签或Scope；禁止从不可信T决定授权。若网关改写T，必须改成保持该链路T或明确应用边界，不能声称原ID完整连续。Envoy在特定边缘配置下默认重建x-request-id，说明这一风险有现实依据，但不能据此推断CronPilot部署了Envoy。见[Envoy官方说明](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/headers.html#x-request-id)。

### R7-05【中】准确名称应是完整链路日志关联，而非完整分布式追踪

同T足以把一条链路的日志找齐；没有span/parent关系时，无法可靠重建并发调用树、各跳父子关系和关键路径。时间戳加endpoint只能辅助阅读，不能总是推断因果顺序。标准traceparent还包含parent-id和flags，UUID文本不能直接当该Header。

**建议：**本期对外描述为“已声明业务链路的统一ID与日志关联”。当前目标无需强加第二个公开请求ID、span表、采样平台或整套OTel基础设施。未来若要求自动调用树和性能诊断，再评估标准traceparent及跨度采集，避免同时维护两个无明确映射的追踪体系。见[W3C](https://www.w3.org/TR/trace-context/)与[OpenTelemetry Traces](https://opentelemetry.io/docs/concepts/signals/traces/)。

### R7-06【高】ContextVar方案合理，实际执行边界还需逐点证明

request.environ持有恢复句柄、finally恢复前值优于仅在g上保存token；但ContextVar不是任意线程/greenlet/队列自动传播机制。当前execution\_context\_executor主要传scheduled\_run\_time，不能由它已有set/reset推导request\_id已跨边界。

**建议：**精确标注定时根scope在single\_task锁检查、抑制日志和cron\_do早期日志之前；同步手动沿用T，执行E变化不改T。跨真正执行边界显式传T值，在接收端建立自身scope，不能把另一上下文的恢复token交过去。按实际gevent与线程运行模型测试，而非只测普通串行Flask请求。见[Python官方文档](https://docs.python.org/3.11/library/contextvars.html)。

**验收：**成功/异常/锁抑制/提前返回、嵌套请求、串行线程复用、并发及重复teardown均恢复原上下文；后续无关执行不出现旧T。HTTP耗时与执行耗时分离的设计应保留。

### R7-07【中】非法值降级合理，缺失兜底不能承担断链发现责任

非法值生成新根并记安全原因，不改变业务HTTP结果，是轻量接入可以接受的可用性选择；并不存在追踪规范要求此类自定义Header一律返回400。冲突不默默取一方也合理。代价是链路已断，需要如实记录。

**建议：**列出Header/query缺失、重复、空白、大小写规范化、冲突及Header合并后的确定结果。规范化一致才采用；完成摘要携带安全枚举，不记原始非法值。缺失T既可能是合法新根也可能是漏传，不能仅对missing计数就断言故障；用操作链用例和调用端断言识别遗漏，不新增用于猜测业务状态的字段。

### R7-08【中】URL和响应行为调整需要逐接口兼容说明

“无JSON信封新增字段”不等于API完全不变。Location及JSON url追加query、缓存头变化、独立页面载入新脚本，都可能影响已有客户端。rev.7已要求Breaking Change标注，这是正确的自我约束，但还缺少逐类具体样例及客户端受影响清单。

**建议：**给出输入/输出Header、旧/新Location与JSON url的样例；明确哪些路由用query、哪些只用Header、哪些不修改返回URL。保留鉴权、Scope、CSRF和现有防重复提交守卫，尤其原生form.submit()绕过普通submit事件的路径。CORS仅在实际需要的跨源浏览器调用上明确允许/暴露Header，不扩大成全站开放。

### R7-09【中】合法ID只是关联标记，不是可信身份或绝对唯一业务证据

外部可提交合法UUID并复用它，因此“安全随机算法”只约束本端生成，不能保证所有收到的T都诚实唯一。按T搜索可能混入不同请求主体的日志；这是相关性元数据的信任边界，不意味着必须拒绝所有外部ID。

**建议：**保持现有鉴权及日志访问控制；排障时同时核对时间、endpoint和已有主体上下文，不能凭T跨租户授权或认定一次业务执行。仅向受控或明确合作的业务目标传播，不向任意第三方附带；不要将高基数T作为Prometheus标签。无需因此引入另一套公开ID或身份数据库。W3C对外部追踪上下文也单列安全及隐私注意事项，见[规范安全章节](https://www.w3.org/TR/trace-context/)。

### R7-10【中】日志可检索和全量禁缓存的运行条件需要补实测

公共filter统一补字段是合理的低侵入方案，但“98调用点”不是“98处日志都落盘”的证明。当前logging\_config.py的INFO文件handler只收恰好INFO，错误文件收ERROR及以上；WARNING/DEBUG不会由这两个文件handler保存，root级别也可能抑制INFO摘要。方案说“所有错误HTTP有摘要”必须受实际配置和handler健康约束。

**建议：**明确本期要求哪些日志级别/handler可检索，验证JSON与纯文本、INFO摘要开关/级别、写入故障与轮转保留，不借此重构所有日志。为动态响应统一private,no-store是可选的保守策略，不是分布式追踪的强制要求；先核对已有缓存用途和流量代价。若保持全量策略，应明确损失和回退方案；若收窄，应测试缓存不会回放别人的关联Header。相关缓存语义见[RFC 9111](https://www.rfc-editor.org/rfc/rfc9111.html)。本次未做压测，不能给出容量或耗时提升结论。

## 4. 复杂度判断：保留必要机制，收敛自定义协议影响面

复杂度的主要来源是同时覆盖Ajax、原生表单、重定向、定时线程、外部触发和异步回传。用户要求覆盖这些真实边界，就不能只加一个接收hook。但也不意味着应扩展为业务工作流平台。

- **保留：**一个链路ID、公共接收/回传、动作scope、受控发起端透传、日志字段注入、根/下游生命周期与实际链路验收。
- **收敛：**限定\_cp\_trace只用于确实需要且声明为继续同一操作的导航；URL构造统一，避免每个view手工字符串拼接。服务内使用上下文，避免逐个service/repo签名加参数。
- **本期无需增加：**新操作表、链路数据库索引、业务状态字段、逐HTTP独立公开ID、完整追踪平台。若未来目标变化，再以明确收益决定。
- **不得删掉：**上下文恢复、并发隔离、根归属、合作方边界及浏览器传播验证。这些直接决定追踪是否可信，不属于装饰性设计。

## 5. 实施前应补充的最小合同

| 合同 | 应写清楚 | 通过标准 |
| --- | --- | --- |
| 动作生命周期表 | 操作、唯一根创建者、采用已有T的优先规则、子请求、结束点、新动作边界 | 表单GET/submit不双建根；两个独立动作不串链 |
| 传播与兼容表 | 每类Header/query/Location/JSON url样例、next编码、业务参数保留、允许目标 | 导航同T，原业务参数/鉴权/CSRF不变 |
| 执行scope图 | 定时/手动、single\_task早退、cron\_do、线程/greenlet、异常恢复 | 所有日志在正确scope，退出恢复原值 |
| 外部能力合同 | 真实代理保真、合作方接收/回传、未支持边界 | 受控整链同T；未支持外部节点明确标明缺口 |
| 可检索验收 | 路由模式映射、Network与文件日志、级别/轮转/故障、配置边界 | 整链ID相等且只生成一次，不以单请求各有ID替代 |

建议按“接收与服务内 → 浏览器所有已声明操作 → 定时/外部/部署”逐批验证。阶段一只能声明阶段一已覆盖，不能提前宣布完整链路完成；外部未支持时，应标出缺口并保留内部已完成事实。每批只实现本批必要机制，避免为了全面性提前建设采集平台。

## 6. 本轮实际验证与限制

```
.venv-py311/bin/python doc/qa/evidence/request-id-rev7-review-2026-11-05/probe.py
.venv-py311/bin/python doc/qa/evidence/request-id-coverage-2026-11-05/verify_inventory.py
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
.venv-py311/bin/python -m unittest tests.test_check_doc_completeness -v
git diff --check
```

2026-11-05实际结果：只读URL探针5项断言通过；当前隔离路由/日志/8类链路源指纹检查通过（零DB连接、零scheduler启动）；HTML/Markdown全仓同步通过；418 HTML登记完整；3189文档引用零断链；索引结构单测4/4通过；git diff --check通过。尝试使用内置浏览器打开本地file协议报告，被浏览器URL安全策略拒绝（仅允许HTTP/HTTPS）；未绕过限制，未完成浏览器视觉验收。

本轮没有修改业务代码、数据库、原设计或发布说明，没有将发现项标为修复。没有执行新协议整链、真实代理、合作方或容量验收；源码清单及标准对照不能替代这些运行证据。报告是独立评估，不是设计批准。

[Markdown 版](request-id-rev7-technical-review-2026-11-05.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
