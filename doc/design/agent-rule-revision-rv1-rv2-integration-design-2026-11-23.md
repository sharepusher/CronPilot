# Agent规则RV1/RV2修订与整合设计 rev.1（2026-11-23）

> HTML 版：[agent-rule-revision-rv1-rv2-integration-design-2026-11-23.html](agent-rule-revision-rv1-rv2-integration-design-2026-11-23.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Agent规则RV1/RV2修订与整合设计

rev.1 · 2026-11-23 · 已明确确认，C0–C4规则修复验收完成

**确认门禁：**用户已明确确认C0–C4及§5精确文字整合；本轮修复验收完成，不commit。§1–§10保留确认时方案，实际状态与结果以§11为准；原提案数据保持原字节，授权原文另存。

## 版本记录

| 版本 | 日期 | 变更与状态 |
| --- | --- | --- |
| rev.1 | 2026-11-23 | RV1/RV2修订及精确文字整合获用户确认，按C0–C4实施并验收；原提案摘要/内容不回写，实际结果及七要素复盘见§11。 |

## 交付契约矩阵

| 对象/传输 | 调用方与认证边界 | 唯一性/信任责任 | 缺失/非法行为 | 结果与日志关联 | 浏览器及文档交付 |
| --- | --- | --- | --- | --- | --- |
| 旧账/旧overlay/历史文件，只读 | Reviewer/本地工具；不接业务账号 | 原migration+原9项overlay仍是既有义务唯一组合；新提案只管范围批准与整合来源 | 旧父指纹、字节或成员变化阻断；不回写历史求PASS | parent SHA与241件历史清单；旧FAIL/PASS不重签 | 新设计HTML/生成MD+双索引 |
| revision-plan.proposed.json，设计数据 | 用户Review后才可由实施代码固定摘要 | 不是自动批准文件；用户明确确认与固定摘要才是本轮准入依据 | 缺计划/空清单/换摘要/自签approved字段/父引用错均非零 | 提案SHA、确认原文、当前代码差量与候选指纹分开记录 | 精确后像.log和追加片段均可Review；本轮不启用 |
| AGENTS/README与9项规范输入，文件快照 | Agent/审查者；不改变mdc加载元数据 | 批准完整后像与精确规范集合，旧义务与并行段落保留 | 未知内容/新文件FAIL；路径/IO错误ERROR；运行可观察漂移ERROR | 逐文件path/type/SHA、集合前后差异、RV编号/精确原因 | 真实CLI/真实IO反例；不以标题/关键词代替差量 |
| T-EDIT与README并行追加，文字整合 | 仅审查规范文字和操作入口；无并行功能交付授权 | 精确观察片段+来源快照，不能把文字准入转为功能签收 | 新增未确认追加仍阻断；并行FAIL/未完成保持原状态 | 当前起点→已批准整合起点→最终候选，三者不混用 | 不代签smoke/角色/真实Docker/接口门禁阶段 |
| 专项CLI/结果与docs GET | 本地拥有新空输出；无网络/DB/应用导入 | 一次执行一个明确候选；临时副本使用同一提案且输出避开源根和原工作区 | 保留历史/输入拒写、symlink拒绝、排他所有权；原始失败不覆盖 | 规范验收、并行功能状态、文档展示分列；缺required不能PASS | HTTP200与字节一致、真实打开文档；纯文档不启业务应用 |

## 1. 问题、根因与设计边界

承接[独立审查rev.1](../qa/agent-rule-five-findings-independent-review-2026-11-23.html)的RV1/RV2（审查级别P2），补充[原R1–R5修复设计rev.1](agent-rule-five-findings-repair-design-2026-11-20.html)。原规范恢复与原台账不重做。本设计当前只写文档、提案数据、来源快照和索引，不修验证器、不修改生效规则或测试。

| 发现 | 已确认事实 | 行为层根因与修复目标 |
| --- | --- | --- |
| RV1 | verify\_agent\_rule\_repair.py:211–215跳过AGENTS/README正文差量；独立副本清空各入口仍PASS/0 | 将路径可变误当内容任意可变。目标是精确批准差量与完整后像，而非简单“不为空”或几个关键词。 |
| RV2 | run:269–287的glob只记开始集合；未登记mdc及audit后新增文件仍PASS | 把当次发现当作批准，并只复算旧路径。目标是批准集合、开始/结束重新枚举和固定分析快照。 |
| 整合阻断 | 原复验因T-EDIT非批准章节追加而FAIL；README也有两节并行内容 | 必须明确“哪些规范文字可纳入新起点”，不能删除追加、放宽原守卫或把148文件子集称完整工作树。 |

问题反例和既有16项运行已保留在原审查/修复证据中。源码字节未变，不为设计再次启动相同缺陷探针；确认后必须执行修复后的工具自身验收。具体方案依据已读取实际run/audit、入口、规则与并行来源，下面的CLI扩展和测试类均为planned。

## 2. 保全、信任链与批准对象

推荐新建范围修订层，保留原migration.json、obligation-clauses.log、9项migration-overlay.json、两轮独立审查、原设计/归档以及全部失败原件。此次[历史保全提案](../qa/evidence/agent-rule-revision-rv1-rv2-integration-design-2026-11-23/history-preservation.proposed.json)列241件既有原件及原证据树成员；缺件、改字节或未知增删均不能以重算摘要解决。当前设计轮258件读取来源保护见[design-inputs.json](../qa/evidence/agent-rule-revision-rv1-rv2-integration-design-2026-11-23/design-inputs.json)；它含当前工具与入口，设计轮全部不变，实施轮仅按§6白名单变更四个源文件，不能把“全部保护”误解为禁止已批准工具修复。

新增[revision-plan.proposed.json](../qa/evidence/agent-rule-revision-rv1-rv2-integration-design-2026-11-23/revision-plan.proposed.json)是**待确认设计数据，当前不生效**。提案摘要：`8d8449ccfe24e11f71401353638010286f377737e01014bdf056fb25ab6ecf89`。它固定原manifest/overlay父SHA、已观察整合字节、入口完整后像与规范清单。提案不复制整份迁移账，不维护第二份义务台账。新候选清单只记录实际运行输入，不得授予批准。

确认后保存用户确认原文/时间/提案摘要，验证器保留原source-baseline的固定SHA，并新增本提案的固定SHA与必需--revision-plan参数；先验摘要，再解析和核对父引用。缺参数不能静默回到旧不安全模式。不得接受调用者任传expected SHA、空保护清单或JSON中的approved=true作为授权；不得从运行时当前入口/规则即时生成期望值。本机代码和JSON不能提供平台级不可篡改批准，工具差量仍须Review；若修改被确认提案、入口后像或规范集合，须修订设计并重新明确确认，不能只换代码常量。

旧提案、旧批准与旧候选保留历史身份；本提案获确认只授权下列文字整合与RV修补，不授权任何commit、外部消息、CI/依赖安装或并行功能关闭。

## 3. RV1：入口批准差量与完整后像

以本轮观察的AGENTS和README完整原字节作为修改前置，保留原边界、触发定位、所有已有门禁和两节并行追加。正式文件当前不修改；精确拟议后像是Review附件：

- [AGENTS完整拟议后像](../qa/evidence/agent-rule-revision-rv1-rv2-integration-design-2026-11-23/AGENTS.md.postimage.proposed.log)：只追加一个RV修订入口段，不重复展开规范。
- [README完整拟议后像](../qa/evidence/agent-rule-revision-rv1-rv2-integration-design-2026-11-23/tests__README.md.postimage.proposed.log)：只修改“Agent规则五项修复复验”节，在原CLI中增加必需--revision-plan，并补批准/并行状态边界；其它节逐字不变。

| 入口 | 观察前像SHA | 批准后像SHA |
| --- | --- | --- |
| AGENTS.md | edc690e5a733643bf60812b11aedabf9dd8a21fbe730c6cc45b8811711d79090 | c824238319a638b5c24c7f9b8b0a78d46c48dfa2d06752b504142ec5088a0f28 |
| tests/README.md | 8c25c792b34962f0dcc10b6b41492d114fc0be59bd014175868e13d77391cc80 | c9e0b8d1ae53d07d76d8eb0455632d4bae81eb4ead55514fe1450377f38420cd |

实施前必须匹配观察前像，否则暂停该文件修改，审查新增差量，不覆盖回旧字节。最终CLI以原始字节校验完整后像，且复核实际差量只有上述准许操作；不以非空、标题、关键词或忽略空白判通过。空文件、删除旧义务、改任一范围外段落、重复追加、交换并行段落顺序或任意额外append均FAIL。中间施工状态可在当批测试临时后像中验证，但不能将前像或半更新入口认作最终整合PASS。生产入口没有“跳过入口检查”或任意更新预期值的开关。

## 4. RV2：批准文件集合、固定读视图与结束复核

本次现行规范批准清单恰为root AGENTS及.cursor/rules下8个现有mdc；root AGENTS使用上述最终后像SHA，其余8件保留当前已审字节（包括精确T-EDIT追加），**不编辑任何mdc**。全部文件名与摘要列于提案。规则树须递归枚举所有目录条目，不只glob当前层\*.mdc；新后缀、隐藏文件、子目录规则及大小写变体都不能借筛选逃过集合核对。相关源路径祖先上的额外AGENTS（scripts/tests/.cursor等）当前期望不存在，出现则作为新适用指导阻断并审查；历史证据中的规则文本是数据，不当作现行规范加载。这是明确的规范作用域，不声称扫描全仓所有潜在配置。

| 阶段 | 行为与结果 |
| --- | --- |
| 准入 | 读取已固定摘要的提案与原历史manifest；枚举实际文件/目录条目、原始相对路径、常规文件类型、真实字节与SHA。与批准集合及内容逐项比较；未批准新增/删除/重命名/内容改写FAIL，符号链接/越界/枚举失败/非普通类型ERROR，不静默跳过。 |
| 采集与分析 | 相关源一次读取到本次拥有的只读快照/内存；lstat前后和读取结果核对。audit、目标正文、源/overlay核对消费该固定视图，不在途中再次glob并读另一时态的规则。工具/测试/计划/旧账/夹具等实际依赖同样纳入候选指纹，但运行清单不自动批准它们。 |
| 结束 | 重新从同一批准发现域枚举集合、类型及字节，比较完整开始/结束映射，不能只遍历原paths。可观察的新建、删除、重命名、移动、同名换型或字节变动均整轮ERROR/非零，覆盖先前暂得的PASS；保留现场与精确差量，下次用新输出目录。 |
| 结果边界 | 保留现有R1–R5原子义务与父账/正文核对，新增入口/集合结果。PASS仅指已确认规范与本次工具候选，不能将code lint或稳定指纹升级为独立语义批准。规则集合初始就未知为FAIL，期间变化为ERROR，IO/路径错误为ERROR。 |

开始/结束扫描不是全文件系统原子快照，也不承诺捕获所有修改后立刻复原的瞬时事件；固定内存视图确保途中出现的未知规则不会进入语义分析。关键持存变更必须通过真实边界IO反例检出。不建设文件监视后台、通用规则推理平台或审批服务。工具本身可被本机编辑的风险按代码Review与守卫失活校准处理，不以自签快照消除。

输出继续新/空、无符号链接、排他所有权和输入不相交。临时source-root不能使原工作区历史树失去保护：输出既不得落本次源根，也不得落提案绑定的原工作区或其历史树；原工作区根迁移需重新核对保护定位。原始结果仍先落仓库外拥有目录，再按原字节归档，不写旧证据。

## 5. T-EDIT与README并行追加：审查范围和具体整合起点

| 层次 | 固定对象 | 可声明/不可声明 |
| --- | --- | --- |
| K0 历史起点 | 原G1–G4账、R1–R5的9项overlay及132件原冻结清单 | 保留历史来源；不得重算/覆盖来承认新追加。 |
| K1 旧隔离候选 | 原owned-candidate.tar.gz的148文件规则审计子集；归档SHA已由提案绑定 | 只作旧本轮差量证据，不是完整工作树，不把16项PASS重签为当前整合通过。 |
| K2 本次观察 | design-inputs记录的当前root AGENTS、8mdc和完整README；与K1差异为T-EDIT及README两节 | 保留真实工作区追加；本次没有批准或迁移并行实现。新增外部变化不能自动进入K2。 |
| K3 拟整合起点 | K2的8mdc原样（含T-EDIT）+两个精确入口后像+确认后本轮工具/测试修复。规范文件/后像期望由提案固定；实际工具候选字节在C3定格 | 只在用户确认本设计和提案后准入。C3产生实际候选清单并绑定提案；开始/结束稳定和完整专项全部满足后，才有该候选的规则修复PASS。 |

本次拟纳入的文字差量仅为：T-EDIT完整既有编辑保护正文后的三项P2防护段；README中“接口门禁第一批（独立组件）”与“三项P2资源防护（2026-11-23）”两节。精确追加片段和K1→K2前后SHA见提案parallel\_text\_integration；新增入口改动为K2→K3另一层，不混算。无权接管并行代码、改写它们的报告或清除工作区其它改动。

| 追加 | 本次必须审查 | 已读取来源与当前边界 | 整合准入结论（拟议） |
| --- | --- | --- | --- |
| T-EDIT资源防护 | 原编辑范围保护原字节保留；日志零泄漏/无关线程、原ID缺席/替身删除、真实SIGTERM/SIGINT与退出码/cleanup三组义务不丢，README定位确实存在；与T01/T04无较弱覆盖 | three-p2-repair-design-2026-11-20与authorization记录其已有确认；交付页仍明确“尚未整体签收”，B3尚欠完整矩阵与真实补证；读取快照已冻结。 | 可按精确文字作为未来强制规范纳入，不据此签收并行功能。外部批次的欠验收继续由其原状态阻断。 |
| README接口门禁 | 只保留已实现的4组件命令与依赖定位，不把后续统一阶段/CI/HTTP/下线计划认作现行命令；核对报告边界和stage\_authorized=false | api-gates-automation-design及B1 summary记录61项组件PASS，但真实export仍FAIL且stage\_authorized=false。 | 仅纳入现行入口与边界文字；真实缺文档缺口和后续未实现阶段不豁免、不代签、不推进。 |
| README三项资源防护 | 命令模块/参数定位存在；真实Docker只用已有不可变镜像、新空输出与本次拥有子进程，不pull/接管；取消内ERROR与外校准PASS不能混为正常成功 | 与三项P2源设计及现行README逐项对照；不从几份结果摘要推定当前全部source同候选已验收。 | 保留要求和未完成边界，功能真实验收仍由所属任务按当前源码执行。 |

确认本设计若获用户认可，授权的是**这些精确规范/入口文字纳入K3与RV修补**，不是“并行任务全部交付”。文字兼容性和引用成立才能消除规则工具的T-EDIT来源阻断；独立功能FAIL/NOT\_RUN仍原样记录。最终报告分列rule\_repair\_acceptance、parallel\_delivery\_observations及document\_checks，绝不把并行export FAIL改为PASS。若用户只确认RV修补而未确认整合范围，则只完成修补候选验收，当前工作区整合仍不签收。

## 6. 最小修改范围与交付义务

| 路径 | 确认后允许的改动 |
| --- | --- |
| scripts/verify\_agent\_rule\_repair.py | 新增固定计划/历史清单准入、精确入口后像/差量、递归规范清单与结束重扫、固定分析视图、具体状态原因；保留原写入安全与R1–R5语义核对，不加应用导入或外发。 |
| tests/test\_agent\_rule\_repair.py | 保留当前16项独立价值回归和两项守卫关闭校准；新增本矩阵。源码超过300行须按P11先AST结构/作用域检查。 |
| AGENTS.md、tests/README.md | 仅实施附件的精确后像变更，保留所有其它原字节和并行段落。缺前像时暂停并审差量，不重置文件。 |
| 本设计/生成MD/双索引、新设计证据的implementation目录 | 登记明确确认、实际候选/日志/归档与同批七要素复盘；提案和历史清单原字节保留，不生成第二份全量迁移账。 |

不改任何mdc、产品Python/模板/JS/CSS/DB/配置、现有CI/runner/术语/图片/UI/后端门禁、依赖或Release，不修改并行资源/接口工具与测试、源设计和进度页。无产品前端可见变更，不需要产品Before/After Demo。若实现发现必须改上述范围或后像文字，先修订再确认。原Seed admin、缺版本Session失效、Scope/范围外编辑保护等规范及原真实浏览器/双后端义务全部保持。

第三方应能拿到新候选清单/原字节归档、精确命令/解释器、父引用和层级说明复现。仅在本次拥有临时副本删改文件做负控，不触碰真实规范或历史证据；失败/取消保留现场，禁止无条件轮询重启同一验证。

## 7. 分批、准入与唯一状态

| 批次 | 内容 | 当批验收与继续条件 |
| --- | --- | --- |
| D0 本轮 | 设计/提案/来源快照与文档登记 | 只做文档门禁、HTTP/浏览器和258件来源未改；停在待Review，不跑新实现。 |
| C0 确认后 | 记录确认原文与提案SHA；核对K2前像、规范集合、241件历史及工作区归属 | 任一相关字节/集合变化先查新差量，不能自动换起点或将用户确认泛化。并行状态只读观察不重签。 |
| C1 RV1 | 先入口清空/旧义务删改负控，后实现精确差量/后像及必需计划参数 | 入口正负控与计划篡改反例实际满足；按临时拟议后像测试本批，未完成RV2/整合仍NOT\_RUN/FAIL，不签整体。 |
| C2 RV2 | 先未知/嵌套/晚到文件反例，后固定输入集合、快照分析、结束重扫及两层漂移结果 | 真实CLI未知文件FAIL、真实边界持存变更ERROR；guard失活校准不得被无关异常满足。保留原输出安全全矩阵。 |
| C3 明确整合起点 | 在前像匹配后仅应用两入口后像，原mdc/T-EDIT与并行README不重写；形成K3实际规范审计候选 | 清单绑定提案和实际工具/测试/解释器/依赖，源范围完整可还原；区分规则子集与完整工作树，当前实际规则与候选逐件一致。 |
| C4 完整验收/复盘 | 同一最终候选执行原16项+新增全矩阵、真实CLI、Ruff、文档/范围与表清单检查，落库七要素 | 全部本轮required实际PASS后才关闭RV1/RV2；并行功能状态另列，缺项不代签；同一候选有效证据复用，改变依赖才重跑；不commit。 |

同批复盘按定位/行为根因/测试漏洞/实际最小修复/防护真实结果/同类排查/新增可复现预防措施记录，使用本设计实施节。当前只是方案，不伪造修复结果。唯一执行状态见§11，不维护另一份进度台账。

## 8. 逐项验收方案

| 义务 | 正控/负控或故障输入 | 必须断言的结果 |
| --- | --- | --- |
| E1 / RV1正控 | 两入口恰为批准完整后像；其它内容与K2完全相等 | 逐文件后像及准许操作匹配，实际CLI PASS；临时施工前像不能冒充最终完成 |
| E2 / RV1负控 | 分别清空AGENTS/README；删除旧边界、门禁命令或一段并行文字；改范围外段落、空白、顺序；重复追加 | 精确entry\_content\_unapproved:<path>或等价结构化原因，FAIL/非零；历史与输入无副作用。不能用任意异常/其它章节失败充当检出 |
| E3 / 计划信任 | 缺--revision-plan；空/坏JSON、篡改expected SHA/集合/批准字段、换父引用；同时把当前空入口当新预期 | 未匹配已确认固定摘要先拒绝，非零；改本机JSON不授予批准；原manifest pin和原overlay/历史文件仍匹配 |
| S1 / RV2初始集合 | 批准9文件及祖先指导集合；负控新增顶层/嵌套/隐藏/其它后缀/大小写规则；删/重命名/移动，出现额外适用AGENTS | 合法正控PASS；未登记集合/内容FAIL且列精确增删改项，枚举/路径/类型错误ERROR；不能只按标题或后缀过滤 |
| S2 / RV2运行漂移 | 在实际采集/语义边界后新建规则文件，或删/改名/同名换型/改字节；开始集合也记录合法目录 | 结束重枚举发现持存漂移，ERROR/非零，覆盖暂得PASS；新文件必须出现在变化证据，不能仅旧paths相等即绿 |
| S3 / 固定视图与校准 | 分析只消费开始只读快照；关闭未知集合拒绝或结束重扫；制造与目标无关异常 | 反例识别目标守卫失活并使校准失败；无关异常为ERROR而非负控PASS；固定快照不吸收途中未知规则，声明瞬时复原观测限制 |
| I1 / 精确并行整合 | 相同T-EDIT/README追加及来源快照；负控另加一句、更改任一旧编辑保护/并行约束或引用到未实现的统一阶段命令 | 只有提案精确文字可进入K3；未知差量继续FAIL，不用通配白名单；旧原件不改，功能stage/缺口仍独立非PASS |
| H1 / 旧义务/历史/写入安全 | 原账183项、9项overlay、R1–R5规范、241件旧证据；原新空/并发/IO/两项guard校准全矩阵 | 未被本批授权的规范/原件字节及成员不变；原门禁零削弱；历史目录/原工作区/临时源根/symlink/非空输出全部拒写 |
| F1 / 最终同源 | 原16项+新增矩阵、真实CLI、实际规范文件集与入口后像、Ruff/文档/工作区差量、缺项和NOT\_RUN | 同一K3候选完整required PASS；结果与源码前后集合/内容一致，原始失败保留；无关并行改动/产品功能未纳入本轮PASS |

新增测试类名称拟为TestRevisionEntries、TestNormativeInventory、TestApprovedIntegration，落既有专项测试文件。以真实生产CLI/函数和文件IO为对象，不复制判断器自证；并发/窗口场景采用有界进程或确定性边界注入并标层级，不依赖反复sleep。所有负控必须精确匹配原因、阶段和无写入副作用。若更早的精确范围守卫替代旧错误码，只可有据更新该用例的明确断言；不得改成“任意非零/任意FAIL即通过”，不得删除原16项或降低断言以凑绿。

## 9. 可执行入口、结果与证据边界

**以下为确认后planned命令，当前脚本尚不支持--revision-plan；本轮不执行。**新参数缺失必须非零，不提供旧不安全旁路。工作区根及计划路径须在C0复核。

```
.venv-py311/bin/python -m unittest tests.test_agent_rule_repair -v
.venv-py311/bin/python scripts/verify_agent_rule_repair.py --source-root /Users/summer/projects/opensource/CronPilot --preservation-manifest /Users/summer/projects/opensource/CronPilot/doc/qa/evidence/agent-rule-five-findings-repair-design-2026-11-20/source-baseline.json --overlay /Users/summer/projects/opensource/CronPilot/doc/qa/evidence/agent-rule-five-findings-repair-design-2026-11-20/implementation/migration-overlay.json --revision-plan /Users/summer/projects/opensource/CronPilot/doc/qa/evidence/agent-rule-revision-rv1-rv2-integration-design-2026-11-23/revision-plan.proposed.json --output-dir /private/tmp/cronpilot-rv-revision-final-new-empty
.venv-py311/bin/ruff check app/ scripts/verify_agent_rule_repair.py tests/test_agent_rule_repair.py
```

最终可使用原工作区或可还原的拥有审计副本，但实际规范输入必须对应同一已确认K3，不再为凑PASS剔除已确认T-EDIT/README追加。输出先在仓库外新目录，原始日志/成员SHA归档到新implementation；旧结果不覆盖，重试换路径。文档门禁在设计轮和最终交付各执行自身当前输入：

```
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
.venv-py311/bin/python scripts/check_terminology.py --check
bash scripts/check_pending_sync.sh
.venv-py311/bin/python -m unittest tests.test_check_doc_completeness -v
```

测试结束按现行规范只读核对开发库表清单。纯规则/工具且本轮不改产品，无产品重启/全量smoke/真实Docker义务；不代表这些原有验收被撤销。不得因为并行README有安装命令就安装依赖或执行其它任务的未授权阶段。

## 10. 风险、备选与回滚

- 只要求入口非空或关键词会保留RV1，故选精确前后像；只允许所有append会接纳弱化例外，故不采用。
- 完全按当时glob学习规范会保留RV2；仅比较旧路径不能检测新文件。选批准清单+快照分析+结束重扫，不建设高成本常驻监视器。
- 本机固定摘要不是外部审批系统；变更工具代码/常量仍需审查，不能让候选自批准。父/后像变动需要重新确认，不重算原历史。
- 并行进展页可能继续演变：本提案保留读取时快照，不阻止他人工作；相关规范/入口字节若变化则当前K3计划失效，审查差量后再定起点，不覆盖他人内容。
- 回滚仅撤销本轮四个源文件有归属差量，保留全部新旧证据；不reset/checkout整文件。回滚工具安全能力时停用该准入入口并标未关闭，不能恢复已知误报的旧旁路。原规范与并行追加始终保留。

## 11. 当前执行状态、逐项验收与七要素复盘

**2026-11-23：C0–C4已完成；RV1/RV2及获准K3规范文字整合的本轮验收PASS，未stage/commit/push。**用户明确批准原文与提案摘要见implementation/confirmation.log。当前AGENTS/README已应用批准的完整后像，全部mdc原样；当前工作区直接复验不再因已批准T-EDIT追加阻断。§1–§10为保留的确认方案，本节为唯一实际执行状态。

原revision-plan.proposed.json仍保留设计时pending/PROPOSAL字段，未改成机器自签批准；实际授权来自本会话明确确认与代码固定摘要8d8449ccfe24e11f71401353638010286f377737e01014bdf056fb25ab6ecf89。工具/候选报告不能授予批准。旧CLI缺计划已拒绝，不存在静默回退。

| 义务/批次 | 实际修复与边界 | 真实验收 | 证据 |
| --- | --- | --- | --- |
| RV1 / C1 | 固定用户已确认提案；两个入口完整后像与精确差量核对；必需--revision-plan，缺失不能回退旧模式 | 4项入口定向PASS；最终30项含清空/改字节/未批准追加/缺计划/篡改/附件指纹正反控；额外CLI拒绝旧Seed边界删除、日志门禁删除、重复批准段落及并行章节换序。 | full-physical-final.log、additional-physical-final.tar.gz、两个approved.diff.log；真实CLI/文件IO层 |
| RV2 / C2 | 递归发现全部规则树条目与额外适用AGENTS；固定字节视图；结束重新发现集合/类型/内容，初始范围不符FAIL、期间漂移ERROR | 5项集合定向及最终30项PASS；顶层/嵌套/隐藏/大小写/其它后缀/指导入口拒绝；晚到/删除/改名/换型/改字节ERROR；关闭集合和结束守卫校准检出。 | full-physical-final.log、k3-physical-final.tar.gz；确定性边界IO与进程CLI分别声明 |
| K3 / C3 | 现工作区两个入口逐字匹配已批准后像；全部8mdc原样，T-EDIT仅精确追加被接纳 | 现工作区直接CLI PASS；无需从候选排除T-EDIT/README。267输入文件、规范集合前后相同；proposal原字节保持固定摘要。 | candidate-manifest.json、k3-physical-inputs.tar.gz；规则审计子集不是完整工作树 |
| 历史/旧义务 H1 | 241历史文件/成员、原manifest、迁移账183项与overlay9项保留；原16项全部保留，未改现有强制门禁 | 完整30项零跳过；旧R1–R5语义函数断言和早期范围拒绝均验证；真实历史/新空输出/并发/异常/输入漂移及原两项guard变异保留；新增实际大小写目录别名CLI拒写，按物理目录身份保护原工作区。 | semantic-and-scope-review.log、full-physical-final.log、scope-review.json |
| F1 / C4 | 同一当前K3代码执行完整专项、真实CLI、额外6反例及Ruff；文档与表清单核对独立记录 | 30项PASS、额外6向量PASS、CLI PASS、Ruff app/和两文件PASS；文档/展示结果见validation.json；不代签产品和并行功能。 | 原始失败、首轮/最终输出与逐成员SHA均保留，不commit。 |

### 复盘：入口批准与规范输入集合漏检

| 七要素 | 实际内容 |
| --- | --- |
| ①定位 | RV1在旧audit对非mdc入口continue、RV2在旧run仅记录glob结果/复算原paths；独立审查两项P2的真实反例与源位置保留。新load\_revision/check\_entries/check\_norms/discover\_norms/collect/run及四文件差量可定位。 |
| ②根因 | 将“允许修改路径”误作任意内容批准；将“当前发现集合”误作已批准集合；分析阶段重新读文件与结束只算旧路径，无法保护新输入。并行文字准入与功能签收曾缺少独立界线。 |
| ③测试漏洞 | 原16项没有AGENTS/README清空、未登记/晚到规范和精确并行整合反例；首轮新测试英文变异词不存在，及旧账错误码期望指向较晚守卫，均由测试先失败暴露。真实原始失败留档，不改成任意非零就PASS。 |
| ④实际最小修复 | 仅验证器/既有测试文件、AGENTS/README四个源文件和本文/索引/新证据；规范mdc、旧台账/overlay/全部历史和并行代码未改。固定提案与完整后像、递归集合/快照/结束重扫，T-EDIT按精确追加整合，不放入通配白名单。 |
| ⑤新增防护与结果 | 原16项身份全保留，完整30项零skip通过；4项入口、5项集合及5项整合方法均纳入完整套件，另6个实际CLI反例通过。实际工作区CLI与267输入前后稳定；Ruff及文档/范围/表清单各层记录，均不代签产品层。 |
| ⑥同类模式排查 | 核对全9个规范文件、相关祖先AGENTS、所有输入采集/语义读取/结束指纹点；audit与overlay均使用拥有只读字节视图。AGENTS/README完整后像包含全部旧义务/并行段落；241历史集合与原件未变；工作区C0与最终差量按归属另核对。实现Agent自查不是外部独立Review。 |
| ⑦新增可复现预防 | TestRevisionEntries、TestNormativeInventory、TestApprovedIntegration和额外真实CLI向量固定本次漏洞；生产main强制固定摘要的revision-plan，入口/规范不从候选自学。按更新后的tests/README两条命令复现；禁止原危险复验脚本和旧CLI无计划旁路。 |

**并行功能未代签：**§5读取时的接口导出FAIL、stage\_authorized=false及三项P2尚未整体签收原义保持；这些是有指纹来源快照的观察，不宣称并行任务当前所有能力已验收。本次只纳入精确规范/入口文字；不改它们的代码、测试、源设计或进度页，也不启动产品/真实Docker补证。规则验收PASS不是API/资源/发布/部署放行。

原迁移账183条、原9项增量勘误及49源行/59核对单元仍保留；不是另建一份全量台账。K3归档的267文件为规则审计依赖子集，不是完整工作树。CLI run\_id=`25ec74b5-88a9-45c8-9d32-93205e811e93`，规范集合和全部267输入前后相同；当前实际规则和工具对应这个候选，没有再去掉获准追加求绿。

证据：[逐项结果与范围摘要](../qa/evidence/agent-rule-revision-rv1-rv2-integration-design-2026-11-23/implementation/validation.json) · [完整30项原始日志](../qa/evidence/agent-rule-revision-rv1-rv2-integration-design-2026-11-23/implementation/full-physical-final.log) · [原始归档与成员SHA](../qa/evidence/agent-rule-revision-rv1-rv2-integration-design-2026-11-23/implementation/archive-index.json) · [K3候选清单](../qa/evidence/agent-rule-revision-rv1-rv2-integration-design-2026-11-23/implementation/candidate-manifest.json) · [义务与差量自查](../qa/evidence/agent-rule-revision-rv1-rv2-integration-design-2026-11-23/implementation/semantic-and-scope-review.log) · [失败、重试与执行边界](../qa/evidence/agent-rule-revision-rv1-rv2-integration-design-2026-11-23/implementation/execution-boundary.log)。文档门禁、HTTP字节、浏览器与表清单的实际结果独立记validation.json；不把代码通过升级为所有层验收通过。

预览使用5002纯文档服务，无需登录；本轮不启动或重启业务应用。按当前tests/README中的完整命令运行，新输出目录不得复用。所有实际失败均保留，最终源/输入变化才重跑对应义务，不为汇报措辞反复执行。

[Markdown 版](agent-rule-revision-rv1-rv2-integration-design-2026-11-23.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
