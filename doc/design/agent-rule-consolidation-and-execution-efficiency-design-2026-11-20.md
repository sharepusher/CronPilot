# Agent规则收敛与执行效率治理设计 rev.1.1（2026-11-20）

> HTML 版：[agent-rule-consolidation-and-execution-efficiency-design-2026-11-20.html](agent-rule-consolidation-and-execution-efficiency-design-2026-11-20.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Agent规则收敛与执行效率治理设计

rev.1.1 · 2026-11-20 · 状态：按rev.1完成G1–G4，范围内验证通过；未commit

**确认门禁：**用户已明确确认按rev.1的G1–G4分批实施，保留全部义务且不削弱强制验收；不混入既有无关差量，先不commit。rev.1正文保留为批准方案，当前实施状态及复盘见§12–§14。

## 版本记录

| 版本 | 日期 | 状态与变更 |
| --- | --- | --- |
| rev.1.1 | 2026-11-20 | 按用户明确确认实施rev.1的G1–G4；新增迁移映射、执行状态、情景核对与七要素复盘。原方案范围不变；范围内验证通过，不提交。 |
| rev.1 | 2026-11-20 | 首次设计，待用户 Review/明确确认；本轮仅新增设计、证据及双索引。以下所有“拟议”规则尚未生效。 |

## 交付契约矩阵

| 对象/传输 | 调用方与认证边界 | 唯一性责任 | 缺失/非法行为 | 响应/日志关联 | 浏览器验收与交付物 |
| --- | --- | --- | --- | --- | --- |
| 设计 HTML / 生成 Markdown / docs GET | 用户与 Reviewer；沿用现有无登录 /docs/ | 本文唯一设计版本；不复制为平行规范 | 缺设计/确认不得修改生效规则；URL失败据实记录 | 版本、来源指纹、检查日志和 validation.json | 浏览器打开 HTML，核对待确认与主要章节；HTML/MD完整URL、双索引 |
| 后续规则与执行状态（拟议） | 实现 Agent；遵守平台指令与用户授权 | 一条义务一个权威归属；任务状态按需求标识独立 | 没有确认记录则停在设计；状态文件不自行授予权限 | 规则ID→源位置→实现去向→验收依据 | 情景演练验证恢复、等待、证据复用；不宣称实际运行了产品浏览器 |
| 验证/长任务证据（拟议） | 验证 Agent；仅本轮拥有资源 | 一个运行ID一个进程/任务句柄；保存命令与来源 | 必需NOT\_RUN/ERROR继续阻断；结果未知不重复启动 | 源码/环境/数据/命令/场景与原始日志关联 | 同一真实浏览器流程可映射多个义务；静态/HTTP不代签浏览器 |

## 1. 问题与结论边界

用户反馈近期开发出现执行偏差、重复思考、低效轮询和重复验证。本轮检查的是当前磁盘 AGENTS.md、全部 .cursor/rules/\*.mdc 及直接关联 Hook、测试规范和少量实现，未审计历史聊天调用轨迹，不能据此认定模型能力下降、模型切换或计算具体节省比例。

可证实的是：相同义务多处完整复述且发生漂移；通则、例外与历史阶段混排；缺少明确的决策重开条件、任务等待责任和验证复用判据。它们会增加执行时反复解释的负担，是待治理机制，不是对所有历史低效的因果证明。

当前工作区有大量既有改动。来源以工作区字节为准，见[source-baseline.json](../qa/evidence/agent-rule-consolidation-and-execution-efficiency-design-2026-11-20/source-baseline.json)；带行号原文见[rule-inputs.log](../qa/evidence/agent-rule-consolidation-and-execution-efficiency-design-2026-11-20/rule-inputs.log)。本轮不回退、不提交、不重排他人改动。

## 2. 重复规则归属清单

“重复”是义务重叠，不表示可以删除义务。下表的拟议归属是规则层唯一展开处；业务详设与测试权威规范继续提供事实与契约。AGENTS 只保留关键边界、触发条件和定位链接。原始逐条入口目录见附录，实施须给每一旧条目填写具体新位置，禁止用主题汇总代替无损迁移。

| 主题 | 当前重复位置（章节定位） | 拟议唯一展开处与处理 |
| --- | --- | --- |
| 设计确认/七要素/分批 | AGENTS 协作闭环、优化/功能/UI；project 设计先行、UI设计、交付闭环；documentation 优化与文档顺序；release 发布清单；rbac 范围 | project；其它仅引用触发条件，不再各写一套流程 |
| 页面对比/父Demo/Demo入库 | AGENTS 前三条；project 前端页面对比；documentation 双格式；format HTML可见结构 | project负责对比契约；documentation只负责文件/索引；format只负责模板差量 |
| 复盘七要素/质量/AskQuestion/持久化 | AGENTS 多条复盘与末尾AskQuestion；project 多节；backend 六要素；testing；Hook | project负责七要素与触发；documentation负责载体；Hook引用同一契约 |
| restart/登录/可验证环境 | AGENTS 本地预览、交付环境、隔离；project 闭环、优化验收、本地进程、交付环境；documentation/release | project统一按变更类型判定；其它引用 |
| 浏览器/角色/完整表单路径 | AGENTS 浏览器自动化、大变更、表单影响；project 对应章节；backend 验证自主性 | project保留触发矩阵；testing保留分层/证据；backend不另写闭环 |
| 测试隔离/资源/清理/结果状态 | AGENTS 隔离、末尾资源及四项防护；project 测试；testing 多条 | 测试质量与验收规范为权威；testing简短执行摘要；入口在tests/README |
| 命令与门禁清单 | AGENTS 快速命令；project 测试/优化验收；testing；release；tests/README | tests/README维护现行操作入口；专项规则保留触发→门禁定位，不复制结果/数量 |
| 侧边栏/Scope回归 | AGENTS角色矩阵；project 侧边栏与Scope；rbac验收 | rbac保留业务触发，project仅链接；角色权威仍源详设/实际policy |
| 颜色/CSS归属/tooltip | AGENTS 三类约束；project颜色；format 多节 | format展开；AGENTS定位；数值留源规格，禁止搬入新汇总 |
| 表单防重复提交/AJAX/弹窗 | AGENTS 多处；project 表单交互及防重复提交；backend AJAX/hidden/keydown | format承接前端执行约束和核对入口；后端JSON契约留backend；现有门禁保留 |
| 大文件/连续替换/跨层重命名 | AGENTS；project 大文件及相关自检 | project统一变更纪律；作用域运行时验证与每次替换读回不能用缓存省略 |
| DB字段迁移/序列化/双后端 | AGENTS；backend 对应章节 | backend展开；独立字段语义、序列化和双后端保证各自保留 |
| API scope/角色/认证/错误脱敏 | AGENTS；backend 对应章节；rbac历史范围 | backend负责API，rbac负责角色/Scope业务；不更改权限或响应 |
| 配置可达/Import/cron同源/持久化旧文案 | AGENTS；backend 对应章节 | backend展开，AGENTS按触发链接；保留所有否定与历史兼容要求 |
| 版本/发布英文/Release资产 | AGENTS；project；documentation；release | release负责发布阶段；documentation负责格式；不在通用规则复制发布状态 |
| 编号/路线/Mockup权威/上游边界 | AGENTS；project；rbac历史范围 | project仅定位权威页与仓库边界；历史进度离开生效指令 |
| 截图保全/受审pin/诊断封装 | AGENTS末尾；testing；documentation；tests/README | testing负责验证边界，documentation负责文档资产，README负责操作；不更改冻结原件/pin |

## 3. 冲突、漂移与拟议裁决

| ID | 类型 | 当前证据 | 确认后拟议处理 |
| --- | --- | --- | --- |
| C01 | 硬冲突 | project:36–64要求正式设计；project:273允许“等价结构化回复”；documentation:80后的类型表仍泛写doc/\*.html | 统一正式doc/design HTML+MD；聊天不能替代设计。设计变更后按确认范围决定是否重新确认。 |
| C02 | 硬冲突 | AGENTS:17和project七要素；backend:65–67写“六要素”；documentation:38设计列表缺风险 | 统一七要素引用，不在专项复制数目；风险不能遗漏。 |
| C03 | 适用边界冲突 | AGENTS:60、project交付清单、documentation:42无条件restart；AGENTS:91、project隔离、测试权威§7允许纯文档保留服务 | 产品Python/模板或启动加载行为变化时restart+POST登录；纯文档/工具且产品字节未改保留服务，只做对应文档/工具验证。 |
| C04 | 硬冲突 | AGENTS:161–165要求页面内CpModal；AGENTS:209要求全局；redesign-confirm.js:107已有window.CpModal | 统一使用已加载全局工厂；CpConfirm正文body，CpModal的bodyHtml需安全构造；本批只改规则，不清理页面代码。 |
| C05 | 实现引用漂移 | AGENTS:40独立页必须common.js；AGENTS:42明确Redesign用common-redesign.js；project防重复提交仍基于common.js | 按实际模板继承/资源链核对等效守卫；Redesign引用common-redesign，旧模板按原路径；不要求为满足文字重复加载旧脚本。 |
| C06 | 通则与窄例外 | backend scheduler事务顺序要求失败回写旧状态；同文件末尾及AGENTS:228为D2禁止无条件恢复 | 把已确认D2适用条件紧邻通则，明确提交前/后与启停边界；不扩到下线、创建或其它动作。 |
| C07 | 历史进度漂移 | AGENTS:34下一Tier与project:483旧路线不同；rbac:13/43/78保留首期S6禁区而backend已有API scope义务 | 生效规则只指权威路线/已确认业务设计；历史首期白名单标历史，不把本次整理当作API演进授权。 |
| C08 | Hook与规范冲突 | project复盘文档化允许对应设计/RFC或postmortem；L1固定postmortem且总要求RELEASE；L2对代码改动总要求RELEASE | Hook分类创建/修复；按project允许载体；Release按用户可感知变更判定；修复七要素同批保留。Hook修改需单列授权与校准。 |
| C09 | 流程不可执行 | project:274复盘未完不得验证，但复盘要求防护测试结果；documentation省略复盘阶段 | 修复前建复盘骨架与防护计划→验证→同批补真实结果→交付；失败留证，不能编造PASS或提前标完成。 |
| C10 | 同文件新旧归属 | format:42允许CSS放block css；format:60后的Redesign决策树限制内联量 | Redesign明确优先适用专属CSS归属；旧模板范围另列，禁止借整理改样式。 |
| C11 | 证据强度边界 | project优化验收允许“浏览器或等价会话”；AGENTS:159/backend要求实际浏览器；AGENTS:213/backend CDP作绝对局限声明 | UI/JS必须实际浏览器；HTTP不替代。键盘局限按实际工具/输入方法与已覆盖场景说明，删除无依据的绝对技术断言前另读工具官方资料；本轮不判定所有CDP能力。 |
| C12 | 范围与已有工作冲突 | project提交门禁写工作区干净；当前已有大量无关未提交改动；format要求最小diff | 提交只在用户要求后按本任务路径/差量审查；不得为工作区干净删除或提交他人改动。不能证明归属的混合文件先核对。 |
| C13 | 检查目标表达过强 | format:58将scrollWidth>clientWidth固定为true；新增/删列并不必然产生横向溢出 | 保留指定视口与操作列可达断言；有溢出才验证可滚动，无溢出验证无需滚动可达；不为满足检查制造滚动。 |

这些是文字/适用边界问题，不等于相应产品已经存在Bug。本轮没有修正规则。涉及实际API行为已读redesign-confirm.js、\_base.html与docs路由；未设计具体Python业务调用。CDP技术事实待专项官方资料核对，不凭旧规则推导工具能力。

## 4. 根因与推荐架构

行为层根因：事故后把完整教训同时追加到AGENTS、总则和专项规则；缺少旧条目替换与权威归属迁移。通则追加例外而不回写原通则；历史进度进入长期指令。执行过程依赖聊天回忆，缺少决策与证据失效条件；检查“做过什么”代替“当前还缺什么”。没有历史轨迹，因此后两项是流程缺口与待验证假设。

推荐：AGENTS保留关键边界与触发索引；project保留跨任务通用义务；专项mdc只展开本域；详设/测试权威/README维持既有职责。保持当前alwaysApply与globs，不假定所有客户端会自动加载mdc。Agent在入口按任务风险主动读取对应规则，包含跨文件关联规则；不能只按编辑文件后缀判断适用。

同层项目规则中，按明确授权与已确认专项例外解释通则；没有明确覆盖关系则停在受影响动作做需求澄清，同时继续独立工作。不得以“最新日期”或“更短文本”自行降级安全义务。平台与更高层指令继续优先。

备选：继续叠加“不要重复”规则，改动小但重复根因不变；立即建立自动缓存/轮询控制平台，成本与风险过高。推荐先完成规则治理与可审查的手工执行契约，再评估是否需要工具。本设计不授权新增执行器、Hook体系或CI。

## 5. 减少重复思考：任务状态与决策契约

拟议在对应已确认设计内维护“执行状态”一节；仅在状态/决策/验证结果改变时更新，短任务沿用设计，不为每个命令新建文档。禁止维护第二份平行状态文件。每次恢复先读该节、确认记录、最新diff及有关文件字节；不重读整个仓库，也不把旧结论当新证据。

| 记录 | 最小字段与动作 |
| --- | --- |
| 执行状态 | 需求标识、设计版本、确认消息/日期/范围、当前批次、已完成证据、未完成项、阻塞、唯一下一步、工作区归属边界。聊天不可持久定位时保存用户确认原文摘录与日期，不能自填“已确认”。 |
| 决定 | 问题、采用方案、依据位置、拒绝其它方案的关键理由、重开触发条件；只记决定与证据，不记录内部思维链。 |
| 重开条件 | 用户改需求/撤销确认、源规范或依赖行为变化、反例/验证失败、依赖文件变化使假设失效；仅换轮次/上下文压缩不重开。 |
| 调查动作 | 每组读取/命令对应一个待确认问题、预期证据、结果后的动作分支；独立只读可批量，依赖操作顺序执行。 |
| 无进展处理 | 同一问题连续两次调查无新增证据，第三次前写明缺口并改变观测/缩小复现/检查依赖；不因计数强行结束任务，也不盲目重复同命令。 |
| 规则读取复用 | 同一来源字节未变且已完整读过可复用定位；实现前必须读取的API/作用域/源设计检查仍按触发执行。文件变动、读输出截断、作用域不明时补读。 |
| 授权边界 | 已确认范围内按批次继续，不重复索要同一权限；新增行为/范围变化/设计补充后依项目规则再次确认。技术障碍自主解决，但不越过平台批准或破坏性操作授权。 |

## 6. 减少轮询：一次启动与有界等待

每个长任务记录运行ID、命令、任务/进程句柄、日志路径、启动时间、预计耗时与完成判据。优先订阅完成事件或使用已有wait接口。返回“运行中”后只等待原句柄，不重新启动；句柄丢失先查拥有进程/输出，不把未知当作未运行。只做独立工作，不并发修改同一验证输入。

建议等待档位为10→20→40→60秒，平台接口有不同限制时按接口约束；不是所有工具统一照抄此数值。60秒为建议单次等待上限，以便保持沟通。预期已知的任务可直接等待合理时长，无事件接口才轮询。测试有必需采样间隔/TTL/锁计时要求时遵守源契约，此策略仅约束Agent查进度。

无变化只读日志增量或简短状态；用户进度更新报告新发现、明确阻塞或下一次诊断动作，不逐次播报运行中。超过任务约定超时后检查日志增量、存活状态、资源与错误；继续等待须有依据。取消仅限本次拥有任务，先保存日志并验证清理，不按端口杀用户进程。不能通过延长轮询或重试掩盖必需ERROR/NOT\_RUN。

## 7. 减少重复验证：义务矩阵与证据有效期

开始实现前从规则触发条件与已确认验收生成一个义务矩阵：义务ID、触发原因、必须层级/角色/后端/场景、命令、输入依赖、已有证据、失效条件。执行前计算缺口，执行后更新证据引用；一个真实流程可证明多个同层义务，记录义务映射，不把多次执行计为更多独立覆盖。

| 情形 | 复用/重跑判定 |
| --- | --- |
| 同一当前输入且已完成 | 命令参数、实际输入字节（含未跟踪）、测试/夹具/runner、解释器依赖、有效脱敏配置、角色/数据前置、后端/浏览器版本、场景、基线pin及运行结果均匹配；日志可追溯且required实际PASS，才可复用。仅HEAD相同或口头说“测过”不够。 |
| 某一依赖改变 | 重跑受影响义务与规定上层；不能可靠列出依赖时保守扩大到对应整门禁。鉴权/共享模板/工厂/全局JS/运行器等广泛依赖，不允许凭单文件路径缩小。 |
| runner源码完整性 | 现有runner运行中源码变化整轮ERROR、新空目录重跑的规则继续生效；本设计不改变其源码指纹范围，也不设计自动跳过门禁。 |
| 局部证据与最终候选 | 诊断用定向结果只能称定向；规定最终完整门禁仍需有覆盖完整候选的PASS。已有同一完整候选全矩阵PASS可引用，不为收尾措辞重复执行；产品/运行环境有变重新判定。 |
| 不同真实边界 | unit/static/HTTP/browser/MySQL/Redis/deploy/replay互不代签；测试工具变化须验证工具本身，产品字节未变也不能自动免掉工具行为验收。 |
| 文档/状态变化 | 只改文档时重跑文档门禁；若产品验证器全仓指纹把该文件算输入，旧运行不能冒充当前全仓同源，保留历史并按原runner要求执行，或明确本次只交文档。不偷偷放宽pin。 |
| 重试/失败 | 保留首次失败、条件变化和后续结果；无条件同命令重试不算修复。缺必需环境仍阻断相应完整签收；旧截图不能冒称本次浏览器。 |
| 服务预览 | 产品Python/模板变更在最终可验证版本restart一次并POST登录；后续再变相关输入才重启；纯文档/工具且产品字节不变保持用户服务，单独核验所交付对象。 |

## 8. 范围、目标文件与分批

**无产品前端可见变更。**本轮新增文档和索引入口，不修改管理端页面、CSS/JS、API、DB或调度行为，无需产品Before/After Demo。后续如要改产品或验证器自动执行逻辑，须另修订方案并再次确认。

| 批次 | 拟改文件/交付 | 准入与验收 |
| --- | --- | --- |
| G0（本轮）设计 | 本文及生成MD、doc/index.html/md、同名QA证据目录 | 核对当前来源、文档门禁、URL、浏览器打开、非doc字节与开发库表清单；只可称设计可Review |
| G1 确认后规则收敛 | AGENTS.md、八份现有mdc；本文/MD、测试权威/README仅必要交叉引用 | 逐旧条目给规则ID、唯一归属、原义务、新位置、保留/修订理由与验证；C01–C13逐项复核；不删任何文件、不改加载元数据 |
| G2 确认后执行契约 | project加入决策/状态/等待契约，testing加入证据有效性；与G1唯一归属合并写入 | 以§9情景演练判定；只约束执行流程，不实现自动缓存/自动重跑引擎 |
| G3 确认后Hook对齐 | 仅.cursor/hooks.json的提示文本与.cursor/hooks/postmortem-reminder.sh的提醒文本 | 不改事件名/工具匹配/超时/次数/退出行为；创建与修复、载体及Release条件校准。确认后先核实Hook宿主，不能宣称Codex本轮运行了Cursor Hook |
| G4 收尾 | 本文记录七要素复盘、迁移映射、实际验证和URL；必要同名MD/双索引 | 零丢失义务、无新冲突、所有必需检查有证据。用户另行要求才commit；不混入当前无关改动 |

## 9. 验收方案（后续拟执行，不代表已通过）

| 场景/检查 | 预期断言与证据 |
| --- | --- |
| A01 逐项迁移 | 附录每条旧入口在迁移记录有处置；细分一个条目中的多项义务；原安全否定、角色/Scope、资源所有权、精确结果、浏览器及双后端义务不丢失。新权威定位存在且可达。 |
| A02 决策恢复 | 模拟新一轮恢复同一输入，只读执行状态与相关差量，沿用已确认决策；改变依赖或加入反例则重开受影响决定，保留理由。 |
| A03 等待 | 模拟任务运行/无更新/完成：一个启动ID，多次等待同句柄，无变化不读取整日志。句柄丢失先核对拥有任务，超时转诊断，不能误杀外部服务。 |
| A04 证据复用正反例 | 同一输入/完整场景PASS复用；改测试、全局JS、配置、后端/角色、数据、基线、任一未知依赖则失效或扩大门禁；FAIL/NOT\_RUN/replay不当当前PASS。 |
| A05 保留强制验收 | 改模板需smoke+实际浏览器；鉴权需受限角色正反；MySQL/Redis/deploy分别保留；runner中途输入变化仍ERROR。使用迁移前后义务对照人工Review，不新增自证算法。 |
| A06 Hook提示校准 | 对创建新设计、代码修复、文档修复、设计内复盘、独立复盘、可感知变更六类输入逐一检查提示；修复必须七要素，非修复不强迫写虚构Bug，合法载体不被拒绝；仅文本演练不是宿主事件执行。 |
| A07 重启与归属 | 文档轮保留用户PID/产品字节；产品轮最终候选按既有restart+POST登录。混合脏工作区不要求清理他人工作；变更路径和证据归属可复核。 |
| A08 规则/文档检查 | 运行html\_docs\_to\_markdown.py --check、check\_doc\_completeness.py --check、check\_doc\_links.py --check、check\_terminology.py --check、check\_pending\_sync.sh；索引结构改变运行tests.test\_check\_doc\_completeness；Hook JSON解析与bash -n；核对生效规则与HTML/MD一致。 |
| A09 真实效果 | 确认后选择首个适用需求记录重复读取/无依据决策重开/重复启动/无依据重跑/无更新查询及其原因；按动作记录统计，不猜内部思考。零无依据重复为目标，不承诺总耗时下降百分比。任务实际输入改变后的必要重跑排除。 |

演练使用脱敏的操作记录，按本节人工检查预期，不假装是自动化产品测试。首次落地先保存对照记录；若希望自动分析调用轨迹或新增CI检查器，另起设计，不在本批临时加代码。

## 10. 风险、回滚与预防措施

- 过度精简导致义务丢失：G1逐条映射并细分复合义务，未映射条目不得删。既有事故教训保留历史定位，生效规则只保留可执行约束。
- 错误复用过期证据：依赖不完整就保守重跑；不改现有runner的源码稳定判定、必需矩阵或信任基线。
- 新的状态表本身成为负担：复用对应设计一节，仅在状态变化更新；不每步写长报告，不重复源规格数值。
- 加载规则被误读：不更改alwaysApply/globs；AGENTS保留主动读取入口与关键安全边界，不依赖特定客户端自动加载。
- Hook跨宿主差异：只承诺对齐现有仓库提示；真正生效需在对应宿主验证，不能用配置存在代替触发成功。
- 回滚仅撤销本批归属差量，保留执行证据和历史原件，不使用整仓reset/checkout、不覆盖他人改动。Hook有问题先回退本批提示差量，不禁用既有硬门禁。

后续治理修复的七要素复盘在G1–G4同批写入本文：定位采用C编号；根因采用§4；测试漏洞为缺迁移/场景覆盖；修复填实际差量；防护采用A01–A08；同类排查覆盖全部旧入口；预防措施为唯一权威归属、逐条义务迁移与A09真实操作记录。当前这些是实施计划，不能提前写成已修复。

## 11. 设计轮交付与实际检查（历史）

以下仅记录设计编写轮：当时规则/Hook/产品/测试实现尚未修改，未运行产品测试、Docker、自动缓存或轮询平台。实际检查结果、来源未变核对、URL与浏览器情况见[validation.json](../qa/evidence/agent-rule-consolidation-and-execution-efficiency-design-2026-11-20/validation.json)；原始输出分别保存在同目录.log。文档检查PASS不代表治理已生效或历史低效已消除。

本轮预览沿用现有5001服务；app/docs/views.py直接从文档目录提供文件，无产品字节变化不重启。无须登录。Review步骤：打开本文，核对§2归属、§3冲突裁决、§5–7执行契约、§8范围和§9反例，再确认是否按rev.1的G1–G4执行。

```
http://127.0.0.1:5001/docs/design/agent-rule-consolidation-and-execution-efficiency-design-2026-11-20.html
http://127.0.0.1:5001/docs/design/agent-rule-consolidation-and-execution-efficiency-design-2026-11-20.md
```

## 12. 唯一执行状态与实际批次

**确认原文（2026-11-20）：**“确认，按 rev.1 的 G1–G4 分批落地，确保规则义务不丢失、现有强制验收不削弱，不混入工作区已有的无关改动。完成后给出验证证据和复盘，先不要 commit。”

| 批次 | 实际范围/决定 | 状态与证据 |
| --- | --- | --- |
| G1 | AGENTS入口；7份mdc收敛，编辑契约原字节保留；全部frontmatter不变；C01–C13按既有权威定位 | 已写入；migration.json、逐文件turn-start diff；结构核对无未映射非空行 |
| G2 | project P-E1/P-E2/P-E3与testing T04；不新增自动缓存/runner/CI | 已写入；23情景人工核对、40关键语义维度核对 |
| G3 | 仅L1 here-doc提醒及L2 stop prompt；不改事件/matcher/超时/循环/退出和pre-commit | 已写入；bash -n、直接shell返回JSON、元数据/执行语句等价核对；宿主事件NOT\_RUN |
| G4 | 本设计HTML/生成MD、双索引状态、迁移/校准/复盘/URL及工作区归属证据 | 范围内检查通过；结果见implementation/validation.json；不commit |

当前阻塞：无规则修改阻塞；宿主自动事件未运行，不能宣称已触发；实际开发耗时收益待后续需求观测。唯一下一步：用户复验；无实现待办，按指令保持未commit。工作区归属以本轮baseline.json为起点，不以HEAD差量冒充本轮差量。已有未提交工作及历史设计证据保留。

决定：不建立第二份执行状态、不引入新执行框架、不迁移加载元数据、不刷新产品pin/视觉基线；有新需求、反例、源规范或依赖变化才重开对应决定。本轮查到旧AGENTS的业务管理员“同Seed”缩写与当前policy不等价：现按policy的effective\_permissions/user\_bypasses\_scope及既有角色矩阵定位，不改产品权限；Operator的/rbac/audit反向403要求明确保留。

## 13. 义务迁移、分拆与防护核对

逐入口映射见[migration.json](../qa/evidence/agent-rule-consolidation-and-execution-efficiency-design-2026-11-20/implementation/migration.json)，逐行/表格单元/分句原文与目标归属见[obligation-clauses.log](../qa/evidence/agent-rule-consolidation-and-execution-efficiency-design-2026-11-20/implementation/obligation-clauses.log)。原文快照和每文件最终差量均在同目录。这里的机械覆盖只证明有归属，不能自动证明语义等价；本轮另外对照原文与现行章节做人工语义和情景核对。

| 证据 | 范围/断言 | 局限 |
| --- | --- | --- |
| structural-audit.json | 每份来源的非空行都有处置；目标ID存在；元数据原字节不变；脚本/测试类方法AST引用可达 | 定位/引用检查不代签语义或产品测试 |
| semantic-review.json | 40个关键维度逐项读取目标：缺键、安全否定、父Demo、逐赋值点、作用域、真实浏览器、角色、资源、双后端、完整候选、冻结原件等 | 人工语义检查加目标标记定位，不是新业务自动测试 |
| scenario-review.json | 23个恢复/等待/证据失效/角色/Hook载体/重启/脏工作区情景；含设计创建、代码修复、文档修复、设计内复盘、独立复盘和可感知变更 | 按真实规则及实际L1输出/L2文本人工演练；未执行提示模型或宿主事件 |
| hook-command-runtime.log | 真实bash执行L1脚本，合法additional\_context JSON；shell语法与权限，剥离提示后shell执行语句相同 | 仅命令协议检查；不能证明当前宿主加载或触发 |
| operation-observations.json | 记录当前任务可观察动作与临时作者脚本保护性中止、变更后重查的原因 | 不猜内部思考，不声称耗时/成本已下降 |
| validation.json / 最终差量 | 最终检查命令与原始日志、URL字节一致、保护文件/新增路径/开发库表清单 | 仅本任务范围；不将原工作区产品改动签收 |

C01正式设计归P05/P06；C02七要素归P09；C03进程归P18；C04弹窗归F14；C05依赖归F07；C06D2窄例外归B25；C07路线和历史范围归P27/R01/R03；C08载体/提示归D09与L1/L2；C09可执行复盘顺序归P09/P15；C10CSS归属归F03/F04；C11浏览器与键盘局限归P19/F13；C12归属差量归P15；C13溢出条件归F03。所有原最低门禁保留在P17、R09和对应专项。

键盘事实核对已读[CDP官方Input协议源](https://raw.githubusercontent.com/ChromeDevTools/devtools-protocol/master/pdl/domains/Input.pdl)的dispatchKeyEvent、insertText与IME定义：它们是不同接口，不能笼统说成所有工具直接赋DOM。此来源不证明某个实际工具或兼容场景已覆盖；手动确认与自动化义务继续保留。Hook脚本旧注释中的历史触发率不是本轮宿主执行证据。

展开逐旧入口→现行规则定位

| 原路径与行 | 入口 | 处置 | 目标 |
| --- | --- | --- | --- |
| .cursor/rules/cronpilot-project.mdc:8–13 | 定位与仓库 | 保留 | .cursor/rules/cronpilot-project.mdc / P01 |
| .cursor/rules/cronpilot-project.mdc:14–19 | 技术栈约束 | 保留 | .cursor/rules/cronpilot-project.mdc / P02 |
| .cursor/rules/cronpilot-project.mdc:20–26 | 命名与协议（绿field，不做旧名兼容） | 保留 | .cursor/rules/cronpilot-project.mdc / P03 |
| .cursor/rules/cronpilot-project.mdc:27–33 | 需求编号与缩写（强制） | 保留 | .cursor/rules/cronpilot-project.mdc / P04 |
| .cursor/rules/cronpilot-project.mdc:36–53 | 设计先行（强制 · 优化与功能开发） | 保留 | .cursor/rules/cronpilot-project.mdc / P05 |
| .cursor/rules/cronpilot-project.mdc:54–67 | 设计必备要素（缺一不可） | 保留 | .cursor/rules/cronpilot-project.mdc / P06 |
| .cursor/rules/cronpilot-project.mdc:68–83 | 前端页面对比 Demo（强制 · 2026-09） | 保留 | .cursor/rules/cronpilot-project.mdc / P07 |
| .cursor/rules/cronpilot-project.mdc:84–93 | 设计安全契约与抢跑半成品（强制 · 2026-09 OPT-P0-22） | 保留 | .cursor/rules/cronpilot-project.mdc / P08 |
| .cursor/rules/cronpilot-project.mdc:184–201 | 大文件修改前结构分析（强制 · 防「作用域误判」） | 保留 | .cursor/rules/cronpilot-project.mdc / P11 |
| .cursor/rules/cronpilot-project.mdc:222–241 | 策略变更影响分析（强制 · 防「策略断点遗漏」） | 保留 | .cursor/rules/cronpilot-project.mdc / P13 |
| .cursor/rules/cronpilot-project.mdc:286–301 | UI / 功能设计确认（在「设计必备要素」之上追加） | 保留 | .cursor/rules/cronpilot-project.mdc / P16 |
| .cursor/rules/cronpilot-project.mdc:334–349 | 大变更浏览器关键路径验证（强制 · 2026-07 追加） | 保留 | .cursor/rules/cronpilot-project.mdc / P19 |
| .cursor/rules/cronpilot-project.mdc:447–456 | 删除功能全仓库引用搜索（追加 2026-08） | 保留 | .cursor/rules/cronpilot-project.mdc / P24 |
| .cursor/rules/cronpilot-project.mdc:34–35 | 工作方式（避免重复沟通） | 容器标题 | .cursor/rules/cronpilot-project.mdc / P05；.cursor/rules/cronpilot-project.mdc / P15 |
| .cursor/rules/cronpilot-project.mdc:94–160 | Bug 修复复盘（强制 · 所有问题修复） | 合并 | .cursor/rules/cronpilot-project.mdc / P09 |
| .cursor/rules/cronpilot-project.mdc:161–183 | 复盘文档化（强制 · 2026-08） | 迁移 | .cursor/rules/cronpilot-documentation.mdc / D09；.cursor/rules/cronpilot-testing.mdc / T01 |
| .cursor/rules/cronpilot-project.mdc:265–285 | 交付闭环（强制顺序） | 合并 | .cursor/rules/cronpilot-project.mdc / P15；.cursor/rules/cronpilot-project.mdc / P09；.cursor/rules/cronpilot-project.mdc / P18；.cursor/rules/cronpilot-documentation.mdc / D09 |
| .cursor/rules/cronpilot-project.mdc:302–314 | 优化验收（验证通过后再写文档） | 边界澄清 | .cursor/rules/cronpilot-project.mdc / P17 |
| .cursor/rules/cronpilot-project.mdc:315–333 | 交付后可验证本地环境（强制 · 防「测过但用户无法验收」） | 合并 | .cursor/rules/cronpilot-project.mdc / P18 |
| .cursor/rules/cronpilot-project.mdc:395–423 | 本地进程与热更新（强制 · 防「刷新无效」） | 合并 | .cursor/rules/cronpilot-project.mdc / P18 |
| .cursor/rules/cronpilot-project.mdc:350–355 | Redesign 侧边栏角色权限回归（强制 · 2026-08 追加） | 迁移 | .cursor/rules/rbac.mdc / R09 |
| .cursor/rules/cronpilot-project.mdc:356–394 | Redesign Mockup 逐节对照（强制 · 2026-08 追加） | 分拆 | .cursor/rules/cronpilot-project.mdc / P20；.cursor/rules/rbac.mdc / R09；.cursor/rules/cronpilot-format-guard.mdc / F-INTERACTION |
| .cursor/rules/cronpilot-project.mdc:424–435 | 优化后文档同步清单 | 迁移 | .cursor/rules/cronpilot-documentation.mdc / D10 |
| .cursor/rules/cronpilot-project.mdc:436–446 | 设计变更后文档即时同步（追加 2026-08） | 迁移 | .cursor/rules/cronpilot-documentation.mdc / D10 |
| .cursor/rules/cronpilot-project.mdc:457–468 | 禁止在中间整合文档中重复源文档数值（追加 2026-08） | 迁移 | .cursor/rules/cronpilot-documentation.mdc / D11 |
| .cursor/rules/cronpilot-project.mdc:469–475 | GitHub Release 发布文案规范（追加 2026-07） | 迁移 | .cursor/rules/cronpilot-release-deploy.mdc / L08 |
| .cursor/rules/cronpilot-project.mdc:476–484 | 路线图优先级（未明确要求不越级实现） | 历史定位 | .cursor/rules/cronpilot-project.mdc / P27 |
| .cursor/rules/cronpilot-project.mdc:485–493 | 测试 | 迁移 | .cursor/rules/cronpilot-testing.mdc / T02；.cursor/rules/cronpilot-project.mdc / P15 |
| .cursor/rules/cronpilot-project.mdc:494–513 | 测试数据库隔离（强制 · 2026-08 system err 事故教训） | 迁移 | .cursor/rules/cronpilot-testing.mdc / T03；.cursor/rules/cronpilot-project.mdc / P18 |
| .cursor/rules/cronpilot-project.mdc:514–522 | 颜色规范（强制） | 合并 | .cursor/rules/cronpilot-format-guard.mdc / F02 |
| .cursor/rules/cronpilot-project.mdc:523–531 | 表单防重复提交（强制） | 迁移 | .cursor/rules/cronpilot-format-guard.mdc / F07 |
| .cursor/rules/cronpilot-project.mdc:532–536 | 版本一致性（强制） | 合并 | .cursor/rules/cronpilot-release-deploy.mdc / L08；.cursor/rules/cronpilot-release-deploy.mdc / L03 |
| .cursor/rules/cronpilot-backend.mdc:9–19 | 分层约定 | 保留 | .cursor/rules/cronpilot-backend.mdc / B01 |
| .cursor/rules/cronpilot-backend.mdc:20–35 | P0 安全（禁止回退） | 保留 | .cursor/rules/cronpilot-backend.mdc / B02 |
| .cursor/rules/cronpilot-backend.mdc:36–41 | 配置项（conf.ini） | 保留 | .cursor/rules/cronpilot-backend.mdc / B03 |
| .cursor/rules/cronpilot-backend.mdc:42–46 | 循环依赖 | 保留 | .cursor/rules/cronpilot-backend.mdc / B04 |
| .cursor/rules/cronpilot-backend.mdc:47–64 | 新增枚举值 / 状态常量扩展检查清单（强制） | 保留 | .cursor/rules/cronpilot-backend.mdc / B05 |
| .cursor/rules/cronpilot-backend.mdc:65–68 | Bug 修复复盘（强制 · 用户报告 \*\*及\*\* Bugbot / Review 发现） | 迁移/合并 | .cursor/rules/cronpilot-project.mdc / P09 |
| .cursor/rules/cronpilot-backend.mdc:69–89 | 查询性能评估（强制 · 2026-08 追加） | 保留 | .cursor/rules/cronpilot-backend.mdc / B07 |
| .cursor/rules/cronpilot-backend.mdc:90–112 | 时间列索引规范（强制 · 2026-08 追加） | 保留 | .cursor/rules/cronpilot-backend.mdc / B08 |
| .cursor/rules/cronpilot-backend.mdc:113–126 | 数据库字段删除 / 迁移前置分析（强制 · 2026-08） | 保留 | .cursor/rules/cronpilot-backend.mdc / B09 |
| .cursor/rules/cronpilot-backend.mdc:127–146 | 验证自主性原则（强制 · 2026-08） | 迁移/合并 | .cursor/rules/cronpilot-project.mdc / P15 |
| .cursor/rules/cronpilot-backend.mdc:147–159 | 新模板 / 新路由自检清单（强制 · 2026-08） | 保留 | .cursor/rules/cronpilot-backend.mdc / B11 |
| .cursor/rules/cronpilot-backend.mdc:160–170 | 双渲染路径上下文一致性（强制 · 2026-08） | 保留 | .cursor/rules/cronpilot-backend.mdc / B12 |
| .cursor/rules/cronpilot-backend.mdc:171–178 | 迁移脚本双后端兼容（强制 · 2026-08） | 保留 | .cursor/rules/cronpilot-backend.mdc / B13 |
| .cursor/rules/cronpilot-backend.mdc:179–192 | 入库文案参与判定时禁止单向替换（强制 · 2026-09） | 保留 | .cursor/rules/cronpilot-backend.mdc / B14 |
| .cursor/rules/cronpilot-backend.mdc:193–200 | API 返回结构变更标注（强制 · 2026-08） | 保留 | .cursor/rules/cronpilot-backend.mdc / B15 |
| .cursor/rules/cronpilot-backend.mdc:201–207 | 模板兜底值语义化（强制 · 2026-08） | 迁移/合并 | .cursor/rules/cronpilot-format-guard.mdc / F10 |
| .cursor/rules/cronpilot-backend.mdc:208–219 | Import 可达性验证（强制 · 2026-08） | 保留 | .cursor/rules/cronpilot-backend.mdc / B17 |
| .cursor/rules/cronpilot-backend.mdc:220–228 | 下次执行 / 有效 crontab 必须与 APScheduler 同源（强制 · 2026-09） | 保留 | .cursor/rules/cronpilot-backend.mdc / B18 |
| .cursor/rules/cronpilot-backend.mdc:229–237 | JS 动态 hidden input 命名冲突防护（强制 · 2026-08） | 迁移/合并 | .cursor/rules/cronpilot-format-guard.mdc / F11 |
| .cursor/rules/cronpilot-backend.mdc:238–245 | JS keydown 可打印字符拦截规范（强制 · 2026-08） | 迁移/合并 | .cursor/rules/cronpilot-format-guard.mdc / F12 |
| .cursor/rules/cronpilot-backend.mdc:246–254 | CDP 验证局限性声明（强制 · 2026-08） | 迁移/合并 | .cursor/rules/cronpilot-format-guard.mdc / F13 |
| .cursor/rules/cronpilot-backend.mdc:255–262 | AJAX 响应字段名规范（强制 · 2026-08） | 保留 | .cursor/rules/cronpilot-backend.mdc / B22 |
| .cursor/rules/cronpilot-backend.mdc:263–272 | 配置读取异常必须拒绝而非放行（强制 · 2026-08 安全审计教训） | 保留 | .cursor/rules/cronpilot-backend.mdc / B23 |
| .cursor/rules/cronpilot-backend.mdc:273–279 | API 端点 scope 校验（强制 · 2026-08 Code Review R2 教训） | 保留 | .cursor/rules/cronpilot-backend.mdc / B24 |
| .cursor/rules/cronpilot-backend.mdc:280–288 | scheduler 操作与 DB 事务顺序（强制 · 2026-08） | 保留 | .cursor/rules/cronpilot-backend.mdc / B25 |
| .cursor/rules/cronpilot-backend.mdc:289–298 | BIGINT 时间戳列比较必须使用 hms 工具函数（强制 · 2026-08 R3 教训） | 保留 | .cursor/rules/cronpilot-backend.mdc / B26 |
| .cursor/rules/cronpilot-backend.mdc:299–310 | API 端点角色权限校验（强制 · 2026-08 S-5 教训） | 保留 | .cursor/rules/cronpilot-backend.mdc / B27 |
| .cursor/rules/cronpilot-backend.mdc:311–320 | API 创建/修改资源端点 scope 对齐（强制 · 2026-08 B-15 教训） | 保留 | .cursor/rules/cronpilot-backend.mdc / B28 |
| .cursor/rules/cronpilot-backend.mdc:321–331 | 认证端点安全对等（强制 · 2026-08 B-13 教训） | 保留 | .cursor/rules/cronpilot-backend.mdc / B29 |
| .cursor/rules/cronpilot-backend.mdc:332–338 | 文件路径必须使用绝对路径（强制 · 2026-08） | 保留 | .cursor/rules/cronpilot-backend.mdc / B30 |
| .cursor/rules/cronpilot-backend.mdc:339–345 | 静态文档路由 | 保留 | .cursor/rules/cronpilot-backend.mdc / B31；.cursor/rules/cronpilot-backend.mdc / B25 |
| .cursor/rules/cronpilot-documentation.mdc:9–23 | 双格式（HTML + Markdown） | 保留/边界修订 | .cursor/rules/cronpilot-documentation.mdc / D01 |
| .cursor/rules/cronpilot-documentation.mdc:24–33 | 同步命令 | 保留 | .cursor/rules/cronpilot-documentation.mdc / D02 |
| .cursor/rules/cronpilot-documentation.mdc:34–50 | 优化与文档顺序（强制） | 合并 | .cursor/rules/cronpilot-project.mdc / P15；.cursor/rules/cronpilot-documentation.mdc / D10 |
| .cursor/rules/cronpilot-documentation.mdc:51–55 | 在线访问 | 保留 | .cursor/rules/cronpilot-documentation.mdc / D04 |
| .cursor/rules/cronpilot-documentation.mdc:56–67 | 文档交付链接（强制） | 保留 | .cursor/rules/cronpilot-documentation.mdc / D05 |
| .cursor/rules/cronpilot-documentation.mdc:68–79 | 规范变更记录 | 保留/边界修订 | .cursor/rules/cronpilot-documentation.mdc / D06 |
| .cursor/rules/cronpilot-documentation.mdc:80–89 | 文档类型与落点 | 保留/边界修订 | .cursor/rules/cronpilot-documentation.mdc / D07 |
| .cursor/rules/cronpilot-documentation.mdc:90–99 | 表述 | 保留 | .cursor/rules/cronpilot-documentation.mdc / D08 |
| .cursor/rules/cronpilot-documentation.mdc:100–105 | `doc/\_pending\_sync/` 与删除纪律 | 保留 | .cursor/rules/cronpilot-documentation.mdc / D12 |
| .cursor/rules/cronpilot-format-guard.mdc:13–33 | HTML 可见结构与文案约束（追加 2026-07） | 保留/边界修订 | .cursor/rules/cronpilot-format-guard.mdc / F01 |
| .cursor/rules/cronpilot-format-guard.mdc:34–39 | 颜色约束（追加 2026-07） | 保留 | .cursor/rules/cronpilot-format-guard.mdc / F02 |
| .cursor/rules/cronpilot-format-guard.mdc:40–59 | 管理端 UI 样式一致性约束（追加 2026-08） | 保留/边界修订 | .cursor/rules/cronpilot-format-guard.mdc / F03 |
| .cursor/rules/cronpilot-format-guard.mdc:60–81 | Redesign CSS 归属约束（追加 2026-08） | 保留 | .cursor/rules/cronpilot-format-guard.mdc / F04 |
| .cursor/rules/cronpilot-format-guard.mdc:82–100 | Tooltip 分类规范（追加 2026-09） | 保留 | .cursor/rules/cronpilot-format-guard.mdc / F05 |
| .cursor/rules/cronpilot-project.mdc:202–221 | 表单交互变更影响分析（强制 · 防「全局守卫冲突」） | 迁移 | .cursor/rules/cronpilot-format-guard.mdc / F08 |
| .cursor/rules/cronpilot-project.mdc:242–264 | 浏览器端 DOM / CSS / JS 修改（强制 · 防「用户反复空验收」） | 迁移 | .cursor/rules/cronpilot-format-guard.mdc / F09 |
| .cursor/rules/cronpilot-release-deploy.mdc:9–17 | 非 Docker 部署（标准路径） | 保留 | .cursor/rules/cronpilot-release-deploy.mdc / L01 |
| .cursor/rules/cronpilot-release-deploy.mdc:18–25 | 访问入口 | 保留 | .cursor/rules/cronpilot-release-deploy.mdc / L02 |
| .cursor/rules/cronpilot-release-deploy.mdc:26–50 | 发布检查清单 | 保留 | .cursor/rules/cronpilot-release-deploy.mdc / L03 |
| .cursor/rules/cronpilot-release-deploy.mdc:51–56 | GitHub | 保留 | .cursor/rules/cronpilot-release-deploy.mdc / L04 |
| .cursor/rules/cronpilot-release-deploy.mdc:57–59 | 生产安全 | 保留 | .cursor/rules/cronpilot-release-deploy.mdc / L05 |
| .cursor/rules/cronpilot-release-deploy.mdc:60–64 | 本地 / Docker 预览与进程 | 保留 | .cursor/rules/cronpilot-release-deploy.mdc / L06 |
| .cursor/rules/rbac.mdc:11–15 | 范围声明 | 历史边界澄清 | .cursor/rules/rbac.mdc / R01 |
| .cursor/rules/rbac.mdc:16–27 | 分层约定 | 保留 | .cursor/rules/rbac.mdc / R02 |
| .cursor/rules/rbac.mdc:28–42 | 允许改动白名单（Scope 相关追加） | 历史边界澄清 | .cursor/rules/rbac.mdc / R03 |
| .cursor/rules/rbac.mdc:43–61 | 三角色与权限（勿增第四内置角色） | 保留 | .cursor/rules/rbac.mdc / R04 |
| .cursor/rules/rbac.mdc:62–69 | Session | 保留 | .cursor/rules/rbac.mdc / R05 |
| .cursor/rules/rbac.mdc:70–79 | 禁止事项 | 保留 | .cursor/rules/rbac.mdc / R06 |
| .cursor/rules/rbac.mdc:80–84 | 验收 | 保留 | .cursor/rules/rbac.mdc / R07 |
| AGENTS.md:17–18 | \*\*协作闭环（强制） | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P05；.cursor/rules/cronpilot-project.mdc / P06；.cursor/rules/cronpilot-project.mdc / P07；.cursor/rules/cronpilot-project.mdc / P15 |
| AGENTS.md:19–20 | \*\*设计附属 Demo 入库纪律（强制 · 2026-09） | 合并/迁移 | .cursor/rules/cronpilot-documentation.mdc / D01 |
| AGENTS.md:21–22 | \*\*前端页面对比 Demo（强制 · 2026-09） | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P07 |
| AGENTS.md:23–24 | \*\*设计文档 API 假设验证（强制 · 2026-09 追加） | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P08-API |
| AGENTS.md:25–26 | \*\*设计安全契约验证（强制 · 2026-09 OPT-P0-22 追加） | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P08 |
| AGENTS.md:27–28 | \*\*会话/认证版本迁移测试矩阵（强制） | 合并/迁移 | .cursor/rules/rbac.mdc / R10 |
| AGENTS.md:29–29 | \*\*抢跑安全半成品 | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P08 |
| AGENTS.md:30–31 | \*\*所有修复必须复盘（强制） | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P09 |
| AGENTS.md:32–35 | \*\*编号读法 | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P04；.cursor/rules/cronpilot-project.mdc / P27 |
| AGENTS.md:36–37 | \*\*交付总览 | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P27 |
| AGENTS.md:38–39 | \*\*优化 / 功能 / UI | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P05；.cursor/rules/cronpilot-format-guard.mdc / F07；.cursor/rules/cronpilot-project.mdc / P17 |
| AGENTS.md:40–41 | \*\*表单防重复提交（强制） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F07 |
| AGENTS.md:42–43 | \*\*Redesign JS 依赖规则（强制 · F5） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F07 |
| AGENTS.md:44–45 | \*\*表单必填字段标注规范（强制） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F07 |
| AGENTS.md:46–47 | \*\*大文件修改前结构分析（强制） | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P11 |
| AGENTS.md:48–49 | \*\*连续 StrReplace 后必须读回验证（强制 · 2026-08 路由丢失事故教训） | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P11-EDIT |
| AGENTS.md:50–51 | \*\*关键路由冒烟测试（强制 · 2026-08 trace\_id 重命名事故教训） | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P17 |
| AGENTS.md:52–53 | \*\*表单交互变更影响分析（强制） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F08 |
| AGENTS.md:54–55 | \*\*禁止 form 嵌套（强制 · 2026-08 change\_password 事故教训） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F07 |
| AGENTS.md:56–57 | \*\*策略变更影响分析（强制） | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P13；.cursor/rules/rbac.mdc / R09 |
| AGENTS.md:58–59 | \*\*本地预览必重启 | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P18 |
| AGENTS.md:60–61 | \*\*交付后可验证本地环境（强制） | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P18 |
| AGENTS.md:62–63 | \*\*大变更浏览器关键路径验证（强制） | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P19 |
| AGENTS.md:64–72 | \*\*Redesign 侧边栏角色权限回归（强制 · 2026-08） | 合并/迁移 | .cursor/rules/rbac.mdc / R09 |
| AGENTS.md:73–74 | \*\*GitHub Release 文案（强制） | 合并/迁移 | .cursor/rules/cronpilot-release-deploy.mdc / L08 |
| AGENTS.md:75–76 | \*\*审查 / 总结 / 评估文档交付（强制 · 2026-09） | 合并/迁移 | .cursor/rules/cronpilot-documentation.mdc / D10 |
| AGENTS.md:77–78 | \*\*颜色规范（强制） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F02 |
| AGENTS.md:79–80 | \*\*Redesign CSS 归属（强制） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F04 |
| AGENTS.md:81–82 | \*\*数据库字段删除/迁移前置分析（强制） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B09 |
| AGENTS.md:83–84 | \*\*验证自主性原则（强制） | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P15 |
| AGENTS.md:85–86 | \*\*迁移脚本双后端兼容（强制） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B13 |
| AGENTS.md:87–88 | \*\*API 返回结构变更标注（强制） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B15 |
| AGENTS.md:89–90 | \*\*模板兜底值语义化（强制） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F10 |
| AGENTS.md:91–92 | \*\*测试数据库隔离（强制 · 2026-08 事故教训） | 合并/迁移 | .cursor/rules/cronpilot-testing.mdc / T03；.cursor/rules/cronpilot-project.mdc / P18 |
| AGENTS.md:93–94 | \*\*用户编辑范围保护回归 | 合并/迁移 | .cursor/rules/cronpilot-edit-contract.mdc / EDIT-01；.cursor/rules/cronpilot-testing.mdc / T-EDIT |
| AGENTS.md:95–142 | \*\*快速命令\*\* | 合并/迁移 | .cursor/rules/cronpilot-testing.mdc / T02；.cursor/rules/cronpilot-release-deploy.mdc / L01；.cursor/rules/cronpilot-project.mdc / P17；.cursor/rules/cronpilot-format-guard.mdc / F02；.cursor/rules/cronpilot-format-guard.mdc / F04；.cursor/rules/cronpilot-release-deploy.mdc / L08；.cursor/rules/cronpilot-documentation.mdc / D01；.cursor/rules/rbac.mdc / R09；.cursor/rules/cronpilot-testing.mdc / T-COMMANDS |
| AGENTS.md:143–144 | \*\*JS hidden input 命名冲突防护（强制） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F11 |
| AGENTS.md:145–146 | \*\*Ruff lint 门禁（强制 · 2026-08） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B-LINT |
| AGENTS.md:147–148 | \*\*新增 conf.ini 配置项必须证明可达（强制 · 2026-09） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B03 |
| AGENTS.md:149–150 | \*\*Import 可达性验证（强制） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B17 |
| AGENTS.md:151–152 | \*\*下次执行 / 有效 crontab 与 APScheduler 同源（强制 · 2026-09） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B18 |
| AGENTS.md:153–154 | \*\*复盘质量门禁（强制） | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P09 |
| AGENTS.md:155–156 | \*\*复盘文档化（强制） | 合并/迁移 | .cursor/rules/cronpilot-documentation.mdc / D09 |
| AGENTS.md:157–158 | \*\*禁止在中间整合文档中重复源文档数值（强制） | 合并/迁移 | .cursor/rules/cronpilot-documentation.mdc / D11 |
| AGENTS.md:159–160 | \*\*浏览器验证自动化（强制） | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P19；.cursor/rules/cronpilot-project.mdc / P15 |
| AGENTS.md:161–168 | \*\*Redesign 确认对话框规范（强制） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F14 |
| AGENTS.md:169–170 | \*\*querySelector CSS class 可达性（强制） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F09 |
| AGENTS.md:171–172 | \*\*try/except 变量作用域安全（强制 · 2026-09） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B-EXCEPT |
| AGENTS.md:173–174 | \*\*含凭据字段的 RBAC 访问面审查（强制 · 2026-09） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B-SECRETS |
| AGENTS.md:175–176 | \*\*入库文案参与判定时禁止单向替换（强制 · 2026-09） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B14 |
| AGENTS.md:177–178 | \*\*模型序列化方法字段同步（强制 · 2026-09） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B-SERIALIZE |
| AGENTS.md:179–180 | \*\*异常信息脱敏（强制） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B-ERROR |
| AGENTS.md:181–182 | \*\*配置读取异常必须拒绝而非放行（强制 · 2026-08 安全审计） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B23 |
| AGENTS.md:183–184 | \*\*API 端点 scope 校验（强制 · 2026-08 Code Review R2） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B24 |
| AGENTS.md:185–186 | \*\*scheduler 操作与 DB 事务顺序（强制 · 2026-08） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B25 |
| AGENTS.md:187–188 | \*\*API scope 缓存形状一致性（强制 · 2026-08 S-4 教训） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B-CACHE |
| AGENTS.md:189–190 | \*\*API 端点角色权限校验（强制 · 2026-08 S-5 教训） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B27 |
| AGENTS.md:191–192 | \*\*API 创建/修改资源端点 scope 对齐（强制 · 2026-08 B-15 教训） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B28 |
| AGENTS.md:193–194 | \*\*认证端点安全对等（强制 · 2026-08 B-13 教训） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B29 |
| AGENTS.md:195–196 | \*\*文件路径必须使用绝对路径（强制 · 2026-08） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B30 |
| AGENTS.md:197–198 | \*\*innerHTML XSS 防护（强制 · S4） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F14 |
| AGENTS.md:199–200 | \*\*状态修改操作必须 POST + CSRF（强制 · S1） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B-CSRF |
| AGENTS.md:201–202 | \*\*重定向参数校验（强制 · P0-2 Open Redirect） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B-REDIRECT |
| AGENTS.md:203–204 | \*\*Cookie SameSite 属性（强制 · C1） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F14 |
| AGENTS.md:205–206 | \*\*AJAX 请求 URL 规范（强制 · F1 Dashboard 404 教训） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F14 |
| AGENTS.md:207–208 | \*\*AJAX 响应字段名规范（强制） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B-AJAX |
| AGENTS.md:209–210 | \*\*Redesign 确认对话框规范（强制） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F14 |
| AGENTS.md:211–212 | \*\*JS keydown 可打印字符拦截（强制） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F12 |
| AGENTS.md:213–214 | \*\*CDP 验证局限性声明（强制） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F13 |
| AGENTS.md:215–216 | \*\*Redesign Mockup 逐节对照（强制 · 2026-08 追加） | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P20 |
| AGENTS.md:217–218 | \*\*Redesign 交互回归约束（强制 · 2026-08 追加） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F-INTERACTION |
| AGENTS.md:219–220 | \*\*Mockup 评估权威文件（强制 · 2026-08 追加） | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P20 |
| AGENTS.md:221–222 | \*\*Tooltip 分类规范（强制 · 2026-09） | 合并/迁移 | .cursor/rules/cronpilot-format-guard.mdc / F05 |
| AGENTS.md:223–224 | \*\*AskQuestion 前置门禁（强制 + Hook 程序化强制） | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P09 |
| AGENTS.md:225–227 | \*\*勿改 | 合并/迁移 | .cursor/rules/cronpilot-project.mdc / P01 |
| AGENTS.md:228–230 | \*\*D2 启停例外（2026-11-02，用户已确认） | 合并/迁移 | .cursor/rules/cronpilot-backend.mdc / B25 |
| AGENTS.md:231–232 | \*\*验收工具资源边界（2026-11-16） | 合并/迁移 | .cursor/rules/cronpilot-testing.mdc / T05 |
| AGENTS.md:233–234 | \*\*四项审查修复防护（2026-11-20） | 合并/迁移 | .cursor/rules/cronpilot-testing.mdc / T05 |
| AGENTS.md:235–235 | \*\*诊断证据封装（2026-11-20） | 合并/迁移 | .cursor/rules/cronpilot-documentation.mdc / D01 |
| AGENTS.md:1–16 | 文件头/入口/元数据 | 元数据原样保留/入口索引 | .cursor/rules/cronpilot-project.mdc / P01 |
| .cursor/rules/cronpilot-backend.mdc:1–8 | 文件头/入口/元数据 | 元数据原样保留/入口索引 | 文件头元数据，原样保留 |
| .cursor/rules/cronpilot-documentation.mdc:1–8 | 文件头/入口/元数据 | 元数据原样保留/入口索引 | 文件头元数据，原样保留 |
| .cursor/rules/cronpilot-edit-contract.mdc:1–6 | 文件头/入口/元数据 | 元数据原样保留/入口索引 | 文件头元数据，原样保留 |
| .cursor/rules/cronpilot-format-guard.mdc:1–12 | 文件头/入口/元数据 | 元数据原样保留/入口索引 | .cursor/rules/cronpilot-format-guard.mdc / F00 |
| .cursor/rules/cronpilot-project.mdc:1–7 | 文件头/入口/元数据 | 元数据原样保留/入口索引 | 文件头元数据，原样保留 |
| .cursor/rules/cronpilot-release-deploy.mdc:1–8 | 文件头/入口/元数据 | 元数据原样保留/入口索引 | 文件头元数据，原样保留 |
| .cursor/rules/cronpilot-testing.mdc:1–6 | 文件头/入口/元数据 | 元数据原样保留/入口索引 | 文件头元数据，原样保留 |
| .cursor/rules/rbac.mdc:1–10 | 文件头/入口/元数据 | 元数据原样保留/入口索引 | 文件头元数据，原样保留 |
| .cursor/rules/cronpilot-testing.mdc:7–32 | 全文契约及逐项验收 | 原位/迁移保留 | .cursor/rules/cronpilot-testing.mdc / T01 |
| .cursor/rules/cronpilot-edit-contract.mdc:7–30 | 全文契约及逐项验收 | 原位/迁移保留 | .cursor/rules/cronpilot-edit-contract.mdc / EDIT-01；.cursor/rules/cronpilot-edit-contract.mdc / EDIT-10 |
| .cursor/rules/cronpilot-format-guard.mdc:9–11 | 禁止范围外格式清理三条 | 原文保留 | .cursor/rules/cronpilot-format-guard.mdc / F00 |

## 14. 复盘：重复规则、冲突与执行空转缺口

| 要素 | 本轮实际记录 |
| --- | --- |
| Bug定位 | C01–C13；AGENTS、project、backend、documentation、format、release与rbac的重复义务/旧边界，以及L1/L2载体/Release条件。原行号和字节见baseline与migration，不推定产品已经故障。 |
| 根因 | 事故后的完整教训被追加到多个生效位置，没有旧条目替换、唯一归属及迁移检查；通则与例外分离；执行缺少决策重开及证据失效条件。历史聊天未审计，不把所有低效归因于此。 |
| 测试漏洞 | 原文档同步/链接门禁能验证载体，不理解“六/七要素”、通则例外、完整候选证据或Hook提示分类；缺少旧义务→新去向与正反情景的同批记录。 |
| 修复 | AGENTS收为主动读取入口，跨任务义务归project，域内义务归专项；逐条保留/合并并裁决C01–C13；新增状态/调查/等待/证据契约；仅修改L1/L2提示，保留独立pre-commit。 |
| 防护测试 | 本轮补充原文分句台账、40关键语义核对和23情景演练、结构/引用与Hook传输核对；现有索引与测试文档回归、文档检查结果见validation.json。人工核对与直接命令测试不冒称宿主或产品E2E。 |
| 同类排查 | 遍历AGENTS及8份mdc全部旧入口，补回仅AGENTS存在的异常作用域、凭据访问面、序列化、API缓存/错误、必填/嵌套等义务；编辑契约无须改写。补充原快速清单独有入口，不删有价值验证。 |
| 预防方案 | 新增可复现措施：project P-E1/P-E2/P-E3要求唯一状态与依据变化才重开、两次无新证据转诊断、按原句柄等待；testing T04要求依赖/场景同源才复用，未知保守扩大。每次规则迁移须逐入口去向与语义核对；本轮复现命令及原件见§15。新措施与当前根因直接对应，非只要求遵守旧规范。 |

## 15. 实施验收与复验入口

最终命令、退出码与证据统一在[implementation/validation.json](../qa/evidence/agent-rule-consolidation-and-execution-efficiency-design-2026-11-20/implementation/validation.json)；原始日志保留，不把首轮失败覆写。纯规则/文档/提示文本变化，保留当前5001服务；产品、测试、CI、基线/pin未改，不运行产品全量/数据库/部署测试来代签本次治理。

复验步骤：①无需登录打开当前HTML，核对“rev.1已确认”及§12–§15；②展开逐入口去向，选Session缺键、D2、CpModal与角色反向路径对照现行规则；③按下列检查及证据中的临时审计命令重现；④核对validation中的所有范围外文件未变、源schema表清单前后相同。表清单只能证明表名集合，不宣称开发DB字节/数据完整性。

```
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
.venv-py311/bin/python scripts/check_terminology.py --check
bash scripts/check_pending_sync.sh
.venv-py311/bin/python -m unittest tests.test_check_doc_completeness tests.test_testing_documentation -v
bash -n .cursor/hooks/postmortem-reminder.sh
```

预防措施的源定位可用rg -n 'P-E1|P-E2|P-E3' .cursor/rules/cronpilot-project.mdc与rg -n 'T04' .cursor/rules/cronpilot-testing.mdc核对；指纹、迁移及Hook协议的本轮临时审计脚本归档为reproduce-audit.log，可在仓库根执行.venv-py311/bin/python doc/qa/evidence/agent-rule-consolidation-and-execution-efficiency-design-2026-11-20/implementation/reproduce-audit.log重现，不是新CI或产品执行器。

未commit，未修改独立pre-commit-gate.sh；日后请求提交仍须按该脚本核对Release暂存要求，不能因本轮提示修订自行绕过。实际宿主事件触发和后续开发效率收益未在本轮验证。

## 附录 A · 当前旧入口全集与迁移核对基准

以下从当前来源机械提取标题与AGENTS顶层粗体入口；是G1迁移核对起点，不是按条计数即可证明语义完整。无标题的子项、表格、代码示例和否定条件必须随所属入口逐项核对。对应原文可在rule-inputs.log读取；本轮仅建立待处置基线，不将任何条目标为已迁移。

| 来源 | 行号 | 当前入口（原文摘要） |
| --- | --- | --- |
| AGENTS.md | 1 | # CronPilot — Agent 指南 |
| AGENTS.md | 17 | \*\*协作闭环（强制） |
| AGENTS.md | 19 | \*\*设计附属 Demo 入库纪律（强制 · 2026-09） |
| AGENTS.md | 21 | \*\*前端页面对比 Demo（强制 · 2026-09） |
| AGENTS.md | 23 | \*\*设计文档 API 假设验证（强制 · 2026-09 追加） |
| AGENTS.md | 25 | \*\*设计安全契约验证（强制 · 2026-09 OPT-P0-22 追加） |
| AGENTS.md | 27 | \*\*会话/认证版本迁移测试矩阵（强制） |
| AGENTS.md | 29 | \*\*抢跑安全半成品 |
| AGENTS.md | 30 | \*\*所有修复必须复盘（强制） |
| AGENTS.md | 32 | \*\*编号读法 |
| AGENTS.md | 36 | \*\*交付总览 |
| AGENTS.md | 38 | \*\*优化 / 功能 / UI |
| AGENTS.md | 40 | \*\*表单防重复提交（强制） |
| AGENTS.md | 42 | \*\*Redesign JS 依赖规则（强制 · F5） |
| AGENTS.md | 44 | \*\*表单必填字段标注规范（强制） |
| AGENTS.md | 46 | \*\*大文件修改前结构分析（强制） |
| AGENTS.md | 48 | \*\*连续 StrReplace 后必须读回验证（强制 · 2026-08 路由丢失事故教训） |
| AGENTS.md | 50 | \*\*关键路由冒烟测试（强制 · 2026-08 trace\_id 重命名事故教训） |
| AGENTS.md | 52 | \*\*表单交互变更影响分析（强制） |
| AGENTS.md | 54 | \*\*禁止 form 嵌套（强制 · 2026-08 change\_password 事故教训） |
| AGENTS.md | 56 | \*\*策略变更影响分析（强制） |
| AGENTS.md | 58 | \*\*本地预览必重启 |
| AGENTS.md | 60 | \*\*交付后可验证本地环境（强制） |
| AGENTS.md | 62 | \*\*大变更浏览器关键路径验证（强制） |
| AGENTS.md | 64 | \*\*Redesign 侧边栏角色权限回归（强制 · 2026-08） |
| AGENTS.md | 73 | \*\*GitHub Release 文案（强制） |
| AGENTS.md | 75 | \*\*审查 / 总结 / 评估文档交付（强制 · 2026-09） |
| AGENTS.md | 77 | \*\*颜色规范（强制） |
| AGENTS.md | 79 | \*\*Redesign CSS 归属（强制） |
| AGENTS.md | 81 | \*\*数据库字段删除/迁移前置分析（强制） |
| AGENTS.md | 83 | \*\*验证自主性原则（强制） |
| AGENTS.md | 85 | \*\*迁移脚本双后端兼容（强制） |
| AGENTS.md | 87 | \*\*API 返回结构变更标注（强制） |
| AGENTS.md | 89 | \*\*模板兜底值语义化（强制） |
| AGENTS.md | 91 | \*\*测试数据库隔离（强制 · 2026-08 事故教训） |
| AGENTS.md | 93 | \*\*用户编辑范围保护回归 |
| AGENTS.md | 95 | \*\*快速命令\*\* |
| AGENTS.md | 143 | \*\*JS hidden input 命名冲突防护（强制） |
| AGENTS.md | 145 | \*\*Ruff lint 门禁（强制 · 2026-08） |
| AGENTS.md | 147 | \*\*新增 conf.ini 配置项必须证明可达（强制 · 2026-09） |
| AGENTS.md | 149 | \*\*Import 可达性验证（强制） |
| AGENTS.md | 151 | \*\*下次执行 / 有效 crontab 与 APScheduler 同源（强制 · 2026-09） |
| AGENTS.md | 153 | \*\*复盘质量门禁（强制） |
| AGENTS.md | 155 | \*\*复盘文档化（强制） |
| AGENTS.md | 157 | \*\*禁止在中间整合文档中重复源文档数值（强制） |
| AGENTS.md | 159 | \*\*浏览器验证自动化（强制） |
| AGENTS.md | 161 | \*\*Redesign 确认对话框规范（强制） |
| AGENTS.md | 169 | \*\*querySelector CSS class 可达性（强制） |
| AGENTS.md | 171 | \*\*try/except 变量作用域安全（强制 · 2026-09） |
| AGENTS.md | 173 | \*\*含凭据字段的 RBAC 访问面审查（强制 · 2026-09） |
| AGENTS.md | 175 | \*\*入库文案参与判定时禁止单向替换（强制 · 2026-09） |
| AGENTS.md | 177 | \*\*模型序列化方法字段同步（强制 · 2026-09） |
| AGENTS.md | 179 | \*\*异常信息脱敏（强制） |
| AGENTS.md | 181 | \*\*配置读取异常必须拒绝而非放行（强制 · 2026-08 安全审计） |
| AGENTS.md | 183 | \*\*API 端点 scope 校验（强制 · 2026-08 Code Review R2） |
| AGENTS.md | 185 | \*\*scheduler 操作与 DB 事务顺序（强制 · 2026-08） |
| AGENTS.md | 187 | \*\*API scope 缓存形状一致性（强制 · 2026-08 S-4 教训） |
| AGENTS.md | 189 | \*\*API 端点角色权限校验（强制 · 2026-08 S-5 教训） |
| AGENTS.md | 191 | \*\*API 创建/修改资源端点 scope 对齐（强制 · 2026-08 B-15 教训） |
| AGENTS.md | 193 | \*\*认证端点安全对等（强制 · 2026-08 B-13 教训） |
| AGENTS.md | 195 | \*\*文件路径必须使用绝对路径（强制 · 2026-08） |
| AGENTS.md | 197 | \*\*innerHTML XSS 防护（强制 · S4） |
| AGENTS.md | 199 | \*\*状态修改操作必须 POST + CSRF（强制 · S1） |
| AGENTS.md | 201 | \*\*重定向参数校验（强制 · P0-2 Open Redirect） |
| AGENTS.md | 203 | \*\*Cookie SameSite 属性（强制 · C1） |
| AGENTS.md | 205 | \*\*AJAX 请求 URL 规范（强制 · F1 Dashboard 404 教训） |
| AGENTS.md | 207 | \*\*AJAX 响应字段名规范（强制） |
| AGENTS.md | 209 | \*\*Redesign 确认对话框规范（强制） |
| AGENTS.md | 211 | \*\*JS keydown 可打印字符拦截（强制） |
| AGENTS.md | 213 | \*\*CDP 验证局限性声明（强制） |
| AGENTS.md | 215 | \*\*Redesign Mockup 逐节对照（强制 · 2026-08 追加） |
| AGENTS.md | 217 | \*\*Redesign 交互回归约束（强制 · 2026-08 追加） |
| AGENTS.md | 219 | \*\*Mockup 评估权威文件（强制 · 2026-08 追加） |
| AGENTS.md | 221 | \*\*Tooltip 分类规范（强制 · 2026-09） |
| AGENTS.md | 223 | \*\*AskQuestion 前置门禁（强制 + Hook 程序化强制） |
| AGENTS.md | 225 | \*\*勿改 |
| AGENTS.md | 228 | \*\*D2 启停例外（2026-11-02，用户已确认） |
| AGENTS.md | 231 | \*\*验收工具资源边界（2026-11-16） |
| AGENTS.md | 233 | \*\*四项审查修复防护（2026-11-20） |
| AGENTS.md | 235 | \*\*诊断证据封装（2026-11-20） |
| .cursor/rules/cronpilot-backend.mdc | 7 | 后端实现规范 |
| .cursor/rules/cronpilot-backend.mdc | 9 | 分层约定 |
| .cursor/rules/cronpilot-backend.mdc | 20 | P0 安全（禁止回退） |
| .cursor/rules/cronpilot-backend.mdc | 23 | ❌ 禁止：拼接 SQL / execute("%…") |
| .cursor/rules/cronpilot-backend.mdc | 24 | ✅ 使用：job\_log\_service 内 delete()/scalars() 或 ORM |
| .cursor/rules/cronpilot-backend.mdc | 26 | ❌ 禁止：新增明文硬编码或仅 strcmp 密码 |
| .cursor/rules/cronpilot-backend.mdc | 27 | ✅ 使用：verify\_login\_password(plain, stored) |
| .cursor/rules/cronpilot-backend.mdc | 29 | ❌ 禁止：未校验即 requests.get(req\_url) |
| .cursor/rules/cronpilot-backend.mdc | 30 | ✅ 使用：validate\_trigger\_url(url, cfg)（注意 url\_ssrf\_observe\_only 灰度） |
| .cursor/rules/cronpilot-backend.mdc | 32 | ❌ 禁止：errcode 返回字符串 "0" |
| .cursor/rules/cronpilot-backend.mdc | 33 | ✅ 使用：datas/utils/json.py → json\_response(errcode=0) # int |
| .cursor/rules/cronpilot-backend.mdc | 36 | 配置项（conf.ini） |
| .cursor/rules/cronpilot-backend.mdc | 42 | 循环依赖 |
| .cursor/rules/cronpilot-backend.mdc | 47 | 新增枚举值 / 状态常量扩展检查清单（强制） |
| .cursor/rules/cronpilot-backend.mdc | 65 | Bug 修复复盘（强制 · 用户报告 \*\*及\*\* Bugbot / Review 发现） |
| .cursor/rules/cronpilot-backend.mdc | 69 | 查询性能评估（强制 · 2026-08 追加） |
| .cursor/rules/cronpilot-backend.mdc | 90 | 时间列索引规范（强制 · 2026-08 追加） |
| .cursor/rules/cronpilot-backend.mdc | 113 | 数据库字段删除 / 迁移前置分析（强制 · 2026-08） |
| .cursor/rules/cronpilot-backend.mdc | 127 | 验证自主性原则（强制 · 2026-08） |
| .cursor/rules/cronpilot-backend.mdc | 147 | 新模板 / 新路由自检清单（强制 · 2026-08） |
| .cursor/rules/cronpilot-backend.mdc | 160 | 双渲染路径上下文一致性（强制 · 2026-08） |
| .cursor/rules/cronpilot-backend.mdc | 171 | 迁移脚本双后端兼容（强制 · 2026-08） |
| .cursor/rules/cronpilot-backend.mdc | 179 | 入库文案参与判定时禁止单向替换（强制 · 2026-09） |
| .cursor/rules/cronpilot-backend.mdc | 193 | API 返回结构变更标注（强制 · 2026-08） |
| .cursor/rules/cronpilot-backend.mdc | 201 | 模板兜底值语义化（强制 · 2026-08） |
| .cursor/rules/cronpilot-backend.mdc | 208 | Import 可达性验证（强制 · 2026-08） |
| .cursor/rules/cronpilot-backend.mdc | 220 | 下次执行 / 有效 crontab 必须与 APScheduler 同源（强制 · 2026-09） |
| .cursor/rules/cronpilot-backend.mdc | 229 | JS 动态 hidden input 命名冲突防护（强制 · 2026-08） |
| .cursor/rules/cronpilot-backend.mdc | 238 | JS keydown 可打印字符拦截规范（强制 · 2026-08） |
| .cursor/rules/cronpilot-backend.mdc | 246 | CDP 验证局限性声明（强制 · 2026-08） |
| .cursor/rules/cronpilot-backend.mdc | 255 | AJAX 响应字段名规范（强制 · 2026-08） |
| .cursor/rules/cronpilot-backend.mdc | 263 | 配置读取异常必须拒绝而非放行（强制 · 2026-08 安全审计教训） |
| .cursor/rules/cronpilot-backend.mdc | 273 | API 端点 scope 校验（强制 · 2026-08 Code Review R2 教训） |
| .cursor/rules/cronpilot-backend.mdc | 280 | scheduler 操作与 DB 事务顺序（强制 · 2026-08） |
| .cursor/rules/cronpilot-backend.mdc | 289 | BIGINT 时间戳列比较必须使用 hms 工具函数（强制 · 2026-08 R3 教训） |
| .cursor/rules/cronpilot-backend.mdc | 299 | API 端点角色权限校验（强制 · 2026-08 S-5 教训） |
| .cursor/rules/cronpilot-backend.mdc | 311 | API 创建/修改资源端点 scope 对齐（强制 · 2026-08 B-15 教训） |
| .cursor/rules/cronpilot-backend.mdc | 321 | 认证端点安全对等（强制 · 2026-08 B-13 教训） |
| .cursor/rules/cronpilot-backend.mdc | 332 | 文件路径必须使用绝对路径（强制 · 2026-08） |
| .cursor/rules/cronpilot-backend.mdc | 339 | 静态文档路由 |
| .cursor/rules/cronpilot-documentation.mdc | 7 | 文档规范 |
| .cursor/rules/cronpilot-documentation.mdc | 9 | 双格式（HTML + Markdown） |
| .cursor/rules/cronpilot-documentation.mdc | 24 | 同步命令 |
| .cursor/rules/cronpilot-documentation.mdc | 34 | 优化与文档顺序（强制） |
| .cursor/rules/cronpilot-documentation.mdc | 51 | 在线访问 |
| .cursor/rules/cronpilot-documentation.mdc | 56 | 文档交付链接（强制） |
| .cursor/rules/cronpilot-documentation.mdc | 68 | 规范变更记录 |
| .cursor/rules/cronpilot-documentation.mdc | 80 | 文档类型与落点 |
| .cursor/rules/cronpilot-documentation.mdc | 90 | 表述 |
| .cursor/rules/cronpilot-documentation.mdc | 100 | `doc/\_pending\_sync/` 与删除纪律 |
| .cursor/rules/cronpilot-edit-contract.mdc | 7 | 编辑与局部更新契约 |
| .cursor/rules/cronpilot-format-guard.mdc | 7 | 格式风格保留规则 |
| .cursor/rules/cronpilot-format-guard.mdc | 13 | HTML 可见结构与文案约束（追加 2026-07） |
| .cursor/rules/cronpilot-format-guard.mdc | 34 | 颜色约束（追加 2026-07） |
| .cursor/rules/cronpilot-format-guard.mdc | 40 | 管理端 UI 样式一致性约束（追加 2026-08） |
| .cursor/rules/cronpilot-format-guard.mdc | 60 | Redesign CSS 归属约束（追加 2026-08） |
| .cursor/rules/cronpilot-format-guard.mdc | 82 | Tooltip 分类规范（追加 2026-09） |
| .cursor/rules/cronpilot-project.mdc | 6 | CronPilot 项目总则 |
| .cursor/rules/cronpilot-project.mdc | 8 | 定位与仓库 |
| .cursor/rules/cronpilot-project.mdc | 14 | 技术栈约束 |
| .cursor/rules/cronpilot-project.mdc | 20 | 命名与协议（绿field，不做旧名兼容） |
| .cursor/rules/cronpilot-project.mdc | 27 | 需求编号与缩写（强制） |
| .cursor/rules/cronpilot-project.mdc | 34 | 工作方式（避免重复沟通） |
| .cursor/rules/cronpilot-project.mdc | 36 | 设计先行（强制 · 优化与功能开发） |
| .cursor/rules/cronpilot-project.mdc | 54 | 设计必备要素（缺一不可） |
| .cursor/rules/cronpilot-project.mdc | 68 | 前端页面对比 Demo（强制 · 2026-09） |
| .cursor/rules/cronpilot-project.mdc | 84 | 设计安全契约与抢跑半成品（强制 · 2026-09 OPT-P0-22） |
| .cursor/rules/cronpilot-project.mdc | 94 | Bug 修复复盘（强制 · 所有问题修复） |
| .cursor/rules/cronpilot-project.mdc | 161 | 复盘文档化（强制 · 2026-08） |
| .cursor/rules/cronpilot-project.mdc | 184 | 大文件修改前结构分析（强制 · 防「作用域误判」） |
| .cursor/rules/cronpilot-project.mdc | 202 | 表单交互变更影响分析（强制 · 防「全局守卫冲突」） |
| .cursor/rules/cronpilot-project.mdc | 222 | 策略变更影响分析（强制 · 防「策略断点遗漏」） |
| .cursor/rules/cronpilot-project.mdc | 242 | 浏览器端 DOM / CSS / JS 修改（强制 · 防「用户反复空验收」） |
| .cursor/rules/cronpilot-project.mdc | 265 | 交付闭环（强制顺序） |
| .cursor/rules/cronpilot-project.mdc | 286 | UI / 功能设计确认（在「设计必备要素」之上追加） |
| .cursor/rules/cronpilot-project.mdc | 302 | 优化验收（验证通过后再写文档） |
| .cursor/rules/cronpilot-project.mdc | 315 | 交付后可验证本地环境（强制 · 防「测过但用户无法验收」） |
| .cursor/rules/cronpilot-project.mdc | 334 | 大变更浏览器关键路径验证（强制 · 2026-07 追加） |
| .cursor/rules/cronpilot-project.mdc | 350 | Redesign 侧边栏角色权限回归（强制 · 2026-08 追加） |
| .cursor/rules/cronpilot-project.mdc | 356 | Redesign Mockup 逐节对照（强制 · 2026-08 追加） |
| .cursor/rules/cronpilot-project.mdc | 395 | 本地进程与热更新（强制 · 防「刷新无效」） |
| .cursor/rules/cronpilot-project.mdc | 424 | 优化后文档同步清单 |
| .cursor/rules/cronpilot-project.mdc | 436 | 设计变更后文档即时同步（追加 2026-08） |
| .cursor/rules/cronpilot-project.mdc | 447 | 删除功能全仓库引用搜索（追加 2026-08） |
| .cursor/rules/cronpilot-project.mdc | 457 | 禁止在中间整合文档中重复源文档数值（追加 2026-08） |
| .cursor/rules/cronpilot-project.mdc | 469 | GitHub Release 发布文案规范（追加 2026-07） |
| .cursor/rules/cronpilot-project.mdc | 476 | 路线图优先级（未明确要求不越级实现） |
| .cursor/rules/cronpilot-project.mdc | 485 | 测试 |
| .cursor/rules/cronpilot-project.mdc | 494 | 测试数据库隔离（强制 · 2026-08 system err 事故教训） |
| .cursor/rules/cronpilot-project.mdc | 510 | 测试文件中不应出现 from manage import |
| .cursor/rules/cronpilot-project.mdc | 514 | 颜色规范（强制） |
| .cursor/rules/cronpilot-project.mdc | 523 | 表单防重复提交（强制） |
| .cursor/rules/cronpilot-project.mdc | 532 | 版本一致性（强制） |
| .cursor/rules/cronpilot-release-deploy.mdc | 7 | 发布与部署流程 |
| .cursor/rules/cronpilot-release-deploy.mdc | 9 | 非 Docker 部署（标准路径） |
| .cursor/rules/cronpilot-release-deploy.mdc | 18 | 访问入口 |
| .cursor/rules/cronpilot-release-deploy.mdc | 26 | 发布检查清单 |
| .cursor/rules/cronpilot-release-deploy.mdc | 51 | GitHub |
| .cursor/rules/cronpilot-release-deploy.mdc | 57 | 生产安全 |
| .cursor/rules/cronpilot-release-deploy.mdc | 60 | 本地 / Docker 预览与进程 |
| .cursor/rules/cronpilot-testing.mdc | 7 | 测试质量与验收 |
| .cursor/rules/rbac.mdc | 7 | RBAC + Resource Scope 开发规范 |
| .cursor/rules/rbac.mdc | 11 | 范围声明 |
| .cursor/rules/rbac.mdc | 16 | 分层约定 |
| .cursor/rules/rbac.mdc | 28 | 允许改动白名单（Scope 相关追加） |
| .cursor/rules/rbac.mdc | 43 | 三角色与权限（勿增第四内置角色） |
| .cursor/rules/rbac.mdc | 62 | Session |
| .cursor/rules/rbac.mdc | 70 | 禁止事项 |
| .cursor/rules/rbac.mdc | 80 | 验收 |

[Markdown 版](agent-rule-consolidation-and-execution-efficiency-design-2026-11-20.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
