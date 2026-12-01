# Request ID 实施步骤与验收计划

> HTML 版：[request-id-implementation-plan-2026-11-05.html](request-id-implementation-plan-2026-11-05.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID 实施步骤与验收计划

日期：2026-11-17 · 版本：rev.17 · 当前执行状态统一见[§7执行登记](#tracking)；版本记录保留各轮当时事实。

有效技术合同为[主设计rev.11](P0-A-lite-Request-ID协议设计-2026-10.html)；最终响应出口以[P1修复设计](request-id-b1-final-response-fix-2026-11-06.html)为准。本计划只定义依赖、修改位置、验收及回退；当前状态只在[§7](#tracking)维护。用户已授权的批次按本批范围执行；B2、B3分别按用户明确授权执行，B4～B8不因前序整改而自动获批。不新增业务表/列，不处理业务重试身份、幂等或自动恢复。

## 版本记录

rev.17（2026-11-17）：用户将低风险N2并入下次实际发布验收，原独立工具/演练暂缓；N3评估与[最小修复设计](request-id-n3-reserved-parameters-design-2026-11-17.html)完成，实施待确认。N1既有专项结论保留，不为本批重复全量。

rev.16（2026-11-16）：用户确认实施N1，归档消费者与状态同步见[N1验收](request-id-remaining-work-review-2026-11-16.html#validation)；日志修复已受控验证，生产部署/合作链/完整制品回退仍NOT\_RUN。旧版本记录保留。

rev.15（2026-11-13）：B8a—B8d本地交付与合同核销完成，统一unit/js/http及CUA矩阵通过；整体PARTIAL\_ACCEPTANCE。共享轮转风险已复现未整改，生产合作/网关及完整制品回退NOT\_RUN，详B8§9。

rev.14（2026-11-12）：B8只读评估、当前路由/日志盘点、专项及同源历史证据复核已完成，正式[B8收口设计](request-id-b8-overall-acceptance-2026-11-12.html)待明确确认；新工具、部署与回退未实施。整体B8和生产验收未关闭。

rev.13（2026-11-12）：B7a及可控B7b已获用户明确确认并实施，完成本地验收；生产合作方、真实部署代理保持NOT\_RUN。详[B7评估与验收](request-id-b7-execution-assessment-2026-11-12.html#validation)。

rev.12（2026-11-12）：B6a/B6b/B6c按真实caller逐批接入并验收；动态form、审批循环、标签双POST与查询边界见B6§7。凭据副作用工厂验证、浏览器确认/取消；B7/B8未实施。

rev.11（2026-11-11）：B5b状态/人工延续、下线和重新调度已实施并验收；B5a/B5b均完成。实际测试、资源边界、全仓图片门禁外部未通过项及未关闭UI展示问题见B5b§7；B6～B8未实施。

rev.10（2026-11-11）：B5a两处立即执行发送者完成验收；1289项全量、86路由、黄金路径及真实浏览器/文件事件与精确负控通过。B5b与B6～B8未实施，具体边界及门禁复验经过见B5a§7。

rev.9（2026-11-10）：按用户明确实施要求完成B4b认证链及前置四项失败修复；最终全量运行1284项（1259通过、25跳过），47项专项、真实浏览器/文件日志及负控、86路由与黄金路径通过，详B4b§8。B4a历史输出保留，B5～B8未实施。

rev.8（2026-11-09）：B4a六表单专项验收通过，整仓门禁4项失败单列，尚未满足合入门禁；B4b完成设计待Review、未实施。历史记录保持。

rev.7（2026-11-09）：按明确授权完成B3公共上下文及新增任务试点；正式评估、实际链路/日志和边界见[B3报告](request-id-b3-browser-pilot-2026-11-06.html)；保留rev.5/P3及rev.6/B2结果。B4～B8未实施。

rev.6（2026-11-06）：按用户本轮明确授权实施B2 URL/Q1/next；保留rev.5的P3文档修正，更新现行测试入口和B2登记。技术评估、范围与验收见[B2实施报告](request-id-b2-url-q1-2026-11-06.html)；B3～B8未实施。

rev.5（2026-11-06）：按用户“评估并修复P3”要求，对齐§5验收入口与测试文件事实，分开当前复验、历史设计门禁和后续拟新增文件；评估、七项复盘及防漂移检查见[§8](#p3-correction)。仅修文档，不扩展B2～B8授权，不修改调度草案或业务实现。

rev.4（2026-11-06）：F2归档守卫与F3状态修正已验收；§7独立列批次、其余当前摘要改为引用；有效技术引用更新到rev.11/WSGI。详细命令、范围与七项复盘见[P2修复记录](request-id-p2-guard-status-fix-2026-11-06.html)。不重写下列历史验收。

rev.3（2026-11-06）：B1公共接收、响应、日志与HTTP上下文实施并验收；30项测试、94条兼容观察及86条路由通过；B2～B8未开始。

rev.2：记录用户授权及B0实际基线、明确本地/生产证据边界；B1～B8保持未开始。

rev.1：把原A-lite-1/2/3拆成B0～B8及必要子批次，先建立可接收/可隔离的底座，再以一条真实业务链闭环验证，随后逐调用点推广，最后验证执行/外部与部署。

## 交付契约矩阵

| 对象/传输 | 调用与认证边界 | 唯一性/缺失规则 | 验收与交付物 |
| --- | --- | --- | --- |
| HTTP接收与日志 | app公共hook；Session/Token/Scope/CSRF保持 | 有效T采用；独立无T建根；下游缺失仅诊断片段，不算闭环 | 隔离集成测试，响应/文件日志同T；无数据库变更 |
| 浏览器Header、原生表单、导航 | 动作/表单拥有ctx；仅受控同源传播 | 根一次生成，预检/提交/实际结果导航沿用；独立动作隔离 | 目标角色自动登录、Network与文件日志、实际页面行为断言 |
| 定时/手动执行与触发HTTP | 最外层执行scope；现有锁、E、签名不变 | 定时新根；手动采用T；跨上下文传值并恢复 | 线程/异常/锁抑制及可控HTTP目标证据 |
| 合作回传及代理 | 原认证/验签/Scope不变；逐目标登记 | 代理/合作方保留T；未透传明确未闭合 | 可控端＋真实部署证据；生产合作方支持状态不能由mock代替 |
| 计划/方案 | 设计与实施授权分开记录 | 一个技术合同，不复制新协议或业务身份规则 | HTML/同名Markdown、双索引；各批实际命令及结果写回本计划 |

## 1. 问题、根因与本计划目标

现有设计覆盖了接收端、浏览器和执行，但三大批次仍较宽，容易出现“只改公共hook”“漏独立XHR”“接收端未兼容就先发导航参数”或最后才发现业务链不连续。根因是路由登记、实际发送点和发布依赖没有绑定到可独立验收的工作单元。

实施目标是每批交付可检查结果，保留原业务响应及页面行为。先验收一条表单整链，再推广不同传输模式；每批同时完成必要测试与证据，不将多文件接入堆到最终一轮才测。

## 2. 范围与实施约束

- 接收/响应Header、UUID规范化、上下文恢复、文件日志、受控URL工具与Q1、发起端及执行scope属于本期。
- 现有JSON信封和业务body不新增字段；导航\_cp\_trace与Location/JSON url、Header及缓存头变化按主设计发布说明处理。业务申请整数ID、执行E、现有数据库事件语义保持。
- 无可见控件/布局变化，沿用父设计网络Before/After；若需改变Toast、跳转、按钮或提示文案等可见交互，先补设计对比并重新Review。
- 所有测试使用隔离应用与内存业务DB；需真实浏览器的本地登录/数据准备由Agent完成。不得导入manage绑定开发DB，不在日常任务数据上执行破坏性验收。
- 每批先读实际实现，300+行文件先确认插入作用域；API假设需读源码验证。修复next等既有问题时同步补7项复盘及必要发布记录。
- 既有工作区修改保留。实施前确定本次差异基线；仅用户要求时commit，不将混杂改动顺带提交。

## 3. 依赖与里程碑

```
用户确认设计/计划
  → B0 开工基线与调用库存
  → B1 接收/日志/上下文
  → B2 URL/Q1/next兼容
  → B3 浏览器公共能力＋新增任务一条链试点
  → B4 表单与认证链
  → B5 任务操作与原生XHR
  → B6a 用户/组/Token → B6b 审批 → B6c 标签及查询
  → B7a 执行scope/出站 → B7b 外部回传/真实代理
  → B8 全覆盖复核、本地交付、发布与回退
```

串行顺序用于控制共享代码依赖；可独立准备的只读库存、测试数据、合作方信息可提前整理。未接入的功能保持原业务行为，但该阶段不得标为完整追踪。生产合作方验证等待期间可以完成内部整改与回归，外部里程碑仍保持未完成。

- **M1：B1＋B2。**后端能够可靠采用/回传T、隔离上下文和安全构造传输URL；不能声称浏览器已贯通。
- **M2：B3。**一条真实新增任务链根一次、下游零次，证明公共抽象可用；不等于全部表单完成。
- **M3：B4～B6。**所有已登记浏览器调用方式及分支完成，6项评审发现具有对应实际证据。
- **M4：B7＋B8。**受控执行/外部/部署链验证完成，生产合作方按登记状态声明覆盖边界。

## 4. 分批实施工作单

### B0：冻结基线与开工清单

**本批实际结果：**[B0深入评估与开工基线](../qa/request-id-b0-assessment-and-baseline-2026-11-05.html)。已完成工作区/源码快照、全部路由归属、发送候选分类、隔离HTTP/缓存及本地脱敏目标登记；生产代理/合作方保持未验证，B7核实。

**输入：**用户本轮明确授权执行B0，以rev.10及本计划作为盘点合同；后续实施不据此自动获批。**工作：**记录HEAD和本次工作区diff；核对运行配置、动态路由、真实页面/发送函数、认证边界和缓存头。以现有72规则、13重点发送场景作为快照起点，补齐每个剩余调用点的method＋caller＋传输方式＋分支；不把13场景当作全部前端函数。

**产出：**逐调用点追踪清单、角色测试数据计划、生产合作目标支持状态、原业务HTTP/JSON/导航/缓存基线。变更源指纹必须review差异后更新；原数量不是永远不变的常数。**通过：**主设计全部操作有负责的实施批次，废弃410入口和资源豁免有验证归属。未映射入口先补清单，不带着缺口宣布开工覆盖完成。

### B1：公共接收、响应、日志与HTTP上下文

当前执行状态见[§7](#tracking)；实现与验收证据见[B1实施记录](request-id-b1-implementation-2026-11-05.html)、[最终响应P1修复](request-id-b1-final-response-fix-2026-11-06.html)及[验证/文档P2修复](request-id-p2-guard-status-fix-2026-11-06.html)。

**文件：**app/request\_tracking.py、app/\_\_init\_\_.py、app/logging\_config.py及相应测试；接口文档沿用已有OpenAPI operation。

**步骤：**统一验证Header/query，采用或生成入口T；before\_request建立HTTP作用域，WSGI出口在下一层接受响应头后保留实际状态，在内侧应用正常返回时写一次摘要；teardown恢复原上下文，摘要临时作用域同样finally恢复。保留规范T/E字段、JSON/纯文本、资源豁免及缓存策略；缓存成本不因追踪关联而视为零。

**验收：**协议及根生成、认证/CSRF/Schema与各错误码、Session/完成信号后置失败、WSGI透传/流式/多Cookie、上下文恢复、日志故障和原业务响应兼容。具体结果引用上述证据，不在本计划复制测试计数。**回退：**按调用方部署情况回退公共接入；无数据库回滚。

### B2：URL工具、Q1与next编码

**文件：**app/request\_tracking\_urls.py公共工具、app/main/views.py、app/api/views.py的已登记Q1入口、app/rbac/decorators.py、app/rbac/views.py的next构造；必要时safe\_redirect.py按原安全语义核对。测试及实际状态见[B2验收](request-id-b2-url-q1-2026-11-06.html#validation)。

**步骤：**先完成受控URL解析/追加/移除与多值业务映射；修复next完整编码；覆盖JSON url/Location构造辅助；Q1读前过滤、不修改Flask全局参数。此时不全局改写所有链接，不向尚未接入的表单批量注入导航T；具体延续URL只在对应浏览器批次激活。

**验收：**重复业务键、空值、fragment、已编码next、嵌套返回地址、同源scheme/host/端口与非法scheme/反斜线；签名URL不改写；申请request\_id不受影响。登录回到原目标且业务参数完整。**回退：**在未启用调用方的前提下恢复对应接入；next既有兼容修复单独记录，避免与追踪回退混淆。

### B3：浏览器公共能力与新增任务试点

**文件：**app/static/js/request-trace.js及app/request\_trace\_forms.py；common-redesign.js、redesign/\_base.html、task\_form.html与提供表单ctx的contextprocessor；只接入/cron\_add试点及其标签联想。scripts/verify\_request\_id\_browser.py提供隔离服务与分场景证据校验；实际浏览器由CUA驱动，验收命令/边界见B3报告。

**步骤：**实现begin/adopt、表单绑定、固定发送快照、受控导航及完成释放；保留jQuery同步加载和原事件/CSRF/防重顺序。全局发送守卫只取显式ctx，不每次生成。后端提供试点表单种子，GET→联想→POST→实际结果页同T。

**验收：**自动登录Operator完成真实新增表单链，Network与文件日志相等；根总生成1、下游0；独立动作不采用列表加载ID；无JS POST、校验失败、多表单/bfcache载体一致性。浏览器准备使用隔离临时数据，禁止自动触发非测试外部目标。**回退：**先移除试点调用方和种子接入，再回退公共脚本；保留B1/B2兼容接收。

### B4：其余独立表单与认证导航

**子批次B4a：**task\_form编辑、user\_form、group\_form、cron\_retire独立GET/POST按表单类型接入；先沿用试点抽象，逐表单验证，不复制生成逻辑。**B4b：**login、register、change\_password、user\_profile、complete\_profile、forgot\_password和独立认证页加载；rbac/views.py及公共守卫的显式结果URL/Location。

**验收：**表单GET种子→POST采用→实际结果导航；原生form.submit；登录失败/限流/待审批/next多参数、强制改密/补资料、注销结果页与新登录种子；无变更、已应用和确认继续按原事件完成。目标角色正向/反向权限，含无权限403。**回退：**按已接入表单/认证调用点逐组撤销，先停发送/导航追加，后移除种子绑定；B2接收与next兼容仍保留。

### B5：任务按钮、详情XHR及状态条件分支

**子批次B5a：**dashboard.html与task\_detail.html立即执行分别接入jQuery和原生XHR；列表只Toast，详情才按原r.url导航。**B5b：**cron-status.js普通update\_status与核实check→apply条件分支、已有业务token应用及当前页刷新；dashboard下线弹窗与重新调度。

**验收：**列表执行无新增结果GET；详情XHR显式Header且实际详情GET同T；独立下线表单与列表弹窗各自正确；状态预检/提交/刷新根一次、token不被T替代；原有人工后续分支保持原业务策略，不顺带实现自动重试。此批先验证HTTP和同步调用关联，定时/完整出站能力在B7闭合。**回退：**按页面发送点退回，保留服务端兼容接收。

### B6：其余管理操作、标签与列表查询

**B6a 用户/组/自身Token：**users.html动态form/fetch、users\_set\_active、groups/api\_token及原独立表单，覆盖重置密码/Token、停用及其拒绝路径。**B6b 审批：**registration\_review单项/批量，内部循环采用同T，不虚构单项HTTP调用。**B6c 标签与查询：**tags查看、dataset编辑、创建、删除双POST与取消；dashboard/users及各日志/审计分页/筛选模板，独立查询新根、必要数据采用当前ctx。

**验收：**每个子批次完成其真实浏览器路径后再进入下一子批次；尤其删除force=false→need\_confirm→force=true同T，查看与编辑独立；no\_change/already\_applied完成后新动作不残留；并发子请求同T、两个独立动作不同。管理员/Operator/Viewer按各自可操作范围验证，不能只用种子admin。旧410接口维持拒绝。**回退：**按子批次撤销发起端接入，不回退鉴权/Scope/业务规则。

### B7：执行scope、出站、回传与真实代理

**B7a文件：**app/crons.py、app/common/functions.py；execution\_context\_executor.py仅在实际需要的跨边界传值点修改，不能因已有scheduled\_run\_time就宣称自动传播。拟新增tests/test\_request\_tracking\_execution.py。

**步骤/验收：**最外层scope包住single\_task的配置读取、锁检查与抑制；手动采用HTTP T，定时激活明确建新根；cron\_do原E及签名保留，出站显式加Header。覆盖成功、异常、锁抑制、early return、线程复用/并发及其他@single\_task任务；退出恢复原值。测试使用可控目标，执行事件/指标原语义回归。

**B7b：**可控合作端接收/异步转发/认证add\_log回传同T，真实代理检查保留策略；登记生产合作目标状态与证据。公网/生产业务方不会自动因本端升级而支持透传，不以本地mock代替该部分。**回退：**先撤回本次出站/外部传输接入，再撤执行scope；E及原回传协议不变。未验证合作方保持未完成，内部可验证里程碑可独立记录。

### B8：全覆盖复核、本地交付与发布准备

**工作：**以B0库存逐method＋caller核销；核对路由/日志与实际配置变化，更新真实日志调用数量及源指纹；执行必要回归、缓存前后比较与回退演练；更新OpenAPI、合作方接入样例、RELEASE\_NOTES及HTML同步、各批复盘/证据和交付状态。无实现前不得预写“已发布/已完成”。

**本地交付：**重启服务，GET登录页200后用浏览器POST登录、执行目标角色关键路径；给出URL、登录方式、可重复步骤及预期断言，服务保持运行。**发布：**先接收兼容再调用方/执行/合作方；准备具体差异供Review，不默认部署生产或自动commit。真实代理/生产合作验证缺失须在交付说明列明。

## 5. 验收命令与证据组织

### 5.1 当前可执行复验入口

**B8最新统一入口：**[B8§9](request-id-b8-overall-acceptance-2026-11-12.html#implementation-validation)记录scripts/run\_test\_gates.py的unit/js/http、单列CUA矩阵、执行链、受控缓存/协议回退和总体判定命令及证据。新增tests/test\_request\_id\_acceptance.py、三个B8验收工具及固定审阅清单均已落库；下方既有按模块命令用于分层复验，不代表B8完整矩阵或生产验收。

以下入口分别验证当前公共实现、归档守卫及文档；适用批次状态只在[§7](#tracking)登记。应用测试采用内存数据库并禁止调度启动与外呼。归档入口默认PASS只认证冻结B0的三类守卫，不等于当前应用完整回归；当前源树与B0不同，严格源树模式预期NOT\_RUN退出2，不属于默认成功命令。

```
.venv-py311/bin/python -m unittest tests.test_request_tracking tests.test_request_tracking_final_response tests.test_request_tracking_integration tests.test_request_id_evidence_guards tests.test_request_tracking_urls tests.test_request_tracking_urls_integration tests.test_safe_redirect tests.test_request_trace_forms tests.test_request_trace_b4a tests.test_request_trace_auth tests.test_request_trace_run_now tests.test_request_trace_status tests.test_request_trace_management tests.test_check_terminology tests.test_operation_log tests.test_ajax_form_guard -q
node tests/js/test_request_trace.cjs
node tests/js/test_request_trace_modal.cjs
node tests/js/test_request_trace_profile.cjs
node tests/js/test_request_trace_run_now.cjs
node tests/js/test_request_trace_status.cjs
node tests/js/test_request_trace_management.cjs
.venv-py311/bin/python scripts/verify_request_id_evidence.py
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
.venv-py311/bin/python -m unittest tests.test_check_doc_completeness -v
bash scripts/check_pending_sync.sh
git diff --check
```

**已存在的测试：**tests/test\_request\_tracking.py、tests/test\_request\_tracking\_final\_response.py、tests/test\_request\_tracking\_integration.py、tests/test\_request\_id\_evidence\_guards.py、tests/test\_request\_tracking\_urls.py、tests/test\_request\_tracking\_urls\_integration.py、tests/test\_safe\_redirect.py、tests/test\_request\_trace\_forms.py、tests/test\_request\_trace\_b4a.py、tests/test\_request\_trace\_auth.py、tests/test\_request\_trace\_run\_now.py、tests/test\_request\_trace\_status.py、tests/test\_request\_trace\_management.py及tests/js/test\_request\_trace.cjs、tests/js/test\_request\_trace\_modal.cjs、tests/js/test\_request\_trace\_profile.cjs、tests/js/test\_request\_trace\_run\_now.cjs、tests/js/test\_request\_trace\_status.cjs、tests/js/test\_request\_trace\_management.cjs；可通过上面的unittest命令运行。各次实际命令、输出与验证边界以[§7链接的验收记录](#tracking)为准，不将历史测试数量当作现行清单。

### 5.2 后续批次拟新增文件

B7专项tests/test\_request\_tracking\_execution.py及真实传输工具scripts/verify\_request\_id\_execution\_http.py已创建，当前命令及真实结果见B7设计§7/§8；没有将拟新增文件继续登记为不存在。生产合作方验证仍需外部证据。

**B2测试已落库：**两个URL/集成模块及既有safe\_redirect模块现列入§5.1；实际运行及范围见B2实施报告。rev.5中并行文件落盘的核对过程保留在§8历史复盘。

### 5.3 历史设计门禁的适用范围

下列命令保留用于开工前rev.10及其匹配源码快照的历史复现，不是当前工作区的通过门禁。rev.11和后续实现已改变版本及部分源指纹；直接执行可预期失败，不能据此判定当前协议损坏，也不能将失败算作特定守卫验证成功。原工具、原快照及历史输出保持不变；当前复验使用§5.1。

```
.venv-py311/bin/python doc/qa/evidence/request-id-coverage-2026-11-05/verify_rev10_contract.py
.venv-py311/bin/python doc/qa/evidence/request-id-coverage-2026-11-05/verify_inventory.py
```

### 5.4 按改动范围选择的已有回归入口

**已有回归入口：**按改动范围选择，最终B8汇总：

```
.venv-py311/bin/ruff check app/
.venv-py311/bin/python -m unittest tests.test_import_smoke tests.test_ajax_form_guard -v
.venv-py311/bin/python scripts/smoke_routes.py --check
.venv-py311/bin/python -m unittest tests.test_execution_tracer -v
bash scripts/verify_golden_path.sh
.venv-py311/bin/python scripts/check_ui_contract.py --check
.venv-py311/bin/python scripts/audit_hardcoded_colors.py --check
bash scripts/check_pending_sync.sh
```

改了模板/跨层接入时运行路由冒烟；B7运行执行回归；CSS/可见交互若超出父设计则先补设计。涉及现有权限/侧边栏文件时追加仓库指定角色回归。上述是按范围选用的入口，不表示每次编辑计划都已全部执行；各次真实结果见§7链接的批次证据，本次文档修正见§8，不以文档检查冒充协议验证。

**基线门禁使用边界：**verify\_rev10\_contract.py等保存的是开工前源码指纹，实施后有意修改源文件会产生预期漂移。不得机械重跑后称协议失败，也不得无Review刷新SHA以绕过检查。每批Review源diff、更新已变更的库存/合同版本，并用新集成测试和浏览器证据承接验证责任；历史评审快照保持可追溯。

**证据：**每批记录代码版本/工作区差异、测试命令/输出、场景与角色、根生成次数、各HTTP同T断言、脱敏Network/HAR、日志片段、截图及未验证项。区分只读设计证据与运行证据；不保存Cookie、Token、密码或含签名原始URL。

## 6. 风险、回退与停止推进条件

- 接收端未兼容前不启用新发送方；出现Header/query冲突、独立动作串T或业务参数变化，停止推广该发送模式，先定位该批问题。
- 后端单批失败可恢复该批接入；调用方已部署后必须先撤发送/导航参数，再撤接收/Q1。浏览器缓存旧脚本或旧页面仍可能继续发送，回退时接收兼容层需保留至旧客户端退出或整套版本切换验证结束，不能立即删除。
- 认证/Scope/CSRF、防重复提交或原业务行为回归，不能以“追踪已连通”抵消；先恢复业务正确性。
- 日志级别、handler故障及代理替换可能造成可观测性缺口；按真实配置声明能力。外部缺T不自动变更业务成功/失败，不自动重发任务。
- 本期没有数据库迁移；启动脚本既有建表检查不属于新增迁移。测试/浏览器准备不得破坏开发数据。

## 7. 执行登记与当前结果

| 批次 | 当前状态 | 证据与范围 |
| --- | --- | --- |
| B0 | 本地基线已验收 | [原始冻结/盘点证据](../qa/request-id-b0-assessment-and-baseline-2026-11-05.html)；现行三类归档守卫见[P2验收](request-id-p2-guard-status-fix-2026-11-06.html#validation)，不等于当前应用完整回归。 |
| B1 | 本批功能及交付复审已验收 | [主体实现](request-id-b1-implementation-2026-11-05.html)、[P1修复](request-id-b1-final-response-fix-2026-11-06.html)及[F2/F3关闭证据](request-id-p2-guard-status-fix-2026-11-06.html#validation)；不包含后续浏览器/执行传播。 |
| B2 | 本批已实施并验收 | [URL/Q1/next评估、实现与验收](request-id-b2-url-q1-2026-11-06.html#validation)；浏览器传播仍归B3以后。 |
| B3 | 本批已实施并验收 | [新增表单→联想→失败修正/POST→实际结果载入同T](request-id-b3-browser-pilot-2026-11-06.html#validation)；原生JSON及缓存证据边界单独说明，不涵盖B4～B8。 |
| B4 | B4a/B4b本批已实施并验收 | [六独立表单历史验收](request-id-b4a-form-rollout-2026-11-09.html#validation)；[认证链、前置失败关闭与最终验收](request-id-b4b-auth-chain-2026-11-09.html#validation)。不包含B5～B8及生产代理/外部链。 |
| B5 | B5a/B5b本批均已实施并验收 | [立即执行](request-id-b5a-run-now-2026-11-10.html#validation)；[状态条件链/人工延续、下线与重新调度](request-id-b5b-status-actions-2026-11-11.html#validation)。调度器为声明的验证替身，不包含B7执行传播；既有orphan行按钮可见性遗留见B5b复盘。 |
| B6 | B6a/B6b/B6c已实施并验收 | [用户/组/Token、审批、标签与查询](request-id-b6-management-2026-11-12.html#validation)；凭据实际变更及批准正向由工厂验证，浏览器边界详报告；不包含B7/B8。 |
| B7 | B7a及可控B7b本地已验收 | [执行scope、出站与可控回传](request-id-b7-execution-assessment-2026-11-12.html#validation)；生产合作方/部署代理NOT\_RUN，尚非整体完成。 |
| B8 | 本地合同/受控验证已交付；整体部分验收 | [B8收口方案与当前结果](request-id-b8-overall-acceptance-2026-11-12.html#validation)；N1归档消费与当前分层结果见[唯一现行验收记录](request-id-remaining-work-review-2026-11-16.html#validation)；日志受控修复通过，历史不安全机制负控保留。生产logrotate部署、合作方/网关仍待验证；N2完整制品回退按用户决定并入下次实际发布，暂不单独实施，详[当前安排](request-id-n2-artifact-rollback-design-2026-11-16.html#decision)。未运行项不计PASS；N3设计待确认。 |

按依赖与明确授权推进；已授权批次内的常规实现/验证不重复确认。新批次依当前明确授权执行，外部/生产未知不被本地验收替代；B1完成不等于M1、浏览器全链或生产可用性已证明。

### 历史验收记录（保留当时事实，不作为当前状态）

2026-11-05 rev.2验收：B0基线复验及3个否定分支通过；文档同步、421 HTML登记、3213引用、索引单测4/4及git diff --check通过。详细运行边界与本地文档URL见B0结果报告。此处仅确认B0完成。

2026-11-05本轮实际检查：B0～B8九节及唯一锚点检查通过；父设计rev.10的72角色/13重点发送场景及源码事实门禁通过；隔离路由/日志指纹通过（零DB连接/零scheduler启动）；HTML/Markdown全仓同步通过；420 HTML登记完整、3205引用零断链、索引结构单测4/4及git diff --check通过。计划HTML/Markdown均HTTP 200；浏览器已打开并确认分批工作单及验收规则可见。此条为rev.1文档交付时的检查记录；本轮B0另见结果报告，业务代码/后续测试实现与迁移仍未开始。

## 8. P3评估、修正与七项复盘（2026-11-06）

**评估：**[全面审查F2/P3](../qa/uncommitted-full-review-2026-11-06.html#f2)成立，是验收入口与文件存在性描述漂移，不是当前Request ID实现故障。原rev.10工具在当前主设计版本断言退出1，本轮再次复现；不修改其断言、冻结SHA或原始证据。本次属于纯文档事实对齐，无业务、API、配置、模板或前端可见控件变更，无需新增功能设计或重启服务。未确认的调度草案保持原状。

1. **Bug定位：**原§5将冻结版本工具列入当前检查，并称已存在的B1测试未创建；§5末尾还保留“只制定计划”的现时描述，与§7不一致。
2. **根因：**上轮把当前批次状态集中到§7时，只改状态摘要及技术引用，没有逐项重验§5命令适用环境与测试文件存在性；将计划初稿段落整体沿用为现行指导。
3. **测试漏洞：**文档同步/索引/链接检查只证明文本生成一致及链接可达，不执行示例命令，也不判断“拟新增”文件已落库；应用单元测试无法检查计划说明。
4. **修复：**§5分开当前复验、后续计划、历史门禁与按范围回归入口；列明已存在的测试，移除现时“只制定计划”表述。旧脚本和历史记录保留；审查报告与双索引同步回写处理结果。
5. **防护验证：**下方检查解析真实HTML的当前命令，校验脚本/测试模块存在；禁止历史门禁混入当前块，禁止已存在文件继续标为拟新增。使用缺失模块、历史命令及已存在计划文件三种变异验证拒绝原因，不依赖裸assert。
6. **同类排查：**核对本页版本记录、B1入口、§5全文、§7历史与当前登记、全面审查报告及索引；B3/B7计划文件仍未创建，B2测试在并行工作落盘后已移出拟新增列表。不将文件存在等同于批次验收，也不把未确认调度设计视为本轮修复范围。
7. **预防方案：**新增本页§5的current-validation/historical-design-checks分区和data-planned-file标记，以及下方可复制检查。后续批次落库时先执行此检查：若出现“计划文件已存在”，须迁移到当前入口并登记真实结果。措施落点为本计划§5/§8；不是新增全局规范或CI行为，也不以固定版本号/测试数量替代事实检查。

从仓库根目录执行；检查只读文档和文件存在性，不导入应用、不执行业务操作。它不替代实际运行§5.1：

```
.venv-py311/bin/python - <<'PY'
from pathlib import Path
import shlex
from bs4 import BeautifulSoup

root = Path.cwd()
source = (root / 'doc/design/request-id-implementation-plan-2026-11-05.html').read_text()

def verify(text):
    soup = BeautifulSoup(text, 'html.parser')
    current = soup.find('pre', id='current-validation')
    historical = soup.find('pre', id='historical-design-checks')
    if current is None or historical is None:
        raise ValueError('missing_section')
    if 'doc/qa/evidence/' in current.get_text():
        raise ValueError('historical_in_current')
    for line in current.get_text().splitlines():
        for token in shlex.split(line):
            name = token.replace('.', '/') + '.py' if token.startswith('tests.') else token
            if name.endswith(('.py', '.sh')) and not (root / name).is_file():
                raise ValueError('missing_file')
    for node in soup.select('[data-planned-file]'):
        if (root / node['data-planned-file']).exists():
            raise ValueError('planned_file_exists')

verify(source)
document = BeautifulSoup(source, 'html.parser')
current_text = document.find('pre', id='current-validation').get_text()
planned_name = document.select_one('[data-planned-file]')['data-planned-file']
for changed, reason in (
    (source.replace(current_text, current_text.replace('tests.test_request_tracking ',
                                                     'tests.missing_p3_fixture ', 1), 1), 'missing_file'),
    (source.replace(current_text, current_text + '\npython doc/qa/evidence/frozen.py'), 'historical_in_current'),
    (source.replace('data-planned-file="' + planned_name + '"',
                    'data-planned-file="tests/test_request_tracking.py"', 1), 'planned_file_exists'),
):
    if changed == source:
        raise SystemExit('mutation_not_applied: ' + reason)
    try:
        verify(changed)
    except ValueError as error:
        if str(error) != reason:
            raise SystemExit('wrong_reason: ' + str(error))
    else:
        raise SystemExit('mutation_not_rejected: ' + reason)
print('PASS: current references; planned files; 3 cause-specific negative controls')
PY
```

### 8.1 本次验收结果与并发边界

本次P3已修正并完成范围内验证，未commit。实际运行§5.1中的四模块unittest：53项通过；归档入口PASS（正向控制及三类否定）；索引结构单测4项通过；上方文档检查输出`PASS: current references; planned files; 3 cause-specific negative controls`。本计划与全面审查报告的HTML/Markdown定点生成比对通过；pending\_sync及git diff --check通过。开发库18表保留。没有把之前审查的69项或86条路由结果当成本次重跑结果。

**全仓检查的当次结果：**同步、登记、链接检查尚未全绿：同时进行的其他工作新增了`doc/design/request-id-b2-url-q1-2026-11-06.html`，当次检查时其同名Markdown尚未生成、索引尚未登记，链接检查报该Markdown缺失。本轮改动的两份源文档定点同步通过，没有覆盖其他工作的B2文档或业务源码。运行期间检测到其他工作修改5个业务源码文件；本次测试只反映执行时快照，不能认证之后的并发变更。后续合并/提交前须在并发工作收尾后重跑§5.1的全仓文档门禁，不将范围内P3修正等同于全工作区可提交。

**文档复验：**无需登录，打开本页#validation应看到当前入口、拟新增文件和历史门禁分区；打开#p3-correction可复制防漂移检查。静态/docs文件按当前磁盘读取，本次纯文档修正无需重启；服务保持原状态。

[Markdown版](request-id-implementation-plan-2026-11-05.md) · [技术方案rev.11](P0-A-lite-Request-ID协议设计-2026-10.html) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
