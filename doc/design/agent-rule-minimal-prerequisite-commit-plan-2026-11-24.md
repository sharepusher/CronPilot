# Agent规则治理最小前置提交范围方案 rev.1（2026-11-24）

> HTML 版：[agent-rule-minimal-prerequisite-commit-plan-2026-11-24.html](agent-rule-minimal-prerequisite-commit-plan-2026-11-24.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Agent规则治理最小前置提交范围方案

rev.1 · 2026-11-24（Asia/Shanghai）· 待Review；未暂存、未commit、未push。

**本轮授权：**用户选择“先整理最小前置提交范围供Review”。本轮仅梳理、冻结拟议材料、做拥有副本的窄诊断与交付方案；不是前置代码或提交授权。RR1、RR2此前已确认关闭，不重开修复。入口：[10项核心范围](#core) · [外部依赖边界](#dependencies) · [提交顺序](#sequence) · [准入与验收](#acceptance)。

## 版本记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| rev.1 | 2026-11-24 | 首次前置范围方案：10项精确pre-G1核心材料，1/10/28不同验证下界，外部命令/工具/业务依赖观察与拒绝自动扩范围，提出先源任务依赖、再核心前置、后规则主提交的顺序。 |

## 交付契约矩阵

| 对象/边界 | 信任与唯一性 | 非法/缺失行为 | 证据与交付 |
| --- | --- | --- | --- |
| HEAD→pre-G1核心材料，文件/差量 | 原G1起点SHA及原件；不从当前混合文件即时学习 | 版本不符停止；不整文件git add、不改变原pin或移除义务 | 10项拟议清单、逐文件diff、原字节tar；HTML/生成MD/双索引 |
| 引用与导入观察，静态读取 | 现有生产引用检查器+Python AST；不导入待查应用/外部工具 | 静态存在不代替运行；到业务/其它任务边界停止自动准入 | 依赖观察清单及原始图.log；不是完整运行/资源/资产闭包 |
| 隔离诊断测试 | 本次拥有HEAD派生副本，实际断言与层级分开 | 缺件FAIL/ERROR保留，PASS不升级为完整提交包可发布 | 1文件夹具正控、10项引用负控、28项静态引用正控原始日志 |
| 后续暂存/commit | 用户明确范围后才执行；先验证拟提交树，正常保留原Hook | 外部前置未落库或候选缺required，仍阻断；不push | 逐提交精确路径/差量、真实SHA、验收及未纳入清单 |

## 1. Review结论与推荐选择

**推荐核准的核心前置范围是10项原始pre-G1材料及其必要索引/本轮发布说明差量；不是“直接提交这10项就全部通过”。**已验证这些材料的字节全部等于原G1快照。现有依赖尚未成为HEAD中的前置，核心包目前不可独立签收或commit。建议先由相关源任务分包提交其依赖并满足自身验收，再单独落核心前置，最后提交G1–G4至RR1/RR2的规则治理主差量。

本方案把外部依赖放入**观察/等待清单而非本轮自动准入清单**。确认方案也不等于批准把43项新工具、12项已有工具差量、18个业务导入边界或9个并行目标一并暂存。若希望本任务代为处理其中一包，应再明确该包的实际归属差量和验收，不以“最小依赖”名义收进全部脏工作区。

这里的“最小”指可证明的必要材料和边界，不宣称已经求得全仓最小运行闭包。动态导入、fixture、服务配置、图片资产/证据、文档递归链接可能带来其它源任务前置；发现后先核对归属，不向本包静默追加。

## 2. 问题、根因与已知起点

此前[关闭与提交范围核对](../qa/agent-rule-governance-closeout-and-commit-scope-2026-11-24.html)已证明：G1开始时工作区不是HEAD。规则收敛基于已有测试治理内容，RV修订又批准了完整入口后像，验证器的原保护manifest还固定依赖未提交的tests/test\_testing\_documentation.py。机械截取本轮hunk会与批准后像冲突；整文件暂存会带入前置差量。

当前Git基准为`764a3ad117eb0cff4335eb4bb843144d949937f7`；G1前快照来自原implementation/baseline.json及原始.before.log，均只读。原manifest/plan/overlay、183项迁移账与全部审查、原生结果继续原义。原44项、11探针及14定向通过不等于当前独立提交候选已通过。

本轮已读取真实test\_preflight、test\_testing\_documentation、相关工具导入及原前置差量；不凭函数名或文件后缀推断能力。preflight只核对元数据与已安装环境，不安装、不导入应用、不接DB或启动服务。

## 3. PRE-CORE：10项核心拟议范围

以HEAD为底，仅重建**HEAD→pre-G1**这段，不包含G1编号/迁移、R/RV/RR实现，也不包含后来API/资源并行追加。前5项必须从本方案冻结的pre-G1原件构造拟议blob，不能从当前混合文件整取。后5项当前字节仍等于pre-G1原SHA，可精确选取。所有拟议文件Git模式为100644。

| 路径 | 允许前置内容 | 排除内容 |
| --- | --- | --- |
| AGENTS.md | 仅原G1开始前235行版本相对HEAD的测试治理/文档补充 | 不把当前精简入口和后续修复路由段提前并入 |
| .cursor/rules/cronpilot-project.mdc | 原层级/隔离/现行请求矩阵等pre-G1前置差量 | 不提前带入G1章节编号、执行效率条款或后续修复 |
| .cursor/rules/cronpilot-documentation.mdc | 原测试权威定位、原生诊断封装及冻结引用增长等pre-G1差量 | 不提前带入本轮收敛编号及流程改写 |
| .cursor/rules/cronpilot-testing.mdc | HEAD没有的原32行测试治理文件，按原字节新增 | 不是当前完整T01–T-EDIT版本，不加入后来并行追加 |
| tests/README.md | 原pre-G1的110行测试操作入口 | 不提前带入Agent规则复验节和后来两个并行节 |
| tests/test\_testing\_documentation.py | 原固定保护项，精确SHA 612b80d57762555267c23c05ad9a3dca7647c0863585a3f8eca2f1b5cbad5868 | 不改checker以忽略缺命令或跳过新节 |
| scripts/test\_preflight.py | 原只读元数据入口，原pre-G1字节 | 不把preflight PASS当测试/资源PASS |
| tests/test\_test\_preflight.py | 原前置检查测试，随对应工具同包 | 不删负控或修改断言凑绿 |
| doc/qa/测试质量与验收规范.html | 原pre-G1规范全文与历史状态，不重新签其源任务 | 不顺手改业务协议或把旧未完成项改成已交付 |
| doc/qa/测试质量与验收规范.md | 与该HTML配套的原生成MD | 不手写替代MD或伪造同步通过 |

精确内容见[10项拟议原字节包](../qa/evidence/agent-rule-minimal-prerequisite-commit-plan-2026-11-24/preG1-core-proposed.tar.gz)及[路径/SHA/模式和操作清单](../qa/evidence/agent-rule-minimal-prerequisite-commit-plan-2026-11-24/core-scope.proposed.json)；10份HEAD→拟议diff同目录逐项提供。这些附件是Review材料，未写入真实源文件、暂存区或Git提交。

配套差量另限：doc/index.html/md中的本包相关条目；RELEASE\_NOTES.md中为原规则提交Hook条件而写的本包最小条目；对应doc/RELEASE\_NOTES.html及生成MD的同条目同步；本方案和新证据。不能整文件暂存现有188行无关发布记录或双索引其它任务条目。源任务支持文档由PRE-DEPS提供，不从这里隐式追加。

## 4. 三种已实测的下界，不能互相代签

| 隔离材料 | 实际操作与结果 | 允许结论 |
| --- | --- | --- |
| 前轮479路径诊断候选，仅额外补tests/test\_testing\_documentation.py | 267个规则审计输入逐字等于已审查候选；只跑TestRuleContracts.test\_final\_candidate\_full\_cli，实际PASS/1方法 | 这个文件是该夹具缺件的物理最小补件；不证明前置规范/全部命令已自足，也不是新跑全44项 |
| HEAD派生环境+10项核心原件 | 运行tests.test\_testing\_documentation，实际FAIL；README中仍缺18个唯一命令/测试目标，权威HTML还报告其中2个 | 10项不是已可提交的全验收包；缺口不能降为历史或skip |
| 10项+上述18个目标文件，共28项 | 相同引用检查实际PASS/2方法，仅做路径和AST符号检查 | 证明直接引用存在下界，不证明这些命令的导入、资源安全或业务能力；不能据此提交28项或放行全部依赖 |

479路径诊断上界不是提交白名单；其中完整后像与原窄授权的冲突仍保留，1文件正控只定位夹具缺件。本轮没有运行这些外部业务/后端命令，也没有安装依赖或启动Docker/产品服务。实际预检在窄诊断前PASS，run\_id=`ca07d8fe-b6c2-4521-8c7f-c8cac5243059`；它只是当前已安装解释器/依赖与源元数据观察，不是拟议提交树的完整验收。完整原始结果见本方案证据目录lower-bound-positive、core10-reference-check、core28-reference-check的.stdout/.stderr.log。

## 5. PRE-DEPS：依赖观察与不自动准入边界

| 观察集 | 已知范围 | 本方案处置 |
| --- | --- | --- |
| 24个新命令/测试目标 | 来自pre-G1规则、README和测试权威；HEAD缺文件，涉及治理、资源、真实后端、Request ID和4个JS测试 | 不是都属于治理包；按源任务先入库并提供本身验收，禁止只为符号存在塞入空壳或完整当前文件 |
| 43个新的工具/测试节点 | 在上述目标上追踪本地Python工具/测试导入所得；包含前述24项，不相加为67项 | 逐路径观察清单，不是授权白名单；38项当前仍等于pre-G1，5项已变，必须按当前归属差量而非原旧SHA自动处理 |
| 12个HEAD已有但有差量的工具/测试 | capture\_visual\_baseline、compare\_visual\_regression、smoke\_routes、后端验证器和集成夹具/测试 | 由所属治理/后端任务提交实际有归属hunk；其中smoke\_routes也已在pre-G1后变化 |
| 18个业务导入边界 | Python静态追踪到app/datas，含工厂、日志、Request ID、编辑与模型 | **明确不纳入本前置核心范围。**在此停止自动扩展；源任务须提供兼容的已提交依赖/验收，不能把这些整文件当本轮治理成果 |
| 9个后来并行目标 | 批准最终README中的4个API CLI、3个API测试及取消验证器/测试 | 不因文字准入而代签代码。先由API/资源源任务入库；本轮verify\_agent\_rule\_repair及其测试2项属于主提交，已从这9项中排除 |
| 8个支持文档 | 治理源设计/交付报告、图片证据治理设计/保全报告及各MD，均缺HEAD且当前字节匹配pre-G1 | 源任务按自己的索引/原件/图片及证据义务提供；8项不是全部递归文档/资产闭包，不在本方案里补造源任务验收 |

AST包含条件分支和测试函数内导入，这些节点是候选观察上界，不认定每项都是当前运行必需；PRE-1仍须逐边确认实际触发与归属，不能据静态扫描强行扩大提交。完整路径、来源边、HEAD状态及当前/pre-G1指纹见[依赖观察清单](../qa/evidence/agent-rule-minimal-prerequisite-commit-plan-2026-11-24/dependency-watchlist.proposed.json)，原始静态图见scope-graph-refined.log。静态分析不遍历业务模块正文，不执行任何被观察模块；动态导入、JS加载、fixture、配置、镜像、证据资产及递归文档仍由对应准入验证，不能把这个有限观察集宣称成完整闭包。

**六项版本漂移需特别隔离：**scripts/backend\_test\_resources.py、scripts/verification\_cancellation.py、scripts/verify\_backend\_create\_recovery.py、tests/test\_backend\_test\_resources.py、tests/test\_smoke\_resource\_isolation.py，以及已有的scripts/smoke\_routes.py。当前字节已不同于pre-G1；不得把旧快照内容直接覆盖到当前工作区，也不能把新差量冒充本轮规则收敛。保留原观察/原证据，不通过刷新原pin解决。

## 6. 推荐分批与拟议提交边界

| 批次 | 允许工作与提交边界 | 继续条件 |
| --- | --- | --- |
| PRE-0 本轮Review | 冻结10项原件、实际差量/依赖观察和窄诊断；仅正式文档 | 本轮已完成；不暂存或提交，不把用户此前主提交授权扩为外部依赖授权 |
| PRE-1 源任务依赖先收口 | 按归属分别处理测试治理/视觉、文档资产、生命周期/后端、Request ID、API/资源并行内容。每包单独列实际hunk、文档与required证据 | 不要求本任务擅自代提交；观察清单不自动准入。缺源任务commit或验收时保持阻塞，不能“先核心commit再说” |
| PRE-2 独立核心前置提交 | 只提交第3节10项pre-G1原件/差量及必要配套；拟议主题：chore: establish prerequisite test-governance baseline | PRE-1必需依赖已在父树；拟提交树引用/工具及所有触发门禁实际PASS；Review确认本包范围后才执行。与后续主提交同轮本地整合，不单独宣称发布 |
| PRE-3 原规则治理主提交 | 仅pre-G1→最终批准后像、G1–G4及各层修复的工具/测试、8条设计/审查链、全部本链原账/证据、本次关闭和前置方案等相关文档；双索引/发布说明仍只取本链差量 | 实际暂存树与批准9规范/入口、父pin、历史/消费者依赖一致；完整专项及其它required通过，Hook正常满足后创建真实commit；不push |

PRE-2不能直接git add当前混合文件。确认后从已Review拟议blob精确构造暂存项；真实工作区当前版本保留，剩余未提交差量仍归原任务。本地将用HEAD→PRE和PRE→MAIN两段分别对照：第一段只含已批准前置；第二段才含本轮规则变更。不得reset/checkout整文件、删除他人内容、使用hooksPath空目录或--no-verify绕过门禁。

拟议commit主题不是commit已经发生。用户确认本方案只表示认可边界和顺序；外部依赖包若需要本任务代执行，须逐包给出明确范围授权。源任务无法及时提供时可另行设计解耦方案，但不在这里改验证器、原manifest或后像。

## 7. 准入与逐项验收

| 义务 | 检查 | 必须满足 |
| --- | --- | --- |
| A1 原件/版本 | 10项SHA、Git模式、pre-G1来源、5个混合文件的HEAD→拟议diff | 逐字匹配；任何目标/版本变更先回Review，不能自学新基线 |
| A2 依赖归属 | 父树是否已有所需路径/符号、当前导入兼容、源任务commit/验收及资源边界 | 跨任务差量单列；不存在“只让AST过”的空壳文件；未完成源任务不代签 |
| A3 核心前置候选 | 只读preflight；test\_test\_preflight、test\_testing\_documentation；文档HTML/MD/索引/链接；按实际源变更触发运行器、浏览器或真实后端门禁 | 来源/命令/解释器及完整required实际PASS；2项静态引用正控不能替代后端、浏览器或完整候选 |
| A4 主提交精确性 | 暂存树中的AGENTS/README完整后像、8mdc、实际overlay路径/SHA、三元数据同字节和全部历史 | 原批准pin不变；包含全部已确认规范文字，未知追加仍阻断；不能用工作区通过代签提交树 |
| A5 主提交回归 | 同一最终候选的tests.test\_agent\_rule\_repair完整44项和原新增边界/CLI/重放；Ruff、文档/范围/表清单 | 按T04复用确实同源完整证据，输入或依赖变更则重跑受影响及规定上层；不把下界诊断当全量 |
| A6 Git与Hook | git diff --cached的路径/hunk/字节；原pre-commit脚本；RELEASE最小条目+HTML/MD；旧原件成员SHA | 无无关stage、无缺required、无Hook旁路；正常commit后比对实际commit树，确认剩余脏改动保持；绝不push |

确认后planned的核心只读/静态检查入口：`.venv-py311/bin/python scripts/test_preflight.py --output-dir /private/tmp/prerequisite-preflight-new-empty`；`.venv-py311/bin/python -m unittest tests.test_test_preflight tests.test_testing_documentation -v`。主提交专项沿现有README完整命令，不新增参数或运行时批准文件。拟提交树必须在拥有、隔离且有正确Git元数据的候选环境验证，不能令--root回落真实混合工作区。

本轮只运行范围诊断；没有运行上述完整核心/外部源任务验收，没有修改测试源码或预期，不将缺件改为skip。修复性改动若在后续实际发生，仍须正式确认和同批七要素；本轮是范围方案创建，不虚构修复结果。

## 8. 风险与停止条件

- 核心材料不是自足运行包：43个静态工具节点与18个业务边界说明前置来自多个任务，不能为快速commit合并全部脏工作。
- 只凭文件存在不够：28项静态引用正控已明确不证明运行正确；没有据此提交或签收外部任务。
- 6项后续版本漂移及9个最终README外部目标应由归属任务确认当前差量；若缺明确来源、父树或required证据，停止相应批次，不反复执行同一缺件门禁。
- 原test\_testing\_documentation.py是固定保护依赖，不能由源任务随意更新成另一字节后仍声称本规则候选相同；确需变动时重开受影响批准设计，不偷偷换hash。
- 文档/索引/RELEASE共享文件只能分段取差量，前后两树及真实工作区都要核对；不把当前整文件含有的其它功能说明带入。
- 本轮没有执行commit，无回滚动作。后续若只撤暂存中的本包项，须保留工作区与其它暂存项；原台账、历史失败及归档永不重算/覆盖。

## 9. 唯一状态与Review要点

**当前：PRE-0方案准备完成，等待用户Review；PRE-1～PRE-3均未执行。RR1/RR2关闭保持；暂存区为空，HEAD未变，无commit/push。**本轮已给出10项原件、逐项拟议diff及可下载包；外部依赖列明但不授权并入；实际1/10/28验证层级独立记录。

请重点Review：是否认可10项精确pre-G1核心材料；是否认可依赖先由源任务收口、不把观察集并入；是否认可先核心前置、后规则主提交及其独立准入。确认时仍不能跳过当前未满足依赖或强制验收。

证据：[核心范围](../qa/evidence/agent-rule-minimal-prerequisite-commit-plan-2026-11-24/core-scope.proposed.json) · [外部依赖边界/版本](../qa/evidence/agent-rule-minimal-prerequisite-commit-plan-2026-11-24/dependency-watchlist.proposed.json) · [分层诊断结果](../qa/evidence/agent-rule-minimal-prerequisite-commit-plan-2026-11-24/scope-bounds.json) · [本轮文档与保全验收](../qa/evidence/agent-rule-minimal-prerequisite-commit-plan-2026-11-24/validation.json)。旧报告和失败原件保持；本页新增范围方案不替代原迁移台账、批准计划或源任务进度。

[Markdown 版](agent-rule-minimal-prerequisite-commit-plan-2026-11-24.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
