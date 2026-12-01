# Request ID 后续未完成项评估与最小收口方案

> HTML 版：[request-id-remaining-work-review-2026-11-16.html](request-id-remaining-work-review-2026-11-16.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID 后续未完成项评估与最小收口方案

2026-11-17 · rev.4 · N1已获明确确认并实施，验证收口见[§7](#validation)；N2已合并到下次实际发布验收，暂不单独实施；N3设计待确认，其余待办保持。承接[Request ID主计划](request-id-implementation-plan-2026-11-05.html#tracking)与[日志修复rev.2.2](multiprocess-log-rotation-assessment-2026-11-13.html#implementation-validation)。

**范围：**先评估当前Request ID/B8主线剩余工作。调度流程状态机作为独立待确认需求单列；不把全仓测试治理、依赖升级或所有路线图项目混入本批，也不重新讨论已明确暂缓的业务操作ID/幂等协议。N1不涉及前端可见变更；其他UI候选尚无本轮页面设计，不能据此开工。

2026-12-01本批实施依据已明确确认：[v4.3.0设计§3](v4.3.0-release-blocker-closure-design-2026-12-01.html#n3)。N3统一入口拒绝、无历史豁免、无执行期新分类；本页旧方案/旧状态保留历史，当前实施状态只归新设计§9。

## 版本记录

rev.4（2026-11-17）：按最新讨论给出当前遗留清单；N3明确为系统专用接口入参处理缺口，原rev.1方案需简化、尚未确认；区分缺陷、可选增强、发布验收、生产待验和独立需求。未修改业务实现、未重跑全量。

rev.3（2026-11-17）：按用户决定将低风险N2并入下次实际发布验收，原独立工具/演练暂缓；N3完成独立最小设计，未实施。历史验收与归档不改写。

rev.2：用户确认N1；实施归档消费者、守卫和状态同步；实际验收以§7为准。下列rev.1事实为评估时快照。

| 版本 | 日期 | 说明 |
| --- | --- | --- |
| rev.4 | 2026-11-17 | 当前遗留清单；N3接口入参职责及原方案待简化。 |
| rev.3 | 2026-11-17 | N2转下次发布，N3评估/设计待确认。 |
| rev.2 | 2026-11-16 | N1工具、专项证据与状态收口。 |
| rev.1 | 2026-11-16 | 核对最新日志证据、当前验收工具、合作指南、发布入口、业务发送点及权限按钮；区分本地代码缺口、受控验证缺口、生产待办与独立需求，给出最小下一批。 |

**当前安排：**[N2并入下次发布、暂不单独实施](request-id-n2-artifact-rollback-design-2026-11-16.html#decision)；[N3保留字段冲突最小方案待确认](request-id-n3-reserved-parameters-design-2026-11-17.html)。N2未执行项不计PASS；以下rev.1评估和§7实际运行结果均为对应历史。

## 当前遗留问题列表（2026-11-17）

本节是当前状态入口；后文带rev.1标识的评估及各次验收均为历史记录。范围覆盖本次Request ID、日志轮转和调度操作主线；全仓其他项目按下方独立线索列出，未重新执行全仓代码审计。

1. **N3：系统专用接口入参冲突——未修复，方案待简化。**POST /api/cron的req\_body为可选业务JSON；cronpilot\_trace\_id、cronpilot\_sign由CronPilot在执行时生成，不是调用方选填的执行编号/签名。当前POST发送只在缺键时注入，调用方传同名键会被保留；GET URL含同名query也会重复。POST /api/cron/add\_log则要求业务方必填收到的执行编号，不能另造编号。下一步是按这三个接口边界统一入口校验、系统注入职责和失败反馈，做专项验证。用户已要求入口校验失败即报错，不做新旧分流；原N3 rev.1的执行前分类/历史编辑豁免不作为已确认方案。没有生产故障证明；此前开发库只读检查未发现冲突，不代表生产无冲突。
2. **N4：下线入口权限展示不一致——未修复。**任务列表异常行与普通菜单的下线入口受cron:write包围，Operator可能看到自己没有cron:retire权限的操作。服务端仍拒绝，已知问题是展示不一致而非授权绕过。下一步只对齐下线入口显示条件，保留其他操作；需正式页面对比及目标角色正反向验收。
3. **N5：access.log缺少独立request\_id字段——可选增强，未实施。**应用日志已有请求关联，Gunicorn访问日志当前没有该独立字段。按排障需要再安排，不是业务失败或轮转修复未完成。若实施，应使用服务端最终采用的ID，不能直接信任原始入站Header。
4. **N2：当前发布制品与升级/回退验收——下次实际发布处理。**已按用户决定暂缓单独实施，不再建设独立演练工具。发布时核对实际候选制品与前版来源，复用现有安装/冒烟及必要回退验证；未执行保持NOT\_RUN。
5. **B8：当前实际发布候选的整体验收——尚未关闭。**N1专项与日志修复受控验证已完成；完整运行层历史尝试因运行中源码变化被拒绝，不能算当前候选全量PASS。下一次实际发布对相应候选统一验收；本轮不追着工作区变化反复全量测试。与N2合并到发布窗口安排，不额外立一个开发项目。
6. **N6：生产合作方与网关——待现场验证。**须列出真实目标和负责人，验证Request ID透传、执行编号回传、异步链、鉴权拒绝、DNS/TLS/SNI和网关/采集行为。当前受控替身通过不能替代实际合作方验收，目标数量未知也不能算已完成。
7. **N6：生产日志轮转落地——待现场验证。**代码及真实Linux双worker受控实验已通过；生产机上的logrotate安装、唯一轮转者、权限、真实定时触发、USR1、日志采集连续性及保留策略仍待验证。不是重新选日志技术，也不需要重做已通过的受控实验。
8. **N7：调度操作阶段追踪与人工恢复——独立需求，暂未实施。**按具体阶段展示进度、异常发现/提醒和人工处理仍需独立梳理确认；不等于当前没有启停流程或操作日志。不在接入request\_id中扩展业务操作身份、幂等协议或自动重试。

**另需评估、尚不能认定为已验证缺陷：**B5b记录下线弹窗未有跨请求busy锁；是否确有重复提交副作用，需核对当前交互与后端行为后才能确定修复。不能把Request ID当幂等锁，也不能从这条历史观察推断所有表单都无防重复提交。

**已完成，不再列为待修：**B0—B7已授权本地/可控范围、B8a—B8d本地交付、外部logrotate修复及Linux双worker受控验证、N1归档消费/状态收口。其生产或发布边界仍按上面相应条目保留；不将已完成专项扩大为全局验收通过。

### 本主线之外的已登记未收口项

[测试治理路线图当前状态](../交付状态与路线图.html#test-governance-b44)登记：B4.4生命周期专项本地通过，但版本门禁仍失败；安装与当前根Dockerfile、生产依赖矩阵及远端验证未签收，S1–S4整体仍未签收。它们属于另一条工作线，本次未复验，不与Request ID的B4编号混用。

路线图另有账户会话超时、结构化add\_log、启动清理悬空Run和远期UI/Scope规划；其中独立执行详情页等旧待办可能与后续已交付能力重叠，须先核销现状再排期，不能照抄旧表断言仍未实现。Tier 3c已明确搁置，不恢复为必做项。发布候选页的历史ready也不能证明本次新增代码已进入候选包。

### 本次清单核对与验证

只读核对主计划、B8、N1/N2/N3、合作指南、路线图，以及app/crons.py、app/api/views.py、app/api/schemas.py、app/templates/redesign/\_dashboard\_rows.html、app/gunicorn\_logger.py；未运行业务任务或全量测试。文档验收：check\_doc\_completeness.py --check通过（464 HTML）；check\_doc\_links.py --check通过（3714引用）；html\_docs\_to\_markdown.py --check通过；tests.test\_check\_doc\_completeness四项通过；git diff --check通过。开发库只读表清单正常（18表）。本轮未重新认证业务运行层。5001原进程未运行，已关闭调度器恢复本地预览；本文HTML/MD与登录页均HTTP200，浏览器已打开current-backlog并确认条目可见；文档无需登录。

## 交付契约矩阵

| 对象 / 调用方 / 鉴权 | 责任及关联 | 缺失/失败处理 | 验收 / 交付 |
| --- | --- | --- | --- |
| B8验收CLI与文档；开发/验收人员，无新增业务接口 | 按来源、源码和验证层级登记；历史负控、修复正控、生产部署分别认定，不能以同一个PASS概括 | 缺证据、源不匹配或目标负控不符须拒绝；生产未知维持NOT\_RUN，不自动补造 | 当前合同只读检查与后续N1正负控；HTML/MD、索引及URL成对交付 |
| HTTP/触发/异步/进度链；原用户、Token、scope与签名 | 保持现有追踪T和执行E边界；不能将诊断ID当认证、业务唯一性或自动重试依据 | 合作方缺T仍兼容，明确断链；异常不能触发自动业务重发 | 逐目标真实接收、异步持久/恢复、进度关联及授权反向证据；本轮不发送生产请求 |
| 日志与部署；服务账号/运维 | 三类文件外部logrotate统一归档；生产目录、调度、采集与信号由实际部署方核实 | 受控Linux通过不替代生产；读API缓存不作为Docker活性证明 | 引用日志专项，不重复建设平台；生产条目按实际结果登记 |
| 候选包/前版/发布人员 | 制品必须绑定实际源码与依赖；本地tag和ready字段不等于当前工作区已打包 | 配对制品/兼容证据缺失时保持未验证；不得reset开发树或回退其他安全修复 | 自有隔离资源安装/切回；提交、tag和发布均非本轮授权动作 |

## 1. rev.1结论与已完成基线（历史）

**建议下一步先做N1“验收总判定与当前状态收口”，再推进制品/合作接入；不再继续堆业务表或统一工作流。**原因是日志专项已完成，而当前总工具仍固定列旧轮转阻断，若不先纠正归因，会反复把已修复项当作待选型任务，也无法准确判断剩余生产门槛。

日志问题本地代码及真实Linux受控验证已通过，当前生产模块、gun.py与生产者验证脚本SHA仍匹配既有证据；其生产部署仍NOT\_RUN。Request ID现有caller/route/source合同本轮只读核对PASS；这不是重新执行全部B0—B8运行矩阵。本轮没有执行新业务测试、浏览器业务操作、制品切回或生产联调。

## 2. 评估时未完成项、优先级与专业判断（rev.1历史）

N1当前实施与核销见[§7](#validation)；以下N1旧工具描述保留为根因依据，不是当前实现结论。

| 事项 | 当前实际依据 | 合理性判断与最小下一步 |
| --- | --- | --- |
| **N1 优先：验收总判定与文档收口** 本地工具/状态缺口 | scripts/verify\_request\_id\_acceptance.py仍要求历史shared\_rotation\_risk=REPRODUCED，并固定输出shared\_multiworker\_rotation阻断；主计划B8仍写“共享轮转已复现”；合作指南仍要求重新选进程独占/集中单写入。与日志rev.2.2受控通过未形成统一登记。 | 不是说当前日志仍按旧机制丢失，而是总判定归因没有接入新证据。应保留历史负控，另认定当前受控修复和生产部署；不能直接删掉阻断或把全局overall改PASS。建议首批只改验收消费与文档，详§3。 |
| **N2 当前安排：并入下次发布，暂缓独立实施** 制品/验证缺口 | B8完整配对安装切回为NOT\_RUN。release/当前只有manifest与包白名单；release-manifest.json写ready，但没有认证本次未提交树的源码。build\_release\_asset.py从指定Git ref解析commit并读取blob；本地v4.2.0树没有新增app/request\_tracking.py与scripts/logrotate目录。 | 2026-11-17用户确认：本次接入风险低，制品安装/必要切回合并到下次实际发布验收；不单独建设工具或反复全量。未运行项保留NOT\_RUN，不是当前N1/普通开发前置。[当前决定](request-id-n2-artifact-rollback-design-2026-11-16.html#decision)；旧ready/tag仍不代表当前制品已验证。 |
| **N3 评估完成：保留字段冲突，设计待确认** 现有条件性业务风险 | app/crons.py的POST构造仅在缺失时补cronpilot\_trace\_id/cronpilot\_sign；配置中已有值会保留。执行行与签名准备仍使用本次生成E。指南已记录此边界，既有正常POST联调未证明冲突配置也正确。 | 当前已确认POST保留旧值与GET重复参数的构造缺口；[最小设计](request-id-n3-reserved-parameters-design-2026-11-17.html)采用保存拒绝＋执行前同源防护，保留无关编辑。尚未实施，不据此认定越权或生产故障。 |
| **N4 产品小缺陷：下线按钮权限展示** UI待独立设计 | \_dashboard\_rows.html异常行按钮及普通“更多”菜单的下线入口均只在cron:write条件中；Operator有write无retire。服务端/cron\_retire仍要求cron:retire，因此不是授权绕过。旧B5b只突出orphan，本轮静态核对发现普通菜单也需一起覆盖。 | 角色可见操作应与可执行权限一致。最小方案是分别限制下线入口，保留Operator的编辑/启停/重新调度；不改变角色定义或服务端鉴权。实施前必须正式Before/After与目标角色浏览器正反向验证，本报告不替代该UI设计。 |
| **N5 按排障需求安排：access日志关联T** 可观测性增强，非轮转修复前置 | app/gunicorn\_logger.py当前没有独立request\_id字段。应用完成摘要已含最终T；仅Header传入的T无法从access path恢复。读取ContextVar又可能处于请求清理之后。 | 如果需要跨应用/访问日志查询，可小步增加最终采用T的字段。来源应是已接受的响应Header等可信载体，不能照抄原始入站Header；静态/豁免/前置错误允许无T。已核对Gunicorn22的resp.headers为列表，不得按dict.get假设。无需新表、链路平台或改业务响应JSON。 |
| **N6 并行准备：生产合作方/网关/采集/日志部署** 现场验证待办 | B7可控回环与异步链通过，但真实合作目标、生产DNS/TLS/SNI、网关缓存/转发、采集和实际logrotate调度均无现场证明。指南只有登记模板，未知目标数不能解释为0项完成。 | 这是实际接入和运维工作，不必再写通用平台。逐关键目标登记维护方与环境，验证T/E、旧端兼容、授权拒绝与真实业务副作用；部署人安装既有logrotate规则并观察真实小时/跨日。不能让缺T自动改变业务成功或自动重发任务。 |
| **N7 独立暂缓：调度流程状态机/人工恢复** | scheduling-operation-state-machine-2026-11-04.html为待确认设计；范围说明明确从公共Request ID接入中分离。 | 它不是已完成追踪功能的漏实现，不是当前日志收口前置。继续保持“阶段清晰、异常提醒、人工恢复”的业务目标；若启动该需求，应重新核对当前实现与部署前提并另行确认，本轮不重启业务ID讨论或新增恢复表。 |

## 3. N1最小技术方案（问题/根因/方案/范围）

**问题：**历史缺陷复现、当前受控修复与生产部署未知，被旧固定阻断字段混成一项。**根因：**B8最初在“共享内部轮转仍未修”的时间点冻结，之后日志专项有独立证据，但总验收消费者和现行指南尚未接入。

1. 保留原controlled工具对旧标准库机制的负控，不把“发现历史丢失”作为当前产品仍不安全的判断，也不删除该测试。
2. 给当前验收引入明确的日志专项证据入口；区分历史负控、当前修复受控结果、生产部署结果。当前受控PASS且生产无证据时，应描述为“修复已验证、生产部署未验证”，整体生产状态仍NOT\_RUN/PARTIAL。
3. 不只读取acceptance.json里的PASS或布尔值：核对正控/负控/策略实际文件、精确拒绝原因、清理、归档成员SHA；比较相关生产代码、请求上下文、gun.py、生产者工具、规则及固定依赖的来源。现有日志归档含裁剪源码和成员SHA，可作审阅输入。
4. 保留B8原有当前运行层源指纹门禁。日志的特性级证据不得把旧浏览器/执行/缓存包伪装成当前全量B8；若要标当前整体本地PASS，需按现行合同重跑相应运行层，而不是仅修改摘要。
5. 同步主计划、B8当前状态入口、合作指南及索引，指向唯一当前状态；历史记录加日期与范围，冻结归档保持原字节。CLI新增或调整的字段/阻断含义须明确兼容说明，不能让旧调用无新证据自动变绿。

**范围：**scripts/verify\_request\_id\_acceptance.py、对应守卫测试和上述登记文档。无应用业务代码、数据库迁移、请求参数或HTTP返回结构变化；无前端可见改动。N2—N7不是随N1自动批准的实现范围。

## 4. rev.1分批、依赖与验收计划（实施进展见§7）

1. **N1a 审阅确认：**先确认当前最小状态模型、证据来源和兼容语义；本稿仅建议，未实施。
2. **N1b 工具与负控：**覆盖合法新证据、缺文件、源过期、仅改PASS字样、错误目标拒绝原因、历史负控正常但当前正控缺失等；精确原因拒绝，不放宽源检查。
3. **N1c 当前状态核销：**同范围重跑消费者与必要运行层。受控日志PASS不得清除生产部署/合作方/完整回退待办；旧CLI/旧证据要明确是历史或待补，而非认证当前源码。
4. **N1d 文档交付：**更新现行入口并保全历史，HTML/MD和索引同步，保留可访问本地环境与七项修复复盘。生产状态必须由现场证据改变，不能由文档改字改变。

N2制品来源与N6现场目标盘点可并行准备；实际发布前需核对N3等真实业务风险。N4与N5可独立小批，不阻塞纯工具收口；N7保持独立。不要把这些候选人为串成必须一次完成的大项目。

## 5. 评估边界与风险

本轮只查了仓库release目录、所查.artifacts及本地Git对象，没有检索整台机器或远端发布资产；因此“未定位配对制品”不是“远端绝不存在”。ready字段和tag只能证明其自身存在。完整制品回退需核对认证/安全及Schema兼容，不得为了演练而降级安全修复、删除数据库字段或重置开发树；必要时先评审可接受的回退边界，不擅自删掉既定验收项。

UI可见性、保留键冲突及access字段是源码层发现，本轮没有执行它们的新运行场景，后续必须各自验证。没有触达生产合作方、读取/公开凭据、调用现有开发任务URL或发送外部消息；不据本报告认定生产已就绪。

## 6. rev.1评估轮实际校验与交付（历史）

已读本文引用的源码与文档，包括Gunicorn22安装源码的Response.headers结构、B1接受响应Header的WSGI边界及发布工具的Git ref读取方式；未凭印象给出Python API调用。只读执行load\_contract/validate\_contract/inventory/routes，当前caller/route/source合同PASS；日志默认/preload结果及生产者SHA与当前代码匹配、清理PASS。没有重新执行整仓测试或生产验收。

本轮源码前后SHA一致，原始事实记录与已读源文件归档见[评估证据](../qa/evidence/request-id-remaining-assessment-2026-11-16/evidence.tar.gz)及[SHA-256](../qa/evidence/request-id-remaining-assessment-2026-11-16/evidence.sha256.txt)。本轮实际check\_doc\_completeness.py --check、check\_doc\_links.py --check、html\_docs\_to\_markdown.py --check、check\_terminology.py --check与git diff --check均通过。HTML/MD、证据归档及SHA文件在交付时核对HTTP200与落盘字节；没有以文档门禁认证业务运行。

## 7. N1实施、兼容语义与验收（2026-11-16）

**授权：**用户明确确认按上述最小方案实施N1。实施范围为验收消费者、守卫测试和现行文档；应用、模板、接口参数/响应、数据库、worker数和部署配置本批均未修改。N2—N7仍是独立待办。

### 7.1 工具变更与兼容

- `--logrotate-archive PATH`为可选新增参数，消费已经Review的Linux归档。归档SHA固定在工具中，无自动刷新或CLI绕过；只读成员，不解压执行。验证成员集合/逐成员SHA、相关当前源码与规则/请求上下文/固定依赖、默认及preload双worker/替换、两类精确负控、策略与清理。仅修改摘要PASS不能过关。新实验归档需重新审阅后更新固定摘要，不能直接替换文件。
- `--logrotate-only`必须显式提供上述归档，且不能混入完整运行证据；它执行当前源合同与日志专项核销，输出`PASS_LOGROTATE_CONTRACTS`、`runtime=NOT_RECERTIFIED`。这提供工具收口的最小复验入口，不冒充B8全量运行。
- 完整模式仍要求unit/JS/HTTP、执行、CUA及controlled证据，继续逐一绑定当前全源指纹。`PASS_LOCAL_CONTRACTS`只在这些证据均通过时输出；日志专项不能豁免`gate_source_stale`等拒绝。
- 旧调用省略新参数仍可验原运行层，但新增`logrotate.status=NOT_RUN`及`current_logrotate_evidence_missing`，不会自动关闭日志缺证据。旧固定阻断`shared_multiworker_rotation`不再作为当前判断；生产现场缺证据单列`production_logrotate_deployment`。工具JSON新增runtime/logrotate字段，production\_blockers的含义已调整；消费CLI结果的脚本应按新枚举适配。产品HTTP API无变更。
- 两种成功模式的`overall=PARTIAL_ACCEPTANCE`、`production=NOT_RUN`保持。exit 0只表示指定本地模式通过；缺证据、过期或错误输入仍非零。没有接受生产证据的参数，因此不能通过填写布尔值变成生产PASS。

### 7.2 来源、实际运行与整体结论

日志来源为[受控Linux冻结归档](../qa/evidence/logrotate-linux-validation-2026-11-16/evidence.tar.gz)及其[SHA](../qa/evidence/logrotate-linux-validation-2026-11-16/evidence.sha256.txt)；本批重新执行的是消费者与当前守卫，不宣称重新启动Linux/Gunicorn轮转实验。原归档227个成员完整验证，相关当前源码匹配；日志修复受控PASS与生产安装NOT\_RUN分别登记。

归档初始快照早于验证runner的校准修正，不能要求整个初/终清单相同；本批按已读归档事实核对产品字节初/终不变、最终runner与每个正控源指纹一致，并比较当前特性源码。首次“全清单必须相同”的过严假设被合法归档拒绝后已校正，未改写原归档。无自动更新或豁免当前源码检查。

**N1工具与日志专项验收通过；B8整体验收仍未关闭。**本次专项CLI实际exit 0：status=PASS\_LOGROTATE\_CONTRACTS、runtime=NOT\_RECERTIFIED、overall=PARTIAL\_ACCEPTANCE、production=NOT\_RUN。它只认证当前caller合同与日志归档消费；不能解释为当前完整B8运行层PASS。

| 实际验证 | 结果 | 范围与限制 |
| --- | --- | --- |
| 当前源合同与日志消费者 | PASS；178候选、97方法组合、127日志调用；归档227成员核对通过 | 不是178次浏览器操作；日志原Linux实验按同特性源码归档复核，本批没有重新执行Linux实验 |
| N1与日志专项unittest | 25项PASS，零跳过；Ruff PASS | TestLogrotateEvidenceOracle新增六个测试方法，多个精确负控子场景；真实CLI另运行五个目标拒绝，均非零且原因准确 |
| 旧B8运行包作为当前证据 | 预期拒绝：gate\_source\_stale | 日志归档已通过仍不放行旧整包；保留原结果JSON与拒绝输出 |
| 执行/代理/异步/认证链 | PASS；4链路、3授权反向；自有线程/服务清理PASS | 回环解析替身和内存工厂；非真实合作方DNS/TLS/SNI，源指纹单独留存 |
| 历史不安全轮转、缓存、旧发送方兼容 | PASS；历史丢失仍REPRODUCED | 仅说明历史负控有效；不表示当前WatchedFileHandler仍有同一缺陷，不是完整制品回退 |
| CUA浏览器 | 14场景PASS；12管理员页面与2条Viewer拒绝，13截图 | 角色/URL/main/heading与服务端HTTP状态交叉核对；API Token页面不截图；不是逐caller浏览器覆盖 |
| 完整统一unit/JS/HTTP复跑的子项 | 1483项Python运行：1459通过、24跳过；JS 6与HTTP 11场景通过 | 这些是实际子项输出，不能写成当前全源门禁已通过 |
| 完整统一门禁汇总 | ERROR：source\_changed\_during\_run，exit 1 | 其他批次变动acceptance\_resources/其测试及生命周期测试；首轮还包含缺模块错误，均原样保留。独立JS/HTTP重跑子项也通过，但AGENTS和容器生命周期工具变动再次触发全源守卫。没有调整源清单、伪写manifest或无止境追跑并行工作树 |
| 完整模式消费者使用上述汇总 | 预期拒绝：unified\_gate\_not\_pass；status=ERROR、overall=NOT\_ACCEPTED | 是该次完整模式调用未获认证，不能被专项PARTIAL\_ACCEPTANCE掩盖。完整当前源码运行层仍NOT\_RECERTIFIED |

**当前安排（2026-11-17）：**N1专项已经完成；完整发布回归按既有要求对下一次实际候选统一执行，不为当前文档或小批次反复重跑。N2制品回退亦并入该次实际发布，不单独建设工具。上表source\_changed\_during\_run仍为真实历史结果，未修改manifest或放宽门禁；生产待验证保持。

### 7.3 可执行复验

```
.venv-py311/bin/python -m unittest tests.test_request_id_acceptance tests.test_logrotate_handlers tests.test_logrotate_linux_oracle -v
.venv-py311/bin/python scripts/verify_request_id_acceptance.py \
 --logrotate-only \
 --logrotate-archive doc/qa/evidence/logrotate-linux-validation-2026-11-16/evidence.tar.gz \
 --output-dir /private/tmp/cronpilot-n1-logrotate-NEW-EMPTY
# 期望：PASS_LOGROTATE_CONTRACTS；runtime NOT_RECERTIFIED；overall PARTIAL_ACCEPTANCE；production NOT_RUN
```

所有输出目录须新/空。完整模式复验命令如下，本次实际原始结果也在本节证据归档；旧B8运行包预期以gate\_source\_stale拒绝，不得复制旧source字段或修改run-manifest来伪造本轮通过。

```
.venv-py311/bin/python scripts/verify_request_id_acceptance.py \
 --gates-dir .artifacts/request-id-n1-20261116/gates-allowed \
 --execution-dir .artifacts/request-id-n1-20261116/execution-current \
 --browser-evidence .artifacts/request-id-n1-20261116/browser-current-result.json \
 --controlled-evidence .artifacts/request-id-n1-20261116/controlled-current/result.json \
 --logrotate-archive doc/qa/evidence/logrotate-linux-validation-2026-11-16/evidence.tar.gz \
 --output-dir /private/tmp/cronpilot-n1-full-NEW-EMPTY
# 本次汇总ERROR，故预期非零 unified_gate_not_pass；不得作为成功命令。
# 待源码冻结后重跑各输入层并替换以上目录；只有同源全部通过才输出PASS_LOCAL_CONTRACTS。
```

### 7.4 仍待生产/发布验证

1. **production\_logrotate\_deployment：**实际主机服务UID/GID、目录和挂载权限；独立配置/专用state/互斥是否安装且无另一轮转者；小时与跨日真实调度；systemd MainPID/USR1；采集不断档、权限异常告警、保留与旧timestamp归档迁移。受控root正控、www-data权限实验和模拟due-state不代替生产cron/systemd/文件系统。
2. **actual\_partner\_and\_gateway\_evidence：**先列实际目标和维护方，再逐目标验证T/E接收、异步持久/恢复、下游透传、认证进度、越权零写、DNS/TLS/SNI、网关缓存与采集查询。未知目标数不能计0个已完成，回环替身不代替真实合作端。
3. **paired\_binary\_deployment\_rollback（下次实际发布处理，暂不单独实施）：**明确包含当前受审源码的候选与前版制品，核对安全/Schema兼容后，在自有隔离资源安装、切换、回退。旧sender兼容PASS不等于完整制品回退；本批没有自动commit/tag/发布或回退其他安全修复。

### 7.5 修复复盘（七项）

1. **Bug定位：**verify\_request\_id\_acceptance.py的main固定输出旧共享轮转阻断；主计划B8、接入指南及索引也保留了修复前选型描述。
2. **根因：**原验收只消费不安全标准库实验，没有当前修复证据入口；专项修复交付后未要求总消费者和现行状态同步，行为上把历史实验发现与当前部署结论共用一个字段。
3. **测试漏洞：**原TestRuntimeEvidenceOracle只校准旧运行证据，没有“历史负控成功、修复正控通过、生产仍未知”的状态组合，也未覆盖新归档缺失/被改写/源码过期。
4. **修复：**新增受审归档消费者和独立状态组合；保留历史负控与现行全源门禁，增加明确专项模式；同步主计划、B8当前入口、指南、索引与发布说明，不改变应用实现。
5. **防护测试：**TestLogrotateEvidenceOracle覆盖合法归档、缺归档/摘要冒充、成员变更/缺件、正控缺失、日志缺失、错误worker/依赖/策略/清理、错误负控原因、旧调用不自动关闭，以及关闭目标源码守卫后只接纳目标变体、仍拒绝无关故障。现有运行层过期源拒绝仍保留。
6. **同类排查：**核对主计划§7、B8当前与历史段、接入指南、两份索引及RELEASE\_NOTES；旧归档字节不改。N2制品与N3—N7未顺带实现。首轮整仓受并行源码变更/缺模块影响拒绝，原始失败保留，重跑结果独立登记。
7. **预防方案：**新增可复现的归档与三层状态守卫落在tests/test\_request\_id\_acceptance.py的TestLogrotateEvidenceOracle；运行本节unittest命令即可验证。消费者固定归档SHA并逐项核对源字节，防止以摘要改字关闭风险；完整模式继续拒绝任一运行层过期源，专项模式名称明确不能作为完整验收。

### 7.6 证据与本地交付

[N1证据归档](../qa/evidence/request-id-n1-closeout-2026-11-16/evidence.tar.gz) · [归档SHA-256](../qa/evidence/request-id-n1-closeout-2026-11-16/evidence.sha256.txt)。含当前工具/测试、具体结果、负控拒绝、运行层原始日志、CUA页面观察与截图、源码来源及清理登记；不修改B0—B8及日志专项冻结归档。API Token页面只记录身份和HTTP证据，不归档Token截图。

交付检查：文档完整性、全仓链接、HTML/Markdown同步、复盘完整性、OPT一致性、术语及git diff --check通过。开发库只读确认18张表可读，app/产品字节与本轮起点一致；两个专用浏览器端口已关闭，原5001服务保留。原始结果见归档中的cleanup.json、delivery.json及各门禁日志。

本地5001原服务保留；本批产品字节无改动，不为纯工具/文档改动重启应用。本文与同名Markdown均通过/docs访问，无需登录即可读文档。复验：打开本节检查overall/production及三项待办；运行7.3专项命令检查精确输出。登录方式沿用现有本地账号，不在文档公开密码。

[Markdown 版](request-id-remaining-work-review-2026-11-16.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
