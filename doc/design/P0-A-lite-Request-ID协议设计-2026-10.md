# P0-A-lite Request ID请求追踪接入设计（rev.11）

> HTML 版：[P0-A-lite-Request-ID协议设计-2026-10.html](P0-A-lite-Request-ID协议设计-2026-10.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# P0-A-lite Request ID 完整请求链路追踪设计

版本：rev.11 · 日期：2026-11-06 · 实施/复审当前状态统一见[计划§7](request-id-implementation-plan-2026-11-05.html#tracking)。

**一条完整操作链路共享同一个request\_id：首入口生成，下游接收并透传；没有有效上游上下文才建立新链路。**rev.4–6的“仅单次HTTP关联、浏览器后续不传播、定时始终null”已被本版替代。本版以[§7.4.1接口链路](#interface-chain-map)、[§7.4.2入口/承接表](#all-operation-map)及[§7.1–7.7](#implementation-contract)为具体实施依据；链路标识用于排障；业务幂等、去重和业务重试规则仍不在范围。

## 版本记录

| 版本 | 说明 |
| --- | --- |
| rev.11 · 2026-11-06 | 仅修订用户授权的F1/P1：最终响应Header及摘要移至WSGI出口，HTTP耗时口径明确；其余协议与分批不变。[修复评估、实现与验收](request-id-b1-final-response-fix-2026-11-06.html)。 |
| rev.10 · 2026-11-05 | 按独立评审纠正实际页面链路；补原生XHR、独立下线表单、标签双POST；明确载体一致性及非导航完成。仅设计，待确认。 |
| rev.9 · 2026-11-05 | 增加L01–L08具体接口链路、E/B/D/R/X角色和逐接口生成责任；区分正常承接与兼容断链片段，纠正普通启停并非必经check→apply。 |
| rev.8 · 2026-11-05 | 按独立评估补齐唯一根、全部操作映射、URL/next合同、执行scope、外部能力、日志/缓存及分批验收；仅设计修订，待确认。 |
| rev.7 · 2026-11-05 | 纠正单请求范围：增加发起端、原生导航、302、同步/异步及出站/回传的链路传递合同；保留72路由/98日志基线，重新列直接修改位置与边界。 |
| rev.6 | 已识别8类链路，但未实现跨接口上下文传递设计，不能达到本次完整链路目标；不再作为现行合同。 |
| rev.4–5 | 单次HTTP追踪、可选Header、后端兜底、接口与日志清单；接收端基础保留，前端零改造结论撤回。 |
| rev.1–3 | 早期客户端required及错误协议设计，历史保留，不作为本版实施依据。 |

实施状态（2026-11-06）：[B1验收与复盘](request-id-b1-implementation-2026-11-05.html)；[分批计划（当前状态）](request-id-implementation-plan-2026-11-05.html#tracking)。rev.11仅改变F1最终响应出口；历史版本记录的“未实施”描述保留当时事实。

## 交付契约

| 对象 | 本版合同 |
| --- | --- |
| 链路入口 | 浏览器一次业务动作、外部API入口或一次定时执行。根产生一次ID；后续接口同ID，不能每个节点再生成。 |
| 接收端 | 优先验证并采用上游Header/受控导航参数；缺失时兜底新根，但不得把兜底成功当作链路连续性证明。 |
| 发起端 | 必须将当前链路ID带到因本动作产生的后续请求。上下游透传是本批能力，不再全部交给后续讨论。 |
| 认证 | 保持Session/Token/CSRF/Scope；request\_id不赋权，不替代业务主键，不用于判断已执行。 |
| 数据/页面 | 无业务数据库新增字段、无JSON信封新增字段。新增Header/导航传输规则及前端上下文组件；表单视觉布局不变，不新增业务必填输入。 |
| 验收 | 以完整链路的所有HTTP/服务/执行日志同ID为准，不能只证明每条请求各有ID。重试ID及幂等仍另议。 |

## 1. 问题与根因

现有后端只读取或生成ID；旧方案即使每条HTTP都能单独定位，浏览器核实→提交→跳转、出站HTTP→回传仍会断开。根因是把路由规则误作追踪边界，遗漏发起端传递责任。方案必须同时定义“生成在哪、谁传递、链路何时结束”。

## 2. 链路边界及范围

链路从一个明确动作或调度激活开始，覆盖为完成该动作而产生的预检/提交/跳转/结果查询及真实服务调用。打开列表与随后无关的多个动作不能共用页面级全局ID；后续新的业务动作建立自己的上下文。这里定义的是因果追踪范围，不规定业务重试如何取ID，也不建立幂等记录。

本地业务路由仍为63条TRACK、资源/探针9条EXEMPT，精确清单保留。资源不参与业务因果链、不从页面继承业务Header；404/405由应用处理时沿用收到的上下文。定时执行是新的根，不永久继承创建任务时的请求ID。

## 3. 生成与接收协议

| 位置 | 生成/采用规则 |
| --- | --- |
| 浏览器明确业务动作入口 | 仅P-A等明确新动作调用拟新增CpTrace.begin()生成UUIDv4；P-F表单采用已有T（adopt），禁止提交时重复begin。本动作预检、提交及后续导航显式持有该对象。优先crypto.randomUUID，兼容用crypto.getRandomValues设置UUID位；不用Math.random。 |
| 首次打开独立业务表单、外部API无上游ID | 服务器G1创建根UUIDv4。独立表单若GET即属于此操作链，将当前ID带入该表单的action导航参数；不能将列表页ID套用给所有操作。 |
| API/内部HTTP/回传有上游ID | X-Request-Id校验通过则沿用，禁止另生成。无ID的新根兼容生成；调用方未传下游上下文属于链路缺口，不因兜底而视作达标。 |
| 定时根 | 在定时任务入口作用域建立一次UUIDv4链路根T，覆盖single\_task/cron\_do及出站；原执行trace E按既有规则保留，二者用途不同。同步手动执行已有上游T时沿用，不再建根。 |

### 3.1 G0/G1/P1算法

1. G0资源豁免：不生成/传播业务ID，作用域临时隔离后恢复。
2. G1业务接收：只收X-Request-Id及保留导航参数\_cp\_trace，不读原request\_id业务字段。Header与导航参数同时出现时必须规范化后一致，来源优先标header；仅导航参数则标navigation；冲突/多值/非法均安全替换为新根并记录原因（含invalid\_conflict），不能默默挑一个。缺失创建新根，合法保留。
3. UUID规范：标准36字符8-4-4-4-12、十六进制、小写规范化、拒绝全0；接收不限制版本，生成默认标准库uuid.uuid4。标准算法为安全随机16字节，设version/variant位，122随机位。已存在有效ID绝不走生成分支。
4. P1发起：从当前动作上下文获取ID并附到后续请求；同源Ajax/fetch/内部HTTP用Header，原生form/导航/302用\_cp\_trace（POST放action query；GET表单用同名保留hidden传输字段）。同一个动作的并行子请求共享该对象，不通过全局变量/全局Cookie串其他动作。
5. 作用域：进入保存恢复令牌，退出按栈恢复原值。结束本动作释放浏览器上下文；结果页后续独立操作依§7.2采用独立种子或调用begin，不盲目从location继续继承。

格式错误不新增协议400，保留原业务响应策略；但日志中明确该输入被替换，链路不连续，不能宣称追踪成功。没有收到上游ID时，服务器无法仅凭路径准确判断“真根”还是“调用方漏传”，完整性必须以发起端和链路验收保证。

## 4. 透传和上下文实现

| 边界 | 必须实现 | 避免的问题 |
| --- | --- | --- |
| 浏览器Ajax/fetch | 拟新增CpTrace组件；依§7.2创建或采用上下文，预检/提交/刷新显式传递。common-redesign/cron-status/dashboard/users等调用点接入；只对同源或明确支持的业务目标加Header。 | 不能在每次beforeSend生成新值，也不能全局ajaxSetup固定一个页面ID。 |
| 原生form和无JS fallback | 原生POST form action追加\_cp\_trace；GET form须用保留hidden字段\_cp\_trace，因为GET提交会重建query。值来自独立表单ctx；动态form创建处采用当前动作上下文。无需改成Ajax，不增加隐藏业务字段；\_cp\_trace仅为传输字段。 | 原生submit无法设置Header，且form.submit()会绕过普通submit事件；不能只靠一个全局监听。 |
| JSON url导航与302 | 前端跳转工具把当前上下文附到同源业务导航URL；后端对属于链路继续的同源Location追加同ID。保留原路径/业务query/fragment，禁止向资源或无关外部Location传播。 | 只在POST响应返回Header，浏览器不会自动把它带到下一次导航。 |
| 保留参数过滤Q1 | hook先读request.args中的\_cp\_trace，再由拟新增business\_args/business\_values过滤此保留参数后构造业务字典。不得读取/改写注册申请request\_id；不得将\_cp\_trace加入业务筛选、签名或保存字段。 | 已读main/views.py的cron\_list、job\_log\_list、job\_log\_all\_list、cron\_add、cron\_edit、operation\_log\_list及api/views.py::crons\_legacy有to\_dict入口，这些位置需要直接接入Q1，不再声称所有view零修改。 |
| Python view→service→repo、批量循环 | ContextVar直接沿用，不生成新ID、不逐方法增加参数。一个HTTP请求一个完成摘要，多条摘要可共享同一链路ID。 | 把内部函数调用误当新请求；每个批量项再分配追踪ID。 |
| 同步手动执行 | 保留当前request\_id，原execution\_trace\_id单独记录；finally恢复调用者。HTTP耗时用http\_duration\_ms，执行耗时仍duration\_ms。 | 执行trace覆盖整个HTTP链路ID。 |
| 定时线程、跨线程/greenlet/队列边界 | 每次定时激活在最外层建立链路根T，原执行trace E仍独立；执行候选重分配不能改T。链路内真正跨执行上下文时传ID值，在接收端set并finally恢复，不能传ContextVar token或继承无关线程残留。 | 线程切换丢ID或把上一次执行串入本次；本批不引入新队列。 |
| 配置的触发HTTP与业务回传 | cron\_do出站显式携带当前X-Request-Id，保留现有签名/cronpilot\_trace\_id协议；外部业务若回传add\_log，必须转发收到的X-Request-Id才能闭合链路。 | 不能用body中的执行trace自动假装已有完整HTTP链路，也不跳过回传认证/Scope。 |

导航传输的\_cp\_trace只是一种承载方式，仍是同一个ID；当前源码无该保留参数。必须限定合法随机UUID，受控同源导航才追加；不拼用户/Token等数据。不用localStorage/Session全局“当前ID”；多标签、多动作、并行请求各有上下文。结果页bootstrap读入上下文后，清理地址栏的保留参数并阻止无关分页/新动作继承；原生无JS时业务链接/表单重新构造或Q1过滤，不从当前query盲目拼接。已经发生的入站日志仍保留原链路。事件处理器通过闭包/参数持有ctx，不能在首个Ajax完成时清掉整个动作的上下文；并行子请求/结果导航结束后释放。多表单页面的独立动作分别建ctx，无JS的独立form可由服务器为该form准备独立根种子，不能把页面ID统一塞给所有form。

HTTP状态保存在request.environ私有state，g.request\_id/g.trace\_id只是兼容别名；嵌套请求共享AppContext时不得覆盖外层恢复句柄。WSGI响应头出口复用已确定ID，teardown同上下文reset一次。认证/CSRF/Schema拒绝也应沿用上游ID并回传。

### 4.1 必须改动的发起端

app/templates/redesign/task\_detail.html的原生XHR与实际r.url导航必须单独接入；cron\_retire.html独立表单采用GET种子。app/static/js/common-redesign.js负责Ajax表单及JSON url跳转；cron-status.js贯穿核实/应用/刷新；dashboard/users的fetch及动态form显式传ctx；register原生form及独立页面、task\_form/user\_form/cron\_retire等表单模板由contextprocessor提供链路action URL。拟新增request-trace.js须覆盖独立认证页面，不仅依赖\_base。API脚本/Swagger可从根调用开始携带Header；下游调用必须沿用，OpenAPI继续将单入口Header标optional，因为新根仍可由服务端建立。

**页面对比：**按钮、字段、布局、表单提交方式均不改变；变化在网络链路。Before：预检A、提交B、跳转C的日志无法按一个ID找齐；After：这些因果子请求均携带T、服务内也为T。若实施需新增可见控件，须先补UI Before/After再确认。

## 5. 接口与日志清单的适用方式

以下72规则/17文件98调用基线保留。H1/O1是接收端；新增P1是发起端透传，Q1是保留query过滤。不是所有路由各写一套生成器，但也不再是“只改全局hook、不改客户端”。API JSON body保持，新增导航参数及Location/JSON url中的同源链路传输需明示兼容并验收。

### 5.2 全部接口逐项登记：实际运行时路由基线

**清单按HTTP路由规则计数，不代表独立业务流程；别名、上下游和服务调用关系见[§5.4链路边界](#request-chain-boundaries)。**

本轮通过隔离testing应用读取url\_map：业务数据库仅内存，禁止Engine.connect，scheduler.init\_app/start和日志落盘初始化均mock；未发业务请求。实际注册72条URL规则，63条TRACK、9条EXEMPT。这里的“条”是URL规则而非请求次数，别名分别列出；HEAD/OPTIONS按Flask实际自动方法列出。证据：[完整登记JSON](../qa/evidence/request-id-coverage-2026-11-05/coverage-registry.json)、[原始url\_map](../qa/evidence/request-id-coverage-2026-11-05/runtime-routes.json)、[隔离采集脚本](../qa/evidence/request-id-coverage-2026-11-05/generate_inventory.py)、[登记/日志清单生成脚本](../qa/evidence/request-id-coverage-2026-11-05/build_registry.py)、[清单漂移自检](../qa/evidence/request-id-coverage-2026-11-05/verify_inventory.py)。

**变更代码说明：**H1＝接收端全局追踪hook、响应头与动态no-store；发起端还必须执行P1链路透传，不能把本表误读为只改后端即可；O1＝已有OpenAPI业务operation增加可选Header及响应Header文档；旧兼容接口若无operation只更新兼容说明，不因此新增operation（自动HEAD/OPTIONS不额外伪造OpenAPI业务operation）；E0＝豁免、响应/缓存保持、无UUID生成。业务字段不变；Header可承载上游链路ID，原生导航用保留参数\_cp\_trace；Q1表示移除该传输参数后再构造业务筛选/表单字典，具体位置见§4。生成/接收算法见G1。

| 编号 | URL | 全部方法 | endpoint | 变更/生成 | 当前来源 |
| --- | --- | --- | --- | --- | --- |
| RID-001 | `/api/auth/token` | OPTIONS,POST | `api.api_auth_token` | H1＋O1／G1 | app/api/views.py:58 |
| RID-002 | `/api/cron/add_log` | OPTIONS,POST | `api.cron_add_log` | H1＋O1／G1 | app/api/views.py:435 |
| RID-003 | `/api/cron/detail` | GET,HEAD,OPTIONS | `api.cron_detail` | H1＋O1／G1 | app/api/views.py:326 |
| RID-004 | `/api/cron/log/detail` | GET,HEAD,OPTIONS | `api.cron_log_detail` | H1＋O1／G1 | app/api/views.py:379 |
| RID-005 | `/api/cron/logs` | GET,HEAD,OPTIONS | `api.cron_logs` | H1＋O1／G1 | app/api/views.py:242 |
| RID-006 | `/api/cron/query` | GET,HEAD,OPTIONS | `api.cron_query` | H1＋O1／G1 | app/api/views.py:135 |
| RID-007 | `/api/cron/retire` | OPTIONS,POST | `api.cron_retire_api` | H1＋O1／G1 | app/api/views.py:484 |
| RID-008 | `/api/cron/status` | OPTIONS,POST | `api.cron_status` | H1＋O1／G1 | app/api/views.py:524 |
| RID-009 | `/api/cron` | OPTIONS,POST | `api.crons` | H1＋O1／G1 | app/api/views.py:662 |
| RID-010 | `/api/cron/add` | GET,HEAD,OPTIONS,POST | `api.crons_legacy` | H1＋O1＋Q1／G1 | app/api/views.py:707 |
| RID-015 | `/api_doc` | GET,HEAD,OPTIONS,POST | `main.api_doc` | H1／G1 | app/main/views.py:413 |
| RID-016 | `/cron_add` | GET,HEAD,OPTIONS,POST | `main.cron_add` | H1＋Q1／G1 | app/main/views.py:807 |
| RID-017 | `/cron_batch_del` | GET,HEAD,OPTIONS,POST | `main.cron_batch_del` | H1／G1 | app/main/views.py:1204 |
| RID-018 | `/cron_del` | GET,HEAD,OPTIONS,POST | `main.cron_del` | H1／G1 | app/main/views.py:1198 |
| RID-019 | `/cron_edit` | GET,HEAD,OPTIONS,POST | `main.cron_edit` | H1＋Q1／G1 | app/main/views.py:854 |
| RID-020 | `/` | GET,HEAD,OPTIONS,POST | `main.cron_list` | H1＋Q1／G1 | app/main/views.py:198 |
| RID-021 | `/cron_list` | GET,HEAD,OPTIONS,POST | `main.cron_list` | H1＋Q1／G1 | app/main/views.py:198 |
| RID-022 | `/cron_reschedule` | OPTIONS,POST | `main.cron_reschedule` | H1／G1 | app/main/views.py:1048 |
| RID-023 | `/cron_retire` | GET,HEAD,OPTIONS,POST | `main.cron_retire` | H1／G1 | app/main/views.py:1022 |
| RID-024 | `/cron_run_now` | OPTIONS,POST | `main.cron_run_now` | H1／G1 | app/main/views.py:993 |
| RID-025 | `/job_batch_delete` | GET,HEAD,OPTIONS,POST | `main.job_batch_delete` | H1／G1 | app/main/views.py:801 |
| RID-026 | `/job_log_all_list` | GET,HEAD,OPTIONS,POST | `main.job_log_all_list` | H1＋Q1／G1 | app/main/views.py:724 |
| RID-027 | `/job_log_delete` | GET,HEAD,OPTIONS,POST | `main.job_log_delete` | H1／G1 | app/main/views.py:795 |
| RID-028 | `/job_log_detail` | GET,HEAD,OPTIONS | `main.job_log_detail` | H1／G1 | app/main/views.py:671 |
| RID-029 | `/job_log_item_list` | GET,HEAD,OPTIONS,POST | `main.job_log_item_list` | H1／G1 | app/main/views.py:655 |
| RID-030 | `/job_log_list` | GET,HEAD,OPTIONS,POST | `main.job_log_list` | H1＋Q1／G1 | app/main/views.py:579 |
| RID-031 | `/operation_log_list` | GET,HEAD,OPTIONS,POST | `main.operation_log_list` | H1＋Q1／G1 | app/main/views.py:1072 |
| RID-032 | `/api/tags/suggest` | GET,HEAD,OPTIONS | `main.tag_suggest` | H1／G1 | app/main/views.py:1180 |
| RID-033 | `/task_detail` | GET,HEAD,OPTIONS | `main.task_detail_v2` | H1／G1 | app/main/views.py:430 |
| RID-034 | `/cron_status_apply` | OPTIONS,POST | `main.update_status` | H1／G1 | app/main/views.py:940 |
| RID-035 | `/cron_status_check` | GET,HEAD,OPTIONS | `main.update_status` | H1／G1 | app/main/views.py:940 |
| RID-036 | `/update_status` | OPTIONS,POST | `main.update_status` | H1／G1 | app/main/views.py:940 |
| RID-041 | `/rbac/api_token` | GET,HEAD,OPTIONS | `rbac.api_token_page` | H1／G1 | app/rbac/views.py:576 |
| RID-042 | `/rbac/api_token/reset` | OPTIONS,POST | `rbac.api_token_reset` | H1／G1 | app/rbac/views.py:590 |
| RID-043 | `/rbac/audit-logs` | GET,HEAD,OPTIONS | `rbac.audit_logs` | H1／G1 | app/rbac/views.py:1226 |
| RID-044 | `/rbac/password` | GET,HEAD,OPTIONS,POST | `rbac.change_password` | H1／G1 | app/rbac/views.py:444 |
| RID-045 | `/rbac/complete_profile` | GET,HEAD,OPTIONS,POST | `rbac.complete_profile` | H1／G1 | app/rbac/views.py:540 |
| RID-046 | `/rbac/profile` | GET,HEAD,OPTIONS,POST | `rbac.edit_profile` | H1／G1 | app/rbac/views.py:476 |
| RID-047 | `/rbac/forgot_password` | GET,HEAD,OPTIONS | `rbac.forgot_password` | H1／G1 | app/rbac/views.py:438 |
| RID-048 | `/rbac/groups/add` | GET,HEAD,OPTIONS,POST | `rbac.groups_add` | H1／G1 | app/rbac/views.py:1169 |
| RID-049 | `/rbac/groups/edit` | GET,HEAD,OPTIONS,POST | `rbac.groups_edit` | H1／G1 | app/rbac/views.py:1190 |
| RID-050 | `/rbac/groups` | GET,HEAD,OPTIONS | `rbac.groups_list` | H1／G1 | app/rbac/views.py:1109 |
| RID-051 | `/rbac/login` | GET,HEAD,OPTIONS,POST | `rbac.login` | H1／G1 | app/rbac/views.py:318 |
| RID-052 | `/rbac/logout` | OPTIONS,POST | `rbac.logout` | H1／G1 | app/rbac/views.py:390 |
| RID-053 | `/rbac/register` | GET,HEAD,OPTIONS,POST | `rbac.register` | H1／G1 | app/rbac/views.py:399 |
| RID-054 | `/rbac/registration_review/approve` | OPTIONS,POST | `rbac.registration_approve` | H1／G1 | app/rbac/views.py:1379 |
| RID-055 | `/rbac/registration_review/batch_approve` | OPTIONS,POST | `rbac.registration_batch_approve` | H1／G1 | app/rbac/views.py:1502 |
| RID-056 | `/rbac/registration_review/batch_reject` | OPTIONS,POST | `rbac.registration_batch_reject` | H1／G1 | app/rbac/views.py:1525 |
| RID-057 | `/rbac/registration_review/reject` | OPTIONS,POST | `rbac.registration_reject` | H1／G1 | app/rbac/views.py:1398 |
| RID-058 | `/rbac/registration_review` | GET,HEAD,OPTIONS | `rbac.registration_review` | H1／G1 | app/rbac/views.py:1289 |
| RID-059 | `/rbac/tags/create` | OPTIONS,POST | `rbac.tag_create` | H1／G1 | app/rbac/views.py:1617 |
| RID-060 | `/rbac/tags/delete` | OPTIONS,POST | `rbac.tag_delete` | H1／G1 | app/rbac/views.py:1695 |
| RID-061 | `/rbac/tags` | GET,HEAD,OPTIONS | `rbac.tag_manage` | H1／G1 | app/rbac/views.py:1556 |
| RID-062 | `/rbac/tags/rename` | OPTIONS,POST | `rbac.tag_rename` | H1／G1 | app/rbac/views.py:1657 |
| RID-063 | `/rbac/tags/tasks` | GET,HEAD,OPTIONS | `rbac.tag_tasks` | H1／G1 | app/rbac/views.py:1676 |
| RID-064 | `/rbac/tags/update` | OPTIONS,POST | `rbac.tag_update` | H1／G1 | app/rbac/views.py:1638 |
| RID-065 | `/rbac/users/add` | GET,HEAD,OPTIONS,POST | `rbac.users_add` | H1／G1 | app/rbac/views.py:670 |
| RID-066 | `/rbac/users/edit` | GET,HEAD,OPTIONS,POST | `rbac.users_edit` | H1／G1 | app/rbac/views.py:771 |
| RID-067 | `/rbac/users` | GET,HEAD,OPTIONS | `rbac.users_list` | H1／G1 | app/rbac/views.py:604 |
| RID-068 | `/rbac/users/reset_password` | OPTIONS,POST | `rbac.users_reset_password` | H1／G1 | app/rbac/views.py:1020 |
| RID-069 | `/rbac/users/reset_token` | OPTIONS,POST | `rbac.users_reset_token` | H1／G1 | app/rbac/views.py:1040 |
| RID-070 | `/rbac/users/set_active` | GET,HEAD,OPTIONS,POST | `rbac.users_set_active` | H1／G1 | app/rbac/views.py:1063 |
| RID-071 | `/rbac/users/view` | GET,HEAD,OPTIONS | `rbac.users_view` | H1／G1 | app/rbac/views.py:989 |

#### 5.2.1 明确不变更的资源/探针（全部9条）

| 编号 | URL | 全部方法 | endpoint | 原因/算法 |
| --- | --- | --- | --- | --- |
| RID-011 | `/api/test` | GET,HEAD,OPTIONS | api.test | 纯API健康探针；E0／G0 |
| RID-012 | `/docs/` | GET,HEAD,OPTIONS | docs.index | 文档索引资源；E0／G0 |
| RID-013 | `/docs/index.html` | GET,HEAD,OPTIONS | docs.index | 文档索引资源；E0／G0 |
| RID-014 | `/docs/<path:filename>` | GET,HEAD,OPTIONS | docs.serve | 文档文件资源；E0／G0 |
| RID-037 | `/metrics` | GET,HEAD,OPTIONS | metrics | Prometheus抓取；E0／G0 |
| RID-038 | `/api/swagger` | GET,HEAD,OPTIONS | openapi.docs | Swagger UI资源；E0／G0 |
| RID-039 | `/api/openapi.json` | GET,HEAD,OPTIONS | openapi.spec | OpenAPI规格资源；E0／G0 |
| RID-040 | `/api/swagger/oauth2-redirect` | GET,HEAD,OPTIONS | openapi.swagger\_ui\_oauth\_redirect | Swagger授权回跳资源；E0／G0 |
| RID-072 | `/static/<path:filename>` | GET,HEAD,OPTIONS | static | 静态文件资源；E0／G0 |

main.api\_doc（/api\_doc）是按角色渲染的业务API目录，纳入TRACK；openapi.docs（/api/swagger）是Swagger资源，豁免。api.test（/api/test）本轮确认为纯健康探针；不存在额外/health路由，不凭名称创造条目。/cron\_del、日志删除等当前410入口仍列入追踪，错误状态不被改写。/cron\_status\_check与/cron\_status\_apply分别按各自GET/POST登记，不能因为同一endpoint就合并漏收。

#### 5.2.2 未匹配及配置边界

应用生成的404/405不在url\_map，单独执行G1；请求方法不匹配时不得把原本业务资源误分为豁免。当前SCHEDULER\_API\_ENABLED=false；metrics依赖当前已安装prometheus\_client。换配置/依赖或新路由使url\_map变化时，必须重新生成/审查登记；当前新路由默认TRACK只是兜底，不代替覆盖清单门禁。采集中的mock不改变业务Blueprint注册，但不能证明所有部署配置均只有72条。

### 5.3 需要变更的日志：写入位置与行为

| 位置/对象 | 本次变更 | 保留内容 |
| --- | --- | --- |
| app/logging\_config.py::\_ContextInjectFilter.filter | 每条经过filter的记录注入request\_id、execution\_trace\_id、request\_id\_source；不得覆盖摘要的http\_duration\_ms。同一链路跨接口保持request\_id，执行字段按当前作用域取值。 | 既有trace\_id/cron\_id/task\_name/duration\_ms/status兼容输出。 |
| \_CronPilotJsonFormatter.add\_fields | 新增三个规范字段缺失时输出null；summary专属字段由该事件提供，不拼接原始Header。 | timestamp、level、logger、message及既有JSON结构。 |
| setup\_logging的纯文本formatter | 前缀补request\_id/execution\_trace\_id，空值“-”；不能只在JSON模式完成关联。 | 原日志级别、handler和轮转路径。 |
| app/request\_tracking.py::\_wrap\_wsgi出口 | 仅覆盖请求新增一条INFO事件request.completed；包含实际接受头部状态/耗时及ID来源；已进入追踪且正常返回WSGI iterable的错误响应也有摘要。不逐接口加logger.info。 | 已有业务异常/审计服务日志照常；不把摘要当作业务成功。 |
| app/crons.py::cron\_do | 生成/必要重分配原执行trace时同步到规范上下文，最外层finally恢复；现有日志自动带两类关联。 | cron.start、task.enqueued等原event和message、执行UUID算法/JobLog策略不变。 |
| app/common/functions.py::single\_task | enqueue上下文成对恢复；redis抑制日志继承当前关联。 | 抑制/锁语义及原message/event不变。 |
| app/rbac/services.py等既有业务logger调用 | 通过公共filter自动补顶层关联字段，不逐行重写日志文案。 | message中的注册申请request\_id整数及历史审计JSON不改；与顶层追踪ID区分。 |
| app/execution\_context\_executor.py | 仅验证当前scheduled\_run\_time已有set/reset，原则上不修改其日志/执行语义。 | 现有作用域归属与恢复句柄。 |
| operation\_log、rbac\_audit\_logs、JobLog及数据库执行事件 | 本批无字段或记录格式修改；只让调用这些服务时产生的文件日志获得关联。 | 数据库历史值/主键/审计差异。 |
| Web服务器/反向代理access log | 不属于应用logging filter自动覆盖；部署验收登记现有格式，可关联应用响应X-Request-Id或明确该层ID映射。 | 不默认改服务器软件/配置，不拿本地应用日志冒充真实代理证据。 |

#### 5.3.1 规范字段和新事件

| 字段 | 值/产生位置 |
| --- | --- |
| request\_id | 当前链路UUID；HTTP入口继承或创建，定时入口只创建一次根。无活动链路为null。纯文本用“-”。 |
| execution\_trace\_id | cron\_do当前原trace；普通HTTP为null；手动执行两者可并存。 |
| request\_id\_source | header/navigation/server/execution/null；header不代表可信客户端身份。 |
| event | 新摘要固定request.completed，其他现有event值不改。 |
| method / endpoint / status\_code | 实际方法、匹配endpoint（未匹配固定unmatched）、最终Flask响应码；不记录raw URL/query。 |
| http\_duration\_ms | 追踪入口到下一WSGI层接受应用响应头的单调时钟差值，非负毫秒；只用于request.completed，不代表正文或网络传输完成。 |
| request\_id\_reason | 合法采用为null；服务端生成时missing/invalid\_length/invalid\_multiple/invalid\_format/invalid\_nil/invalid\_conflict；每请求仅安全枚举，不记非法原值。 |
| duration\_ms / status | 原scheduler执行耗时/执行结果，不改为HTTP耗时/状态码。HTTP请求用上面的http\_duration\_ms/status\_code。 |

诊断仅放完成摘要，不因非法ID另发一条包含原值的日志；summary只发一次。纯文本摘要message须包含受控的method/endpoint/status\_code/http\_duration\_ms/source/reason，避免只输出“request completed”而丢失extra字段；普通原日志message不改。日志写入失败不得改业务响应或递归使用同一失败logger；实施须覆盖handler故障，记录能力异常单独告警/受限stderr处置，不伪称日志已落盘。未形成响应的进程/WSGI故障不保证存在request.completed。

```
{
  "timestamp": "2026-11-05T08:00:00Z",
  "level": "INFO",
  "logger": "cronpilot.request",
  "event": "request.completed",
  "request_id": "4ba91ec2-46e3-4622-b727-d016bdc9c38c",
  "execution_trace_id": null,
  "trace_id": "4ba91ec2-46e3-4622-b727-d016bdc9c38c",
  "request_id_source": "server",
  "request_id_reason": "missing",
  "method": "POST",
  "endpoint": "main.cron_add",
  "status_code": 200,
  "http_duration_ms": 12
}
```

上例只表示HTTP完成，不推断添加任务成功；原业务errcode继续决定业务结果。request.completed由INFO记录，沿用现有datas/logs/info.log（每小时轮转、backupCount=7）；ERROR及以上沿用error.log（每日轮转、backupCount=15）。本批全请求摘要验收配置必须允许INFO（现有log\_level默认INFO）；若部署主动设为ERROR，INFO摘要按原策略不输出，不能宣称该配置已具全请求摘要，也不能绕过用户级别配置强制写入。当前INFO handler精确接收INFO、error handler仅ERROR及以上，所以既有WARNING/DEBUG并不因本次接入就保证落盘；本批不顺带改变级别过滤，不能将“注入字段”误报为“所有级别日志都持久化”。

#### 5.3.2 所有已识别应用日志调用的影响清单

对app/当前源码AST扫描，识别17个文件98处logging/logger/\_logger/\_log/log/current\_app.logger等调用。逐调用位置、级别、原message表达式及event见[完整日志清单JSON](../qa/evidence/request-id-coverage-2026-11-05/logging-inventory.json)；下表列全文件。清单不含第三方或Web服务器自身日志，源码指纹已保存。调用文案原则上零修改，字段由公共filter注入；cron\_do/single\_task改的是上下文边界，非逐日志复制request\_id。

| 源文件 | 调用数 | 当前级别分布 | 变更方式 |
| --- | --- | --- | --- |
| app/\_\_init\_\_.py | 1 | error:1 | 公共filter自动影响；原日志调用不改 |
| app/api/\_\_init\_\_.py | 3 | error:1, warning:2 | 公共filter自动影响；原日志调用不改 |
| app/common/functions.py | 8 | error:4, exception:1, info:3 | 执行上下文包装＋公共filter |
| app/crons.py | 19 | error:7, exception:1, info:4, warning:7 | 执行上下文包装＋公共filter |
| app/decorated.py | 1 | error:1 | 公共filter自动影响；原日志调用不改 |
| app/main/errors.py | 1 | error:1 | 公共filter自动影响；原日志调用不改 |
| app/main/views.py | 5 | debug:2, error:1, exception:1, warning:1 | 公共filter自动影响；原日志调用不改 |
| app/rbac/\_\_init\_\_.py | 1 | warning:1 | 公共filter自动影响；原日志调用不改 |
| app/rbac/context.py | 1 | warning:1 | 公共filter自动影响；原日志调用不改 |
| app/rbac/services.py | 31 | debug:1, error:1, exception:27, warning:2 | 公共filter自动影响；原日志调用不改 |
| app/rbac/views.py | 3 | error:1, exception:1, warning:1 | 公共filter自动影响；原日志调用不改 |
| app/services/cron\_edit\_apply.py | 3 | exception:3 | 公共filter自动影响；原日志调用不改 |
| app/services/cron\_edit\_concurrency.py | 1 | exception:1 | 公共filter自动影响；原日志调用不改 |
| app/services/cron\_service.py | 8 | error:2, exception:1, info:5 | 公共filter自动影响；原日志调用不改 |
| app/services/cron\_status\_apply.py | 6 | exception:5, info:1 | 公共filter自动影响；原日志调用不改 |
| app/services/operation\_log\_service.py | 1 | exception:1 | 公共filter自动影响；原日志调用不改 |
| app/services/sqlite\_write\_boundary.py | 5 | exception:5 | 公共filter自动影响；原日志调用不改 |

logging\_config.py本身没有这些业务logger调用，故不在98处表中，但其filter/formatter是直接修改点，已列于§5.3。接收端hook/字段/OpenAPI是共用修改，但完整链路还必须改发起端传输、导航与Q1过滤；不能继续声称前端零改动。

### 5.4 八类链路的统一ID规则

| 链路 | 正确实现 |
| --- | --- |
| C01 别名：/与/cron\_list | 同一入口处理一次；不会因两个路由声明生成两个ID。 |
| C02 表单GET→POST→列表 | 操作表单入口T通过action、提交及结果导航透传；列表后新独立动作另建上下文。 |
| C03 核实→启停应用→刷新 | cron-status的同一动作ctx覆盖所有条件分支，GET check和POST apply及因果刷新均为T。 |
| C04 API新旧入口共用service | 接收上游T，Python服务继续T；不经HTTP互调，不重复生成。 |
| C05 登录POST→302→目标页 | 登录链路T经同源Location传递；密码必改/登录失败分支同样关联，不能仅最终GET有ID。 |
| C06 批量审批 | 一个ctx T，循环各项服务均T；注册申请整数ID保留，各自仍需权限检查。 |
| C07 手动执行→cron\_do→出站 | request\_id始终T，执行trace是E；列表入口Toast结束、详情入口才跟随实际结果url；原生XHR须接入，业务目标接收T。 |
| C08 业务回传add\_log | 合作方转发T，回传/Scope/写日志均T，既有E用于执行归属。未透传则该边界未闭合，不能声称端到端完成。 |

```
业务动作入口生成 T
  ├─ GET 预检 [T] → service [T]
  ├─ POST 执行 [T] → cron_do [request_id=T, execution_trace_id=E]
  │                         └─ 业务HTTP [X-Request-Id:T]
  │                                      └─ 回传 add_log [T]
  └─ 同源结果导航 GET [T]
所有子节点沿用T；无关业务动作使用自己的上下文。
此图定义因果追踪，不定义重试或业务幂等。
```

#### 链路验收

Network记录该调用点实际存在的预检/提交/302/结果GET（不为验收新增请求），确认同一动作的所有Header/导航值/完成摘要同T；链路根生成次数必须为1，下游为0（原生form根由GET提供）。并行子请求同T，两个无关动作T/U不串。定时根在执行入口建立一次，手动E不得替换T；真实目标/回传不传ID时必须报告未接入，不拿兜底生成另一个ID蒙混通过。

## 6. 跨系统及代理边界

同一业务链的代理、内部HTTP和合作方必须保留并转发T，不能在中间替换。需要检查真实代理生成/保留规则；根可由网关建立，但后续节点只能沿用。ID不是认证信息，不传播Cookie/Token或无关Header；配置触发URL只增加诊断Header，不改URL签名参数。外部重定向按既有安全策略，不能向未约定目标自动扩散上下文。

服务端缺失兜底用于兼容入口，不是完整链路替代方案。外部系统若不支持Header透传，本次不能单方面证明外部日志与回传已关联，必须明确该集成项未关闭。控制范围内链路用真实代理及可控业务回传端验证，生产合作方另供证。浏览器跨域若纳入，还需CORS允许X-Request-Id及暴露响应头；本版默认浏览器同源，服务端HTTP出站不受浏览器CORS限制。

有链路ID的业务动态响应默认private,no-store，资源缓存保持；现有缓存冲突逐端点Review。保留参数不能成为缓存无限变体或留在后续无关导航中。纯文本/JSON日志均可按T检索，request.completed仍每HTTP一条，而不是每链路仅一条。

## 7. 分批及修改位置

**配套实施步骤：**[实施计划§7](request-id-implementation-plan-2026-11-05.html#tracking)统一登记B0～B8当前状态；技术合同为本稿rev.11，最终响应出口见P1修复设计，B2 URL/Q1/next实现见[本批报告](request-id-b2-url-q1-2026-11-06.html)。下表保留三大技术范围，不单独复制当前进度。

| 批次 | 修改 | 验收 |
| --- | --- | --- |
| A-lite-1 接收端/日志 | request\_tracking.py、init、logging\_config；Header/query校验、Q1、scope/reset、OpenAPI。 | 收到T不生成新ID，缺失才建根；异常和业务响应关联；字段与签名/筛选不混。 |
| A-lite-2 发起端与完整应用链 | request-trace.js、common-redesign/cron-status、dashboard/users/task\_detail原生XHR、cron\_retire及其他独立表单、tags确认闭包及contextprocessor、同源Location。 | 8类链路在Network/日志同T；并发动作隔离；原生form.submit无漏传；不改变鉴权/CSRF/防重守卫。 |
| A-lite-3 执行/外部/部署 | cron\_do/single\_task/线程scope；出站Header与业务方回传合同；运维/文档/发布。 | 手动与定时根、真实代理、外部回传、异常恢复；未合作外部边界不得标完成。 |

直接修改补充：app/rbac/decorators.py的登录next构造、rbac/views.py的明确重定向/响应URL位置及原生form action；分页与局部页面模板仅处理业务链接，不修改app/services/pagination.py的查询/分页语义。原生认证模板与多表单模板需分别接入，不能只改\_base。后台任务根scope需包住single\_task；具体装饰器/入口位置实施时对照调用顺序。**无业务数据库列/状态机。**Q1直接修改位置和客户端透传是rev.6之外新增范围，须Review后才实现。导航URL增加诊断参数、Location/返回url值变化及出站Header必须在发布说明明确；按仓库API变化规范标注⚠️ API Breaking Change并给兼容样例。

新增证据：[72规则的接口角色JSON](../qa/evidence/request-id-coverage-2026-11-05/operation-roles-rev10.json) · [只读合同检查脚本](../qa/evidence/request-id-coverage-2026-11-05/verify_rev10_contract.py)。

## 7.1 rev.10 实施合同：能力与数据模型

本期能力名称为**业务链路统一Request ID与日志关联**，覆盖已登记的操作；不承诺自动调用树、span关键路径或标准traceparent互通。X-Request-Id为本项目自定义关联Header，UUID文本不直接填入traceparent。未来确需分布式性能追踪时另行设计标准协议接入，本期不引入OTel平台或第二个公开HTTP ID。

**数据模型：**无新表、无业务列、无数据库迁移。request\_id、source、reason为内存scope及文件日志字段；浏览器ctx为动作闭包/表单私有对象。现有operation\_log、rbac审计及JobLog不增加T索引，因此不承诺从业务数据库按T查询。既有注册申请request\_id整数和执行cronpilot\_trace\_id E保持原语义。日志中的T是外部可提供的关联信息，不是可信身份、绝对唯一业务证据或授权依据。

### 7.2 唯一根创建者与动作生命周期

| 动作类型 | 唯一根与沿用规则 | 终止/新动作边界 |
| --- | --- | --- |
| P-F 独立表单：任务新增/编辑/下线、用户新增/编辑、组新增/编辑、登录/注册/改密/资料/资料补全 | 进入该表单的GET有有效T则沿用，否则服务端建立T；表单bootstrap/action保存T。提交、字段联动、校验、该次提交引发的导航采用表单T，**提交处理禁止无条件begin()**。直接POST无T仅兼容兜底为新根，不视作已证明GET链连续。 | 校验失败原页/重渲染保留T；取消/离开终止。成功后结果页的一次载入沿用T，随后独立操作另建根。改密成功转登录页属于结果展示，后续重新登录为新操作，使用该表单独立种子。 |
| P-A 列表/详情页上的按钮、筛选、分页、弹窗编辑、批量审批、Token重置 | 客户端在动作开始创建一次T；所有预检、确认后提交、联动/局部刷新与结果GET共享对象。列表加载ID不用于这些动作；取消确认未发请求时释放本地ctx。 | 结果页/局部刷新完成且全部并行分支结束后释放；同页再次独立操作新建U。无JS表单由服务端逐表单独立预种T，不共用页面T。 |
| P-R 独立查询、普通链接、刷新、帮助/文档页入口 | 普通导航不携带旧T，接收端建新根；只有操作矩阵中明确标注的“结果导航”可以续T。因果刷新必须使用受控导航工具带T，不能依赖location.reload()自动延续。 | 该次页面载入及其声明的数据加载结束；下一次筛选/分页/人工刷新是新动作。静态资源不加入链路。 |
| P-I API入口 | 调用方已有ctx则Header传T；独立调用未传由服务端建根。Python内部调用沿用，不按函数/批量项生成。 | 本次调用及真实下游调用结束；独立下一次操作新根。调用方能否连续多次调用属于其明确的链路合同，不从相同用户或URL推断。 |
| P-E 定时/手动执行及回传 | 手动入口采用浏览器动作T；定时激活最外层建T；下游触发及合作回传使用相同T。进程不能凭“目前ContextVar非空”判断定时任务继承关系。 | 本端scope退出即恢复；已派发外部系统持有T，可在稍后回传。浏览器ctx结束不禁止合作方继续使用该链路T；本期没有持久化生命周期锁。 |
| P-X 资源/探针 | 不建立业务根；临时隔离并恢复外层上下文。 | 资源结束，不影响外层业务ctx。 |

**采用优先级：**已声明的动作ctx/表单种子 → 有效入站Header或导航T → 无有效上下文时唯一根生成器。begin仅用于明确的新动作，拟新增adopt用于已存在的上下文，不能把这两个接口混用。多个独立表单的种子可以与页面载入T不同：它们是尚未开始的独立操作，不算该页面请求的下游节点；表单自己的联动/提交才属于其种子T。

**浏览器恢复规则：**结果页读入T后用受控history替换去掉顶层\_cp\_trace，保留业务query及fragment；同链的必要表单/联动先取得自己的ctx。浏览器返回缓存恢复（pageshow.persisted）按新动作准备表单种子。显式再次打开或复制已清理地址的标签，不携旧T，由服务端建新根。服务端无会话状态，无法辨别用户手工复制的有效T，故不承诺任意手工复制/旧书签具备唯一根；无JS场景只保证模板生成的规范业务链接不继承旧T。同源新链接不自动携带ctx。失败后人工再次提交的业务重试语义本期不定义，只约束同次预检→提交→渲染不得中途换T。

### 7.3 URL构造、next及业务参数隔离

1. 拟新增统一导航工具，仅接收声明为链路继续的目标与显式ctx；不得全局遍历所有a标签、重写任意JSON字符串或所有Location。服务端各明确的返回URL构造位置调用同一工具，前端相同T已存在时幂等保留。
2. 仅允许受控HTTP(S)同源业务路径，按scheme/host/有效端口比较；拒绝协议相对、反斜线/控制字符歧义、非HTTP scheme。普通相对路径按当前受控origin解析；外部Location、OAuth及签名URL不附query。原本允许的外部跳转保持原业务安全策略，不因追踪扩大允许范围。
3. 解析query为多值键值序列；仅替换/移除顶层\_cp\_trace，其他重复键、空值及fragment保持语义；不得先转普通dict丢失重复参数。URL编码可规范化，但不能修改签名URL的字节表现；签名业务目标只使用Header。
4. 登录next必须先作为**独立完整参数值编码**，不能把request.full\_path直接拼进外层query。清理next目标顶层\_cp\_trace并验证安全返回目标，再构造外层login URL附T；登录成功再将当前T附到安全目标。不要递归解码/重写任意业务字符串。
5. 原生GET表单不依赖action中的query保存T，须放单个hidden name=\_cp\_trace；POST仍使用action query且不再放同名hidden。检查表单不存在同名可见字段/重复hidden，动态创建不得重复追加。该字段只进入URL传输，不进入业务模型。
6. Q1在hook提取导航T后，对进入业务筛选/保存/签名的映射移除顶层\_cp\_trace；不改变Flask全局request.args、不移除业务request\_id、不改变其他多值。现有七个to\_dict类入口之外，额外审查full\_path、next、分页模板、JSON url、Location与动态form action。
7. 同源访问日志/Referer可能包含导航T；history清理不抹除已写日志。T不得含凭据/用户信息，不向不受控第三方传播。保留现有Referrer策略，若需调整须另做全站影响分析；本期不以扩大安全策略变更替代受控传播。

| 场景 | Before | After（T表示实际UUID） | 必要性 |
| --- | --- | --- | --- |
| Ajax/API调用 | 原业务body、可能无Header | body不变；请求/响应X-Request-Id:T | 跨HTTP沿用；响应供排障，不自动转成下一次请求 |
| 原生表单POST | action=/cron\_add | action=/cron\_add?\_cp\_trace=T | 原生提交无法自行携带自定义Header；不新增业务必填字段 |
| 操作结果JSON url | {"url":"/cron\_list"} | {"url":"/cron\_list?\_cp\_trace=T"} | 仅显式标记的结果导航继续链路；信封及业务状态不变 |
| 登录前访问 /rbac/users?username=alice&page=2 | 直接拼next可能拆分参数 | /rbac/login?next=%2Frbac%2Fusers%3Fusername%3Dalice%26page%3D2&\_cp\_trace=T | 完整编码next，业务参数不能跑到外层 |
| 登录成功Location | /rbac/users?username=alice&page=2 | /rbac/users?username=alice&page=2&\_cp\_trace=T | 目标GET为同链结果载入；之后独立分页新根 |
| 外部触发 | 现有URL/body内E及签名 | URL/body原样，Header增加X-Request-Id:T | 不把追踪参数塞进现有签名输入 |

以上next编码调整属于拟实施的必要兼容修复，尚未修改代码；实现时按仓库要求独立测试并补修复复盘。登录失败/限流/待审批的回到登录页、强制改密、补资料及logout均须使用同一受控URL工具。认证拒绝不自动重放原POST；只关联提示/安全GET返回页。

### 7.4.1 具体接口链路：根、首接口与后续接口

**先区分三个位置：**业务链根负责生成T；首个HTTP接口接收T；后续接口承接T。浏览器动作可先生成T，因此“首个HTTP接口”不一定是生成位置。下图是拟实施传递合同，接口顺序依据当前源码；方括号E/B/D/R与下表角色对应。箭头标“浏览器”表示前端接续，标“Python”表示函数调用，不能误认为接口之间自动HTTP转发。

| 角色 | 是否可以创建业务链根 | 接收规则 |
| --- | --- | --- |
| E 独立入口 | 无上游上下文时可以；已有有效T时禁止另建。 | 独立打开页面/独立API调用可由服务器生成；从已有链路进入则承接。 |
| B 浏览器动作首接口 | 根在浏览器动作开始生成，该接口通常不生成。 | Header或原生传输承接浏览器T；旧客户端独立调用缺失时才兼容新根。 |
| D 声明链路的后续接口 | **正常链路禁止主动生成**；必须从调用方获得T。 | 发送端必须持ctx；后端缺失/非法的降级仍按G1，不据此宣布操作链连续。D是调用责任，不新增鉴权或强制400。 |
| R 结果/查询双角色 | 独立打开是E；作为结果页/数据加载是D。 | 不能仅按URL判定；是否有显式ctx由调用点决定。 |
| X 豁免 | 不生成业务T。 | 资源/探针不参与业务链。 |

**兼容边界：**“只能承接”针对已声明操作链中的调用，不能与“任意外部客户端缺ID一律拒绝”混为一谈。本版保留G1兼容策略：D漏传时新生成的T仅关联断链后的片段，摘要记missing；它不是原业务链根，链路验收必须失败。服务端无状态无法从一个通用查询URL判定这是独立访问还是漏传下游，故不能把所有缺失一律称合法新入口，也不能声称所有接口只有单一永久角色。严格拒绝缺ID不在本版合同。

#### 链路L01：新增/编辑任务（含标签联想）

```
直接打开 GET /cron_add 或 /cron_edit?id=… [E：无T时服务器生成T]
  ├─ 浏览器 GET /api/tags/suggest?… [D：Header T]
  └─ 浏览器 POST /cron_add 或 /cron_edit [D：表单T]
       └─ 浏览器 GET /cron_list [R→D：结果导航T，载入后结束]
点击列表“新增/编辑”：普通链接不继承列表加载ID；表单GET成为新根。
若明确以动作T导航到表单：表单GET、联想、POST及结果均承接该T。
Python service/repo全部沿用T；两个表单端点之间无HTTP互调。
```

#### 链路L02：暂停/启动与核实应用的实际条件分支

```
普通暂停/启动：浏览器确认动作生成T
  → POST /update_status [B：承接T]
  → 成功后浏览器 GET 当前列表/详情页 [R→D：因果刷新T]
核实当前目标：浏览器核实动作生成T
  → GET /cron_status_check [D：承接动作T，返回现有业务token]
  → POST /cron_status_apply [D：同T，并携原有业务token]
  → 成功后浏览器 GET 当前页 [R→D：T]
已有业务token的应用分支可直接POST /cron_status_apply [D]，不虚构必经check。
这三条路由共用Python update_status函数，不代表每次依次调用三条接口。
```

当前cron-status.js普通perform在确认后发update\_status；reconcile才走check→apply。本图只说明每次已声明调用链的上下文传递，不规定跨次人工重试的ID语义。原有业务token与T相互独立。

#### 链路L03：下线、调整调度、手动执行（按调用页面拆分）

```
列表立即执行（dashboard.html::cpRunNow）：
  浏览器动作生成T → jQuery POST /cron_run_now [B]
  → Python cron_do[T/E] → 配置目标HTTP[T]
  → Toast并恢复按钮；不读取r.url，无结果GET，本端完成。
详情立即执行（task_detail.html::cpRunNow）：
  浏览器动作生成T → 原生XHR POST /cron_run_now?id=… [B]
  → Python cron_do[T/E] → 配置目标HTTP[T]
  → 仅成功且r.url存在时，浏览器 GET /job_log_detail?id=… [R→D：T]。
两种入口的合作方异步回传均 POST /api/cron/add_log [D：T；E保留原归属]。
下线入口一：列表弹窗生成T → POST /cron_retire [B] → 成功当前页刷新[T]。
下线入口二：独立 GET /cron_retire?id=… [E/R：生成或采用表单T]
  → cron_retire.html POST /cron_retire [D：采用表单T]
  → 成功时实际JSON url导航 GET /cron_list [D：T]。
调整调度：浏览器动作生成T → POST /cron_reschedule [B] → 成功当前页刷新[T]。
服务端返回url不代表所有调用方自动跟随；保留原页面Toast/跳转/刷新行为。
cron_run_now经Python调用cron_do，不经HTTP调用本端另一API。
```

#### 链路L04：定时触发与进度回传

```
一次定时激活 [E：执行最外层生成T，不是任务创建时ID]
  → single_task → cron_do [Python，同T]
  → 配置目标HTTP [D：T]
      → 合作方处理/异步消息 [D：传播T]
      → POST /api/cron/add_log [D：T]
无对应首次HTTP接口；根在定时执行入口。
外部未转发T：只保留断链片段的诊断关联，不宣布闭环。
```

#### 链路L05：登录、认证拦截、强制补全及退出

```
独立 GET /rbac/login [E：服务器生成T]
  → POST /rbac/login [D：表单T]
  → 302 → 安全next目标 GET [R→D：T]
未登录访问受保护页面 [E：服务器生成T]
  → 302 /rbac/login?next=完整编码目标 [D：T]
  → POST /rbac/login [D：T] → 302安全目标GET [R→D：T]
登录失败/限流/待审批：302回登录提示页 [D：T]
强制改密/补资料：GET、POST /rbac/password 或 /rbac/complete_profile [D：T]
  → 本次结果页 [R→D：T]；改密后重新登录动作使用新表单种子U。
退出：浏览器动作生成T → POST /rbac/logout [B] → GET /rbac/login [R→D：T]
  登录页展示属于退出结果；之后填写登录的新操作使用独立表单种子U。
```

#### 链路L06：注册、自助资料、用户新增/编辑

```
GET /rbac/register [E] → POST /rbac/register [D] → GET /rbac/login?msg=… [R→D]
GET /rbac/profile [E/R] → POST /rbac/profile [D] → 原页更新/当前响应结束
GET /rbac/password [E/R] → POST /rbac/password [D] → 本次响应声明的安全结果页 [D]
GET /rbac/users/add 或 /rbac/users/edit [E/R]
  → 同表单POST [D] → 成功后 GET /rbac/users [R→D]
所有箭头沿用入口T；注册/改密成功后的重新登录是新动作，不继承结果页T。
```

#### 链路L07：列表页动作、组、标签、审批、Token（实际条件分支）

```
独立列表/详情GET [E/R] → 该次必要数据请求 [D：载入T]
筛选/分页：新动作生成U → 同URL局部GET [B] → DOM更新完成。
用户管理动作：浏览器生成T
  → POST /rbac/users/reset_password、reset_token、set_active之一 [B]
  → 仅按原事件处理器实际结果导航/刷新 GET /rbac/users [D：T]。
组表单：GET /rbac/groups/add 或 /edit [E/R] → 对应POST [D] → 实际GET /rbac/groups [D]。
标签查看：独立动作T → GET /rbac/tags/tasks [B] → 只读弹窗；无编辑POST。
标签编辑：独立动作U → 本地dataset编辑弹窗 → POST /rbac/tags/update[U] → 成功刷新[U]。
标签创建：独立动作V → 本地弹窗 → POST /rbac/tags/create[V] → 成功刷新[V]。
标签删除：独立动作W → POST /rbac/tags/delete[force=false,W]
  ├─ 直接成功 → 当前页刷新[W]
  └─ need_confirm → 本地二次确认
       ├─ 确认 → POST /rbac/tags/delete[force=true,W] → 成功刷新[W]
       └─ 取消 → 本端结束；不发送第二次POST。
删除二次确认属于当前动作的后续阶段，不另建ID，不定义跨次业务重试身份。
/rbac/tags/rename保留独立兼容端点；当前编辑按钮使用update，不虚构先调用tasks或rename。
审批：浏览器T → POST approve/reject/batch_approve/batch_reject之一 [B]
  → Python内部单项/批量服务[T] → 原事件处理器实际审批列表结果导航[T]。
重置自身Token：浏览器T → POST /rbac/api_token/reset [B] → 实际GET /rbac/api_token [D]。
旧删除410端点只保留拒绝与关联，不恢复能力、不添加下游业务请求。
```

#### 链路L08：外部API及新旧接口

```
外部一次独立调用：POST /api/cron，或 GET|POST /api/cron/add [E]
  → Python upsert_cron_by_task_name [D：同T] → 返回；新旧接口不HTTP互调。
API调用方已有链路T → /api/cron/query、/detail、/logs、/log/detail、/status、/retire [D：同T]
上述API若由调用方作为独立操作调用 [E：已有T采用，无T服务器生成]。
POST /api/auth/token可为独立认证入口[E]；若业务客户端明确将取Token作为当前操作前置，
  则取Token及后续业务API均传播客户端根T，不由服务端猜测归并。
POST /api/cron/add_log是已触发执行的后续回传[D]，不是该执行链的新根入口。
```

查询与过滤接口在实际页面加载、联动、结果查看时为D；用户独立打开同URL时可以是E/R。不能为图中未声明的服务调用自动添加HTTP箭头；所有出站真实HTTP仍须在发送处注入T。

### 7.4.2 全部接口：入口/承接角色与生成责任

下面每条当前路由均有一个模式；表中属于拟实施合同，不宣称已运行。具体方法及源码位置沿用§5.2。每条TRACK须有入口契约用例；每种传输模式再做真实浏览器全流程。别名分别登记，服务内部循环不算HTTP子接口。未使用/废弃端点也验证原拒绝结果及关联，不恢复旧能力。

| 登记/操作 | 接口 | 模式 | 本期调用合同 | 接口角色（按方法/场景） | 生成责任 / 必须承接的来源 |
| --- | --- | --- | --- | --- | --- |
| RID-001 获取API Token | `/api/auth/token` | P-I | 采用上游Header；独立入口可兜底；无浏览器URL改写 | E：独立API；D：已有外部链下游 | 已有Header必须承接；独立无上游调用才由服务器生成，不按路径固定重建 |
| RID-002 进度回传 | `/api/cron/add_log` | P-I | 执行链后续回传必须转发T；缺失兼容仅得到断链诊断片段；E仅执行归属 | D：已有执行链的进度回传 | 合作方从触发Header/异步元数据承接T；本接口不得把缺失当作原执行的新入口 |
| RID-003 任务详情API | `/api/cron/detail` | P-I | 采用上游Header；独立入口可兜底；无浏览器URL改写 | E：独立API；D：已有外部链下游 | 已有Header必须承接；独立无上游调用才由服务器生成，不按路径固定重建 |
| RID-004 执行详情API | `/api/cron/log/detail` | P-I | 采用上游Header；独立入口可兜底；无浏览器URL改写 | E：独立API；D：已有外部链下游 | 已有Header必须承接；独立无上游调用才由服务器生成，不按路径固定重建 |
| RID-005 执行列表API | `/api/cron/logs` | P-I | 采用上游Header；独立入口可兜底；无浏览器URL改写 | E：独立API；D：已有外部链下游 | 已有Header必须承接；独立无上游调用才由服务器生成，不按路径固定重建 |
| RID-006 任务查询API | `/api/cron/query` | P-I | 采用上游Header；独立入口可兜底；无浏览器URL改写 | E：独立API；D：已有外部链下游 | 已有Header必须承接；独立无上游调用才由服务器生成，不按路径固定重建 |
| RID-007 API下线 | `/api/cron/retire` | P-I | 采用上游Header；独立入口可兜底；无浏览器URL改写 | E：独立API；D：已有外部链下游 | 已有Header必须承接；独立无上游调用才由服务器生成，不按路径固定重建 |
| RID-008 API启停 | `/api/cron/status` | P-I | 采用上游Header；独立入口可兜底；无浏览器URL改写 | E：独立API；D：已有外部链下游 | 已有Header必须承接；独立无上游调用才由服务器生成，不按路径固定重建 |
| RID-009 API新增/更新 | `/api/cron` | P-I | 采用上游Header；独立入口可兜底；无浏览器URL改写 | E：独立API；D：已有外部链下游 | 已有Header必须承接；独立无上游调用才由服务器生成，不按路径固定重建 |
| RID-010 旧API新增/更新 | `/api/cron/add` | P-I | 采用上游Header；独立入口可兜底；无浏览器URL改写 | E：独立API；D：已有外部链下游 | 已有Header必须承接；独立无上游调用才由服务器生成，不按路径固定重建 |
| RID-011 API测试 | `/api/test` | P-X | 原资源/探针响应；不建业务根、不改导航 | X | 不生成业务ID、不从页面传播 |
| RID-012 资源/探针 | `/docs/` | P-X | 原资源/探针响应；不建业务根、不改导航 | X | 不生成业务ID、不从页面传播 |
| RID-013 资源/探针 | `/docs/index.html` | P-X | 原资源/探针响应；不建业务根、不改导航 | X | 不生成业务ID、不从页面传播 |
| RID-014 资源/探针 | `/docs/<path:filename>` | P-X | 原资源/探针响应；不建业务根、不改导航 | X | 不生成业务ID、不从页面传播 |
| RID-015 管理端API文档 | `/api_doc` | P-R | 独立载入新根；若为已声明结果导航则采用T；必要数据加载同T，下一独立查询新根 | R：独立载入E / 结果或数据加载D | 独立无T页面入口服务器生成；来自提交/认证/局部加载时必须承接上游T |
| RID-016 新增任务 | `/cron_add` | P-F | GET采用/创建表单T → 联动/POST采用T → 本次结果导航T；内联打开则采用动作T | GET E/R；POST D（采用该表单T） | 独立GET无T服务器生成；已有动作/认证链GET及表单POST只承接T；直接旧POST仅兼容入口 |
| RID-017 旧批量删除拒绝路径 | `/cron_batch_del` | P-A | 由按钮/筛选动作持有T → 当前端点/必要分支 → 声明的结果刷新/导航T；不继承列表加载T | B：浏览器动作首HTTP；有前置时D | 浏览器动作先生成T，接口接收；预检后的提交/导航承接同T；旧独立客户端才允许服务端兜底新根 |
| RID-018 旧删除拒绝路径 | `/cron_del` | P-A | 由按钮/筛选动作持有T → 当前端点/必要分支 → 声明的结果刷新/导航T；不继承列表加载T | B：浏览器动作首HTTP；有前置时D | 浏览器动作先生成T，接口接收；预检后的提交/导航承接同T；旧独立客户端才允许服务端兜底新根 |
| RID-019 编辑任务 | `/cron_edit` | P-F | GET采用/创建表单T → 联动/POST采用T → 本次结果导航T；内联打开则采用动作T | GET E/R；POST D（采用该表单T） | 独立GET无T服务器生成；已有动作/认证链GET及表单POST只承接T；直接旧POST仅兼容入口 |
| RID-020 任务列表别名 | `/` | P-R | 独立载入新根；若为已声明结果导航则采用T；必要数据加载同T，下一独立查询新根 | R：独立载入E / 结果或数据加载D | 独立无T页面入口服务器生成；来自提交/认证/局部加载时必须承接上游T |
| RID-021 任务列表 | `/cron_list` | P-R | 独立载入新根；若为已声明结果导航则采用T；必要数据加载同T，下一独立查询新根 | R：独立载入E / 结果或数据加载D | 独立无T页面入口服务器生成；来自提交/认证/局部加载时必须承接上游T |
| RID-022 调整调度 | `/cron_reschedule` | P-A | 由按钮/筛选动作持有T → 当前端点/必要分支 → 声明的结果刷新/导航T；不继承列表加载T | B：浏览器动作首HTTP；有前置时D | 浏览器动作先生成T，接口接收；预检后的提交/导航承接同T；旧独立客户端才允许服务端兜底新根 |
| RID-023 下线任务 | `/cron_retire` | P-F/P-A（按调用方） | 独立GET下线表单 → POST采用表单T → 实际结果URL；列表弹窗直接POST采用动作T → 当前页刷新 | GET E/R；表单POST D；列表弹窗POST B | 独立GET无T服务器生成；表单POST采用GET种子；列表弹窗浏览器建T，不能统一按按钮重新begin |
| RID-024 手动执行 | `/cron_run_now` | P-A | 列表jQuery执行只Toast结束；详情原生XHR执行成功且有url才导航；执行/出站与实际导航同T | B：列表jQuery/详情原生XHR两个发送点 | 各独立动作浏览器只建一次T；XHR须显式setRequestHeader，现有结果导航采用该T |
| RID-025 旧批量执行日志删除拒绝路径 | `/job_batch_delete` | P-A | 由按钮/筛选动作持有T → 当前端点/必要分支 → 声明的结果刷新/导航T；不继承列表加载T | B：浏览器动作首HTTP；有前置时D | 浏览器动作先生成T，接口接收；预检后的提交/导航承接同T；旧独立客户端才允许服务端兜底新根 |
| RID-026 全部执行日志 | `/job_log_all_list` | P-R | 独立载入新根；若为已声明结果导航则采用T；必要数据加载同T，下一独立查询新根 | R：独立载入E / 结果或数据加载D | 独立无T页面入口服务器生成；来自提交/认证/局部加载时必须承接上游T |
| RID-027 旧执行日志删除拒绝路径 | `/job_log_delete` | P-A | 由按钮/筛选动作持有T → 当前端点/必要分支 → 声明的结果刷新/导航T；不继承列表加载T | B：浏览器动作首HTTP；有前置时D | 浏览器动作先生成T，接口接收；预检后的提交/导航承接同T；旧独立客户端才允许服务端兜底新根 |
| RID-028 执行详情 | `/job_log_detail` | P-R | 独立载入新根；若为已声明结果导航则采用T；必要数据加载同T，下一独立查询新根 | R：独立载入E / 结果或数据加载D | 独立无T页面入口服务器生成；来自提交/认证/局部加载时必须承接上游T |
| RID-029 执行日志项 | `/job_log_item_list` | P-R | 独立载入新根；若为已声明结果导航则采用T；必要数据加载同T，下一独立查询新根 | R：独立载入E / 结果或数据加载D | 独立无T页面入口服务器生成；来自提交/认证/局部加载时必须承接上游T |
| RID-030 任务执行日志 | `/job_log_list` | P-R | 独立载入新根；若为已声明结果导航则采用T；必要数据加载同T，下一独立查询新根 | R：独立载入E / 结果或数据加载D | 独立无T页面入口服务器生成；来自提交/认证/局部加载时必须承接上游T |
| RID-031 操作日志 | `/operation_log_list` | P-R | 独立载入新根；若为已声明结果导航则采用T；必要数据加载同T，下一独立查询新根 | R：独立载入E / 结果或数据加载D | 独立无T页面入口服务器生成；来自提交/认证/局部加载时必须承接上游T |
| RID-032 标签联想 | `/api/tags/suggest` | P-A | 作为表单联动采用表单T；独立搜索动作创建T；仅返回数据，不追加导航 | D：表单联动；独立搜索动作可B | 表单ctx T；独立搜索由浏览器先建T，不在每次联想生成 |
| RID-033 任务详情 | `/task_detail` | P-R | 独立载入新根；若为已声明结果导航则采用T；必要数据加载同T，下一独立查询新根 | R：独立载入E / 结果或数据加载D | 独立无T页面入口服务器生成；来自提交/认证/局部加载时必须承接上游T |
| RID-034 启停应用 | `/cron_status_apply` | P-A | 同一启停动作T贯穿预检/确认/应用/因果刷新；分支不得另建根 | D：启停核实/应用后续 | 承接浏览器当前核实/应用动作T；check与apply不得各生成 |
| RID-035 启停预检 | `/cron_status_check` | P-A | 同一启停动作T贯穿预检/确认/应用/因果刷新；分支不得另建根 | D：启停核实/应用后续 | 承接浏览器当前核实/应用动作T；check与apply不得各生成 |
| RID-036 启停兼容入口 | `/update_status` | P-A | 同一启停动作T贯穿预检/确认/应用/因果刷新；分支不得另建根 | B：浏览器动作首HTTP；有前置时D | 浏览器动作先生成T，接口接收；预检后的提交/导航承接同T；旧独立客户端才允许服务端兜底新根 |
| RID-037 资源/探针 | `/metrics` | P-X | 原资源/探针响应；不建业务根、不改导航 | X | 不生成业务ID、不从页面传播 |
| RID-038 资源/探针 | `/api/swagger` | P-X | 原资源/探针响应；不建业务根、不改导航 | X | 不生成业务ID、不从页面传播 |
| RID-039 资源/探针 | `/api/openapi.json` | P-X | 原资源/探针响应；不建业务根、不改导航 | X | 不生成业务ID、不从页面传播 |
| RID-040 资源/探针 | `/api/swagger/oauth2-redirect` | P-X | 原资源/探针响应；不建业务根、不改导航 | X | 不生成业务ID、不从页面传播 |
| RID-041 Token页面 | `/rbac/api_token` | P-R | 独立载入新根；若为已声明结果导航则采用T；必要数据加载同T，下一独立查询新根 | R：独立载入E / 结果或数据加载D | 独立无T页面入口服务器生成；来自提交/认证/局部加载时必须承接上游T |
| RID-042 重置自身Token | `/rbac/api_token/reset` | P-A | 由按钮/筛选动作持有T → 当前端点/必要分支 → 声明的结果刷新/导航T；不继承列表加载T | B：浏览器动作首HTTP；有前置时D | 浏览器动作先生成T，接口接收；预检后的提交/导航承接同T；旧独立客户端才允许服务端兜底新根 |
| RID-043 审计日志 | `/rbac/audit-logs` | P-R | 独立载入新根；若为已声明结果导航则采用T；必要数据加载同T，下一独立查询新根 | R：独立载入E / 结果或数据加载D | 独立无T页面入口服务器生成；来自提交/认证/局部加载时必须承接上游T |
| RID-044 修改密码 | `/rbac/password` | P-F | GET采用/创建表单T → 联动/POST采用T → 本次结果导航T；内联打开则采用动作T | GET E/R；POST D（采用该表单T） | 独立GET无T服务器生成；已有动作/认证链GET及表单POST只承接T；直接旧POST仅兼容入口 |
| RID-045 补充资料 | `/rbac/complete_profile` | P-F | GET采用/创建表单T → 联动/POST采用T → 本次结果导航T；内联打开则采用动作T | GET E/R；POST D（采用该表单T） | 独立GET无T服务器生成；已有动作/认证链GET及表单POST只承接T；直接旧POST仅兼容入口 |
| RID-046 修改资料 | `/rbac/profile` | P-F | GET采用/创建表单T → 联动/POST采用T → 本次结果导航T；内联打开则采用动作T | GET E/R；POST D（采用该表单T） | 独立GET无T服务器生成；已有动作/认证链GET及表单POST只承接T；直接旧POST仅兼容入口 |
| RID-047 忘记密码说明 | `/rbac/forgot_password` | P-R | 独立载入新根；若为已声明结果导航则采用T；必要数据加载同T，下一独立查询新根 | R：独立载入E / 结果或数据加载D | 独立无T页面入口服务器生成；来自提交/认证/局部加载时必须承接上游T |
| RID-048 新增组 | `/rbac/groups/add` | P-F | GET采用/创建表单T → 联动/POST采用T → 本次结果导航T；内联打开则采用动作T | GET E/R；POST D（采用该表单T） | 独立GET无T服务器生成；已有动作/认证链GET及表单POST只承接T；直接旧POST仅兼容入口 |
| RID-049 编辑组 | `/rbac/groups/edit` | P-F | GET采用/创建表单T → 联动/POST采用T → 本次结果导航T；内联打开则采用动作T | GET E/R；POST D（采用该表单T） | 独立GET无T服务器生成；已有动作/认证链GET及表单POST只承接T；直接旧POST仅兼容入口 |
| RID-050 组列表 | `/rbac/groups` | P-R | 独立载入新根；若为已声明结果导航则采用T；必要数据加载同T，下一独立查询新根 | R：独立载入E / 结果或数据加载D | 独立无T页面入口服务器生成；来自提交/认证/局部加载时必须承接上游T |
| RID-051 登录 | `/rbac/login` | P-F | GET采用/创建表单T → 联动/POST采用T → 本次结果导航T；内联打开则采用动作T | GET E/R；POST D（采用该表单T） | 独立GET无T服务器生成；已有动作/认证链GET及表单POST只承接T；直接旧POST仅兼容入口 |
| RID-052 退出登录 | `/rbac/logout` | P-A | 由按钮/筛选动作持有T → 当前端点/必要分支 → 声明的结果刷新/导航T；不继承列表加载T | B：浏览器动作首HTTP；有前置时D | 浏览器动作先生成T，接口接收；预检后的提交/导航承接同T；旧独立客户端才允许服务端兜底新根 |
| RID-053 注册 | `/rbac/register` | P-F | GET采用/创建表单T → 联动/POST采用T → 本次结果导航T；内联打开则采用动作T | GET E/R；POST D（采用该表单T） | 独立GET无T服务器生成；已有动作/认证链GET及表单POST只承接T；直接旧POST仅兼容入口 |
| RID-054 单项批准 | `/rbac/registration_review/approve` | P-A | 审批动作T → 单项/批量内部服务T → 审批列表结果载入T；申请主键不变 | B：浏览器动作首HTTP；有前置时D | 浏览器动作先生成T，接口接收；预检后的提交/导航承接同T；旧独立客户端才允许服务端兜底新根 |
| RID-055 批量批准 | `/rbac/registration_review/batch_approve` | P-A | 审批动作T → 单项/批量内部服务T → 审批列表结果载入T；申请主键不变 | B：浏览器动作首HTTP；有前置时D | 浏览器动作先生成T，接口接收；预检后的提交/导航承接同T；旧独立客户端才允许服务端兜底新根 |
| RID-056 批量拒绝 | `/rbac/registration_review/batch_reject` | P-A | 审批动作T → 单项/批量内部服务T → 审批列表结果载入T；申请主键不变 | B：浏览器动作首HTTP；有前置时D | 浏览器动作先生成T，接口接收；预检后的提交/导航承接同T；旧独立客户端才允许服务端兜底新根 |
| RID-057 单项拒绝 | `/rbac/registration_review/reject` | P-A | 审批动作T → 单项/批量内部服务T → 审批列表结果载入T；申请主键不变 | B：浏览器动作首HTTP；有前置时D | 浏览器动作先生成T，接口接收；预检后的提交/导航承接同T；旧独立客户端才允许服务端兜底新根 |
| RID-058 审批列表 | `/rbac/registration_review` | P-R | 独立载入新根；若为已声明结果导航则采用T；必要数据加载同T，下一独立查询新根 | R：独立载入E / 结果或数据加载D | 独立无T页面入口服务器生成；来自提交/认证/局部加载时必须承接上游T |
| RID-059 创建标签 | `/rbac/tags/create` | P-A | 由按钮/筛选动作持有T → 当前端点/必要分支 → 声明的结果刷新/导航T；不继承列表加载T | B：浏览器动作首HTTP；有前置时D | 浏览器动作先生成T，接口接收；预检后的提交/导航承接同T；旧独立客户端才允许服务端兜底新根 |
| RID-060 删除标签 | `/rbac/tags/delete` | P-A | 同次删除POST force=false → 可选need\_confirm → POST force=true → 成功当前页刷新，全部同T | 首次POST B；确认后的第二POST D | confirmDelete创建T；doDeleteTag与确认闭包承接同T；取消结束，不按send次数生成 |
| RID-061 标签管理 | `/rbac/tags` | P-R | 独立载入新根；若为已声明结果导航则采用T；必要数据加载同T，下一独立查询新根 | R：独立载入E / 结果或数据加载D | 独立无T页面入口服务器生成；来自提交/认证/局部加载时必须承接上游T |
| RID-062 重命名标签 | `/rbac/tags/rename` | P-A | 由按钮/筛选动作持有T → 当前端点/必要分支 → 声明的结果刷新/导航T；不继承列表加载T | B：浏览器动作首HTTP；有前置时D | 浏览器动作先生成T，接口接收；预检后的提交/导航承接同T；旧独立客户端才允许服务端兜底新根 |
| RID-063 标签关联任务 | `/rbac/tags/tasks` | P-A（独立只读查看） | 独立查看关联任务动作 → GET /rbac/tags/tasks → 只读弹窗；不作为当前标签编辑前置 | B：查看关联任务动作；已有明确外部链时D | 查看动作在浏览器建T，GET承接；不得与另一次编辑动作共享页面ID |
| RID-064 更新标签 | `/rbac/tags/update` | P-A | 本地dataset编辑弹窗 → POST /rbac/tags/update → 成功当前页刷新；没有tag\_tasks前置 | B：编辑弹窗提交；弹窗ctx已创建时采用 | 编辑动作只建一次T，弹窗提交与实际刷新同T |
| RID-065 新增用户 | `/rbac/users/add` | P-F | GET采用/创建表单T → 联动/POST采用T → 本次结果导航T；内联打开则采用动作T | GET E/R；POST D（采用该表单T） | 独立GET无T服务器生成；已有动作/认证链GET及表单POST只承接T；直接旧POST仅兼容入口 |
| RID-066 编辑用户 | `/rbac/users/edit` | P-F | GET采用/创建表单T → 联动/POST采用T → 本次结果导航T；内联打开则采用动作T | GET E/R；POST D（采用该表单T） | 独立GET无T服务器生成；已有动作/认证链GET及表单POST只承接T；直接旧POST仅兼容入口 |
| RID-067 用户列表 | `/rbac/users` | P-R | 独立载入新根；若为已声明结果导航则采用T；必要数据加载同T，下一独立查询新根 | R：独立载入E / 结果或数据加载D | 独立无T页面入口服务器生成；来自提交/认证/局部加载时必须承接上游T |
| RID-068 重置用户密码 | `/rbac/users/reset_password` | P-A | 由按钮/筛选动作持有T → 当前端点/必要分支 → 声明的结果刷新/导航T；不继承列表加载T | B：浏览器动作首HTTP；有前置时D | 浏览器动作先生成T，接口接收；预检后的提交/导航承接同T；旧独立客户端才允许服务端兜底新根 |
| RID-069 重置用户Token | `/rbac/users/reset_token` | P-A | 由按钮/筛选动作持有T → 当前端点/必要分支 → 声明的结果刷新/导航T；不继承列表加载T | B：浏览器动作首HTTP；有前置时D | 浏览器动作先生成T，接口接收；预检后的提交/导航承接同T；旧独立客户端才允许服务端兜底新根 |
| RID-070 停用用户/拒绝恢复 | `/rbac/users/set_active` | P-A | 由按钮/筛选动作持有T → 当前端点/必要分支 → 声明的结果刷新/导航T；不继承列表加载T | B：浏览器动作首HTTP；有前置时D | 浏览器动作先生成T，接口接收；预检后的提交/导航承接同T；旧独立客户端才允许服务端兜底新根 |
| RID-071 用户详情 | `/rbac/users/view` | P-R | 独立载入新根；若为已声明结果导航则采用T；必要数据加载同T，下一独立查询新根 | R：独立载入E / 结果或数据加载D | 独立无T页面入口服务器生成；来自提交/认证/局部加载时必须承接上游T |
| RID-072 资源/探针 | `/static/<path:filename>` | P-X | 原资源/探针响应；不建业务根、不改导航 | X | 不生成业务ID、不从页面传播 |

**调用点对应：**P-F：task\_form、user\_form、cron\_retire及login/register/password/profile/complete\_profile模板，contextprocessor逐表单提供种子；common-redesign使用adopt而非再次begin，独立认证页显式加载追踪组件。P-A：cron-status的预检/应用/刷新、dashboard筛选及局部数据、users动态form/fetch、组/标签/审批/Token页面的提交与确认事件处理器都持有ctx；register的form.submit直接在action带T。列表分页模板重建业务URL，不从当前地址盲目复制T。P-R：页面入口与声明的数据加载使用该次载入ctx，其他资源豁免。P-I：OpenAPI只描述Header，业务body无新增request\_id；脚本示例根创建一次再传递。现有全局CSRF和防提交守卫原样接续，不改button类型/提交机制。

### 7.4.3 按真实发送位置登记：方法、调用方与结束分支

路由清单说明接收面；下表说明真实发送点。本表是本次6项发现的直接修改/验收清单，与§4.1的其他已登记调用点共同使用。相同接口的不同页面不能只登记一次；每个发送点须选择创建或采用ctx、携带方式及结束分支。下面路径/函数已读源码确认，不新增页面跳转或业务请求。

| 发送位置 | 实际请求/分支 | ID责任 | 完成/继续 |
| --- | --- | --- | --- |
| dashboard.html::cpRunNow | jQuery POST /cron\_run\_now；成功只Toast，无结果GET | 确认动作创建T，POST及服务/出站沿用T | 响应/提示处理完成即本端完成；外部异步仍可持T |
| task\_detail.html::cpRunNow | 原生XMLHttpRequest POST /cron\_run\_now?id=…；成功且r.url存在才导航 | 创建动作T，xhr.setRequestHeader注入；导航显式同T | 有实际导航则结果载入后完成；无URL/错误按对应分支结束，不伪造GET |
| dashboard.html下线弹窗 | jQuery POST /cron\_retire，成功location.reload当前页 | 弹窗动作T贯穿提交及受控因果刷新 | 成功刷新载入结束；校验留弹窗；取消结束 |
| cron\_retire.html::js-ajax-form | GET /cron\_retire渲染表单 → 公共Ajax POST → 当前成功URL | GET独立入口生成/已有T采用；POST adopt表单T | 失败字段回显保留；成功实际导航载入完成 |
| dashboard.html::cpReschedule | jQuery POST /cron\_reschedule → 成功当前页刷新 | 动作T，POST/实际刷新同T | 刷新结束；无成功刷新分支按错误结束 |
| cron-status.js::perform/reconcile/send | 普通update\_status；核实check→apply；已有token可直apply | 当前明确动作只建一次T，send不得再次创建 | 本次确认/预检及结果导航同T；跨次业务重试身份不在本期定义 |
| tags.html::.btn-tag-tasks处理器 | GET /rbac/tags/tasks → 只读弹窗；不提交编辑接口 | 独立查看动作创建T | 数据响应及渲染结束；关闭不新发请求 |
| tags.html::.btn-tag-edit处理器 | 本地dataset弹窗 → POST /rbac/tags/update；无tag\_tasks前置 | 编辑动作T保存在弹窗闭包，提交承接 | 字段错误保留，取消结束；成功实际刷新完成 |
| tags.html创建标签弹窗 | 本地弹窗 → POST /rbac/tags/create → 成功刷新 | 动作T，提交与刷新承接 | 校验保留/取消结束/刷新完成 |
| tags.html::confirmDelete/doDeleteTag | POST delete(force=false) → 可选need\_confirm → POST delete(force=true) | confirmDelete创建T；doDeleteTag及二次确认事件处理器仅采用传入T | need\_confirm继续，不释放；取消结束；直接成功或二次成功后实际刷新完成 |
| common-redesign.js::js-ajax-form | 现有preflight、cp:form-outcome、confirm\_reactivation、结果跳转/无导航分支 | adopt所属表单ctx，Header与action一致；不在每次Ajax开始创建 | 按§7.4.5；保留原事件及交互顺序 |
| task\_form.html标签联想fetch | GET /api/tags/suggest | adopt表单ctx；每次输入联想不生成新根 | 该子请求结束不释放整个表单ctx |
| users/dashboard列表fetch与分页 | 同列表URL的局部查询 | 新筛选/分页动作建T；同一次必要数据请求采用ctx | 对应局部DOM更新完成；不能把上次载入ctx套给新动作 |

**修改位置增补：**task\_detail.html的原生XHR及其r.url导航、cron\_retire.html表单bootstrap/action、tags.html查看/编辑/删除确认闭包必须直接接入。原生XHR在发送前明确设置X-Request-Id，不以jQuery/fetch封装覆盖率代替；无需全局patch XMLHttpRequest。其余原生form、动态form.submit、fetch与302发送点继续按现有合同逐项接入。

### 7.4.4 表单ID创建/采用/轮换：所有载体一致

拟新增公共表单绑定能力（概念名bindFormContext，尚无实现），每个独立表单拥有自己的ctx。创建、采用与轮换都通过此入口更新以下传输状态：内存ctx/表单bootstrap、POST action顶层\_cp\_trace或GET单个hidden、该表单发送闭包。点击按钮的data-action若覆盖form action，也必须由同一ctx构造。不同表单分别绑定，不把页面所有种子一起替换。

1. 确认当前表单没有正在发送的提交；沿用既有防重复提交守卫。收到旧请求事件处理器时，用该请求发送时的ctx快照处理，不从已轮换的全局/表单值重新取ID。
2. 固定一个有效T，先构造候选URL/hidden及内存引用，校验业务参数、重复字段和Header/query一致，再同步提交到该表单的所有载体；中间态不得发送请求。
3. Ajax/Header与原生action/hidden均从同一绑定ctx取T；发送前若载体不一致，以已固定的ctx重建冲突载体，不重新生成T。安全URL构造失败时保留原业务URL/原响应策略并记录接入缺口，不把降级当作完整追踪成功；不得因诊断功能故障篡改业务参数或自动重发。
4. 已有下游请求发送后，其ctx不可变；表单的新独立动作可绑定新种子U，但旧响应只能更新旧请求对应的处理分支，不覆盖新ctx。旧闭包释放按本动作完成规则执行。
5. bfcache恢复、明确新动作、成功无导航后的再次独立编辑需要轮换时，调用同一绑定入口。校验失败重渲染采用原T，不盲目生成；确认待继续时不得轮换。

Header/query在有效正常请求中必须一致；G1处理非法/冲突的兼容规则仍保留，它不是客户端不同步的替代方案。无JS原生表单由服务端渲染一致的action/hidden/独立种子；无法识别任意手工复制有效T的限制不变。此处的绑定和完成是浏览器内存管理，不新增业务状态机、数据库字段或持久化记录。

### 7.4.5 明确继续、完成与取消，不依赖“总会刷新”

| 实际分支 | ctx处置 | 约束 |
| --- | --- | --- |
| confirm\_required或confirm\_reactivation | 保留T，确认事件处理器与随后提交仍T；取消时结束 | 先让原事件处理器接管，追踪组件不得在首个响应/HTTP成功时提前清理 |
| 标签need\_confirm | 二次force提交同T；取消结束 | 两次POST属于同次确认流程，不各自begin；不改变原业务force规则 |
| 字段校验失败 | 表单ctx保留，回显/联动继续T | 不把校验返回当作成功完成；不改变现有字段错误显示 |
| no\_change、already\_applied | 原页面处理器及本次局部更新完成后结束该动作；下一明确独立操作使用新种子 | 原cp:form-outcome仍先执行；不额外制造刷新/跳转 |
| 成功Toast无导航（如列表立即执行） | 响应及本次UI处理完成后结束本端ctx | 不主动跟随服务端未被原代码采用的url；外部持T回传不受本地释放影响 |
| 已有实际结果导航/因果刷新 | 导航工具固定并携T；本页交接后释放，目标载入及必要数据结束后完成 | 结果页新独立表单采用自己的种子；不能靠window全局ID跨动作 |
| 取消确认、关闭尚未提交的编辑弹窗 | 本动作结束，丢弃ctx引用 | 后续独立打开新动作不复用；不发送取消接口 |
| 确定拒绝且无后续提示导航 | 错误UI处理完成后结束该按钮动作；表单字段校验例外按上行 | 403/业务失败仍保留本次日志T，不额外发业务请求 |
| 网络失败/结果未知 | 本次传输及错误显示结束，保留可展示的诊断T；不自动发请求 | 不在本批定义随后人工重试的业务身份；若原功能有后续确认分支，必须由该分支显式持有ctx，不能借公共complete擅自改原流程 |

“子请求完成”不等于“整个动作完成”；并发联动或确认分支由动作拥有者决定何时没有后续工作。拟新增完成入口由拥有者调用，必须幂等释放本地引用；不逐个HTTP complete后就清空共享ctx。公共追踪模块订阅/接入原事件顺序，不抢占原业务监听器，也不改变按钮禁用/恢复、CSRF或防重复提交行为。

### 7.4.6 本次6项发现的处置及验收

| 发现 | 本版合同 | 实施时必验 |
| --- | --- | --- |
| V9-01 | L03分开列表Toast与详情实际导航；按当前页面刷新 | 列表立即执行无新增GET；详情已有结果GET同T |
| V9-02 | §7.4.3登记task\_detail原生XHR及导航 | 真实XHR请求Header与实际结果GET同T |
| V9-03 | L07分开查看/编辑/创建/删除，删除双POST同T | 查看不调用编辑；编辑不先查tasks；直接删除、二次确认/取消全覆盖 |
| V9-04 | RID-023明确GET表单及POST双调用方；§7.4.3登记模板 | 独立GET→POST→结果同T；列表弹窗POST→当前页刷新同T |
| V9-05 | §7.4.4统一绑定/快照/轮换，覆盖data-action | 多表单/bfcache/重渲染/旧事件处理器；发出的Header/query一致，无第三ID |
| V9-06 | §7.4.5将继续/完成/取消绑定现有结果语义 | confirm\_required、confirm\_reactivation、no\_change、already\_applied、Toast/局部更新及取消后新动作 |

仅完成设计层处置，尚未实施或通过新协议E2E。证据见[rev.9独立评审](../qa/request-id-rev9-technical-review-2026-11-05.html)。文档门禁除路由相等，还必须固定本轮真实调用点与方法分支，防止图表和JSON共同写错仍通过；源码指纹变化需重新Review。

### 7.5 服务端scope、错误边界与外部能力合同

```
HTTP: 业务分类 → 提取/验证T → 本请求state保存恢复句柄
      → CSRF/认证/业务/内部service → 明确的下游发送/结果URL携T
      → 响应Header与request.completed → teardown恢复原值一次
定时: 外层scope明确创建新T → single_task（含配置/锁/抑制）
      → cron_do（原执行E；早期日志同T） → 配置目标HTTP Header:T
      → finally恢复执行字段与T
手动: HTTP已有T → 执行外层采用T → single_task/cron_do[E]
      → finally恢复原HTTP上下文 → 原页面实际采用的导航才携T；列表Toast结束
跨线程: 显式传T值 → 接收端建立自己的scope → finally恢复
合作方: 接收T → 当前处理及异步消息元数据保留T → add_log Header:T
```

根scope必须包住single\_task，不能只放在cron\_do函数体；定时来源由入口/调用来源明确指定，不能继承残留T。需覆盖同文件其他@single\_task后台任务的独立根与恢复，不能改动锁/抑制策略。request state存environ，兼容g别名嵌套退出恢复；token不跨执行上下文传递。未接受响应头或WSGI应用未正常返回iterable时不承诺摘要，流式响应仅量到应用头部被接受，不把http\_duration\_ms宣称为流传输总耗时。

| 输入 | 确定行为 |
| --- | --- |
| 两处均缺失 | 建根，reason=missing；不能单凭此识别调用方漏传 |
| 一个有效Header或导航值 | 采用规范化T，source为header/navigation |
| 两处有效且规范化相同 | 采用T，source=header |
| 两处有效但不同 | 新根，invalid\_conflict，不默默择一 |
| 任一来源多值/重复（即使相同）或合并逗号值 | 新根，invalid\_multiple；不得只取第一个 |
| 有值但空白/非法长度/格式/全零 | 新根并用对应安全枚举；不trim接受歧义输入；UUID仅大小写规范化 |

一个合法来源加一个非法来源也替换新根。多个错误优先级固定：multiple → length → format → nil → conflict；缺失仅指两处均不存在。代理在应用前丢弃/合并重复Header的能力不由Flask保证，需真实部署验证。所有降级只改变追踪元数据，不新增协议400，不改变现有认证/业务拒绝结果；日志不写非法原值。

**合作集成登记：**每个目标需记录owner、目标类别/环境、是否接收Header、异步转发和add\_log回传、代理保真证据、验收日期及支持状态（未验证/已验证/不支持）。不在文档存Token或签名。未支持目标仍可执行业务，本端边界标未闭合，禁止以新生成T冒充同链。真实网关必须保留T；本地mock结果不能代替生产合作方确认。跨域浏览器默认不纳入，若实际需要才逐来源配置CORS允许及暴露Header。

### 7.6 日志、缓存、发布与回退

日志沿用既有handler/轮转与级别，INFO摘要验收需部署允许INFO；JSON及纯文本均验证T/E、source/reason与独立http\_duration\_ms。WARNING/DEBUG文件持久化不是本批新增承诺。T不做指标标签；外部可复用合法T，排障按T、时间、endpoint及已有主体核对，日志权限不放宽。故障处理使用受限stderr/既有告警通道，不能因日志失败改业务响应或递归写同一失败handler；实施前证明故障用例。

缓存策略明确为本批取舍：63 TRACK应用动态响应默认private,no-store（包括携T的错误），9 EXEMPT保持原缓存。禁止覆盖本已更严格的策略；冲突须逐项记录，尤其动态文档/Schema业务路由。采用保守策略是为避免关联Header缓存回放，并非追踪规范强制；实施前记录原Cache-Control及动态流量基线，验收资源缓存未误关，不宣称性能提升。若要保留动态共享缓存必须另行设计安全Header生成时机，不能随意加Vary产生高基数缓存。

发布须按仓库规范标⚠️ API Breaking Change，列出Header、受控导航query、Location/JSON url及缓存头变化，业务body/JSON信封不新增字段。按接收兼容→调用方→部署集成顺序上线；先回退调用方再回退接收端，避免仍发\_cp\_trace的页面进入旧业务参数处理。旧页面无ID仍能作为独立根工作，但不认定完整链路覆盖。无数据库回滚；历史文件日志按既有保留周期可读。回退后不宣称链路连续能力仍完整。

### 7.7 分批验收与10项发现处置

| 批次/门禁 | 必须验证 | 证据 |
| --- | --- | --- |
| A-lite-1 接收/日志 | 上表每种输入；401/403/CSRF/404/405/500；JSON/纯文本/INFO被禁用与handler故障；串行/嵌套恢复 | 隔离测试命令及输出；原业务响应不变，T相等或明确降级；不能宣称浏览器整链完成 |
| A-lite-2 所有浏览器操作 | §7.4逐行入口用例；P-F/P-A/P-R各实际传输模式自动登录操作；根总生成1/下游0；多标签、并发、动态form.submit、登录next多参数、校验失败、返回缓存、无JS | Network/HAR脱敏记录与文件日志按T对照；目标角色权限正反路径；原筛选/分页/重复参数/CSRF/防重行为不变 |
| A-lite-3 执行/集成 | 手动T/E、定时根、锁抑制/配置异常/早退、线程复用/并发、真实代理、可控合作端及异步回传 | 链路生成计数、上下文恢复断言、代理和目标日志；合作方未验证明确列缺口 |
| 发布 | 缓存前后清单、文档/API样例、回退演练；重启及POST登录、本地关键操作 | 各批测试实际命令和结果写回本节；未实施前不预填通过 |

计划新增的隔离协议/URL/scope测试及浏览器脚本应在实施批次落库并登记可执行命令；本轮不编写实现测试，也不以尚不存在的命令充当验收证据。任何未映射新增路由或新调用方式均阻断“全覆盖”结论。

| 评估发现 | 本版处置 |
| --- | --- |
| R7-01 | §7.2唯一根、adopt/begin分离及恢复边界 |
| R7-02 | §7.3受控URL、next完整编码、Q1及参数保留 |
| R7-03 | §7.4.1–7.4.2具体链路及全部72规则角色映射，逐条入口+逐传输模式E2E |
| R7-04 | §7.5真实合作/代理登记与未闭合边界 |
| R7-05 | §7.1能力命名与标准互通边界，不新增追踪平台 |
| R7-06 | §7.5外层执行scope及异常/线程恢复 |
| R7-07 | §7.5确定输入表与降级原因，missing不当断链证明 |
| R7-08 | §7.3旧新样例、§7.6发布/回退 |
| R7-09 | §7.1/7.6不可信关联、权限及高基数限制 |
| R7-10 | §7.6日志级别与缓存取舍、§7.7实测门禁 |

上述处置仅表示合同补充，**不表示10项发现已通过运行验收**。参考[独立评估及规范来源](../qa/request-id-rev7-technical-review-2026-11-05.html)。

## 8. 验收与风险

- 收到有效T→响应/文件日志/服务内/下游仍T；根只生成一次，不以“每请求都有ID”作为替代。
- 同链HEAD/OPTIONS必须沿用上游T，不能另建业务根；独立无上下文请求可按G1建根。别名注册不触发额外请求或生成；资源豁免；旧脚本缺ID仍可作为独立根进入。
- 两动作/多标签/并行分支隔离；禁止页面全局ID污染；登录302、原生form、预检/确认/提交完整验证。
- Header/query冲突、多值、坏格式安全处理；Q1不落库不参与业务签名，申请整数ID不变；认证/Scope/CSRF正反路径。
- 上下文嵌套/线程/early return/重复teardown恢复；手动执行保留T/E，定时不继承任务创建链路。
- 完整63/9路由登记、98日志源指纹与真实调用图验证；日志失败不改业务结果，INFO摘要及文本模式可查。

风险主要在调用方漏传、动作边界不清、代理替换和外部不配合。新增fallback不能掩盖漏传；建立明确链路用例才能证明闭环。本版不承诺不受控第三方全部自动接入；request\_id也不保证业务只执行一次。

## 9. 评估与历史结论修订

F01中的业务重试/幂等仍移出，但用户已明确“完整链路同ID”属于本批。F03/F04因此必须包含调用方/原生导航/代理透传；F05仍允许根无ID兜底，不能理解为下游可随意不传。其他输入安全、上下文、命名和缓存处置保留。原报告单请求范围的当前矩阵须按本版理解，历史分析不能直接作为本版验收。

## 10. 设计补充复盘

1. 定位：rev.9仍合并不同页面调用，漏原生XHR/下线GET，错画标签前置；载体轮换与非导航完成未闭合。
2. 根因：从路由与返回url推导客户端行为，未追踪每个实际发送函数及其事件处理器分支。
3. 检查漏洞：旧文档门禁只验证两份清单相等；图与JSON共同写错仍通过，未固定已读发送点事实。
4. 本轮修订：L03/L07及RID-023/024/060/063/064纠正，§7.4.3发送清单、§7.4.4载体绑定、§7.4.5完成语义。
5. 防护计划：§7.4.6逐项验收6项发现，分别覆盖列表/详情、双POST、GET表单、轮换与非导航分支，尚待确认后实施。
6. 同类排查：动态form.submit、因果刷新、登录失败/强制改密/补资料、后台@single\_task和合作回传。
7. 预防措施：新增operation-roles-rev10.json逐路由角色清单与verify\_rev10\_contract.py只读文档门禁，除漏映射外校验本轮源码事实指纹、受影响行的差异合同及6项处置；此门禁不能替代实施后的浏览器传播测试。命令：`.venv-py311/bin/python doc/qa/evidence/request-id-coverage-2026-11-05/verify_rev10_contract.py`。

## 11. 本轮文档检查

2026-11-05 rev.10实际检查：verify\_rev10\_contract.py通过（72角色、13重点发送场景、已评审源码事实、载体/完成合同及6项处置）；verify\_inventory.py隔离路由/日志及代表链路指纹通过（零DB连接/零scheduler启动）；HTML/Markdown全仓同步通过；419 HTML登记完整、3197引用零断链、索引单测4/4及git diff --check通过。在线HTML/Markdown均HTTP 200，浏览器已打开rev.10并确认发送点、ID轮换与结束规则可见。仅完善设计/证据/双索引，无应用实现或迁移；六项处置尚未通过新协议运行验收。

依据已读main/api/rbac views、common-redesign/cron-status、原生form调用及cron\_do出站代码。request\_id传递须新增发起端实现，不把已有上下文能力当成已完整支持。[8类代表链路源码证据](../qa/evidence/request-id-coverage-2026-11-05/request-chain-map.json)、[评估范围说明](../qa/request-id-professional-review-2026-11-05.html)。

[文档索引](../index.html) · [Markdown版](P0-A-lite-Request-ID协议设计-2026-10.md)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
