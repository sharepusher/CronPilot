# Request ID rev.9 独立深度评审

> HTML 版：[request-id-rev9-technical-review-2026-11-05.html](request-id-rev9-technical-review-2026-11-05.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID rev.9 独立深度评审

日期：2026-11-05 · 版本：rev.1 · 状态：评审完成，未修订原方案、未实施业务代码。

## 版本记录

rev.1：逐调用点核对rev.9接口链路、入口/承接角色及实际浏览器行为；区分架构成立、源码事实错误和待细化合同。

**结论：核心架构合理，可继续沿用；接口链路图仍有事实错误和发送端遗漏，现稿不宜直接作为全部操作的实施清单。**本次发现4项P1及2项P2设计问题。主要整改是纠正调用关系、补齐真实发送点与方法分支，明确上下文轮换和非导航完成规则；无需新增表、业务字段或完整追踪平台。不能将“72条接口已登记”当作“所有操作调用图准确”。

## 1. 评估范围与证据

对象：[P0-A-lite rev.9](../design/P0-A-lite-Request-ID协议设计-2026-10.html)，当前工作区源码HEAD基线为`764a3ad117eb0cff4335eb4bb843144d949937f7`；工作区设计以[SHA256及只读证据](evidence/request-id-rev9-review-2026-11-05/probe-result.json)锁定。仅评估统一链路ID、接口传播、浏览器生命周期和可验证性，不加入业务重试/幂等需求。

对照了dashboard、task\_detail、task\_form、cron\_retire、tags、users等调用位置，main/rbac/API路由、公共Ajax处理、执行上下文与当前门禁。新增[源码探针](evidence/request-id-rev9-review-2026-11-05/probe.py)仅检查6组事实，不导入项目应用、不发业务请求、不接触DB或scheduler。下文“会漏传”表示按现稿清单直接实现的风险，不声称未实现的协议已经在线故障。

## 2. 准确性评估：四项实施前应修正的问题

### [P1] V9-01：L03把两种“立即执行”页面行为合并，包含不存在的必经导航

**定位：**方案§7.4.1 L03将手动执行统一画成POST /cron\_run\_now → JSON url → GET /job\_log\_detail。实际dashboard.html:184起的cpRunNow只显示Toast、恢复按钮，既不读取r.url，也不发结果GET；task\_detail.html:170起的另一函数才会在成功时跟随r.url。列表中的下线也只是刷新当前页面，并非所有调用点都固定去/cron\_list。

**影响：**把服务端“返回URL”当作客户端“实际跟随URL”，会验收不存在的请求，或为了符合图而擅自新增页面跳转。这超出本期“保持交互行为”的范围。误读造成的不是ID算法问题，而是操作拓扑错误。

```
列表立即执行：浏览器建T → POST /cron_run_now[T]
              → Python执行/配置目标HTTP[T] → Toast，本端动作结束
详情立即执行：浏览器建T → POST /cron_run_now[T]
              → Python执行/配置目标HTTP[T] → 实际GET /job_log_detail[T]
共同外部进度回传可稍后继续使用T，不依赖浏览器是否跳转。
```

**建议：**拆成按调用页面的两条链，按真实事件处理器决定终止点；不改变原有Toast/跳转策略。验收分别证明列表无新增结果GET、详情已有结果GET沿用T。原业务调用是否同步执行与日志返回URL含义保持不变。

### [P1] V9-02：发送端改动清单遗漏task\_detail中的原生XHR

**定位：**task\_detail.html:179–196使用new XMLHttpRequest、xhr.open和setRequestHeader，独立发送cron\_run\_now并处理结果URL；方案§4.1/§7.4.2主要列common-redesign、cron-status、dashboard/users、Ajax/fetch和表单，没有把该原生XHR发送点列成明确修改位置。已有公共jQuery守卫或fetch封装不会自动覆盖它。

**影响：**只修改所列公共模块，详情页首HTTP可能不带浏览器动作T；服务器生成新T仍能让单个请求有ID，却无法证明调用方上下文连续。若响应URL处理又采用另一个ctx，还会再次断开。

**建议：**明确将task\_detail.html的XHR发送及成功导航接入同一动作ctx；不必全局patch XMLHttpRequest，也不必把它改成jQuery。发送端库存按DOM事件/函数及传输类型登记，至少覆盖jQuery、fetch、原生XHR、原生form、导航五类；端点出现一次不能代表所有调用点都已覆盖。用浏览器Network确认该XHR和其真实导航同T。

### [P1] V9-03：L07混淆标签查看和编辑，漏掉删除的双POST确认链

**定位：**方案将GET /rbac/tags/tasks描述为标签编辑所需前置，角色表RID-063也称“标签编辑所需数据”。实际tags.html:156–190是单独“查看关联任务”的弹窗，只读后结束；:193起编辑按钮直接使用dataset构造表单，随后POST tag\_update，不先GET tag\_tasks。:256–286删除流程先POST tag\_delete，遇need\_confirm再由确认事件处理器调用同一函数、带force再次POST。

```
查看关联：动作T → GET /rbac/tags/tasks[T] → 只读弹窗 → 关闭
编辑标签：动作U → 本地编辑弹窗 → POST /rbac/tags/update[U] → 实际刷新[U]
删除标签：动作V → POST /rbac/tags/delete[force=false,V]
         → 若need_confirm：本地二次确认
         → POST /rbac/tags/delete[force=true,V] → 实际刷新[V]
```

**影响：**既会错误关联两个独立动作，又可能在第二次POST创建新ID。删除中的两次POST是同一次确认流程的两个阶段，本评审不据此定义跨次人工重试语义。

**建议：**分开三条链；删除的确认事件处理器闭包必须持有原ctx，取消才结束该动作。对“直接成功、需要确认后成功、二次确认取消”分别验收。同URL出现两次必须能承接同T，不能按每次send生成。

### [P1] V9-04：/cron\_retire按整条路由标B，遗漏GET独立下线表单

**定位：**RID-023的模式统一为P-A，生成规则是浏览器按钮动作T；但main/views.py:1025–1045明确支持GET渲染redesign/cron\_retire.html，模板:25包含独立js-ajax-form。该入口与dashboard弹窗直接POST并存。L03只画直接POST，P-F模板清单也没有明确包括cron\_retire。

**影响：**独立GET已生成T后，若按通用P-A按钮提交时begin产生U，就漏掉表单GET阶段；若只依P-F模板清单注入种子，该表单可能根本没有T。仅一行覆盖GET/POST方法并不足以说明各方法的根归属。

**建议：**将此路由分为“GET表单E/R → POST D → 实际结果导航”和“列表弹窗B → POST → 当前页刷新”两种调用合同。角色清单以method＋caller为粒度，需要时拆行；路由总表仍保留，不额外创建接口。验收两个入口都遵守各自唯一根，按钮/页面不新增交互变化。

## 3. 合理性评估：两项需要细化的生命周期合同

### [P2] V9-05：表单ctx轮换没有规定各传输载体同步更新

方案§7.2要求返回缓存恢复时新建表单种子，并在结果页把页面T与下一动作种子U分离；§7.3又规定POST action query、GET hidden及Ajax Header可能分别承载T，G1在Header/query冲突时重新生成ID。如果只替换内存ctx而action仍是旧T，提交Header U与query T就会触发冲突，得到第三个ID，完整链路断开。

这不是已证明的运行缺陷：本期组件尚未实现，现稿也未给出载体更新函数。问题是多个必须同时成立的规则缺少组合合同，开发者需要自行猜测。

**建议：**规定一个表单ctx的创建/采用/轮换，同时更新其bootstrap、POST action或GET hidden、该表单的发送闭包；发请求前先固定一次ctx再构造所有载体。不得全页统一替换不同表单的ID。实际页面复制含有效T的限制已写明，可保留，无需为识别所有复制场景增加服务端状态。

**验收：**bfcache恢复、多表单、结果页新登录种子、校验失败重新渲染时，实际发出的Header/query若同时存在必须一致；独立新动作只创建一次根，同链下游不得补生成。

### [P2] V9-06：动作结束过于依赖刷新，未绑定现有非导航结果分支

公共Ajax处理common-redesign.js:126对no\_change、already\_applied、confirm\_required会直接return；列表立即执行也只显示Toast。方案写了“结果页/局部刷新完成后释放”，但尚未明确这些分支如何向追踪ctx报告继续、完成或取消。若将第一个成功响应一律结束，confirm\_required的后续提交会断链；若永远等待导航，成功但不导航的操作可能残留ctx。

**建议：**绑定现有结果语义：confirm\_required继续当前ctx；no\_change/already\_applied及成功且无后续请求时完成；弹窗取消结束；字段校验仍处于当前表单上下文。保留现有cp:form-outcome事件与页面自己的处理顺序，避免追踪组件先清理影响确认事件处理器。下一次明确独立动作必须建立新ctx；不在本期扩展到业务重试身份或去重。

**验收：**分别观察“确认后继续”“无变更完成”“成功Toast无导航”“局部更新完成”“取消确认”的ctx取值和后续独立操作，不能只测POST成功→刷新这一种路径。

## 4. 可以接受的设计，不应再次过度扩展

- **根一次生成、链内同ID：合理。**符合跨边界注入/提取上下文的原则。浏览器动作可以是逻辑根，首个HTTP只是接收点；独立服务端入口也可生成。见[OpenTelemetry上下文传播](https://opentelemetry.io/docs/concepts/context-propagation/)。
- **同URL可能E或D：合理。**角色由因果关系和调用点决定；GET /cron\_list既可独立访问也可作为结果页。不要将“D只能承接”的调用责任误当成URL固定的认证属性。
- **D缺失兼容降级：可以接受，但须如实限定。**缺失生成片段ID不会恢复原链。现稿已明确验收失败，这是准确表述。missing不能自动区分真实入口与漏传；可对已知D入口另作诊断，但无需本期强制400或新增数据库。不能宣称角色表已经在运行时阻止下游建根。
- **Header与原生表单分别承载：可行。**原生GET表单需将传输字段放入entry list，不能只依赖action query；POST action可带保留query。见[WHATWG表单提交算法](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#form-submission-algorithm)。实际URL工具应覆盖重复参数和完整next编码；合法UUID不是凭据，但query仍可能进入日志/Referer。
- **ContextVar、finally恢复与定时新根：合理。**跨线程显式传值，不传恢复token；已有execution\_context\_executor只处理scheduled\_run\_time，不能假定request\_id已自动传播。见[Python 3.11 ContextVar](https://docs.python.org/3.11/library/contextvars.html)。需在实际gevent/线程模型验证，不为此新增队列。
- **T与现有执行关联E并存：合理。**追踪关联与执行归属职责不同，保留E和签名能减少迁移风险。外部异步回传必须由合作方保留T；无法单方闭合不受控系统。
- **轻量相关性协议：足够。**本期不承诺调用树，因而无需强制新增span、操作表或完整OTel平台。W3C traceparent含父节点等字段，自定义UUID Header不等于标准互通。见[W3C Trace Context](https://www.w3.org/TR/trace-context/)。
- **缓存策略：保守取舍而非强制最佳实践。**统一private,no-store能降低动态关联响应缓存回放风险，但有成本；现稿已要求原缓存/流量基线，按该门禁执行即可，不能直接声称无性能影响。见[RFC 9111](https://www.rfc-editor.org/rfc/rfc9111.html)。

## 5. 专业性与复杂度判断

rev.9相较rev.7已补足具体链、角色表、无状态限制与可验证边界，工程表达明显更完整。当前主要问题不是缺少更多架构组件，而是**把通用模式与服务端返回值直接推广成所有页面的真实调用行为**。

推荐保留现有公共接收器、发送工具、作用域和URL工具，将库存补成“方法＋页面/事件函数＋传输方式＋前置/后置请求＋终止分支”。该细化是落实当前目标所需的工程工作，不应新增数据库或逐服务传参。E/B/D/R/X是文档符号，不必变成五套运行时框架；实现上仍可归纳为创建、采用、发送和恢复少数公共能力。

当前verify\_rev9\_contract.py只证明JSON与HTML相等、路由未漏登记及必要词条存在；这些表与图可能共同描述错，门禁仍会通过。它没有分析JS实际事件处理器，也没有运行浏览器。其“document only”限制是正确的，但不能以通过结果替代调用图准确性。新增源码事实探针能固定本次反例，实施时仍需浏览器Network与文件日志的真实验证。

## 6. 建议的最小整改与放行条件

1. 先修四项P1：拆分列表/详情手动执行，补task\_detail原生XHR，纠正标签三种动作并画双POST，拆分cron\_retire GET/POST两种入口。
2. 将每条真正发送点绑定ctx创建/采用和终止分支；不要把虚构请求加入验收，更不能为了凑图改变页面行为。
3. 补充ctx轮换载体一致性与非导航完成合同；检查Header/query同时存在场景。
4. 设计确认后逐批实现，覆盖独立入口、带T下游、已知D漏传、并发隔离、异常恢复与外部合作边界。以真实Network/日志同T和生成次数为准。

本评审建议**修订后再确认实施**，不要求推翻主方案。不能因为当前实现尚未接入就列为Bug；本报告仅将明确错误的源码关系和影响实施一致性的合同缺口列为发现。浏览器/外部端到端验收尚未执行，P1/P2是设计风险分级，不代表线上事故等级。

## 7. 本轮实际验证

```
.venv-py311/bin/python doc/qa/evidence/request-id-rev9-review-2026-11-05/probe.py
.venv-py311/bin/python doc/qa/evidence/request-id-coverage-2026-11-05/verify_rev9_contract.py
.venv-py311/bin/python doc/qa/evidence/request-id-coverage-2026-11-05/verify_inventory.py
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
.venv-py311/bin/python -m unittest tests.test_check_doc_completeness -v
git diff --check
```

2026-11-05实际检查：源码探针6组事实通过；rev.9清单/合同门禁及隔离路由/日志指纹核对通过（零DB连接/零scheduler启动）；419 HTML登记完整，3196引用零断链，索引结构单测4/4、git diff --check通过；HTML/Markdown全仓同步检查通过。报告HTML/Markdown在线均HTTP 200，浏览器已打开并确认标题、6项发现及正文可见。新协议业务链、真实代理与外部系统运行验收未执行。

本轮只新增评审HTML/Markdown、只读证据及索引；不改原设计或应用实现，不将发现项标记已修复。无修复动作，因此没有编造修复复盘；整改应在后续设计修订和实施中分别记录。

[Markdown版](request-id-rev9-technical-review-2026-11-05.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
