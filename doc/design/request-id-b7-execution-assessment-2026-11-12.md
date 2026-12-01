# Request ID B7 执行链路评估与实施设计

> HTML 版：[request-id-b7-execution-assessment-2026-11-12.html](request-id-b7-execution-assessment-2026-11-12.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID B7 执行链路评估与实施设计

2026-11-12 · rev.3 · B7a及可控B7b本地已验收；生产合作方待验证。承接[主计划B7](request-id-implementation-plan-2026-11-05.html#tracking)，不改写B0—B6冻结证据。无前端可见变更。

**确认记录：**rev.1按仓库“设计文档→用户Review并明确确认→实现”先行落库。用户随后明确确认“按上述设计实施B7a及可控B7b，完成验证并明确验收结果和生产合作方的待验证项”，本轮据此实施。rev.1方案描述保留设计依据，当前状态和实跑结果以§8为准。

## 版本记录

rev.3：修正旧transport测试Context隔离及工具术语，完成1380项Python整仓复验（1356通过、24跳过）、6个JS文件、真实HTTP/代理/异步/权限专项和本地登录交付；生产合作方、生产代理与完整私网/TLS部署链仍NOT\_RUN。补齐七项复盘、证据归档与待验证清单。

rev.2：用户确认按本设计实施B7a及可控B7b，已接入最小execution scope、两个显式出站Header及E日志上下文；新增实际装饰器、真实线程、HTTP/代理/异步回传验证。早期scope异常额外在恢复前记录execution.scope\_failed，日志故障不掩盖原异常。最新验收以下方本轮实施记录为准。

rev.1：基于当前源码核对十项发现，补齐入口/承接链路、最小作用域、出站和回传接口、日志语义、分批验收及安全验证边界。仅新增本文及双索引登记；未变更产品、测试或CI行为。

## 前置交付契约矩阵

| 对象/传输 | 调用方与认证边界 | 产生/承接责任与非法行为 | 响应/日志与验收 |
| --- | --- | --- | --- |
| POST /cron\_run\_now | 列表或详情按钮；原cron:write、资源scope和CSRF | B5发送已有T，B1校验并承接；缺失/非法由B1生成HTTP根。同步cron\_do承接此有效T，不重新生成 | 原JSON字段、结果URL和HTTP完成事件保留；HTTP响应X-Request-Id=T。隔离Operator正向、Viewer/跨组/CSRF反向 |
| APScheduler→@single\_task任务，无HTTP | 调度器工作线程；不套用Web用户身份 | 每次实际进入装饰器的新激活生成uuid4 T，不能采用线程残留值；one\_shot同样新根 | 配置读取/抢锁/释放和函数体同T；退出恢复父值。调度器在装饰器之前抑制/错过的任务仍属调度器事件，不宣称已有执行T |
| cron\_do→业务触发URL，GET/POST | 显式触发发送点；原URL校验、DNS pinning、签名、超时、禁止跟随重定向 | 仅新增X-Request-Id: T；这里必须使用执行scope已有T，不能另建根。正常产品调用缺scope视为契约缺陷，不静默制造第二根 | 原GET query或POST JSON中的cronpilot\_trace\_id=E、cronpilot\_sign及既有保留策略不改；两个方法分别验证。Header是诊断信息，不授予权限 |
| 业务方→异步任务/下游HTTP | 业务方拥有其线程/队列/HTTP客户端 | 接收有效T并显式保存到该任务的元数据，发送下游时承接；CronPilot无法替它自动完成。不得用共享全局“当前ID” | 真实发送、接收与异步转发记录相等；缺失透传只能声明断链，不自动重发业务 |
| POST /api/cron/add\_log，form | 业务方；现有API认证、cron:write及任务scope | Header承T；form继续使用cronpilot\_trace\_id=E、content。B1缺失/非法处理不变，不能由E推导或从数据库补造T | JobLogItems按E关联，HTTP响应和完成日志按T关联；未授权/跨组拒绝且零新增进度行。无新增必填body字段 |
| 代理、部署及文档交付 | 代理配置与合作端维护方 | 检查X-Request-Id是否保留/覆盖，不把ID当可信身份；不复制Authorization/签名到追踪日志 | 本地可控网络与生产代理分开验收；本文HTML/同名MD和双索引。无页面改动，浏览器只验证本地登录、主页和文档可达，不能代替后端执行证明 |

## 1. 问题、根因与总评

主计划方向合理：完成从HTTP动作或调度激活到执行、出站和进度回传的关联，恰好承接B5/B6；没有必要新增操作表、数据库字段、自动重试或业务幂等机制。但是，当前代码只具备HTTP公共底座和执行ID，尚不能声称执行链完整贯通。根因是入口作用域、执行上下文和外部协议分属不同层，HTTP上下文不会自动穿过调度线程与合作方异步队列。

**结论：**建议批准下述收敛后的B7a和可控B7b；生产合作验证作为独立里程碑。Request ID是本次诊断关联T，执行日志标识是E，二者可以同时出现。本稿不讨论T是否升级为业务操作/幂等键。

## 2. 十项发现与合理性评估

| 发现/性质 | 代码依据与判断 | 处理及验收 |
| --- | --- | --- |
| F1 高：只在函数体内建scope会漏锁阶段；设计约束 | functions.single\_task先读configs、连接Redis并可能直接返回，之后才调用cron\_do | 执行scope必须在装饰器inner入口建立，覆盖配置异常、锁抑制和释放异常；不能只包业务请求 |
| F2 高：旧日志别名由T改写为E且未局部恢复；当前代码事实 | crons.py在创建pending JobLog后调用\_ctx\_trace\_id.set(trace\_id)，当前日志filter从该上下文覆盖record.trace\_id；canonical request\_id与HTTP响应Header没有被这处赋值覆盖，不能将别名问题误称为所有T丢失 | 旧trace\_id日志别名在scope内保持T，execution\_trace\_id写E；DB JobLog.trace\_id和ExecutionTracer继续E。退出token reset恢复父值 |
| F3 高：错误继承调度线程旧值；潜在实现风险 | executor目前仅传scheduled\_run\_time；不能据此推断T自动传递 | 定时/一次性激活每次新T；仅显式manual且有真实HTTP上下文才继承有效T。工作线程复用与并发实测 |
| F4 高：执行出站未发送T；当前覆盖缺口 | cron\_do两个\_http.get/post调用只有user-agent Header | 两个发送点显式合并X-Request-Id，不改全局requests Session，不向告警Webhook等额外目标自动传递 |
| F5 中：复用HTTP scope会破坏调度延迟；潜在实现风险 | request\_tracking.\_scope\_values将scheduled\_run\_time置None；executor负责设置/恢复真实计划时间 | 单独最小execution scope；保留计划时间。enqueue\_time在执行包装入口重置并最终恢复；回归原指标和事件 |
| F6 中：E分配碰撞与早期日志不能混淆；边界 | cron.start在pending分配之前；唯一冲突最多重分配E三次 | 最终E成功分配后才写execution\_trace\_id；分配前日志E为空是合法阶段，不给它伪造最终E；不移动已有事件以改变时序 |
| F7 高：合作方不会自动透传；外部依赖 | add\_log按E找JobLog并做权限/scope，未存储或推导T；B1只接收到达的Header | 合作端显式传T，异步任务显式携带；验证认证回传及拒绝路径，不改add\_log业务schema，也不以E代T |
| F8 高：本地回环验证可能绕开安全边界；验收风险 | url\_security.validate\_and\_resolve\_url对loopback硬拒绝；block\_private\_ip=0与observe开关均不能放行执行阶段硬禁止地址 | 禁止为了测试放宽生产SSRF。完整执行集成优先使用本次拥有的非硬禁止私网服务；loopback若替换URL解析边界，只能认证传输/关联，须明示替身，不能称完整安全链通过 |
| F9 中：自定义关联Header不等于标准分布式追踪；术语 | 本项目使用带连字符UUID的X-Request-Id；W3C协议还有traceparent及父span等语义 | 定位为轻量关联方案，不增加OpenTelemetry/采样/span平台；不能宣称W3C兼容或exactly-once |
| F10 中：测试替身及完成状态容易夸大；证据边界 | 现有executor测试使用\_InlinePool；已有transport测试调用cron\_do.\_\_wrapped\_\_绕过锁包装 | 保留旧测试但新增实际装饰入口、真实单工作线程复用/双线程并发、真实HTTP传输及生产合作证据分层；本地PASS不关闭生产NOT\_RUN |

## 3. 完整接口链路与唯一生成点

```
手动：浏览器动作T → POST /cron_run_now [B1承接T]
      → 同线程cron_do(manual) [承接T] → single_task配置/锁
      → cron_do业务体 [分配E] → GET或POST业务URL [Header T，业务E/签名]
      → 业务方异步工作 [显式携T/E] → POST /api/cron/add_log [Header T，form E/content]
      → 原HTTP结果/详情GET [B5承T]

定时：调度线程 → executor [只携计划时间]
      → single_task入口 [此处生成新T] → 配置/锁 → cron_do(schedule/one_shot)
      → 出站、业务异步与add_log同上；下一次激活生成U，不沿用T
```

手动同步调用已由main/views.py的cron\_run\_now确认；目前没有必要把整个HTTP Context复制进executor。异步进度可能晚于手动响应，图示表示关联关系，不保证回传先于响应。锁抑制有T但无E/出站请求；任务被调度器提前抑制则根本未进入本scope，不能虚构执行。

## 4. 最小实现设计：数据、接口、上下文与日志

**数据库及API：**不增加/迁移/删除任何表或字段。cron\_run\_now的body/JSON结构不改；业务触发GET/POST只新增可选诊断Header；add\_log仍接收现有form字段和既有认证。T不进入签名计算，不替代E、不承担重放保护。没有新增配置项或依赖。交付时在RELEASE\_NOTES明确Header与日志语义影响；若最终实现发生任何API字段变化，必须单独标注⚠️ API Breaking Change并重新审查，不能隐含扩张。

**拟新增模块：**app/execution\_tracking.py提供execution\_scope和只读Header构造helper。显式设置request\_id、request\_id\_source、legacy trace\_id=T、execution\_trace\_id空、cron/task标签、duration/status及enqueue\_time；每个set保存token，在finally逆序reset。scheduled\_run\_time由executor拥有，本scope不清空、不重写。只使用Python 3.8—3.11支持的set/reset，不采用新版Token上下文管理语法。

**装饰器：**single\_task拟增加keyword-only的inherit\_http=False；只在cron\_do标注True，其他四个任务默认独立根。装饰时读取函数签名，运行时绑定args/kwargs识别trigger\_source，覆盖位置和关键字调用，不能凭函数名猜调用语义。manual且存在真实HTTP及B1有效request\_id时承接；其他情况新uuid4，HTTP来源标记承接，定时新根标记scheduler，脱离HTTP的manual标记server。ID保持B1同样的非零规范UUID格式，不重复接收未校验原始Header。

scope是inner执行的最外层，包含当前enqueue\_time赋值、configs及Redis acquire/release。绑定已有cron\_id时在scope中填上下文供抑制日志使用；其余任务不能假设首个参数就是cron\_id。保持functools.wraps和cron\_do.\_\_wrapped\_\_指向原业务体，不额外堆叠改变既有测试入口。scope不吞业务异常，不把日志故障转成业务重试。

**执行体：**唯一E分配成功后以\_ctx\_execution\_trace\_id写E，替换将E写入\_ctx\_trace\_id的那一处。不改变E的uuid1算法、JobLog和ExecutionTracer关联。两个\_http调用显式使用执行T Header与原user-agent。正常产品调用必须有活跃scope；原\_\_wrapped\_\_测试入口绕过scope时不替它生成T，保持既有无Header测试兼容，此入口不作为产品执行验收依据。

**退出及特殊分支：**无任务/无URL/禁用/SSRF拒绝、配置读取失败、Redis被占用、函数抛错、释放失败都恢复父T/E/标签/计时值；原锁token/TTL/Lua释放策略不改。配置失败和执行失败保持既有业务异常/结果语义。没有自动重试；已有E唯一冲突分配循环不扩展成网络或业务重试。

**日志影响清单：**single\_task的锁抑制/执行期间日志获得T；cron.start及原cron.http\_sending/结果/错误日志获得T，E分配后execution\_trace\_id=E；HTTP完成事件继续T；执行事件表的trace\_id仍E；add\_log HTTP完成日志T、进度行E。任务尚未分配E或任务不存在时允许execution\_trace\_id为空。日志formatter和全局handler配置不改，T不加入Prometheus label，避免高基数。外部日志不保证本端控制。

## 5. 范围、分批和可执行验收计划

范围限于app/common/functions.py、app/crons.py、拟新增execution\_tracking模块及专项测试/验证工具/文档。executor只在实测证明必要时调整；当前评估无需修改。URL安全、认证、scope、签名、状态机、重试策略、告警发送协议和页面布局不变。rev.1确认前只完成只读评估及文档；本轮已收到明确确认。

1. **B7a-1 上下文：**先新增tests/test\_request\_tracking\_execution.py，验证装饰器配置/锁前已绑定T，成功/异常/抑制/释放失败恢复父值；manual位置/关键字、无HTTP manual、schedule与one\_shot、其他四任务新根。真实单工作线程连续两次不同T并恢复原值，双线程barrier并发不串线；计划时间不丢失。
2. **B7a-2 生产执行体：**通过真实工厂、内存数据库、实际装饰cron\_do入口覆盖GET/POST及早退。断言HTTP T=执行日志T=出站Header T；最终E=JobLog/Event/业务参数E且不等于T；E冲突重分配、签名输入、超时、allow\_redirects=False、pinning和指标回归。接收业务接口不得凭T绕过授权。
3. **B7b-1 可控外部链：**先登记所有权再创建服务，使用新空证据目录；实际网络接收T/E→异步任务→带既有认证的add\_log，同T且正确新增一条进度。无认证、Viewer、跨组、缺失/非法T分别验证拒绝或新片段，零越权行。真代理保留/移除/覆盖三分支，异常超时与重定向不得被判通过。仅本次拥有目标可连接；禁止使用开发DB/现有业务URL。
4. **B7b-2 部署合作验证：**逐部署/合作目标记录负责方、接入版本、代理Header策略、实际链路证据、PASS/FAIL/NOT\_RUN和日期。无实际接入权限或记录时保持NOT\_RUN，不用本地代理替代生产TLS网关。B7a与本地B7b可独立交付，但B7整体不能标全部完成。
5. **最终交付：**统一runner回归、源码指纹前后一致、文档同步/门禁，再重启本地服务，GET登录200→浏览器POST登录→主页正常。输出URL、登录方式和验收步骤，保持服务运行；没有明确请求不创建commit。

拟实施后的命令如下，rev.1时专项文件尚未创建，**这些不是本轮已通过的命令**：

```
.venv-py311/bin/python -m unittest tests.test_request_tracking_execution tests.test_single_task_lock tests.test_cron_execution_transport tests.test_execution_context_executor -v
.venv-py311/bin/python scripts/run_test_gates.py --gates unit js --output-dir /private/tmp/cronpilot-b7-gates-NEW-EMPTY
.venv-py311/bin/ruff check app/
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
git diff --check
```

资源前置检查与源码指纹按测试规范执行。原始命令输出先保存.artifacts或本次新建临时目录，归档完整输出与SHA索引；文档仅引用范围与结果。关键判定器需正控、针对性负控以及关闭目标检查的mutant校准，不能靠任意403/500或另一个异常宣称检测到断链。

## 6. 风险、替代方案与回滚

简单地在get/post之前uuid4会制造断链；整个copy\_context会继承多余的HTTP/执行残留；把T覆盖到E会破坏进度与签名。因此选择局部scope加两个显式Header发送点，复杂度与需求相称。无须数据库事务协调表、重试表、全局客户端拦截器或追踪平台。

主要风险是线程复用泄漏、E日志语义变化、计划时间被清空、测试URL绕过安全及外部代理覆盖。回滚先撤出站/合作端传输接入，再撤装饰器scope及E日志上下文改动；保留B1接收与原E/签名/进度协议。不因缺Header自动回滚业务结果或重发任务。合作端脱离本端发布周期，按真实部署清单逐项核对。

## 7. 原始评估依据与设计轮验证

已读实际实现：`app/common/functions.py:218—261`、`app/crons.py:231—668`、`app/main/views.py:995—1020`、`app/request_tracking.py:34—81`、`app/logging_config.py:41—72`、`app/execution_context_executor.py:9—28`、`app/api/views.py:436—477`、`app/services/url_security.py`；AST确认cron\_do是模块级函数，装饰器inner属于single\_task闭包，避免将scope插错层。行号对应本次读取，不是永久锚点。

官方依据：[Python 3.11 Context Variables](https://docs.python.org/3.11/library/contextvars.html)说明set返回token并可恢复旧值，线程上下文彼此独立；本方案据此设计显式作用域，并不假设线程池自动继承。[W3C Trace Context](https://www.w3.org/TR/trace-context/)定义traceparent/tracestate协议；本项目X-Request-Id只是自定义关联约定，本评估不将二者等同。

本轮仅完成源码/AST/官方资料核查与文档门禁。产品执行测试、真实HTTP外部链、生产合作透传均NOT\_RUN；待确认后实施。不引用B6历史结果充当B7验收。

**2026-11-12实际自证：**下列五项命令均exit 0；完整性检查445篇HTML均登记、0失效引用，链接检查3574处引用、0 broken。HTML与MD在线地址各200；CUA实际打开本文，标题、待确认状态、十项发现和链路均可见。核对339个app/datas/tests/scripts源码文件SHA，前后无变化；只读查询开发库确认18张表且cron\_infos/job\_log存在。未启动测试调度器、未发送业务触发、未重启既有服务。原始日志及source-before/results在本地.artifacts/request-id-b7-review-2026-11-12/，不是产品执行验收证据。

```
.venv-py311/bin/python scripts/check_doc_completeness.py --check  # PASS
.venv-py311/bin/python scripts/check_doc_links.py --check         # PASS
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check   # PASS
.venv-py311/bin/python scripts/check_terminology.py --check       # PASS
git diff --check                                                # PASS
```

## 8. 已确认实施与当前验收

当前状态：B7a及可控B7b已经实现并完成本地验收；统一Python/JS、专项及最终HTTP验收通过。生产合作方及生产代理NOT\_RUN，B8未开始，不将整个B7登记为全部完成。

**实际变更：**新增app/execution\_tracking.py，single\_task增加显式inherit\_http和局部scope，cron\_do两处出站使用trigger\_headers，并将唯一分配成功的E写execution\_trace\_id。executor、URL安全、API schema、DB模型及签名函数未改；未引入表、字段、自动重试或全局HTTP拦截。scope异常在恢复之前记录execution.scope\_failed；日志本身异常采用既有有界兜底，原异常仍向外传播。

| 实际验收 | 结果与层级 | 证据/边界 |
| --- | --- | --- |
| 专项模块与原锁/transport/executor回归 | 23项PASS | focused-final2.log；包括新模块14项及原9项，真实工厂、装饰入口、E唯一冲突、超时仅一次、早退、上下文恢复和真实并发线程。出站使用明确替身，不能充当网络证据 |
| 整仓首轮失败及修正专项 | 首轮1380项：3失败、24跳过；修正专项52项PASS | gates-final/unit保留首轮结果；两项B1日志断言揭示旧transport夹具绕过scope污染E，另一项发现新增工具命名不符合术语规范。tests/test\_cron\_execution\_transport.py以copy\_context隔离每个测试的完整生命周期，工具改用进度语义命名，不新增术语豁免。corrective-focused.log证明旧transport→B1→B7及术语检查均通过；整仓复验以下方最终结果为准 |
| 最终统一Python/JS门禁 | PASS：1380运行，1356通过，24跳过，0失败/错误；6个JS文件全部PASS | gates-delivery/run-manifest.json及unit/evidence/result.json；unittest实跑526.147秒，完整矩阵与源码前后指纹检查通过。24跳过为11个旧独立live集成方法及13个依赖jq的发布shell方法，不计通过；本批独占HTTP验证另列，不用单元层代替网络层 |
| 真实executor→真实run\_job→装饰函数，单worker复用 | 两次激活PASS | executor-probe.log及归档probe源脚本；不同T、真实计划时间、退出后T空且计划时间None。不是\_InlinePool自证 |
| 真实HTTP GET/POST→真代理保留→业务端→异步线程→认证add\_log | 两条正向PASS | http-final/result.json：每条原HTTP完成后才释放异步回传，各新增一条进度行；T贯穿响应/代理/业务/回传和结构日志，E/签名/业务字段保留 |
| 代理删除Header、覆盖Header | 两个针对性负控PASS | 都由header\_chain\_broken精确识别；业务仍成功不是追踪成功。关闭Header检查后两个变体会被接受，反证目标检查确实有效；无关业务失败仍判trigger\_failed |
| 真实API认证/权限/scope | 三条反向PASS | 未认证401、Viewer403、跨组200且“任务不存在”；逐项查零进度DML。200本身不算正向成功 |
| 非法Header兼容 | PASS | 有效认证及E不变时，非法T由B1改建新片段；业务进度仍可写入，不能将可观测性校验升级成业务鉴权 |
| 安全边界 | 原执行URL校验拒绝回环：PASS；完整私网/生产TLS链：NOT\_RUN | 工厂用原validate\_and\_resolve\_url验证两个兼容开关均不能放行loopback。HTTP工具仅在隔离进程替换URL解析返回本次端口，实际pinned Session/HTTP/proxy/auth都运行；这不是完整SSRF/DNS部署验收 |
| 资源与源码 | PASS | http-final内的ownership/resources/result及源码SHA；Engine连接前只允许内存SQLite，Session只允许本次拥有的回环端口；三个服务和异步线程均已关闭，最终SHA与当前源码匹配 |
| 本地交付 | 浏览器POST登录与主页PASS | 已重启5001，GET登录200、POST登录302、主页正常可见；后台进程会随工具会话结束而退出，改用前台常驻且调度器关闭，不将启动日志当存活证明 |
| 最终质量及交付文件 | 九项检查exit 0；HTML/MD/归档/SHA地址各200 | Ruff、文档完整性、文档链接、Markdown同步、复盘完整性、术语、OPT一致性、pending同步及git diff --check。CUA实际打开rev.3，确认最终通过/跳过计数及生产NOT\_RUN状态可见 |

```
.venv-py311/bin/python -m unittest tests.test_request_tracking_execution tests.test_single_task_lock tests.test_cron_execution_transport tests.test_execution_context_executor -q
# Ran 23 tests; OK
.venv-py311/bin/python scripts/verify_request_id_execution_http.py --output-dir .artifacts/request-id-b7-2026-11-12/http-final
# status PASS; cases 4; auth_negatives 3; production_partners NOT_RUN; cleanup true/true
.venv-py311/bin/python scripts/run_test_gates.py --gates unit js --output-dir .artifacts/request-id-b7-2026-11-12/gates-final
# 首轮FAIL，原样保留；最终复验改用新空目录如下
.venv-py311/bin/python scripts/run_test_gates.py --gates unit js --output-dir .artifacts/request-id-b7-2026-11-12/gates-delivery
# PASS; 1380 run / 1356 passed / 24 skipped; JS 6 files PASS; source fingerprint unchanged
.venv-py311/bin/python -m unittest tests.test_cron_execution_transport tests.test_request_tracking tests.test_request_tracking_execution tests.test_single_task_lock tests.test_execution_context_executor tests.test_check_terminology -q
# 修正专项52项PASS
```

**证据：**[完整运行证据归档](../qa/evidence/request-id-b7-2026-11-12/evidence.tar.gz)及[归档SHA-256](../qa/evidence/request-id-b7-2026-11-12/evidence.sha256.txt)，内含逐成员SHA清单、首轮失败、最终门禁、HTTP资源所有权/指纹/脱敏事件、复现probe源脚本与本地交付记录。原始工具首轮SQL异常曾打印临时内存token，交付副本已精确脱敏并记录原字节SHA；未导出原始凭据文本。源码前后盘点仅修改common/functions.py、crons.py及旧transport测试，新增execution\_tracking.py、B7测试及HTTP工具，无其他源码变化。

**可复验本地入口：**http://127.0.0.1:5001/rbac/login，使用现有本地admin凭据；进入任务中心确认无500，再打开本文及Markdown。不要点击现有业务任务做验证。执行链复验使用上面的独占内存HTTP工具并选新空输出目录：应为status PASS、四场景、三权限反向、cleanup true/true，生产状态仍NOT\_RUN。凭据不写入文档/证据。

## 9. 修复复盘（七项）

1. **Bug定位：**cron\_do把执行E写入旧日志上下文且未局部恢复；single\_task没有执行T作用域，出站不携T。新增验证工具初稿还存在夹具缺组ID/密码哈希、登录后沿用旧CSRF，以及先标PASS再检查源指纹的结果顺序隐患。整仓发现旧transport测试的绕过装饰器调用污染后续E上下文，以及工具旧业务术语命名。
2. **根因：**先有HTTP接收和旧执行日志字段，跨生命周期的上下文所有权没有统一；旧测试调用原函数体却没有承担外层scope原有的恢复责任，E接入后暴露串扰。验证初稿把登录前后token当成不变，把业务链完成和整个验证完成混为同一阶段，未将资源/指纹纳入最终判定时机。
3. **测试漏洞：**原transport测试绕过装饰器且未隔离Context，executor用内联替身，不能发现锁前断链、跨线程串线和退出残留；B7专项单独执行通过不能替代旧transport→B1的整仓顺序。工具首轮未在等待异步回传前精确断言手动请求业务结果，CSRF拒绝被延后呈现为等待超时；首次冻结前也遗漏了对新工具的术语门禁。
4. **修复：**入口局部scope及token逆序恢复；仅manual继承有效HTTP T；E独立字段和两个显式Header。旧transport测试整个run在独立copy\_context内完成，不为测试修改生产行为，不改变原断言；工具改为进度语义。测试补齐夹具必需字段，真实登录后读取新CSRF，在等待前检查手动HTTP及errcode；最终源码比较通过后才标PASS，清理失败降为ERROR且非零退出。
5. **防护测试：**新增测试覆盖配置/函数/释放/日志故障、抑制、位置/关键字、其他四任务、线程复用/并发、E冲突、超时仅一次、真实安全拒绝及早退。52项修正专项按旧transport→B1→B7顺序复现并通过；既有B1否定断言保留。HTTP工具真实代理正反向、认证反向、结构化事件关联，并校准删除目标检查和无关错误；失败记录保留，未将中间失败计为通过。
6. **同类排查：**核对全部五个@single\_task入口、crons两个HTTP触发发送点、所有\_ctx\_trace\_id写点、request\_tracking的计划时间清空、executor的设置恢复、add\_log鉴权/scope。告警HTTP发送属于不同协议，不顺带加入Header；未复制整个HTTP Context或改签名。其他历史问题和生产代理不冒称已修。
7. **预防方案：**新增落地测试tests/test\_request\_tracking\_execution.py，统一unit发现执行；tests/test\_cron\_execution\_transport.py的run实现为每个绕过装饰器的测试隔离完整Context，未来新增上下文字段也不会泄漏，无须维护脆弱的字段清理白名单。可用python -m unittest tests.test\_cron\_execution\_transport tests.test\_request\_tracking -q复现顺序防护。scripts/verify\_request\_id\_execution\_http.py的validate\_chain及真实keep/drop/replace场景锁定Header关联、业务结果与副作用。第三方可分别运行本节专项命令及HTTP工具，在新空输出目录复现；工具连接前拒绝非本次目标、最终核对源码SHA并检查清理。实际装饰入口、完整测试Context隔离与主动破坏Header验证是本批新增措施。

## 10. 生产合作方及部署待验证清单

本轮未获得生产目标清单和合作端/网关部署证据，以下均NOT\_RUN；不检查开发库内现有业务URL来冒充生产合作目标。整体B7保持部分完成，下一步是逐实际合作方补证据，而非扩建追踪数据库。

1. 每个实际触发目标：记录维护方、环境、接入版本，确认GET/POST接收X-Request-Id且不把它用于认证/签名。
2. 异步队列/线程：逐任务显式保存T/E，恢复后出站/进度回传继续原T；并发两任务不互串，进程重启后持久任务载体仍能恢复T。
3. 实际网关/代理：在各跳采集脱敏Header证据，核对外部合法T保留、缺失/非法值的边界行为、TLS终止、超时和重定向策略；本地HTTP代理不能证明生产TLS/SNI或网关重写配置正确。
4. 进度接口：使用真实既有认证和任务scope，确认T关联日志、E关联正确执行行，未授权/跨组无写入；缺T只产生新片段，不推导T、不自动重发业务。
5. 可观测性与回退：实际日志handler/采集器查询能关联T/E，T不进入指标标签；演练先撤外部透传/发送接入再撤scope，保留原E签名协议。逐项登记PASS/FAIL/NOT\_RUN、日期及证据，缺任一项不宣布该合作目标贯通。

[文档索引](../index.html) · [Markdown](request-id-b7-execution-assessment-2026-11-12.md)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
