# N3 触发请求保留字段冲突：评估与最小修复设计

> HTML 版：[request-id-n3-reserved-parameters-design-2026-11-17.html](request-id-n3-reserved-parameters-design-2026-11-17.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# N3 触发请求保留字段冲突：评估与最小修复设计

2026-11-17 · rev.1 · 评估与设计完成，待用户Review确认；本轮未修改业务实现。[Before/After页面对比](#page-compare) · [N2已并入下次实际发布验收](request-id-n2-artifact-rollback-design-2026-11-16.html#decision)。

**当前Review结论（2026-11-17）：**本rev.1未确认、未实施。用户明确要求按接口入参的必填/可选/系统生成职责处理，入口校验失败直接报错，不采用新旧数据分流；下文执行前新增失败分类及历史编辑豁免方案需要删减，不能据此实施。最新待办见[当前清单](request-id-remaining-work-review-2026-11-16.html#current-backlog)。

2026-12-01本批实施依据已明确确认：[v4.3.0设计§3](v4.3.0-release-blocker-closure-design-2026-12-01.html#n3)。N3统一入口拒绝、无历史豁免、无执行期新分类；本页旧方案/旧状态保留历史，当前实施状态只归新设计§9。

## 版本记录

| 版本 | 日期 | 变更 |
| --- | --- | --- |
| rev.1 | 2026-11-17 | 核对POST构造、URL重复参数、签名/进度接收与全部配置写入路径；提出两个精确保留键、保存拒绝＋执行前防护的小范围修复。保留编辑意图与正常业务参数，不新增状态机/表/自动重试。 |

## 前置交付契约矩阵

| 对象/调用方/认证 | 字段与责任 | 缺失/冲突处理 | 响应、日志及验收 |
| --- | --- | --- | --- |
| Web /cron\_add、/cron\_edit 的POST；原用户、cron:write、scope、CSRF和签名编辑基线 | 沿用req\_url、req\_method、req\_body。系统持有cronpilot\_trace\_id=执行E和cronpilot\_sign；X-Request-Id=诊断T为另一条独立合同 | 新增配置或有效修改请求单元时，拒绝URL query中的两个保留键、POST JSON顶层同名键；字段未实际修改的历史配置不阻塞无关编辑 | 复用原errcode/errmsg/field和编辑outcome；不新增HTTP参数/JSON层级；浏览器验证字段内提示与修正后保存 |
| POST /api/cron、GET/POST /api/cron/add兼容入口；原Token/用户权限与任务scope | 两个入口共同经过upsert\_cron\_by\_task\_name；继续原task\_name upsert、请求位置与业务字段 | 与Web同规则；同值保留键、空值/null仍冲突；no-op仍保持零写语义。不是从外部payload接收“跳过校验”开关 | 沿用原失败响应结构/状态码，不自动改成400或新成功模型。输入允许值收紧需在实施Release Notes标注兼容影响 |
| 定时/一次性/手动最终执行，共用cron\_do；原任务、锁、URL安全及签名 | 从数据库读取的当前配置也须检查；通过后才签名、pinning并注入本次E/sign，业务字段不重写 | 历史/直接写库冲突在网络前阻止，不发DNS/HTTP、不跟随重定向；原任务配置和状态不自动变更，人工修正后再验证 | 复用error、pre\_request、not\_started、response\_received=false；新增精确fail\_reason标签并检查所有消费点；健康/告警走既有失败链 |
| 合作端验签和/api/cron/add\_log；既有认证、签名/任务scope | 正常触发E与本次执行记录一致；进度继续按E定位，T仅Header关联 | 不改变验签算法、API key或add\_log字段/授权，不把冲突当已证明越权，也不新增业务幂等身份 | 正常GET/POST签名、业务参数、T/E及进度链保持；不重复B8全量、N2制品回退或合作方全矩阵 |

## 1. 必要性与优先级

**这是值得修正的输入契约缺口，属于条件性正确性问题；目前没有证据表明存在大面积故障或已利用的越权漏洞。**与N2的独立回退工程相比，这里用小范围校验就能防止错误配置真正进入业务触发。建议作为普通小修复实施，先确认本稿，不建设治理平台。

本轮只读盘点本地开发SQLite的46条任务：活动URL query冲突0、活动POST body冲突0，未解析body0；没有输出URL、body或签名值。这个结果说明所查开发数据没有此类配置，不能推断生产也为0。生产发生率未调查；发布前由有权限的维护者只读检查，发现后人工修正即可，不要求新建扫描服务或批量迁移工具。

## 2. 已核对的问题与实际影响

| 场景 | 当前实现事实 | 可能影响与边界 |
| --- | --- | --- |
| POST JSON顶层预填E/sign | crons.py只有在key不存在时才补本次值。源码AST构造探针确认：预填的旧E/旧sign实际被保留；正常业务order字段也保留 | 发给合作端的E可能不同于本次JobLog E；可能验签失败，或进度回传落到历史执行/找不到执行。是否误关联还受原认证、scope及对应记录存在性约束 |
| GET URL query预填保留键 | requests准备URL时保留原query，又追加系统参数。纯构造探针确认两个保留键各出现两次；不同接收方取首值/末值可能不同 | 同一触发可能使用不同E/sign解释，不能认为“最后追加就一定覆盖”。无需为此禁止所有重复普通业务query键 |
| POST URL query预填保留键 | POST仍发送原URL，系统E/sign另在JSON；签名构造从query生成字典并替换E，原query中旧sign也可能进入签名输入 | 配置不再有唯一解释；不能靠只修POST body漏掉此入口。签名算法本身保持，本方案禁止这两种冲突输入 |
| 进度回传 | cron\_add\_log按收到的E查询JobLog，然后检查用户/Token权限及任务scope | 现有认证并未因冲突消失；不应将此问题直接描述为任意任务越权。N3修的是发送端参数与执行身份一致性 |

OWASP指出重复参数在不同组件中可能采用不同解释，存在参数污染风险。[OWASP WSTG：HTTP Parameter Pollution](https://owasp.org/www-project-web-security-testing-guide/stable/4-Web_Application_Security_Testing/07-Input_Validation_Testing/04-Testing_for_HTTP_Parameter_Pollution)。本项目据此只约束两个系统拥有的精确键；没有证据支持扩大为全量输入清洗或更换协议。

本轮诊断只运行从当前文件AST提取的POST构造语句、签名参数和requests准备URL函数，没有启动应用、发HTTP、验签真实合作端或写数据库。它证明构造缺口，不是一次完整业务链重放。

## 3. 根因

页面/Schema写“系统注入”，但保存校验只验证JSON合法且为object，没有明确系统保留键。执行端POST采用set-if-missing，URL端采用追加参数，签名端又按query字典取值；这三处在冲突输入下语义不一致。正常GET/POST用例没有覆盖预填保留值，所以现有测试不能阻止此类误配置。

## 4. 推荐最小方案

### 4.1 一个共享检查，只管两个精确键

- 在现有cron\_validator.py内增加可复用的小检查，不另建校验框架。保留集合仅为`cronpilot_trace_id`、`cronpilot_sign`；任何值都不能让用户预填它们，包括空、null或声称与系统相同的值。
- URL query对GET/POST都检查：按现有urlsplit/parse\_qsl的标准单次解码检查键名，识别百分号编码和重复保留键；fragment不发送，不作为query。不得靠原始字符串contains、递归解码或改写整个URL。
- JSON只检查POST实际生效body的顶层键，使用JSON解析后的键名（含转义还原）；不递归禁掉嵌套业务对象。GET保存的未使用body不因同名键单独拒绝，切到POST时检查。
- 普通query重复键、顺序、空值与既有签名约定不改。普通`request_id`/`trace_id`或大小写不同的业务键不按前缀误拦。保存时JSON非法/非object继续按既有校验拒绝；历史非法JSON/非object的执行行为不在本次重新定义，也不能拿其异常冒充保留字段拒绝。

### 4.2 保存边界：只检查当前有效请求意图

新增Web/API任务必须检查。修改任务则比较服务端当前值与最终候选的`req_url/req_method/req_body`单元，只在该单元有效改变时检查；新候选修正后仍冲突就拒绝。历史冲突任务只改关键词、超时、组/标签或调度等无关字段时不强制先清洗body；不进行全量覆盖或静默删除。

落点是现有validate\_cron\_form，在通用格式校验后调用共享检查。可新增一个仅Python内部使用的`request_changed`参数，默认True；编辑调用方必须从已授权的当前值/合并候选计算，绝不从客户端取值。normalize\_cron\_form仍只做原格式规范化，避免在比较意图之前把历史配置挡住。具体入口：

| 入口/服务 | 接入点及保留行为 |
| --- | --- |
| Web add\_cron\_web → validate\_cron\_form | 默认检查；失败返回req\_url或req\_body字段错误，零任务写入/注册 |
| API两个入口 → upsert\_cron\_by\_task\_name | 新增默认检查；更新对当前模型与normalized请求单元比较后传内部标记。现有no-op短路和Scope检查保留 |
| 签名Web save\_task\_edit | 在当前锁与CAS/三方合并流程中，以最终candidate及effective中的request单元决定；在任何模型/关系写入和commit前失败，保留原编辑基线及输入 |
| 兼容内部edit\_cron\_web路径 | 按当前cif与normalized请求单元比较接入，不能因为主页面已用签名服务而遗漏此调用路径 |

启停/重新调度/立即执行不再复制一份表单校验；它们最终执行时受共同运行防护约束。编辑保留历史输入不等于允许其发出歧义请求；执行防护始终检查当前实际生效配置。

### 4.3 执行边界：历史冲突不发请求，沿原失败链闭环

cron\_do加载任务及判断存在性后、进入URL安全解析/签名/DNS pinning/Session构造前调用同一检查。冲突用明确分支结束本次发送流程，不靠抛进catch-all来丢失配置错误原因；仍走既有finally与终态写入。拟复用现有字段：

```
status = error                         # 既有状态
fail_reason = reserved_parameter_conflict  # 唯一拟新增原因标签
failure_stage = pre_request             # 既有阶段
transport_state = not_started           # 既有状态
response_received = false
http_status = null
content = 请求配置含系统保留字段，请编辑修正（只列字段名和位置，不含值）
```

复用\_save\_job\_log、已有http.error事件、健康更新和通知链，不新建事件表或告警服务。不得伪造http.start、远端状态码或“已经连接”证据；签名函数、DNS解析和HTTP方法调用次数均应为0。直接分支使用相同执行E，不另建业务操作ID。

通过检查后的正常GET/POST继续走现有构造、签名、pinning、超时、重定向及T/E逻辑。此时POST的set-if-missing不再面对保留键输入，无需顺带改成无条件覆盖或重写请求构造器。原周期触发策略不变，不自动暂停任务、不新增重试或自动修复；管理员修正配置后选择手动验证，再沿原周期运行。

### 4.4 历史配置与发布

不执行DB迁移，不更新历史req\_url/req\_body。发布前按当前授权范围只读盘点；有冲突就展示/报告任务及键名，原值只在原有受权编辑页面查看，人工删除保留键或将真实业务字段改名。发布后仍残留的冲突会产生明确“请求前置”错误与既有告警，任何业务HTTP都不发出。该行为变化必须在发布说明明确，不能静默宣称兼容无影响。

## 5. 数据模型、接口、日志与消费点

**模型：**无新表、列、索引或自动清洗；JobLog已有字段足够。**接口：**无新增入参/返回字段；保存允许值收紧，fail\_reason增加可见枚举值。实施时在Release Notes明确标注`⚠️ API Breaking Change`，说明此前可保存的冲突配置会被拒绝、历史执行会被阻止；旧add\_log认证和签名算法不变。

只增加一个原因标签，保持status=error。因此必须按枚举扩展检查清单全局核对定义/守卫、过滤、健康、告警、UI与测试。预期run\_inspector\_presenter的原因映射增加“保留字段冲突”；现有error过滤/健康/告警集合可复用，但必须以用例证明没有漏记。http.error事件沿既有字段白名单记录原因/阶段，不扩展任意payload。应用日志/DB内容/通知只输出键名、位置、任务标识和T/E，不记录JSON原文、完整query或sign值。

**拟改文件：**cron\_validator.py、cron\_service.py、cron\_edit\_concurrency.py、crons.py、run\_inspector\_presenter.py；task\_form.html两处hint及api/schemas.py说明；对应专项测试、发布说明及本设计验收记录。无需修改common-redesign.js、DB迁移、URL安全模块或B8/N1门禁。对300+行文件，实施前按仓库要求确认AST/作用域。

## 6. Before/After 页面说明（设计示意，尚未实施）

对照实际task\_form.html的请求区域及common-redesign.js现有field错误回显；保留字段、提交方式、js-ajax-form和防重复守卫。示意使用虚构值，不是本轮现网截图。

### BEFORE · 新增/编辑请求区域

请求 JSON Body{"order":7,"cronpilot\_trace\_id":"old-execution"}

仅 POST 时生效；须为 JSON 对象；系统会注入 cronpilot\_trace\_id / cronpilot\_sign

保存

未专门识别保留键冲突，配置可进入后续保存流程。

### AFTER · 同一区域

请求 JSON Body{"order":7,"cronpilot\_trace\_id":"old-execution"}

请求 JSON Body 不可配置系统保留字段：cronpilot\_trace\_id

保存

正常提示：仅 POST 时生效；须为 JSON 对象；cronpilot\_trace\_id / cronpilot\_sign 由系统生成，禁止在顶层配置。

输入原样保留；通过已有field=req\_body回显错误。删除冲突键后再次保存。

URL hint同步说明这两个键不能在query中预填；query冲突定位field=req\_url。只列键名不显示配置值；不新增弹窗或表单JS。

### BEFORE · 执行详情（风险示意）

状态：远端200且未命中失败规则时可能显示成功

阶段：远端响应

合作端收到旧E时，执行/进度关联仍可能不一致。

### AFTER · 历史冲突执行详情

状态：执行异常（既有error样式）

失败原因：保留字段冲突

失败阶段：请求前置

传输状态：尚未开始；未获得HTTP响应

提示：请求配置含系统保留字段，请编辑修正。

## 7. 分批与最小验收

1. **N3a 规则与保存：**用户确认后实现共享检查与所有新增/修改入口；针对内存SQLite验证Web、两个API入口及兼容服务路径。新冲突拒绝且零DB/JobStore/成功审计副作用；无关历史编辑、no-op、并发字段保护及基线保留需通过。
2. **N3b 执行防护：**扩展既有transport fixture，构造历史query/body冲突；断言无签名/DNS/HTTP调用，只有同E终态error、准确字段/事件、健康更新和告警；无保留键GET/POST及嵌套业务数据全部保持。
3. **N3c 页面/说明：**按本节AFTER更新hint和原因映射。浏览器仅验证“新增冲突→字段错误→修正保存”、编辑无关字段不被误挡、一个历史失败详情、Viewer无权保存，不重复14页矩阵。应用改动后按规则重启与POST登录自证。
4. **N3d 交付：**记录专项命令、结果与七项修复复盘，HTML/MD、索引、发布说明同步；保留可验证本地环境。N2留到下次发布，不拉入本轮全量回归。

| 必须覆盖 | 精确断言 |
| --- | --- |
| 两个键分别出现、同时出现、重复query、编码键、空/null值 | 始终按位置拒绝，普通参数不受影响；不能仅靠“返回非零”证明目标原因 |
| nested业务同名、普通重复query、fragment、GET未生效body、正常GET/POST | 不误拦、不重写；正常E/sign与现有计算一致，X-Request-Id继续承接 |
| 历史冲突只改关键词/超时/组标签/调度、完全no-op；实际请求单元修改 | 前者保留原配置及既有CAS/零写语义；后者仍冲突就零写拒绝，修正后可保存；不扩大scope或改变认证副作用 |
| 运行防护负控 | 合法正控能发送；关闭目标保留键检查时能观测旧缺陷，开启后准确阻止；无关的JSON格式、鉴权或传输异常不能冒充该拒绝成功 |
| 新fail\_reason消费点 | error筛选可见、健康失败计数按原策略、通知调用、执行详情标签与日志脱敏均准确；不新加状态或业务表 |

拟新增tests/test\_trigger\_reserved\_params.py，并按实际边界补充现有tests/test\_cron\_execution\_transport.py、test\_cron\_edit\_concurrency.py、test\_run\_inspector\_presenter.py及必要API入口测试。上述新模块当前未创建；确认后只跑相关专项、必须的渲染/静态门禁及定向浏览器。不会为了此校验修复重跑N1/B8全量或新建长驻验收平台。

## 8. 风险、替代方案与停止条件

- **方案取舍：**只改文档无法阻止真实歧义；仅校验保存漏掉历史/直接写库；发送时覆盖/删除会静默改用户配置语义。推荐“保存拒绝＋同源运行检查”，额外逻辑有限，错误在发生业务副作用前可见。
- 生产残留冲突会从原“可能错误发送”变为不发送并告警，需发布前盘点与通知维护者；不得把开发库0冲突写成生产0风险。当前没有证据要求紧急停机或批量清洗。
- 业务方确有同名业务字段时，人工协商改业务键名或放入嵌套业务对象；不新增任意放行开关、第二套字段命名空间或全局协议版本。
- 不变更现有MD5签名算法、请求超时、SSRF、DNS pinning、重定向、认证、scope或操作幂等；这些若另有问题应独立评估。回退代码会恢复旧歧义，因此先保留人工修正的配置，不恢复有冲突数据来验证兼容。
- 专项和少量页面路径通过即可结束；真实合作端若有特殊参数解析约定，由其维护者定向确认，不拉入全合作方、全平台或全量发布演练。

## 9. 本轮实际证据及交付边界

本轮只读源码/本地开发库，运行源码构造探针与聚合盘点。详[评估证据](../qa/evidence/request-id-n3-assessment-2026-11-17/evidence.tar.gz)及[SHA](../qa/evidence/request-id-n3-assessment-2026-11-17/evidence.sha256.txt)。没有实现保存/执行检查，没有真实HTTP触发或通知，没有改任务配置；N3实施与业务验收均NOT\_RUN。N2已按用户明确决定改为并入下次实际发布，独立工具和演练暂不实施，原归档不改写。

2026-11-17实际文档校验通过：check\_doc\_completeness.py --check、check\_doc\_links.py --check、html\_docs\_to\_markdown.py --check、check\_terminology.py --check、check\_opt\_consistency.py --check、git diff --check；tests.test\_check\_doc\_completeness四项通过。只读开发库18张表可读，原5001服务保留；仅文档/评估，不代表拟定修复通过业务验收。

本地5001原服务保持，无需登录即可读本文。打开本页应见“待确认、未实施”，§6是内嵌Before/After、§7是定向验收；不能把本轮文档/构造探针通过当作修复已上线。

[Markdown 版](request-id-n3-reserved-parameters-design-2026-11-17.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
