# Request ID B0评估与开工基线

> HTML 版：[request-id-b0-assessment-and-baseline-2026-11-05.html](request-id-b0-assessment-and-baseline-2026-11-05.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID B0评估与开工基线

日期：2026-11-06 · 版本：rev.2 · 本页保留2026-11-05原B0盘点/验收记录；当前执行状态见[计划§7](../design/request-id-implementation-plan-2026-11-05.html#tracking)。

## 版本记录

rev.2：历史输入/结果未改；原检查器留作历史复现，现行三类守卫使用scripts/verify\_request\_id\_evidence.py，范围及严格源树模式见[P2修复记录](../design/request-id-p2-guard-status-fix-2026-11-06.html)。下列旧命令为当时验收记录，不作为当前应用验收入口。

rev.1：评估B0准确性/合理性，采集工作区、源码、路由、发送点、现状HTTP/缓存和本地目标基线，建立可复验检查。

**结论：B0作为开工前基线必要且合理；以本地可验证范围完成。**原计划的产出应具体化为“有指纹的快照、每个真实发送点的调用责任、分层行为证据及未验证项”。本轮已完成这些产出，全部当前路由有批次归属，扫描候选无未分类项。生产代理、合作方和全浏览器路径尚未验证，明确归入B7/B8，不把未知填成支持；B0完成不等于Request ID已实现，也不自动授权B1。

## 1. 深入评估：哪些准确，哪些需要补实

- **冻结HEAD与工作区差异，准确。**仓库有多轮未提交设计，仅记录HEAD不能锁定本轮输入。现已同时记录tracked patch、状态清单、应用/配置源码指纹和方案/计划文件指纹；不删除或合并现有工作区改动。
- **盘点调用方而非只数路由，必要。**一个端点可有jQuery、原生XHR、动态form及条件导航多种来源。现有13重点场景是抽样起点，不能作为全部发送函数的完成数。上下文传播需要发送端注入与接收端提取配合，依据[OpenTelemetry传播说明](https://opentelemetry.io/docs/concepts/context-propagation/)；这不要求接入其SDK。
- **记录原业务行为与缓存，合理。**后续应区分追踪元数据变化与业务回归。Google SRE强调比较应有代表性且变化可归因，见[Canarying Releases](https://sre.google/workbook/canarying-releases/)。本轮采集轻量状态/字段形状/导航/缓存，不做容量压测或引入灰度平台。
- **“全部操作有归属”应可核销。**需要route→method/caller→传输→分支→批次，普通链接和本地交互明确分类。静态候选数不是独立业务操作数；扫描不是任意JavaScript的完备分析器，新增文件/新发送方式必须重新审查。
- **不能把所有GET当无副作用。**旧GET|POST /api/cron/add有写入语义，B0不调用它；HEAD登录也实测与GET不同。探针只执行经源码判断安全的页面/查询及确定拒绝POST，测试行为与生产证明分开。
- **外部支持状态应在B0登记，而非提前要求外部完工。**仓库不能证明生产合作方是否转发T。B0记录目标类别、已知/未知与负责批次即可；真实代理/合作闭环是B7验收条件。
- **授权边界明确。**用户已指定B0，因此可执行本批只读盘点与隔离探针；这不是对所有后续业务改造的确认。无需为每个本批读取动作再次确认。

## 2. 本轮锁定的代码与环境

HEAD：`764a3ad117eb0cff4335eb4bb843144d949937f7`。采集时app/无Git差异；既有修改主要为设计、评估及索引。本轮未改app/、配置、业务模型、迁移或正式测试实现。

证据：[工作区/应用与方案指纹](evidence/request-id-b0-2026-11-05/worktree-baseline.json)、[采集时tracked patch](evidence/request-id-b0-2026-11-05/tracked-working-tree.patch)。未跟踪文档以状态记录；应用/配置源码按文件SHA固定，未保存conf.ini内容或凭据。方案/计划后续补执行记录属于文档变化，不冒充原始冻结稿。

本地配置文件显示业务库/调度库均为SQLite、单实例模式开启、全局API Token未配置；log\_level/log\_json\_enabled未显式设置，源码默认INFO/JSON开启。这些是配置文件及源码推导，未冒充运行进程环境或生产配置。API在本地未配全局Token时有兼容放行路径，故隔离API观察不能当作生产鉴权结论。

本轮访问5001的三个公开只读URL均连接失败，见[真实本地服务探测](evidence/request-id-b0-2026-11-05/live-public-headers.json)；未为B0启动业务调度服务、未在真实业务库登录或执行任务。报告已通过5002独立静态文档服务预览，它只读取doc文件，不连接业务库或启动调度器；不能把其HTTP 200当作CronPilot业务服务已恢复。

## 3. 路由、发送点与服务端边界

重新在隔离应用读取当前url\_map：**72条规则，63 TRACK、9 EXEMPT**，数据库连接与scheduler启动均为0；与原登记一致。全部规则已分配公共批次和caller批次，见[新采集路由](evidence/request-id-b0-2026-11-05/runtime-routes.json)、[逐路由批次归属](evidence/request-id-b0-2026-11-05/route-batch-map.json)。HEAD/OPTIONS/别名如实登记，未将一次Python调用计为额外HTTP。

扫描47份HTML/第一方JS，jquery.js作为第三方资源排除。得到**176个语法候选**：112个a声明、21个form声明、12个jQuery请求表达式、6个fetch、1个原生XHR、7个原生提交、17个导航表达式。其中**26个实际发送/提交表达式**逐项解析目标与生命周期；声明、调度函数及业务动作互相重叠，不能把这些数相加后当作操作总数。

完整证据：[候选清单](evidence/request-id-b0-2026-11-05/browser-candidates.json)、[176项分类＋26个发送合同及本地分支](evidence/request-id-b0-2026-11-05/caller-contracts.json)。普通链接默认独立导航；用户确认链接被拦截转换POST的例外已单列；clipboard、本地占位不新增HTTP。检查还覆盖window.location的loc别名，避免只搜索location漏掉公共成功刷新。

展开：26个实际发送/提交位置及批次

| 发送位置 | 方法/目标 | 当前分支与拟接入责任 | 批次 |
| --- | --- | --- | --- |
| `app/static/js/common-redesign.js:62` | POST declared form action / button data-action | adopt form T；confirm\_required/reactivation keeps T; actual URL or no-navigation result branches; user clear-email confirmation retains ctx | B3/B4 |
| `app/static/js/cron-status.js:20` | GET /cron\_status\_check | adopt explicitly held status action T；existing manual follow-up branch; no new ID per GET | B5b |
| `app/static/js/cron-status.js:38` | POST /update\_status OR /cron\_status\_apply | adopt status action T；token selects endpoint; success actual current-page refresh; original manual follow-up semantics retained | B5b |
| `app/static/js/cron-status.js:51` | GET /cron\_status\_check | browser reconcile action root T；GET -> explicit apply POST -> actual refresh same T | B5b |
| `app/static/js/redesign-shell.js:211` | POST /rbac/logout via #cp-logout-form | logout action T, not page-load T；native submit -> login result page T; future login seed independent | B4b |
| `app/templates/redesign/api_token.html:92` | POST /rbac/api\_token/reset via data-href | token reset confirmation T；dynamic form -> actual response navigation | B6a |
| `app/templates/redesign/audit_logs.html:76` | GET /rbac/audit-logs?partial=1 | new filter/page action T；partial DOM update and local history update | B6c |
| `app/templates/redesign/change_password.html:101` | POST /rbac/logout | independent logout action T；dynamically creates native form; same authentication boundary as global logout | B4b |
| `app/templates/redesign/dashboard.html:314` | GET /cron\_list?partial=1 (same list URL) | new filter/page action T；partial DOM update; replaceState is local URL update, not HTTP | B6c |
| `app/templates/redesign/dashboard.html:188` | POST /cron\_run\_now | browser confirmation action T；success Toast only, no result GET | B5a |
| `app/templates/redesign/dashboard.html:243` | POST /cron\_retire | browser retirement modal T；field error retain; cancel end; success reload current page same T | B5b |
| `app/templates/redesign/dashboard.html:270` | POST /cron\_reschedule | browser action T；success current-page refresh same T | B5b |
| `app/templates/redesign/execution_logs.html:144` | GET /job\_log\_list OR /job\_log\_all\_list?partial=1 | new filter/page action T；partial render; empty->nonempty missing table causes actual reload which must keep current T | B6c |
| `app/templates/redesign/operation_log.html:76` | GET /operation\_log\_list?partial=1 | new filter/page action T；partial DOM update and local history update | B6c |
| `app/templates/redesign/register.html:337` | POST /rbac/register | adopt register form T；confirmation form.submit bypasses submit event; action must carry T | B4b |
| `app/templates/redesign/registration_review.html:269` | POST /rbac/registration\_review/batch\_approve OR batch\_reject | batch action T；all\_success+url navigates; partial/all\_failure/unknown stays in panel; manual refresh is independent action | B6b |
| `app/templates/redesign/registration_review.html:189` | POST /rbac/registration\_review/approve OR reject | single review action T；native dynamic form; same-name reactivation confirmation uses existing business fields | B6b |
| `app/templates/redesign/tags.html:129` | POST /rbac/tags/create | modal action T；validation retain; success current-page refresh | B6c |
| `app/templates/redesign/tags.html:160` | GET /rbac/tags/tasks | independent view-associated-tasks action T；read-only modal, no edit POST | B6c |
| `app/templates/redesign/tags.html:225` | POST /rbac/tags/update | local dataset edit modal T；no tag\_tasks prerequisite; success refresh | B6c |
| `app/templates/redesign/tags.html:257` | POST /rbac/tags/delete | confirmDelete T passed to doDeleteTag；force=false -> need\_confirm -> force=true same T; cancel ends | B6c |
| `app/templates/redesign/task_detail.html:179` | POST /cron\_run\_now?id=taskId | browser confirmation action T; raw XHR header；success with r.url follows execution detail; no invented navigation otherwise | B5a |
| `app/templates/redesign/task_form.html:281` | GET /api/tags/suggest | adopt form T；typing/debounce child requests not new roots | B3/B4a |
| `app/templates/redesign/users.html:214` | GET /rbac/users?partial=1 | new filter/page action T；partial DOM update and local history update | B6a |
| `app/templates/redesign/users.html:155` | POST /rbac/users/set\_active | deactivation modal T；native $form[0].submit bypasses event; reason fields preserved | B6a |
| `app/templates/redesign/users.html:188` | POST /rbac/users/reset\_password OR /rbac/users/reset\_token | confirmation link action T；intercept anchor -> URL split -> hidden business params -> native/jQuery submit; keep cp transport out of business fields | B6a |

AST另识别**103处服务端URL构造/响应URL/外呼/执行装饰器边界**；其中7处真实HTTP发送表达式、5个single\_task执行入口。清单中的URL构造与响应可能重复，非103条独立调用链。见[服务端边界清单](evidence/request-id-b0-2026-11-05/server-boundaries.json)。原文件日志库存98调用/17文件的源码指纹保持一致，见[本轮核对的日志库存](evidence/request-id-b0-2026-11-05/logging-inventory.json)。

## 4. B0补充识别的真实分支及后续责任

| 位置/分支 | 接入责任 | 批次 |
| --- | --- | --- |
| redesign-shell.js → \_topbar logout form | 全局退出native submit独立动作；不是由当前页面GET的T永久继承 | B4b |
| change\_password动态退出、complete\_profile第二个退出表单 | 分别属于退出动作，不能和资料/改密表单共用全页ID | B4b |
| cron-edit-noop.js重新加载编辑页 | 显式放弃输入并重载是新操作；当form.action已有\_cp\_trace时，导航工具须构造清理后的业务URL，不沿用旧种子 | B4a |
| 任务编辑无变更preflight | 可能在发请求前preventDefault，零HTTP；不能为了追踪制造一次提交 | B4a |
| user\_form清空邮箱确认后trigger提交 | 原表单动作T跨确认事件处理器保持，业务确认hidden与追踪参数分离 | B4a |
| registration\_review批量部分失败/全部失败/未知结果 | 留在结果面板，不走成功导航；all\_success才采用实际url，面板手动刷新是新动作 | B6b |
| execution\_logs局部查询空表→有记录的fallback reload | 这是本次查询的延续刷新，须同T；不能按无关手动刷新新建 | B6c |
| operation\_log/audit\_logs独立fetch；run\_inspector Escape；普通菜单/快捷导航 | 查询及局部更新有自己的ctx；Escape/普通菜单是新导航，不沿用触发执行T | B6c/B8 |
| 企业微信取Token/推送、钉钉和告警webhook共5处发送 | 属于通知/凭据侧路，不默认向任意第三方扩散T；按受控业务目标合同复核豁免/接入范围，不能把它们误当配置触发HTTP | B7a复核，未扩大本期目标 |

这些是既有主合同在具体调用点的补充，不引入新的业务身份机制。B0只登记与分配责任，尚未修改上述发送点。

## 5. 现状HTTP、JSON与缓存基线

在独立testing应用内建立**SQLite内存夹具**，Engine.connect强制拒绝任何非内存连接；mock日志初始化和scheduler，并禁止requests实际外呼。通过Session夹具覆盖业务管理员、Operator、Viewer及种子admin，auth\_version键存在，CSRF真实启用。共采集**94次HTTP观察**，无500、无scheduler启动、无外呼；没有请求成功执行、审批或重置真实凭据。

证据：[94次HTTP元数据与13个OpenAPI操作形状](evidence/request-id-b0-2026-11-05/http-baseline.json)、[可重放内存探针](evidence/request-id-b0-2026-11-05/probe_http_baseline.py)。只保存状态、白名单头、Location及JSON字段形状/通用消息，不保存Cookie、Token、页面正文或业务敏感数据。内存夹具和拒绝审计允许发生内存写入；“只读B0”指真实配置/库/实现没有写入，不虚称探针完全无内存DML。

- 业务管理员/Operator访问cron\_add为200；Viewer和种子admin为403。用户管理对Operator/Viewer为403。角色差异可复验。
- 缺CSRF的可操作角色POST仍按现有业务信封返回errcode=1（HTTP可能200）；不能把业务失败擅自改成新HTTP码。
- GET cron\_run\_now为405、空输入API status为422、旧删除为410、未登录受保护页为302。
- HEAD /rbac/login本轮为302，独立GET为200；自动注册HEAD不代表view按GET分支执行。本期追踪接入须保留/单独处理该现状，不将其当作已修复。
- 现有追踪hook采用合法上游值，也原样接受not-a-uuid；本轮响应均无X-Request-Id。新增规范化/回传属于B1，不是B0已经实现。
- 主要动态响应本轮无显式Cache-Control，通常有Vary: Cookie；测试静态JS为no-cache。不能将缺少显式头等同“必然被缓存”；这是B1新增缓存策略的比较基线。
- partial响应信封不同：任务列表有rows/pagination/stats/total，用户列表有counts，其他日志列表形状有差异；追踪不能强行统一信封。
- 登录next多query未完整编码的既有行为已保存，本轮不修，B2按既定兼容修复实施。

上述为隔离当前实现的HTTP观察，不是浏览器事件执行；模板调用分支来自源码分析。真实生产认证、gevent并发、成功业务写路径、吞吐/容量和外部代理均未由本轮证明。

## 6. 本地配置目标与外部准备

对配置的本地业务SQLite使用URI mode=ro和query\_only读取任务目标概要：46行任务、6个scheme/host指纹组（含历史下线目标）。这是本地数据快照，不推断生产规模或合作系统数量。仅保留scheme、host哈希、字面私有/loopback标志及计数，未做DNS解析，未保存URL路径/query/userinfo、请求body或签名；所有目标的转发/回传支持状态均为**未验证**，计划B7b核实。

证据：[白名单配置与脱敏目标汇总](evidence/request-id-b0-2026-11-05/environment-targets.json)、[只读采集脚本](evidence/request-id-b0-2026-11-05/inspect_environment.py)。现有本地运行进程环境、真实生产反向代理配置、合作方owner/版本无法从仓库确认，已登记未知；不因此伪造支持，也不把生产集成拖进只读B0。

## 7. B0验收与放行边界

| 验收项 | 结果 | 证据/限制 |
| --- | --- | --- |
| HEAD＋工作区＋源文件指纹 | 通过 | tracked patch及SHA；app/无变更；旧文档不丢弃 |
| 全部当前路由有归属 | 通过 | 72条逐项映射公共/caller批次，资源/410/别名有登记 |
| 真实发送候选无未分类项 | 通过（已定义扫描范围） | 176项逐项分类，26发送/提交表达式解析；不是任意JS的完备证明 |
| 原HTTP/JSON/导航/缓存基线 | 通过（隔离观察） | 94次、4角色、13个OpenAPI操作；不是完整浏览器/成功业务流程 |
| 目标与部署支持状态 | 登记完成 | 本地只读目标概要；生产/代理/合作方未验证，责任B7b |
| 不进入B1、不改真实业务数据 | 通过 | 应用源指纹不变；内存测试连接守卫，本地库仅ro/query\_only |

**B0完成，可供后续B1开工Review使用；B1～B8尚未开始。**本次用户只明确授权B0，不将本结论解释为后续实现授权。后续改动会使源码指纹有意漂移，应Review源diff后升级基线并由集成/浏览器证据承接，不能静默刷新SHA绕过。

## 8. 采集与文档补充复盘（7项）

1. 定位：初版B0文本没有把“完整库存”限定为可复核产物；采集探针首次在退出app context后读取group.id导致DetachedInstanceError而中断，未触及真实DB。
2. 根因：将ORM夹具对象跨会话生命周期传给角色准备步骤，且默认route/13场景库存足以代表所有调用点。
3. 检查漏洞：旧文档门禁只校验清单镜像和关键词，不执行角色HTTP夹具或检查全部发送表达式；没覆盖上下文退出后的标量读取。
4. 本轮修正：组ID在有效会话内复制为标量，角色Session只使用标量；补全候选、实际发送合同、HTTP元数据及生产未知边界；没有修复业务实现。
5. 防护检查：verify\_baseline.py固定源文件SHA、路由归属、候选集合一致、26发送合同、四角色关键状态、94观察及零非内存DB/外呼/调度器。
6. 同类排查：fixture中用户/任务/日志/标签均使用在会话内取出的标量ID；发送点检查覆盖jQuery/fetch/XHR/原生提交/导航及局部fallback。
7. 预防措施：把可复验验证落在doc/qa/evidence/request-id-b0-2026-11-05/verify\_baseline.py；已用内存替换数据验证缺caller、缺批次、源指纹变化3个否定分支均被拒绝；今后新增候选没有分类或应用源漂移即失败，命令见下节；历史基线不通过重跑采集脚本自动“追绿”，有意变更须Review并新建批次证据。

## 9. 可执行验收与本轮结果

```
.venv-py311/bin/python doc/qa/evidence/request-id-b0-2026-11-05/verify_baseline.py
.venv-py311/bin/python doc/qa/evidence/request-id-b0-2026-11-05/verify_negative_cases.py
.venv-py311/bin/python doc/qa/evidence/request-id-b0-2026-11-05/probe_http_baseline.py
.venv-py311/bin/python doc/qa/evidence/request-id-coverage-2026-11-05/verify_rev10_contract.py
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
.venv-py311/bin/python -m unittest tests.test_check_doc_completeness -v
git diff --check
```

collect\_inventory.py是新建基线的采集入口，重跑会覆盖本文件夹快照；日常复验优先运行verify\_baseline.py。inspect\_environment.py会重新采集当时本地目标概要，数据随时间变化；不把后续变化误报为应用改动。B0没有改正式测试文件，也没有导入manage。

2026-11-05实际验收：verify\_baseline.py通过；缺caller/缺批次/源指纹变化3个否定分支均被拒绝；94次隔离HTTP观察、4角色、CSRF开启，非内存连接尝试/连接、scheduler启动、requests外呼均为0；父设计rev.10门禁通过。HTML/Markdown同步通过，421 HTML登记完整、3213引用零断链、索引单测4/4和git diff --check通过；本地业务库只读检查表目录存在（18表）。报告HTML/Markdown经5002独立静态服务均HTTP 200，浏览器已打开并确认评估与验收正文可见；该服务仅提供文档，未启动业务调度器。B1尚未开始。

[Markdown版](request-id-b0-assessment-and-baseline-2026-11-05.md) · [实施计划](../design/request-id-implementation-plan-2026-11-05.html) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
