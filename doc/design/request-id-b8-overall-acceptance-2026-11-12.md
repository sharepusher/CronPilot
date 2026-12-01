# Request ID B8 整体验收评估与收口设计

> HTML 版：[request-id-b8-overall-acceptance-2026-11-12.html](request-id-b8-overall-acceptance-2026-11-12.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID B8 整体验收评估与收口设计

2026-11-12设计 · 2026-11-17 后续安排 · rev.5 · B8a—B8d本地交付完成；整体部分验收，生产未就绪。承接[主计划](request-id-implementation-plan-2026-11-05.html#tracking)，不改写B0—B7冻结证据。无前端可见变更。

**确认记录：**用户已明确确认按本设计实施B8a—B8d、完成验证并分别声明整体与生产状态。本轮据此新增合同核销工具、守卫校准测试、受控缓存/协议回退及双进程轮转实验、接入指南；不改变产品配置或默认worker数。

## 版本记录

rev.5（2026-11-17）：N2按用户决定转入下次实际发布验收，当前不单独实施；N3评估/设计待确认。历史运行结果、冻结归档、未运行状态保持，不因延期标整体PASS。

rev.4（2026-11-16）：用户确认N1，接入已审Linux日志修复归档，区分历史负控/当前受控修复/生产部署。最新结论见[N1当前验收](#validation)；§1—§11原B8设计和运行数字均保留为对应历史。

rev.3（2026-11-13）：完成固定源合同/运行证据核销、1389项Python/6个JS文件/11个HTTP场景/14个CUA场景，缓存与协议回退通过。双进程共享轮转丢失已复现；完整制品回退及生产目标仍NOT\_RUN。总体PARTIAL\_ACCEPTANCE，详§9。

rev.2（2026-11-13）：按明确确认实施。当前源合同178候选/97显式HTTP方法组合（含资源/豁免），源码与审阅清单固定；新工具区分源合同与运行层，不承诺178次浏览器执行。受控共享轮转实验已复现丢失，完整制品回退及生产仍NOT\_RUN；最终结果以§9为准。

rev.1：逐层评估覆盖率分母、日志库存、缓存、OpenAPI、历史证据、回退及生产部署风险；完成72路由零连接盘点、47项既有专项、B7归档/指纹复核及B0归档守卫。本轮没有产品/测试/CI实现改动，不能标B8已验收。

## 前置交付契约矩阵

| 对象/传输 | 调用方与认证边界 | 唯一性责任及缺失/非法行为 | 关联、验收与交付 |
| --- | --- | --- | --- |
| Web GET/POST、Ajax/fetch/XHR、结果导航 | 既有页面及当前角色；原CSRF、RBAC和资源scope | 独立动作新T，明确延续采用T；无显式载体由B1生成HTTP片段，不用页面全局ID统领后续动作 | 以method＋caller＋分支核销；独立链接走B1即可，不为凑浏览器生成率增加JS。浏览器目标角色正反向与实际结果载入另列，不以静态命中/200代替 |
| 11项业务OpenAPI operation及进度回传 | 现有API调用方与合作端；既有Bearer/用户token权限和scope | X-Request-Id为可选诊断Header；缺失/非法按B1兼容改建片段。add\_log业务form中的E不替代T | 现有Header文档已存在，不重复新增参数。补充触发接收→异步元数据→认证回传样例及实际边界；不增加body字段、表或业务幂等语义 |
| 执行与出站 | 手动HTTP或调度器；既有URL安全、签名、超时和锁 | 手动采用HTTP T；调度激活在scope新根；B7两个显式发送点承接，不改E | 复核B7同源码证据，必要时按当前工具重跑；回环解析替身与真实安全链分开，生产目标不得用开发库URL冒充 |
| 应用日志/服务器access日志/采集器 | 进程handler、Gunicorn及部署维护方；日志权限保持 | 应用T/E按各自scope；服务器日志不能只取未校验的入站Header声称最终采用T；缺关联明确断链 | AST数量、上下文注入、级别落盘、轮转完整和采集可查分层。实际生产轮转与采集无证据则NOT\_RUN；INFO被关闭时不承诺完成摘要 |
| 缓存与回退 | 响应包装、原调用方和发布运维 | 跟踪响应保持原业务状态/主体，诊断ID不得被共享缓存复用；旧客户端缺T仍兼容。退发送、保接收不等于完整制品回退 | 缓存成对对照、Cookie/重复Header/流式语义；真实前版/候选包配对才能认证代码或部署回退，无配对制品保持NOT\_RUN |
| 总体结论及交付 | 本地评审、发布负责人和生产合作方 | 本地收口、可控部署、生产接入分别有结果；不相加不同层测试，不用历史PASS替代当前新跑 | HTML/同名MD、双索引、每条库存与源SHA、完整脱敏证据归档。浏览器登录和主页正常只证明本地可用，不等于业务链/生产已验收 |

## N1当前验收（2026-11-16）

**整体PARTIAL\_ACCEPTANCE；生产NOT\_RUN。**日志修复已有受控Linux证据，不能继续认定当前产品仍使用旧共享内部轮转。生产安装与真实定时/信号/采集仍待验证；合作方/网关仍未关闭；N2完整制品回退已[并入下次实际发布验收](request-id-n2-artifact-rollback-design-2026-11-16.html#decision)，暂不单独实施且未运行项不计PASS。N3方案见[独立设计](request-id-n3-reserved-parameters-design-2026-11-17.html)，待确认。当前逐层结果、CLI兼容、实际命令、复盘与唯一证据入口见[N1实施与验收§7](request-id-remaining-work-review-2026-11-16.html#validation)。本地合同和日志专项的通过不等于生产就绪；历史记录不能作为当前全量运行替代。

## 1. 问题、根因与专业结论

B8有必要，但定位应是可追溯的覆盖核销、受控部署/兼容验证和发布准备，不能成为新增一套状态表、重试平台或全站JS拦截的理由。B0是开工库存，B1—B7解决了分层接入；尚缺按当前源码核销的闭环、缓存对照和真实回退/部署证据。将它们简单汇总为“全部通过”会把不同层级、不同源码和不同环境的能力混为一谈。

**设计轮结论（rev.1）：**B0—B7已登记本地能力具有可复核证据，评估当时B7归档与源码/依赖完全匹配；但不能据此认证后续B8。实施新增工具/测试后，当前整仓与指纹以§9的B8最终运行结果为准。已知双worker共享轮转风险必须明确规避或单独整改并验证；生产合作与实际部署证据仍需补齐。

## 2. 深入评估：十项准确性与合理性发现

| 发现/级别 | 实际依据与判断 | B8收口要求 |
| --- | --- | --- |
| F1 高：路由数量不是完整操作覆盖率 | 当前与B0均72条rule，无endpoint/URL/method集合增删；但一条rule可有不同方法、角色、调用者和分支，自动HEAD/OPTIONS也不能当新业务接口 | 按当前method＋caller＋场景＋预期业务结果＋证据逐行核销，不能把72/72注册率写成72/72业务链通过 |
| F2 高：旧caller定位已经漂移 | B0浏览器语法候选176，按相同正则当前178；五处source/kind计数变化，旧source:line键不能稳定识别逻辑动作。CpTrace等包装调用也不是原正则的完整JS语义 | 保留旧库存，新增语义映射，列出新增/委托/合并/独立导航/本地元素。新增无法映射项阻断核销，禁止只改数字或原SHA |
| F3 高：B8根导航有独立核销责任 | B0有100个候选登记为B8 root navigation audit，并非都已在B3—B6完成浏览器实测；当前仍有112个anchor声明，包含本地/外部/截获提交等不同类型 | 独立同源导航未带延续参数时由B1建根合理，不必为每个a标签生成新前端T；核对分页/筛选不误带旧T、纯本地无HTTP、认证跳转按原ctx延续 |
| F4 中：日志调用统计必须区分口径 | 同B0所述窄口径98→99；加入模块getLogger别名后101；再加入两个调度器包装层的self.\_logger共26处，当前审阅口径127处/22文件。另一个Future.exception是读Future结果，不是日志，已排除 | 报告全部口径及逐行库存；新增请求完成\_LOGGER.info和导航\_LOGGER.debug不能遗漏。127不等于127处已运行、带T或落盘 |
| F5 高：双worker共写轮转文件未解决 | gun.py使用两个worker；logging\_config的info/error与gunicorn\_logger的access都用共享路径的TimedRotatingFileHandler。异常兜底并未增加进程间轮转协调 | 不改默认worker数来伪造修复。需要受控双worker/轮转证据及明确进程独占输出或单写入端方案；未解决前保留生产部署阻断，不承诺日志完整 |
| F6 中：应用关联不自动扩展到access日志 | CronPilotLogger.access记录method/path/status等，没有专用T/E字段；入站Header T的API可能不在path里出现。应用request.completed有T并不意味着每一层access都有T | 发布指南说明各跳可观测边界。若增加服务器T，必须取最终采用的响应/受信任状态并保持脱敏，作为显式设计变更单独验证，不能直接记录任意原始Header |
| F7 中：缓存变化是刻意的兼容影响 | B1对跟踪响应设置private/no-store并保留原Cache-Control的其他指令；静态/docs/OpenAPI/metrics等豁免。已有用例涵盖重复Header和Cookie，但不代表生产缓存层实际遵守 | 同一业务状态/主体做有无追踪成对比较，核对status/body/Location/Cookie/流式不变及缓存元数据预期；生产CDN/网关单独实证，不承诺未测性能数值 |
| F8 中：OpenAPI公共接收已做，缺的是接入说明 | \_document\_request\_tracking已给现有11个业务operation添加可选Header与响应Header；现有测试断言13个operation中11个业务项 | 不再增加第二个request\_id body参数。补充合作方同T的接收/异步保存/回传和缺失片段说明；原E/签名/认证协议不改 |
| F9 高：回退兼容不等于代码/部署回退 | 旧客户端不带T可继续被B1接收；这只能证明协议兼容，不能证明原安装包、迁移状态和版本切回可用。当前工作树还包含多个批次未提交改动 | 禁止git reset工作区或从HEAD打包后声称包含当前功能。受控副本只撤本特性发送接入且保留鉴权/SSRF修复；没有明确前版/候选配对制品时，完整二进制/部署回退保持NOT\_RUN |
| F10 高：历史证据、当前验证及生产结论需拆开 | B7最终1380项/24跳过和6个JS文件证据已验SHA并匹配当前源码/依赖；本轮新跑47项，不是再次整仓1380项。B0守卫PASS只认证归档规则 | 记录每一层当前运行/同源复用/未运行及替身；B8本地验收与生产就绪分别判定，生产未知清单不能标0遗漏 |

## 3. 设计轮只读核查与预验收（历史）

| 对象 | 本轮结果 | 证据及实际边界 |
| --- | --- | --- |
| 环境前置及当前路由 | PASS：72条；相对B0零增删；DB连接/调度启动均0 | preflight、current-routes.json；使用已读的历史零连接生成器，仅输出到本轮.artifacts，不运行会重写B0库存的collect\_inventory.py |
| 当前语法/日志盘点 | 178浏览器语法候选；127审阅日志调用/22文件 | current-static-inventory.json、current-log-alias-inventory.json、current-logging-reviewed.json；仅静态来源核查，不是完整caller核销或实测覆盖率 |
| 既有专项新跑 | PASS：47项，0失败/错误 | HTTP真实工厂、最终响应、URL及B7执行模块；内存数据库，禁止启动调度器和真实出站。不是本轮浏览器或网络验收 |
| B7同源历史复核 | 归档SHA、源码SHA、Python及依赖版本匹配；原门禁PASS | 1380运行，1356通过、24跳过，6个JS文件通过；原HTTP四场景及权限反向见B7。只作为同源历史证据，本轮整仓/浏览器/网络重跑均NOT\_RUN |
| B0归档守卫 | PASS：正控及missing\_caller/missing\_batch/wrong\_source\_hash | 只认证冻结归档；没有刷新旧SHA，没有把它用作当前业务正确性证据 |
| B8实际部署、完整回退、生产合作/网关 | NOT\_RUN；已知轮转风险未关闭 | 等待本稿确认后的受控执行及生产实际环境证据。此行不能被上面的单测PASS抵消 |

```
.venv-py311/bin/python scripts/test_preflight.py --output-dir .artifacts/request-id-b8-2026-11-12/preflight
.venv-py311/bin/python doc/qa/evidence/request-id-coverage-2026-11-05/generate_inventory.py
# 本轮stdout保存到current-routes.json，未写历史目录；72规则，无DB/调度启动
.venv-py311/bin/python -m unittest tests.test_request_tracking_integration tests.test_request_tracking_final_response tests.test_request_tracking_urls tests.test_request_tracking_execution -q
# Ran 47 tests; OK
.venv-py311/bin/python scripts/verify_request_id_evidence.py
# PASS archived B0 guards only; strict_source_tree_checked=false
```

实际读取gun.py、app/gunicorn\_logger.py、logging\_config、request\_tracking、request\_trace\_forms、B0生成/库存与路由映射、现有专项测试及B7归档。B0的176→178变化发生在cron-status.js、dashboard.html、registration\_review.html、tags.html五个source/kind组合；必须按函数/委托语义复核，不能把减少一处ajax或增加一处导航直接视为遗漏/新增业务操作。

## 4. 推荐方案、数据模型及接口调整

选择“补齐库存映射与可重复验收，再补接入/发布文档”，不扩建业务功能。数据库、模型、迁移、HTTP body、状态机、认证、scope、签名和重试策略均无计划调整；现有公共T校验和E归属继续有效。OpenAPI仅补充description/examples或接入指南，不增加必填参数；若实施时确需改API字段，必须列明确切diff并按规范标记兼容影响，不能静默扩展。

**拟新增交付工具：**scripts/verify\_request\_id\_acceptance.py及其判定器测试（rev.1时尚未创建），输入当前路由/调用者与对应证据，输出分层状态、源SHA及未映射项。它不得“看到CpTrace字符串”就判覆盖；核心合同核对method/caller/分支、动作所属T、预期业务结果、授权副作用和真实证据层级。必须有合法正控、删除caller/错误证据/过期源码/意外新增路由等针对性负控，关闭目标检查应能放过对应变体，无关500/403不能冒充正确拒绝。

**拟补接入材料：**独立指南说明触发Header取T，既有业务参数取E；队列/线程显式携T/E，POST /api/cron/add\_log继续Bearer＋form E/content＋Header T，回传不能重新生成T；缺失Header仍按既有兼容语义形成新片段。样例只用占位凭据，不将token放query，不将T当身份、签名或幂等键。页面/api\_doc若仅有正文新增也属于可见变更，需先补Before/After另行确认；本稿优先仓库指南与OpenAPI非页面布局说明。

**部署日志：**本稿不顺带默认新增日志平台、修改worker数或直接重写共享handler。生产多进程日志治理可选进程独占输出/集中单写入端，须与实际采集系统匹配。默认两worker共享轮转的既有风险作为明确发布阻断保留；如果期望本轮关闭该项，需追加确切handler/输出/迁移设计与用户确认后实施，不能将一个可选方案当成已经部署的事实。

## 5. 分批实施计划与验收

1. **B8a 当前覆盖核销：**保存B0不动，建立当前语义caller映射。为72 rule按真实method拆分、178候选分类并补包装委托点；每个已跟踪动作连接实现、期望和证据，独立根/延续/豁免/无HTTP分别明确。未映射或无证据的必需分支阻断本地整体PASS；不能用目录存在或B0分类字段代表已经执行。
2. **B8b 受控复验与兼容：**先test\_preflight、资源身份与清理登记，冻结当前源码；使用统一runner运行unit/js/http及与本次边界相关的browser矩阵，按实际契约选场景，不机械把可视基线候选当审批。手动/定时/进度真实链沿B7工具复验，回环解析替身与完整安全部署链分开。缓存采用同业务响应的对照及重复Header/Cookie/流式负向；不得请求现有开发任务的真实业务URL。
3. **B8c 受控部署/回退：**仅本次拥有的临时副本、内存或经连接前校验的专用资源。先验证无Header旧客户端与接收兼容，再明确可认证的制品/源片段，演练先撤发送、保留接收；鉴权/SSRF和其他并行修复不得被回退。双worker和日志轮转必须登记实际可支持的配置；不能用单worker实测替代双worker。缺前版制品时，只能交付协议兼容结果，完整安装/切版回退仍NOT\_RUN。
4. **B8d 文档与交付：**补OpenAPI/合作接入样例、Release Notes、计划与索引；按实际结果更新本地/受控部署/生产三种状态。产品Python/模板有改动才重启5001，先GET登录200再浏览器POST登录/主页及目标角色路径；纯文档保留服务并验证HTML/MD/证据URL。所有修复必须七项复盘，原始失败输出保留并脱敏归档，源SHA一致才允许交付。

下列为确认后拟执行的验收入口，**不是本轮已通过结果**；新工具/指南尚未创建。每条命令使用新的空目录：

```
.venv-py311/bin/python scripts/run_test_gates.py --gates unit js http browser --output-dir /private/tmp/cronpilot-b8-gates-NEW-EMPTY
.venv-py311/bin/python scripts/verify_request_id_execution_http.py --output-dir /private/tmp/cronpilot-b8-execution-NEW-EMPTY
.venv-py311/bin/python scripts/verify_request_id_acceptance.py --output-dir /private/tmp/cronpilot-b8-acceptance-NEW-EMPTY
.venv-py311/bin/ruff check app/
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
.venv-py311/bin/python scripts/check_postmortem_completeness.py --check
git diff --check
```

统一browser门禁只验证其自身登记矩阵，不自动认证全部Request ID caller；B8a发现的必需差额须由真实场景补证据。只运行现有通用browser并不能声称本特性全部浏览器链完成；现有凭据变更浏览器仅确认/取消的边界继续保留，实际凭据副作用用隔离工厂验证。

## 6. 风险、回滚与验收判定

主要风险为调用语义漂移、将模拟/历史输出当当前实测、共享日志轮转、错误回退并行修复、原始输出暴露凭据以及绕过URL安全做“全链路证明”。不为通过而新增宽泛术语/指纹豁免，不覆盖旧证据，不直接删除工作区改动。新验收工具先做守卫校准，确认失败保留输出与资源清理结果。

**本地整体PASS的必要条件：**所有当前必需method/caller分支已核销，源指纹一致，相关统一门禁与专用链路实际PASS，兼容/缓存/本地交付完成；任何未测项必须界定为范围外或阻断，而非混入通过分母。**生产PASS额外要求：**实际配置下日志输出/轮转、网关、合作异步传递、认证进度回传、真实安全链和部署回退均有对应证据。当前两种结论均不能提前填写PASS。

## 7. 生产验证待办与发布门槛

| 待验证对象 | 当前状态 | 关闭所需证据 |
| --- | --- | --- |
| 实际合作目标清单及接入版本 | NOT\_RUN；目标数量未知 | 逐目标登记维护方、环境、版本、T/E接收与异步持久/恢复；未知不能算0目标全部完成 |
| 生产网关/反向代理/TLS与缓存 | NOT\_RUN | 各跳脱敏Header及最终采用T，覆盖保留/删除/替换、请求超时、缓存不串ID；实际DNS pinning/TLS/SNI不由回环替身替代 |
| 多worker轮转与日志采集 | 已知风险未关闭；生产验证NOT\_RUN | 进程输出所有权/采集方案、受控强制轮转完整性及生产采集可查。现有\_safe handler不等于进程间协调 |
| 真实认证与scope下进度回传 | NOT\_RUN | 合作方使用实际授权凭据，T关联请求，E归属执行，未授权/跨组无写入；缺T只新片段，不重发业务 |
| 制品发布、CI与真实回退 | NOT\_RUN | 候选/前版来源、校验值、安装与切回、关键路径及日志证据；本轮不默认推送/生产部署/发布版本 |

## 8. 设计轮依据与只读预验收（历史）

代码与API假设均核对实际实现：gun.py及CronPilotLogger.access、setup\_logging/各handler、\_document\_request\_tracking、\_tracked\_headers、request\_trace\_forms、B0只读生成器与冻结库存、既有测试。[Python官方Logging Cookbook](https://docs.python.org/3.11/howto/logging-cookbook.html#logging-to-a-single-file-from-multiple-processes)明确区分线程日志安全与多进程共写文件；本稿据此将共享轮转列为未关闭部署风险，不从单进程单测推断多worker完整性。

本轮源码/依赖预检、72路由核查、47项既有专项和历史证据复核结果见§3；没有新增/修改产品、测试或CI实现，前后源码SHA一致。B8新整仓/浏览器、受控部署、回退及生产验证均NOT\_RUN，等待正式设计确认。不将文档存在作为B8整体完成。

**本轮文档验证：**check\_doc\_completeness、check\_doc\_links、html\_docs\_to\_markdown --check、check\_terminology --check及git diff --check均exit 0；447篇HTML登记正常、0失效引用，链接扫描3590处、0 broken。HTML/Markdown可由本地/docs访问；纯文档/只读核查保留既有5001服务，不为文档重启。

**预验收证据：**[本轮只读评估归档](../qa/evidence/request-id-b8-2026-11-12/review-evidence.tar.gz)及[SHA-256](../qa/evidence/request-id-b8-2026-11-12/review-evidence.sha256.txt)，含当前库存、路由、源码/依赖前后指纹、47项完整输出和B7同源复核。归档状态为AWAITING\_DESIGN\_CONFIRMATION，不是B8实施交付PASS。

**2026-11-13续核：**源码及依赖仍与前轮一致；47项既有专项再次PASS（1.082秒）。原归档及10个成员SHA均通过；只读确认开发库18张表及业务表可读，不宣称数据库字节未变。发现5001服务已停止，恢复既有本地服务且保持调度器关闭，GET登录/HTML/Markdown均200。没有产品、测试或CI实现改动，B8仍待设计确认。完整输出见[续核证据](../qa/evidence/request-id-b8-2026-11-12/continuation-2026-11-13.tar.gz)及[SHA-256](../qa/evidence/request-id-b8-2026-11-12/continuation-2026-11-13.sha256.txt)；原归档保留不变。

## 9. 2026-11-13已确认实施与最终结果（历史）

**总体：PARTIAL\_ACCEPTANCE（部分验收），生产未就绪。**B8a源合同核销、B8b受控复验、B8c协议回退/轮转实验、B8d接入与交付材料已完成；本地合同及已执行运行层证据通过。默认多进程共享轮转风险已复现而未整改，真实合作/网关与配对制品切回仍未验证，因此不把B8整体或生产发布标为PASS。

新增三个工具scripts/verify\_request\_id\_acceptance.py、verify\_request\_id\_controlled.py、serve\_request\_id\_acceptance\_browser.py，tests/test\_request\_id\_acceptance.py及固定审阅清单tests/fixtures/request\_id\_coverage\_contract.json。现有app源码没有本批变化，也未增加业务表、字段、参数、配置或自动重试。OpenAPI公共Header合同已由工厂专项核对，本批以[合作方接入与发布指南](../ops/request-id-partner-and-release-guide-2026-11-13.html)补充触发/异步/进度样例，不重复新增API字段。

| 层级/对象 | 实际结果 | 证据与边界 |
| --- | --- | --- |
| B8a当前源合同 | PASS\_LOCAL\_CONTRACTS：178候选、97显式HTTP方法组合、127日志调用精确核销 | 97含9个资源/豁免方法组合，88个应跟踪组合；不含自动HEAD/OPTIONS。清单有source/kind/表达式SHA、目标/方法/ctx归属/结束/授权/证据组/层级，并固定清单SHA，源码变更或未审阅metadata改写均拒绝。不是178次浏览器实测或72/72业务覆盖率。 |
| 统一Python/JS/HTTP | PASS：1389运行，1365通过、24跳过，0失败/错误；JS6文件；HTTP11场景 | gates-final/run-manifest.json及子结果；Python494.523秒。24跳过为旧live方法及依赖jq的发布shell，未计通过；相关11个live方法另在专用内存HTTP门禁实际通过。源码前后指纹一致。 |
| 新守卫/缓存/协议专项 | 9项PASS | 源/清单哈希、漏caller、路由漂移、错误运行矩阵/角色/状态、跳过冒充通过等负控。关闭目标检查会放过对应变体，无关失败不能代替目标拒绝；完整正控接受。成对12种GET/POST状态比较保留body/status/Location/Vary/重复Cookie，保持private/no-store；流式内容不变。旧发送方不携T仍成功，但生成新的诊断片段。 |
| 真实执行/代理/异步/认证进度 | PASS：两条GET/POST正向、两条代理断链负控、三条授权反向及非法T片段 | execution-final：真实pinned Session、回环HTTP代理和异步任务；同T/E/签名/业务字段保留。loopback URL解析边界有显式替身，原安全拒绝用例独立通过；不能认证生产DNS/TLS/SNI。 |
| CUA浏览器 | PASS：管理员12页面、Viewer两条403、两个独立查询不同T | 浏览器实际POST登录、URL/主区域class/heading和线上的HTTP状态/角色交叉核对；14场景，14张JPEG证据（Token页不截敏感内容，另有查询截图）。两个Viewer查询实际Header T不同且响应同T。原有scheduler/执行是声明的替身，出站禁止；没有凭据变更。 |
| 双进程轮转实验 | 风险REPRODUCED：共享输出丢A-before/B-before；独占输出正控无丢失 | controlled-final使用生产\_SafeRotatingFileHandler和两个真实OS进程，在本次临时目录强制轮转；保留实际文件内容。实验控制PASS表示发现风险，不表示默认部署安全；进程独占模式未在产品启用。 |
| 完整部署/制品回退 | NOT\_RUN | 没有将明确前版和当前候选配对进行安装切回；协议回退PASS不替代此项。未reset工作树、未回退其他安全修复、未自动提交/发布。 |
| 生产合作/网关/采集 | NOT\_RUN；共享轮转仍为发布阻断 | 逐目标接入、异步持久/恢复、认证scope、实际网关缓存/TLS、采集关联及回退演练须按§7补生产证据，未知目标数量不算0项全部通过。 |

浏览器使用CUA操作拥有的内存工厂；现有统一browser CLI会启动Playwright，受本会话浏览器操作约束不调用。统一unit/js/http和单列CUA矩阵分别验收，不伪造通用browser门禁PASS。截图和页面状态记录均由CUA获取，服务器只提供真实HTTP证据。

```
.venv-py311/bin/python scripts/run_test_gates.py --gates unit js http --output-dir .artifacts/request-id-b8-implementation-2026-11-13/gates-final
# PASS: 1389 run / 1365 passed / 24 skipped; JS 6; HTTP 11
.venv-py311/bin/python scripts/verify_request_id_execution_http.py --output-dir .artifacts/request-id-b8-implementation-2026-11-13/execution-final
# PASS; actual HTTP/proxy/async/auth; loopback resolver seam declared
.venv-py311/bin/python scripts/verify_request_id_controlled.py --output-dir .artifacts/request-id-b8-implementation-2026-11-13/controlled-final
# experiment PASS; risk REPRODUCED; deployment rollback NOT_RUN
.venv-py311/bin/python scripts/verify_request_id_acceptance.py --output-dir /private/tmp/cronpilot-b8-acceptance-NEW-EMPTY \
  --gates-dir .artifacts/request-id-b8-implementation-2026-11-13/gates-final \
  --execution-dir .artifacts/request-id-b8-implementation-2026-11-13/execution-final \
  --browser-evidence .artifacts/request-id-b8-implementation-2026-11-13/browser-result.json \
  --controlled-evidence .artifacts/request-id-b8-implementation-2026-11-13/controlled-final/result.json
# actual output acceptance-final: PASS_LOCAL_CONTRACTS; overall PARTIAL_ACCEPTANCE; production NOT_RUN
```

复验输出目录须新/空。清单绑定审阅源码SHA，验收工具不提供自动刷新审阅摘要的“修绿”选项；源码改动后必须重审清单、更新守卫/相关证据并重跑，不能直接沿用本结果。

## 10. 实施修正复盘（七项）

1. **定位：**新守卫测试的路由变体初稿未触发预期拒绝；初稿审阅清单还误写了cron-status两个发送点顺序，并把委托查询分页按普通导航描述。均发生在源码冻结/整仓前，原失败输出保留。
2. **根因：**对含实际/期望列表的整个tuple一次deepcopy会保留原有共享引用，变异实际路由时也改了期望；元数据生成初稿把旧候选source/kind序号当语义依据，不能保证委托后发送点次序与原来相同。
3. **测试漏洞：**只看正控或“复制过fixture”无法证明负控输入独立；只看href或旧ordinal无法识别preventDefault→doFetch。浏览器初稿还把页面scope想成body class，实际源模板在main上，写判定前已按源实现校正。
4. **修正：**实际、期望与合同逐项独立复制；读取当前cron-status及查询事件源码后校正GET/POST、查询委托/本地/历史元素；97明确为含豁免的显式HTTP方法集合。页面按实际main class/heading、角色、URL和HTTP状态判定。固定审阅清单SHA，不让任意metadata改写自我认证。
5. **防护：**TestCoverageOracle覆盖正控、六个库存/metadata负控、源/清单哈希与禁用目标检查校准；TestRuntimeEvidenceOracle覆盖过期源、缺JS场景、跳过冒充运行、授权副作用、错误页面状态/角色和缺协议回退。9项专项及整仓均通过，CUA正反向由线上的HTTP交叉核对。
6. **同类排查：**核对178候选所有种类、分页/筛选拦截、命令面板sidebar委托、动态原生表单、其余97路由方法、127日志接收者；排除Future.exception伪日志，保留调度器scope外/日志级别不落盘的真实边界。旧B0—B7证据未改写，未把源合同当逐候选浏览器执行。
7. **预防落地：**tests/test\_request\_id\_acceptance.py的独立变体构造、scripts/verify\_request\_id\_acceptance.py的固定清单摘要和源/方法/运行证据守卫均为新增可验证措施。第三方可运行python -m unittest tests.test\_request\_id\_acceptance -v复现目标拒绝及禁用守卫校准；共享轮转风险由verify\_request\_id\_controlled.py的真实双进程负控和独占输出正控持续暴露，不能把实验PASS当生产整改。

## 11. 交付文件、资源及本地复验

[B8实施与验收证据归档](../qa/evidence/request-id-b8-implementation-2026-11-13/evidence.tar.gz) · [归档SHA-256](../qa/evidence/request-id-b8-implementation-2026-11-13/evidence.sha256.txt)。归档含成员SHA清单、审阅合同/新增工具/测试的精确源字节、首轮守卫失败、最终统一门禁完整输出、执行/控制实验、CUA JPEG与浏览器/线上HTTP对应观察、源指纹与资源清理。浏览器服务以http.jsonl保存每个请求的脱敏元数据；TTY屏幕输出不冒称完整原始访问日志。原B0—B7及B8设计轮只读证据保持原样。

**最终检查：**Ruff、文档完整性/链接/Markdown同步、复盘完整性、OPT一致性、术语、pending同步、git diff --check均exit 0；图片资产及原件/像素/历史引用保全检查通过。源指纹仍匹配最终unit/JS/HTTP、执行和CUA证据，应用源码本批没有变化。合同JSON另由工具源码中的固定SHA绑定，不能利用通用源清单不含JSON来偷偷刷新审阅合同。

**本地：**5001原服务保持运行且调度器关闭；现有admin完成真实浏览器POST登录，任务中心heading及主体正常可见，未修改凭据、未执行开发业务任务。GET登录200；本文HTML/MD、接入指南HTML/MD及归档/SHA六个URL均200。使用现有本地admin凭据登录http://127.0.0.1:5001/rbac/login，再打开本文#validation应看到总体PARTIAL\_ACCEPTANCE和各层实际结果。

**清理与复验：**本次CUA专用端口52121已关闭，内存工厂finally完成清理；执行链自己的服务/线程及受控双进程均关闭，只保留5001供复验。开发库仅做只读检查，18张表及业务表可读，不宣称字节完全不变。执行§9各命令须选择新空输出目录；预期本地合同PASS\_LOCAL\_CONTRACTS、整体PARTIAL\_ACCEPTANCE、生产NOT\_RUN，不把报告明确保留的阻断自动“修绿”。

[文档索引](../index.html) · [Markdown](request-id-b8-overall-acceptance-2026-11-12.md)

## 2026-11-16日志专项续验边界

原B8共享内部轮转实验与归档是历史证据，保留不变。后续已按独立确认方案将三类文件改为外部logrotate＋标准WatchedFileHandler，恢复Docker并完成默认/preload双worker实际轮转、USR1、worker替换、目标负控及保留/权限检查，受控日志修复验收通过；详[rev.2.2日志验收](multiprocess-log-rotation-assessment-2026-11-13.html#implementation-validation)。本批不重新认证B8所有运行层、合作方/网关或完整制品回退；B8历史整体PARTIAL\_ACCEPTANCE和生产NOT\_RUN不得被本专项扩大为全局PASS。

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
