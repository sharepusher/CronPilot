# Agent规则RR1/RR2来源绑定修订设计 rev.1（2026-11-23）

> HTML 版：[agent-rule-rr1-rr2-source-binding-revision-design-2026-11-23.html](agent-rule-rr1-rr2-source-binding-revision-design-2026-11-23.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Agent规则RR1/RR2来源绑定修订设计

rev.1 · 2026-11-23 · 已明确确认，D0–D4修复验收完成。

**确认门禁：**用户已明确确认本设计rev.1 D0–D4并完成本轮工具修复验收；不commit。§1–§9保留确认时方案，实际逐项证据和七要素见§10；此前精确规范整合、原计划/台账和历史继续保留。入口：[推荐方案](#solution) · [逐项验收](#acceptance) · [唯一执行状态](#state)。

## 版本记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| rev.1 | 2026-11-23 | 针对独立审查RR1/RR2两个P2首次正式修订：绑定实际消费overlay；统一批准元数据字节、解析与快照；保留全部原规范、原账与历史。 |

## 交付契约矩阵

| 对象/传输 | 调用方/认证边界 | 唯一性与信任责任 | 缺失/非法行为 | 结果/日志关联 | 验收与交付 |
| --- | --- | --- | --- | --- | --- |
| --overlay、本地文件 | CLI/run调用者；无业务账号 | 只接受源根内固定批准原件路径，消费其批准快照字节；副本不是批准 | 替代路径即使同字节也ERROR/2；固定路径不符原批准SHA为FAIL/1；路径/IO错误ERROR/2 | 规范化相对路径、批准/实际SHA及精确原因；不记录凭据 | 实际CLI正反控，HTML/生成MD/双索引 |
| manifest、revision-plan、history清单 | 验证器内部引导；不接收调用方自签批准对象 | 每个对象一次语义字节采集，hash与解析共用该字节；快照与消费来源绑定 | 初始非法元数据ERROR；引导后持存变化ERROR；无即时重学、自动重试或静默回退 | 元数据路径/hash、引导与快照一致性；结束观测另外记录 | 真实生产函数/文件IO边界、无关异常校准与同字节重放 |
| 规范树/入口/旧账与历史 | 只读源根；根可为原仓库或拥有临时副本 | 原固定提案、父指纹、精确后像与规范集合不换；原migration+overlay组合不变 | 未知变化继续拒绝；不以复制件替代旧父项、不重算历史求绿 | 全部依赖及规范树前后集合/类型/字节，候选不是批准 | 原30项+新增专项完整矩阵；不代签产品功能 |
| 结果输出与文档GET | 新/空且本次拥有输出；文档预览无需登录 | 输出在源根及原工作区外，旧证据只读；来源/语义/展示分层 | 历史树、输入重叠、别名、symlink、非空/并发输出原守卫保留 | 原始失败、run\_id、代码/解释器/依赖和归档SHA | HTTP200/本地字节+真实打开文档；用户明确要求后才commit |

## 1. 问题、根因与已核实起点

权威输入为[RV1/RV2独立审查rev.1](../qa/agent-rule-rv1-rv2-independent-review-2026-11-23.html)及其原始探针；上一[RV1/RV2整合设计](agent-rule-revision-rv1-rv2-integration-design-2026-11-23.html)与全部实施事实保留，不把新发现回写为旧运行未发生。

- **RR1 / P2：**当前verify\_agent\_rule\_repair.py:429–430只要求传入overlay位于根内且存在；:208–209校验固定父文件，:416–417却消费调用方传入另一文件。根因是“验证批准原件”和“实际消费对象”未绑定。真实CLI仅替换另一文件中的interpretation仍PASS，原父项并未改变。
- **RR2 / P2：**:68–78、90–102先digest再read\_text，:177–196重新采集字节；:203–215缺快照历史清单与固定摘要的核对。根因是元数据hash、解析及候选快照取自多次读取，缺少跨阶段同源关系。持存追加换行可先PASS、同字节重跑却ERROR，不能用“瞬时复原不保证”解释。

本方案写入前已阅读上述实际函数、现有30项测试及README入口，未凭API印象设计。当前两入口后像与8mdc仍匹配原批准计划；原迁移183项、9项overlay、49源行/59核对单元及174继承条目保持。原241件历史字节/集合和后续RV设计/实施/审查证据合计371件来源已单独只读记录，覆盖6个证据树及相关旧文档；数字仅是设计起点，不当作新增产品测试数。

## 2. 不变量与批准范围

1. 消费overlay必须同时满足**批准路径身份+批准字节**，不得只让另一个原件通过pin。允许拥有克隆中的相同固定根相对路径；不允许另一路径的同字节复制件、硬链接名、大小写别名或symlink代替。绝对路径中的点段按现有no\_symlinks的绝对化处理，正常源根路径与该固定相对路径相等才准入。
2. manifest、plan、history清单的语义对象只能由**同一份已验hash的拥有字节**解析；该字节是候选view对应项，分析期间不重新读盘解析、不从调用方可变对象更新批准内容。
3. 引导、初始采集、语义分析与结束重扫形成一个显式验证区间。引导之后的可观察持存变更必须ERROR，即使最终语义分析使用旧的合法快照。结束观测保留；不声称原子文件系统事务、检测采样间瞬时复原或结束后变化。
4. 原MANIFEST\_SHA、REVISION\_SHA、history清单pin与父overlay SHA不变；原提案pending/PROPOSAL字样不改。用户确认本设计授权修复工具，不重新授予规范或历史内容变更。
5. AGENTS/README完整后像、9个规范输入、T-EDIT精确追加和所有强制验收保持；本设计不放宽EDITABLE、不批准新的并行文字、不代签并行接口或资源功能。
6. 来源合法与语义合法均是必需条件。新增来源守卫不能删除原R1–R5/overlay人工勘误机械核对；机械通过仍不是独立语义证明。

## 3. 推荐方案与取舍

### 3.1 RR1：由已批准父项绑定唯一消费overlay

保留必需--overlay参数及原命令，新增唯一规范相对路径标识：`doc/qa/evidence/agent-rule-five-findings-repair-design-2026-11-20/implementation/migration-overlay.json`。参数绝对化与无symlink检查后，必须等于source-root下这个路径。不能从候选JSON学习路径，也不能在根内任找内容看似合法的文件。该路径必须已存在于原固定plan.parent\_sha256，预期SHA为`52b8a840c65574f8481ad769020f2f383938ae098d3a4c3de419fcc6a05cf0d4`。

验证与audit消费同一个已绑定view键及字节。现有固定路径内容篡改仍按原revision\_parent\_fingerprint原因FAIL；路径替换为overlay\_location前置错误，ERROR/2。报告明确实际消费的路径和SHA，可用它与父项直接比对；不能仅写“父引用通过”。不接受参数指定另一路径后悄悄忽略它继续消费原件，因为这会掩盖调用者错误。

备选“允许同字节替代文件”不采用：虽能固定内容，仍增加身份/来源解释与别名策略，并非本轮必要能力。删除--overlay参数也不采用，避免破坏现行入口。原overlay人工解释、验收和目标正文内容一律只读。

### 3.2 RR2：受信字节引导、解析与快照共源

消除批准元数据的digest(path)+json.loads(path.read\_text())分离读取。沿用现有read\_regular的路径/类型/读前后stat防护，获取拥有bytes后，对该bytes计算hash并解码/解析，解析过程不再接收磁盘路径。引导对象记录固定相对路径、原字节、批准SHA及解析对象；嵌套数据不得由外部可变引用注入或被分析阶段更新，可采用递归只读表示，或等价的私有隔离与消费前一致性断言，实施须用测试证明。

| 引导顺序 | 批准来源 | 约束 |
| --- | --- | --- |
| 固定manifest路径→拥有字节→hash→解析 | 原MANIFEST\_SHA=`8a51e032d18decb2805bbbd338c9be01dd99ca598d5f68866047ac4d997b1419` | 保留原partition/coverage/schema含义；不能以当前文件重新生成预期hash |
| 固定revision-plan路径→拥有字节→hash→解析 | 原REVISION\_SHA=`8d8449ccfe24e11f71401353638010286f377737e01014bdf056fb25ab6ecf89` | 原CLI必需参数保留；批准字段或内容变化仍拒绝，不自签approved |
| 由已验证plan定位history清单→拥有字节→hash→解析 | plan.history\_preservation.sha256=`eb527951ab6d7c4eec42d60ff60514558e68e5a3ba25a0462fcce445070d89e6` | 源路径仍经source\_path；保留文件数、根成员及全部历史原件检查 |
| 固定父overlay→初始拥有view字节→批准hash→解析 | 3.1的固定父项 | hash校验与check\_overlay使用同一view字节，不能传另一可变解析件 |

引导先解决依赖集合的来源，随后collect收集规范树及全部旧依赖。初始view中的三份批准元数据必须等于引导字节：可将受信字节植入view并在初始采集验证磁盘一致，或采集后逐字比较再消费；不得重新解析新字节、重新建立受信上下文来掩盖漂移。快照校验需显式包括history清单SHA，不能仅假定引导时验过。引导对象的路径、hash、解析来源与view一一对应，任何不同都在语义消费前阻断。

结束重扫必须**独立读磁盘**重枚举规范集合/类型/字节、历史成员及所有依赖，包含这三份元数据和实际消费overlay；不能复用引导缓存填充“结束观测”。只比较固定批准的历史/manifest路径，不根据漂移后的JSON去学习新根、新白名单或缩小采集范围。分析只消费初始拥有view，结束观测只用于检测变化，不回灌分析对象。

“一次读取”指一次**用于批准和解析的语义字节采集**，不是禁止为漂移检测再次读取；后续读取只能验证一致性。初始采集/结束观测遇到缺失、symlink、类型、读取异常仍ERROR，不把无法完整采集当作一致。不引入常驻监视器、sleep轮询、重试至绿或任何新依赖。

### 3.3 结果与异常的明确边界

| 场景 | 状态/建议原因 | 写入与消费 |
| --- | --- | --- |
| 正确固定路径、合法元数据、全部输入稳定且原语义检查通过 | PASS/0；RR1/RR2均有独立结果字段 | 新拥有输出；消费来源与before/after可追溯 |
| 替代overlay路径（含同字节复制/另一硬链接名） | ERROR/2，overlay\_location；symlink按原symlink\_path | 预检拒绝在输出首次写入前，不能继续审另一原件 |
| 固定overlay路径但字节不等于批准父SHA | FAIL/1，保留revision\_parent\_fingerprint:<path>或同等精确旧断言 | 不得check\_overlay后以结构合法转PASS |
| 初始manifest/plan/history清单非法或pin不匹配 | ERROR/2，保留manifest\_fingerprint / revision\_plan\_fingerprint / history\_manifest\_fingerprint | 不解析未批准内容；原CLI缺参数依旧拒绝 |
| 引导完成后、初始采集前元数据持存变更 | ERROR/2，authority\_changed\_during\_capture:<path>等精确原因 | 不消费新解析件，不重学；尚未拥有输出则仅留stdout原件与外层采集证据 |
| 分析期/结束采集元数据、overlay或其它输入漂移 | ERROR/2，inputs\_changed\_during\_run或精确读取/类型原因 | 覆盖暂得PASS，保留原审计原因；已有拥有输出须记ERROR及可取得的变化证据 |
| 异常与guard校准 | 无关异常ERROR，不能记负控PASS；禁用目标守卫必须被对应拒绝判定检出 | 原非空/并发/路径/历史树与输出故障矩阵保留 |

状态分类不以任意非零替代指定原因。若实现需改变现有特定错误码/原因，先按同一目标与阶段证明等价并在本设计实施节登记，不能下调原断言。所有预期失败仅在拥有临时副本制造。

## 4. 最小修改范围与历史保全

**确认后可改源文件仅两项：**scripts/verify\_agent\_rule\_repair.py、tests/test\_agent\_rule\_repair.py；另可更新本文/生成MD/自己的双索引条目，以及本设计新证据树的implementation目录。两Python超过300行，修改前必须AST结构/作用域分析，逐批运行真实生产入口验证。无需新增运行时参数、依赖或批准计划，不改CLI调用契约，所以AGENTS/README保持现有批准完整后像；本设计通过双索引可达，本文保留父设计引用，不以追加新入口破坏原后像。

不改任何mdc、旧manifest/plan/history清单/overlay/迁移账、旧设计/审查/原生日志/归档、产品源码/模板/JS/CSS/配置/DB、现有runner/CI/门禁/依赖、发布资产或并行任务。无产品前端可见变更，不触发产品Before/After Demo。原有Seed admin、缺版本Session失效、Scope和范围外编辑保护、真实MySQL/浏览器及其它强制矩阵均保持。

本设计附件[来源绑定提案](../qa/evidence/agent-rule-rr1-rr2-source-binding-revision-design-2026-11-23/source-binding.proposed.json)仅作可Review设计数据，不接入生产读取、不成为新批准文件。[历史来源快照](../qa/evidence/agent-rule-rr1-rr2-source-binding-revision-design-2026-11-23/history-preservation.design.json)记录371件旧来源及6树成员，[当前实现/规则输入](../qa/evidence/agent-rule-rr1-rr2-source-binding-revision-design-2026-11-23/design-inputs.json)记录18件来源，workspace-before记录2718个现有文件指纹。它们不是第二份迁移账，也不能替代原migration+原overlay的义务组合。

D0用设计起点逐项审差量；若相关规则/入口/批准父项改变，暂停相关实施，先说明归属和是否需修订，禁止刷新预期或覆盖他人内容。无关并行改动只记录，不纳入本批成果，不为干净工作区清理或还原；同文件差量以D0字节为起点，确认后形成的全部实现证据写入本新树，原371件及旧结果原样保留。

## 5. D0–D4分批实施与唯一状态

| 批次 | 内容 | 当批准入/验收 |
| --- | --- | --- |
| 本轮设计 | 正式文档、逐项矩阵、只读来源附件、文档检查及展示 | 仅设计交付；RR1/RR2仍未修复。不得开始代码/测试改动。 |
| D0 明确确认后 | 记录本设计版本、确认原文/范围；复核两源文件、精确入口/规则、原批准pin、371历史及工作区差量；列唯一义务矩阵 | 先AST与只读preflight；不一致先定位，不即时重学新批准，不代签并行功能 |
| D1 / RR1 | 先补会检出替代overlay的真实CLI反例，再绑定唯一路径与实际消费SHA | 固定原件正控PASS；同字节替代/篡改解释及验收字段拒绝；目标guard失活校准通过；保留原overlay语义负控 |
| D2 / RR2 | 先补加载→采集持存漂移反例，再统一manifest/plan/history语义字节，绑定view与结束观测 | 元数据表中各阶段正负控和读/解析一致性通过；同字节重放稳定；各独立守卫失活可检出 |
| D3 整合候选 | 在两个源文件最小差量上形成包含原精确T-EDIT/README的实际规范审计候选 | 旧规范/入口/原账/全部历史逐件不变；代码/测试/解释器/依赖、命令及实际消费来源记录，归档可还原审计子集 |
| D4 完整验收与复盘 | 同一最终候选跑原30项+新增全矩阵、实际CLI、RR1/RR2边界、Ruff、文档/范围/只读表清单；补真实七要素 | 全部required实际PASS才关闭两项；FAIL/SKIP/NOT\_RUN/ERROR不代PASS，原始失败保留；不commit |

## 6. 逐项验收方案与反例

拟在既有测试文件追加TestOverlaySourceBinding、TestAuthoritySnapshotConsistency；名称为planned，当前未实现。原30项（含原16项）保留其身份与独立语义/副作用断言，不因更早来源守卫挡住就删除旧语义生产函数验证。定向方法数量在实施后据实际记录；不把一个方法的多个subTest重复计为独立产品覆盖。

| 义务 | 场景/真实边界 | 必须断言及证据 |
| --- | --- | --- |
| O1 / RR1合法正控 | 原根与拥有克隆中的固定相对overlay；现有完整参数及全部合法输入；实际CLI | PASS/0，实际消费路径/SHA等于批准父项；两次新输出run\_id独立，报告能还原消费来源 |
| O2 / RR1路径负控 | 根内替代文件逐字相同；替代文件只改interpretation/acceptance；另一硬链接名、大小写别名、symlink、根外路径 | 同字节也overlay\_location/2；symlink按精确路径原因拒绝；不进入语义、不创建输出、不改原件。硬链接仅在自有临时副本，不连接真实原件 |
| O3 / RR1字节负控 | 固定路径修改解释、must\_or\_prohibit、exception或acceptance字段；真实CLI | 原revision\_parent\_fingerprint:<canonical> FAIL/1；不能因字段非空或结构成立PASS；原件与原pin不重算 |
| O4 / RR1期间漂移与校准 | 初始view后固定overlay持存变更；禁用路径守卫；禁用消费hash绑定 | 期间ERROR覆盖语义PASS；路径失活由同字节替代反例发现。字节绑定校准须停用全部等价路径上的目标hash绑定但保留语义，或独立消费边界校准；不能被另一个相同父hash守卫遮住，不能用无关异常算成功 |
| M1 / RR2字节—解析正控 | manifest/plan/history分别记录实际read\_regular返回值及真实解析输入；合法稳定IO | hash使用字节、解码/解析输入、消费对象和view项逐一共源；每份仅一次用于语义的字节采集。可有额外漂移读取，但不得再次解析磁盘新内容 |
| M2 / RR2初始非法 | 三元数据分别清空/坏JSON/改批准字段/hash/父引用；同时改候选预期；缺必需计划；symlink/类型/读异常 | 固定pin或精确类型/IO原因ERROR/2，无自批准与旧模式回退；不能仅依靠后续无关章节抛错。合法JSON换行改变也应pin拒绝 |
| M3 / RR2加载→采集持存变更 | 逐份在其已验hash/解析完成后、初始view完成前追加换行/替换合法JSON、删除/换型；确定性生产边界真实IO | ERROR/2，明确变更路径及阶段；不接纳新解析对象，不把变化后的快照作为新起点；包含独立审查history追加换行原反例。源/历史原件仅临时副本变更 |
| M4 / 读取内部窗口 | 在旧digest→read\_text逻辑对应窗口切换同长度合法内容；观察新实现解析源或通过实际读边界注入 | 被解析对象必须对应已验hash bytes；读中可观察变化精确ERROR；不得通过继续调用旧read\_text再解析第二份内容。不是只断言源码不存在字符串 |
| M5 / RR2分析与结束 | view形成后/分析后/结束采集时三元数据分别持存变化；晚到规范、删/改名/类型/字节的旧矩阵继续 | ERROR/2覆盖暂得PASS，报告存在可取得的新旧SHA/变化路径或明确IO诊断；结束读取不能用缓存填平，不能学习漂移JSON里的新根/集合 |
| M6 / 可复现性 | 从本次PASS原字节归档重建拥有子集，保持完整参数语义与环境，仅替换拥有源根及其派生绝对路径、新空输出目录；变更候选对照 | 不复用旧输出，合法重放仍PASS且批准元数据/实际overlay一致；审查中“PASS候选同字节再跑ERROR”的状态不能重现。仅规则审计子集，不称完整工作树或产品回放 |
| M7 / 独立守卫校准 | 分别关闭快照history pin/引导与view字节绑定、消除hash/解析共源、结束新读/比较；注入无关异常；尝试可变对象污染 | 对应反例的拒绝判定能识别guard失活，不被其它同类hash/比较守卫或语义检查掩盖；明确独立测试的边界与隔离范围。无关异常ERROR不能充当预期拒绝，外部可变对象不能改变消费批准内容 |
| H1 / 义务与历史 | 原账/overlay/旧371来源及6树成员；入口后像、8mdc、T-EDIT/README；原输出安全与原全部30项 | 原字节/成员与原pin不变；未削弱Seed/Session/Scope/编辑、UI、构建、lint、完整渲染与其它验收。所有变化只在两源文件和自己的新文档/证据 |
| F1 / 最终同源与交付 | 完整专项、当前工作区实际CLI、O/M全矩阵、Ruff、文档/范围/表清单及七要素 | 同一最终候选required均PASS，源码/规范/输入集合与内容稳定；原始失败、命令/解释器/依赖和归档可追溯。定向/历史/产品层不混签 |

所有反例匹配目标原因、对象、阶段及无越权写入副作用，不使用“任意非零/任意异常即通过”。确定性函数边界IO测试明确标层，不冒充系统并发CLI；O类路径行为必须实际CLI运行。guard失活校准先定义目标与隔离等价守卫的方法，若无法证明目标失活被发现，记未验收而非PASS。对资源前置/可选能力不足不能隐式跳过必需项。

## 7. 可执行命令、依赖与证据复用

**确认后planned：**保留当前README完整CLI，无新参数或旧模式回退。每个输出必须新/空且位于源根和原工作区外，示例路径只作一次使用；解释器/安装依赖先只读核对，不自动安装或pull。

```
.venv-py311/bin/python scripts/test_preflight.py --output-dir /private/tmp/cronpilot-rr-preflight-new-empty
.venv-py311/bin/python -m unittest tests.test_agent_rule_repair -v
.venv-py311/bin/python scripts/verify_agent_rule_repair.py --source-root /Users/summer/projects/opensource/CronPilot --preservation-manifest /Users/summer/projects/opensource/CronPilot/doc/qa/evidence/agent-rule-five-findings-repair-design-2026-11-20/source-baseline.json --overlay /Users/summer/projects/opensource/CronPilot/doc/qa/evidence/agent-rule-five-findings-repair-design-2026-11-20/implementation/migration-overlay.json --revision-plan /Users/summer/projects/opensource/CronPilot/doc/qa/evidence/agent-rule-revision-rv1-rv2-integration-design-2026-11-23/revision-plan.proposed.json --output-dir /private/tmp/cronpilot-rr-final-new-empty
.venv-py311/bin/ruff check app/ scripts/verify_agent_rule_repair.py tests/test_agent_rule_repair.py
sqlite3 datas/job_log.sqlite ".tables"
```

依testing T04按输入依赖一次执行完整矩阵；命令/源码/测试/夹具/解释器/依赖或批准源变化时重跑对应义务及规定上层。旧30项PASS继续作为历史原件，不能代替修复后新候选完整运行；多个义务映射到一次相同真实运行不重复启动，不能把次数相加冒充覆盖。元数据本轮变更ERROR后保留现场，定位变化条件并换新输出，不重复轮询凑绿。

本设计轮和最终交付各按当前文档输入运行：

```
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
.venv-py311/bin/python scripts/check_terminology.py --check
bash scripts/check_pending_sync.sh
.venv-py311/bin/python -m unittest tests.test_check_doc_completeness -v
```

纯设计/规则测试工具、产品字节不改时保留业务服务，不重启5001、不跑未触发的产品smoke/Docker/真实后端；这些原强制验收并未撤销。开发库只读表清单仅说明表名未变，不冒称数据库功能完整。文档HTML/MD须HTTP200且逐字匹配本地，并真实打开HTML。原生测试输出保持.log/tar.gz，JSON仅摘要/命令/链接与指纹；失败不覆盖，归档逐成员SHA核验。

## 8. 同批修复复盘骨架与防护计划

本轮是新建设计，未修复实现，不编造PASS或“修复完成”。确认后在本设计实施节合并同根因七要素，当前已明确以下证据与待补内容：

1. 定位：保留RR1/RR2原审查源位置、实际CLI/IO反例及新实现函数/行差量。
2. 根因：批准原件与消费路径脱节；多次读盘造成hash、解析与快照来源脱节，追到实际消费行为。
3. 测试漏洞：既有30项缺替代overlay准入与加载→采集窗口；新增O/M反例及guard失活校准。
4. 实际最小修复：确认后只改两Python，按D0差量说明，原入口/规则/历史保留。
5. 新增防护真实结果：逐项写名称、精确断言、层级、首轮失败与最终结果，未运行不得写PASS。
6. 同类模式排查：manifest/plan/history/overlay的读、验hash、解析、传递、view与结束观测逐点枚举；其余输入采集/输出安全矩阵继续。
7. 新增可复现预防：落既有专项的TestOverlaySourceBinding/TestAuthoritySnapshotConsistency及来源绑定断言，完整命令与新候选原件可复现；不能只写“加强Review”。

## 9. 风险、备选与回滚

- 固定路径会拒绝此前被错误允许的替代overlay，这是预期收紧；README已有合法命令保持，不加兼容旁路。需要支持新来源时须新设计/明确批准，不在当前候选自学。
- 引导元数据决定后续依赖集合，不能简单从collect后解析回溯而忽略引导来源；受信字节上下文解决依赖次序，结束仍独立读盘。只补history hash不解决digest/read双读，故不选单点补丁。
- 浅层MappingProxyType不自动冻结嵌套JSON；实现须隔离或冻结解析对象并测试消费一致性。重新解析新磁盘内容去验证旧对象不被允许。
- 新守卫可能比旧语义拒绝更早触发：保留明确来源断言，同时用实际生产语义函数继续检验旧R1–R5反例；不能削弱为任意错误即通过。校准需避免等价守卫相互遮蔽。
- 无全局文件系统锁，不承诺发现采样间复原或结束后修改；对所有可观察持存漂移一律阻断，不将该限制用于豁免RR2已复现窗口。
- 回滚只撤本轮两源文件的有归属差量，保留新旧证据，不reset/checkout整文件或删除他人工作。若回滚会恢复已知误报，停用该来源签收声明、标RR1/RR2未关闭，不把旧入口重新宣称安全。

## 10. 唯一执行状态、逐项验收与七要素复盘

**用户已明确确认rev.1 D0–D4；D0–D4本轮工具修复验收完成，RR1/RR2 PASS；未stage/commit/push。**§1–§9保留确认时方案，实际状态仅在本节更新。确认原文、设计起点SHA与义务矩阵在新implementation；来源绑定提案仍保留设计pending数据，未接入工具作为新批准。AGENTS/README和全部8mdc原字节不变，T-EDIT/README只有此前已批准的精确文字整合，未新增规范或代签并行功能。

D0核对371历史/6树成员和18来源，先AST与preflight；D1先反例失败、后5项PASS；D2先窗口反例失败、后9项PASS；D3捕获最终267输入，D4同一候选完整44项PASS、继承6向量、当前CLI及归档重放均PASS。工具/test未在最终完整套件之后改变；后续只更新本文/索引/新证据，267输入字节再次核对。

| 义务 | 结果 | 实际断言/层级 | 原件 |
| --- | --- | --- | --- |
| O1 | PASS | actual-workspace and same-bytes-replay CLI; canonical actual consumed path/SHA, separate run IDs | candidate-runs.tar.gz |
| O2 | PASS | same-byte/changed-interpretation/hardlink/alias/outside/symlink CLI refusals; alternative acceptance-only supplemental CLI refusal before output | full-first.log; supplemental-boundaries.tar.gz |
| O3 | PASS | fixed overlay interpretation/must\_or\_prohibit/exception/acceptance changes rejected by original parent reason | full-first.log |
| O4 | PASS | overlay persistent drift ERROR; path guard mutant admits same-byte alternate; isolated consumption-hash mutant admits altered interpretation | full-first.log |
| M1 | PASS | all3 acquisition bytes equal hash/parse/view source; nested mappings read-only and roots tuple | full-first.log |
| M2 | PASS | all3 empty/badJSON/newline/type/symlink specific refusal; original missing-plan/field/pin controls retained | full-first.log; inherited-six-vectors.tar.gz |
| M3 | PASS | all3 loader-to-collect append/delete/directory controls; original persistent history newline ERROR no output | full-first.log; supplemental-boundaries.tar.gz |
| M4 | PASS | post-acquisition same-length disk replacement does not enter parsed object; split-read mutant caught; actual during-read/stat changes ERROR all3 | full-first.log |
| M5 | PASS | all3 before-analysis/after-audit/during-final-collect persistent changes ERROR; exact changed path and distinct before/after SHA | full-first.log |
| M6 | PASS | captured267 files restored in owned clone; actual CLI PASS with same byte set, same approved sources, different run ID/output | candidate-inputs.tar.gz; candidate-runs.tar.gz |
| M7 | PASS | snapshot/capture equivalent guards isolated; paired-loss mutant false PASS detected; cache-ending mutant detected; split-parser mutant detected; unrelated exceptions ERROR | full-first.log |
| H1 | PASS | old30 AST bodies retained; history371 and6 memberships plus entries/8mdc original hashes rechecked at final scope; old mappings not rewritten | original-methods-preservation.log; scope-review.json |
| F1 | PASS tooling; docs checked separately | full44, inherited6, actual CLI, replay, supplemental2; Ruff PASS; document/HTTP/browser/scope results in validation | validation.json |

### 复盘：批准原件与实际消费、元数据快照来源脱节

| 七要素 | 实际事实 |
| --- | --- |
| ①定位 | RR1原run参数校验与audit消费分离；现checked\_overlay/read\_overlay/check\_overlay\_fingerprint绑定。RR2原load\_manifest/load\_revision双读与collect分离；现load\_pinned\_json/freeze\_json/bind\_authority/check\_snapshot\_history共源。源差量与原审查位置保留。 |
| ②根因 | 校验的是固定父文件，消费的却能是另一路径；批准元数据的hash、解析、快照来自不同读盘，缺跨阶段字节关系。不是靠增加结束轮询能解决。 |
| ③测试漏洞 | 旧30项缺替代overlay准入及引导完成到初始采集的窗口，历史换行可误PASS；D1先红5个子场景、D2先红3个持存变更，原始失败保留。消费/快照等价守卫需隔离校准，避免另一个检查遮蔽目标失活。 |
| ④实际最小修复 | 仅两个源文件：唯一overlay根相对路径+消费SHA；同字节读取验hash/解析、递归冻结、引导字节绑定view与history快照pin。入口、8mdc、原批准提案/pin、原迁移与全部旧证据不变。无新CLI参数或运行时批准文件。 |
| ⑤防护与真实结果 | 新增2类14方法，完整44项零skip通过，原30 AST正文逐项原样。继承6个实际CLI反例PASS；补充替代acceptance CLI与原历史窗口真实IO两例PASS；当前CLI及同字节重放PASS/267稳定输入。Ruff首次发现F841后去除未使用赋值并校准对应变异，最终PASS。 |
| ⑥同类模式排查 | 枚举manifest/plan/history的读取、hash、解析、对象传递、初始view与结束新读；三份均用共享受信字节路径并做各阶段控制。实际overlay在预检和消费两处绑定，原R1–R5语义及全部输出安全/集合漂移回归保留。371历史与6树成员、18来源及工作区差量最终另核；本节是实施自查，不冒称外部独立Review。 |
| ⑦新增可复现预防 | TestOverlaySourceBinding和TestAuthoritySnapshotConsistency固定两缺陷及等价守卫校准；完整复现继续使用现有tests/README命令。新candidate-inputs与原始run成员SHA支持同字节重放；不以候选重新生成批准hash，不重跑未变化的完整矩阵凑次数。 |

**并行差量隔离：**最终范围观测发现D0后范围外变化：contracts/api/schemas/retirement.schema.json、scripts/api\_gates/http\_resources.py、scripts/api\_gates/retirement.py、scripts/check\_api\_retirement.py。其D0/当前指纹或新增状态及排除处置见scope-review.json；本任务未写入、还原或纳入这些文件。它们不在本轮267审计依赖、371历史或18设计来源中，也不被本轮测试对象导入；不因此重跑相同规则专项或代签并行接口功能。这里不声明完整工作树冻结。

当前工作区CLI run\_id=`5e8c8cae-42ae-4d95-b362-079fca54e411`；同字节拥有候选重放run\_id=`f868a103-0733-48e9-a1b0-b7a020aa3501`。实际消费overlay路径等于原批准父路径、SHA等于原父SHA；三个authority\_sha256均等于对应view/before/after原件。267文件是规则审计依赖子集，不是完整工作树；371件保全是额外只读历史核对，不冒称CLI改变了原保全批准范围。原迁移183项、overlay9项、49源行/59核对单元与174继承条目继续原组合。

**验收边界：**旧审查反例与旧PASS/FAIL不重签。规则工具通过不放行产品smoke、浏览器角色、MySQL/Redis、接口门禁阶段或三项P2并行功能。无产品源码或服务加载变更，未重启业务服务、未启动Docker、未安装依赖。仅读取开发库.tables，并只声明表名未变。没有原子文件系统/采样间瞬时复原/结束后变化的保证，所有本轮规定可观察持存漂移均阻断。

证据：[逐项验收](../qa/evidence/agent-rule-rr1-rr2-source-binding-revision-design-2026-11-23/implementation/acceptance.json) · [完整44项原始日志](../qa/evidence/agent-rule-rr1-rr2-source-binding-revision-design-2026-11-23/implementation/full-first.log) · [实际候选与重放清单](../qa/evidence/agent-rule-rr1-rr2-source-binding-revision-design-2026-11-23/implementation/candidate-manifest.json) · [原始归档/成员SHA](../qa/evidence/agent-rule-rr1-rr2-source-binding-revision-design-2026-11-23/implementation/archive-index.json) · [历史和差量核对](../qa/evidence/agent-rule-rr1-rr2-source-binding-revision-design-2026-11-23/implementation/scope-review.json) · [命令/层级/文档交付结果](../qa/evidence/agent-rule-rr1-rr2-source-binding-revision-design-2026-11-23/implementation/validation.json) · [首轮失败与重验条件](../qa/evidence/agent-rule-rr1-rr2-source-binding-revision-design-2026-11-23/implementation/execution.log)。本地文档预览5002，无需登录；业务5001原服务保持。3步复核：先读acceptance逐项断言，再看full-first及candidate清单，最后按现有README命令换新输出复现；预期原批准来源PASS、替代路径/漂移按矩阵非零。

[Markdown 版](agent-rule-rr1-rr2-source-binding-revision-design-2026-11-23.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
