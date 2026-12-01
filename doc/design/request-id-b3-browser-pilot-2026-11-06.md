# Request ID B3 浏览器公共能力与新增任务试点

> HTML 版：[request-id-b3-browser-pilot-2026-11-06.html](request-id-b3-browser-pilot-2026-11-06.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID B3 浏览器公共能力与新增任务试点

2026-11-06设计启动 · 2026-11-09验收 · rev.2 · 承接已落库[B3计划](request-id-implementation-plan-2026-11-05.html)及主协议§7.2～7.4。用户本轮明确要求评估并实施B3，本稿在实现前固定范围与验收。当前进度只在[计划§7](request-id-implementation-plan-2026-11-05.html#tracking)登记。

rev.2：实现与验收结果见§7；保留初稿技术合同，补充真实返回路径与合成恢复事件的证据区分，以及长驻内存验证环境的连接回收防护。

## 1. 专业评估、问题与根因

先做公共组件再以一条真实新增链验证，合理且比一次铺开所有页面更易控制风险。B1/B2只证明后端接收与URL隔离，当前公共Ajax、标签fetch、结果导航尚不传T，故不能用“每个HTTP都有ID”替代一条链连续。现有preflight/CSRF/防重复提交/结果事件必须原顺序保留，不能在ajaxSetup.beforeSend每次生成，也不能用页面全局ID或Cookie覆盖独立动作。

1. 单个新增表单GET以B1有效g.request\_id作为种子，不再生成；已有T的GET采用。页面上的其他独立表单必须有自己的显式种子，不批量复制该T。
2. 服务器action与bootstrap、内存ctx及data-action覆盖值应同步；POST不新增\_cp\_trace隐藏业务字段，GET传输用唯一hidden。发送快照不可变，旧事件处理器不得读取新种子覆盖旧请求。
3. 新增页面字段失败是JSON+原DOM内联错误，没有服务器HTML重渲染；保留同表单T继续修正。成功实际返回/cron\_list，导航只在原代码已有分支追加T。
4. 无JS原生POST原来返回JSON，B3保留该行为，只认证GET→POST→JSON响应及返回url的连续；不新增自动跳转或“无JS全链结果页”承诺。
5. bfcache是否实际发生取决于浏览器及缓存策略；以pageshow.persisted处理恢复，覆盖真实往返路径并单独测试事件分支，不能以合成事件冒充真实缓存命中。

参考：[jQuery Ajax beforeSend/headers与完成事件处理器](https://api.jquery.com/jQuery.ajax/)、[Web Crypto UUID](https://developer.mozilla.org/en-US/docs/Web/API/Crypto/randomUUID)、[pageshow.persisted](https://developer.mozilla.org/en-US/docs/Web/API/Window/pageshow_event)。采用显式上下文、标准安全随机和生命周期控制，不新增业务状态机/表/列或追踪平台。

## 2. 技术方案与契约

| 对象 | 输入/产生位置 | 约束与异常 |
| --- | --- | --- |
| CpTrace.begin/adopt | begin仅明确新动作/恢复时用crypto.randomUUID或getRandomValues的UUID4；adopt有效36位UUID规范小写，不生成。 | 无安全随机则返回null、记录有界接入缺口；不退化Math.random，不自动重发业务。 |
| CpTrace.bind/capture | WeakMap逐form保存ctx；bind先验证并计算action/hidden/data-action候选，再一起更新；capture修复载体并固定ctx、返回幂等finish。 | 有发送中的请求不换ctx；并行联想共享T，结束单个子请求不释放整个表单；恢复轮换待当前请求释放后执行，旧快照不变。POST删诊断hidden，GET唯一hidden；同名可见控件则拒绝绑定。 |
| CpTrace.url/headers | 显式ctx，HTTP(S)同源、B3声明的/cron\_add、/api/tags/suggest、/cron\_list及/；仅顶层\_cp\_trace替换为单值。 | 外部、资源、签名/用户信息、控制字符/反斜线/未知目标不改；按scheme/host/有效端口比较。URL工具不代表redirect授权。此allowlist随未来批次显式扩展，不全局patch fetch/XHR。 |
| 服务端表单contextprocessor | 仅main.cron\_add GET提供{id, action}；id直接采用B1上下文，action由B2 trace\_url构造。 | 其他模板不提供种子；不读业务request\_id、不新增UUID；POST action query承载，不向body加诊断字段。 |
| common-redesign Ajax | 原preflight后capture已接入form；Header与action同T，结果导航使用发送时ctx；完成仅释放该发送持有。 | 未接入表单保持原路径，确认/结果事件仍先执行；失败不轮换；旧事件处理器不读取轮换后ID；不改变原Toast/导航/提交方式。 |
| task\_form与\_base | 仅not is\_edit绑定种子，标签联想捕获ctx；defer request-trace置于defer common之前，jQuery继续同步。 | 结果页bootstrap清理地址顶层\_cp\_trace，保留业务query/fragment；不以页面ID启动其他动作；独立认证页/编辑不接入。 |

## 3. 接口链路与范围

```
独立 GET /cron_add：B1生成T → 渲染action/bootstrap T
  → 零或多次 GET /api/tags/suggest：Header T，零生成
  → POST /cron_add：action query T + Ajax Header T，业务body不变
  → 字段错误：保留表单T；修正后仍T
  → 成功JSON url=/cron_list?_cp_trace=T
  → 原有浏览器导航 GET /cron_list：沿用T；bootstrap清理地址
  → 新增/筛选等下一独立动作不采用结果页ID（其余发送方在后续批次接入）
原生无JS：GET表单T → 原生POST action T → 原JSON结果及返回url T；不制造新GET。
```

本批修改app/request\_trace\_forms.py、app/\_\_init\_\_.py、main/views.py的cron\_add成功url、request-trace.js、common-redesign.js、\_base及task\_form；已新增针对性Python/JS测试与scripts/verify\_request\_id\_browser.py。没有数据库或业务JSON字段增删，只有新增成功url值携保留query；按发布规范标注⚠️ API Breaking Change。B4～B8、编辑表单、认证链、执行/出站不在本批。无控件、布局或文案变化；网络Before/After承接主协议§7.3，不改变既有页面外观/无JS业务响应方式。

## 4. 分批与源码确认

B3-a先实现服务器种子和JS上下文/URL/绑定，测试生成与采用；B3-b只接新增表单、联想及公共Ajax的显式ctx分支；B3-c隔离Operator真实新增链、文件日志/HTTP观察、角色反向及多表单/缓存/失败验证，最后文档/复盘。本轮已读app factory、B1/B2、cron\_add、add\_cron\_web/create\_cron及scheduler注册、模板/common完整嵌套、CSRF与防提交选择器；大文件作用域和SHA记录于证据before-structure.json。原生form.submit不触发submit监听，因此action种子在服务器渲染时即有效，不依赖新全局submit生成。

## 5. 验收与证据设计

Python内存factory验证GET种子/请求头/日志、Q1零污染、编辑未接入、原生POST及错误同T；JS运行实际模块验证begin/adopt、数据载体一致、data-action、多表单、发送快照与恢复轮换/无crypto降级。真实浏览器由CUA自动登录/填写/点击/截图，隔离服务只用内存DB、真实权限与业务create，scheduler注册替换为不执行的接缝，禁止真实外呼。文件日志使用真实ContextInjectFilter/JsonFormatter；采集仅方法/声明路径/导航和响应ID/生成次数/业务结果，不保存密码、Cookie、Token或签名原URL。

scripts/verify\_request\_id\_browser.py提供隔离服务及采集结果校验，显式--serve与--scenario/--output-dir；它不冒充可脱离浏览器自动点击的驱动。浏览器操作由CUA执行，验收脚本核对服务端边界与文件日志。测试fixture的多表单/恢复按钮只在测试进程内注册，生产没有调试路由。

```
.venv-py311/bin/python -m unittest tests.test_request_trace_forms -v
node tests/js/test_request_trace.cjs
.venv-py311/bin/python scripts/verify_request_id_browser.py --serve --output-dir /private/tmp/cronpilot-b3-browser
.venv-py311/bin/python scripts/verify_request_id_browser.py --scenario chain --output-dir /private/tmp/cronpilot-b3-browser
.venv-py311/bin/python scripts/smoke_routes.py --check
.venv-py311/bin/python -m unittest tests.test_ajax_form_guard -q
.venv-py311/bin/ruff check app/
```

以上保留实施前命令清单；实际执行及证据见§7，不以计划命令充当通过结果。主链必须证明根生成总数1、联想/POST/结果GET均0、HTTP与文件日志同T，且任务确实写入内存库。无JS/并行多表单/非法seed/失败重提分别标注证据边界。

## 6. 风险与回退

发送前ctx缺失或构造失败保留业务行为并记录缺口，不冒充连续；协议只作诊断，不保证幂等。脚本加载顺序、jQuery data缓存、原ajaxSetup CSRF和confirm事件最易回归，均作定向验证。测试fixture的scheduler接缝不证明生产scheduler/出站；真实bfcache未命中须如实记录事件级验证。回退先撤调用方/表单种子及成功url追加，再撤公共组件，保留B1/B2兼容与Q1；无数据库回滚。

## 7. 实施结果、验收与复盘

B3已实施并完成本批验收，尚未commit；当前状态统一见计划§7，以下记录本轮实际验收。

### 7.1 实际变更与接口兼容

新增request-trace.js和request\_trace\_forms.py；factory注册仅用于新增GET的contextprocessor。task\_form仅not is\_edit有种子/带T的action，联想fetch采用该form发送快照。common-redesign仅已绑定form增加Header/结果URL上下文；原CSRF、preflight、防重、结果事件/Toast顺序保留。\_base按defer先公共追踪后common，jQuery同步不变；结果页只清理诊断参数，不新建其他动作ctx。cron\_add成功JSON url携T，已在Release Notes标⚠️ API Breaking Change；业务JSON字段/信封、数据库、Scope及业务request\_id未改。

### 7.2 实际测试与自动化浏览器

- 74项Python测试通过：6项B3实际factory/HTTP/业务写入测试，加既有B1/B2、安全返回与Ajax表单守卫回归。7组实际生产JS模块不变量测试通过，覆盖安全随机主/后备/缺失、采用不生成、URL安全、POST/GET载体、data-action、多表单并发、幂等finish、延迟轮换及旧快照。
- 路由冒烟86/86；Ruff app/与新增测试/脚本通过；main/views路由完整性、UI契约/颜色门禁通过。测试后开发库18表保留；AST确认main原有函数作用域/路由未丢失。测试没有导入manage或写开发任务。
- CUA实际登录隔离Operator：从列表独立打开新增表单→标签联想→重复名称的服务端字段失败→原表单修正提交→真实结果列表出现b3-browser-chain；HTTP入口生成1次，四个下游请求（失败POST、联想GET、成功POST、结果GET）生成0次，全部ID一致，来源分别为header/navigation。列表旧载入ID与该表单根不同。
- 真实业务create\_cron写入内存库并记录cron.created；scheduler注册接缝不执行、DNS返回固定公网测试IP、外呼禁止，不将本结果用于证明B7调度/外部能力。实际文件日志采用生产ContextInjectFilter/JSON Formatter，request.completed五条及服务创建日志同T；验收器逐方法/endpoint/状态多重集对照，并明确唯一根属于GET /cron\_add，拒绝把先前列表根算作表单根。不是仅测HTTP头。
- 原生form.submit真实浏览器POST没有Header，采用action中的T；返回原JSON及同T结果url，不自动跳转。无JS属性层面另由实际模板/Flask客户端验证；没有声称关闭浏览器JS后走了整条自动结果页链。
- 实际浏览器返回新增页发生新的GET，取得新服务器根，随后联想采用新T，未复用已完成操作。此次不是bfcache命中；多表单、持有旧发送、延迟轮换与旧快照另以真实浏览器合成pageshow.persisted验证，页面明确标synthetic。
- Viewer真实登录列表200，新增入口403；前后截图留证。6项B3测试另覆盖CSRF拒绝/组越界、非法多载体重建、编辑及其他表单未接入；不改变角色导航/权限矩阵。

证据：[74项测试](../qa/evidence/request-id-b3-2026-11-06/unit-tests.txt) · [7组JS](../qa/evidence/request-id-b3-2026-11-06/js-tests.txt) · [86路由](../qa/evidence/request-id-b3-2026-11-06/route-smoke.txt) · [脱敏HTTP观察](../qa/evidence/request-id-b3-2026-11-06/browser/http.jsonl) · [实际文件日志](../qa/evidence/request-id-b3-2026-11-06/browser/request-events.jsonl) · [验收器结果](../qa/evidence/request-id-b3-2026-11-06/browser-validation.json) · [六种专属原因拒绝实验](../qa/evidence/request-id-b3-2026-11-06/negative-controls.json)。

截图：[字段错误保留](../assets/screenshots/ea03e6af1942c3d9ad4b9b1224261a007609be9e48c50b53e63a542499d081c0.png) · [新增结果](../assets/screenshots/90b3053169e986bfb23c8ffef3c835c375d9bd67aaa1a74394ca7c13e36809f0.png) · [原生JSON](../assets/screenshots/a0df02a6307882ed6b13b19f4547966089d0c34e162bee635fd6985e2d95c41b.png) · [合成恢复分支](../assets/screenshots/1121825b987ee99483e1f5cabdd9b768ddb3b29326b97c1036b6bae6a010c27d.png) · [Viewer允许](../assets/screenshots/bc4ebf76bf319db68c573176b264148220de23a2077bb171520671b63dfa2915.png) · [Viewer拒绝](../assets/screenshots/7a4d7aa83135fef5e27247a833f6bbb707400dc161cf8c8cee021d0bbe843f91.png)。

### 7.3 可执行复验与七项修复复盘

```
.venv-py311/bin/python -m unittest tests.test_request_trace_forms tests.test_request_tracking tests.test_request_tracking_integration tests.test_request_tracking_final_response tests.test_request_tracking_urls tests.test_request_tracking_urls_integration tests.test_safe_redirect tests.test_ajax_form_guard -v
node tests/js/test_request_trace.cjs
.venv-py311/bin/python scripts/verify_request_id_browser.py --scenario all --output-dir doc/qa/evidence/request-id-b3-2026-11-06/browser
.venv-py311/bin/python doc/qa/evidence/request-id-b3-2026-11-06/verify_negative_controls.py
```

本次专用内存测试服务已关闭，正式本地Web服务保持运行。若重新采集，--serve须传一个全新的空输出目录（非上面的已归档目录），默认端口50994；用专用b3-operator/隔离测试口令b3-isolated-browser登录，按§7.2实际操作，最后运行对应目录的--scenario all。测试页/\_\_b3\_\_/lifecycle和/\_\_b3\_\_/native只在该内存进程注册。验收器不驱动UI，浏览器通过CUA自动执行；保留的JSONL可离线复验。阴性控制可运行同证据目录verify\_negative\_controls.py复现。验收器使用真实正向证据，再对临时副本分别删除联想、污染生成次数、移除日志、伪造列表继承根、破坏发送载体、用重复日志替换缺失端点，六个实验均只接受对应ValueError原因，不能捕获任意异常就PASS。

1. **Bug定位：**B1/B2接收已就绪，但新增表单/联想/公共Ajax/实际结果导航没有统一发送ctx；长驻测试进程跨日后继承生产pool\_recycle=3000，SQLite内存连接回收导致测试表消失。
2. **根因：**以HTTP公共钩子代替动作拥有者的发送责任；未约束各载体同源ctx及发送快照；复用短时unittest配置启动长驻内存浏览器服务，未验证连接生命周期差异。
3. **测试漏洞：**旧后端单测不执行真实浏览器发送/导航，短时内存测试也未跨过回收周期。首版测试导入TestCase别名导致重复收集、直接改logger.level未清启用缓存导致日志断言失真，均已修为导入模块及setLevel。
4. **修复：**显式表单种子/WeakMap绑定、immutable快照、受控URL/Header、原分支导航及恢复轮换；原生action服务器直接带T。测试服务单独禁用pool\_recycle，保留生产配置，不使用文件数据库替代隔离。
5. **防护测试：**新增6项实际factory与服务写入测试、7组生产JS不变量、CUA真实主链/角色/原生/合成恢复、HTTP与日志验收器和六因果反例。隔离服务启动前还真实模拟3601秒后的数据库checkout，确认用户/表保留，结果见下方fixture-preflight.json。
6. **同类排查：**检查common各success/error/confirm/complete分支、标签timer/fetch和模板加载顺序、form.submit绕过submit事件、data-action的jQuery缓存、结果页独立动作、B1生成位置及B2过滤；编辑/认证/其他动作未激活。检查测试配置继承与数据库隔离，不修改生产连接池/调度。
7. **预防方案：**tests/test\_request\_trace\_forms.py固定真实种子/业务写入/Scope；tests/js/test\_request\_trace.cjs固定多载体/旧事件处理器/轮换；scripts/verify\_request\_id\_browser.py用真实边界与日志闭环、启动时未来checkout门禁防止长驻内存表回收。以上命令第三方可复验，新增调用方必须提供自己的链路证据，不能因公共脚本加载就宣称全覆盖。

[真实未来checkout防护结果](../qa/evidence/request-id-b3-2026-11-06/fixture-preflight.json)：memory\_only=true、pool\_recycle=-1、3601秒后用户保留，生产配置仍原值。该检查只mock时间与监听服务，不mock数据库连接/查询；跨日失效环境已弃用，正式HTTP/UI证据来自重新建立的干净环境。

[本轮交付汇总与源码SHA](../qa/evidence/request-id-b3-2026-11-06/delivery-summary.json)。

### 7.4 本地交付与未验证边界

正式本地127.0.0.1:5001已重启并保持Web-only运行，调度器禁用；登录页GET 200、现有admin浏览器POST登录后任务中心正常。账号使用现有admin及conf.ini的login\_pwd；该账号无新增任务权限，角色写入验证使用专用隔离Operator，不绕过角色规则在开发库新建测试任务。业务页面复验可打开http://127.0.0.1:5001/；完整B3写链应在上述隔离服务中重建，以免触发真实任务。

B4～B8未实施；没有生产代理/合作方、真实bfcache命中、全部表单/浏览器/执行链闭环或业务幂等保证。截图和日志是本次隔离真实流程证据，不把合成恢复分支当作真实缓存命中，不把调度接缝当作生产调度验收。

2026-11-09：429份HTML登记完整、3283条引用零断链，索引单测4项及pending\_sync通过，HTML/Markdown同步、Ruff、UI/颜色、路由完整性及git diff --check通过。复盘完整性检查退出0，保留53条既有历史Release引用警告，不扩展本批修复范围。正式本地报告已在浏览器打开，HTML/Markdown访问与源码SHA见交付汇总。

[Markdown版](request-id-b3-browser-pilot-2026-11-06.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
