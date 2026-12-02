# N0–N3行为与工作流程规范落地独立审查 rev.1.4

> HTML 版：[behavior-workflow-n0-n3-independent-review-2026-11-26.html](behavior-workflow-n0-n3-independent-review-2026-11-26.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# N0–N3行为与工作流程规范落地独立审查

rev.1 · 2026-11-26 · **整体可验收：未发现阻断性问题；记录1项P3措辞歧义NW1，不是实施偏离。建议一次小范围文字澄清，不重开验证框架或历史pin机制。本轮只审查，未改规则、未commit/push。**

依据[已确认规范rev.1四段原位补充](../design/unittest-discovery-minimal-convergence-design-2026-11-25.html#rule-integration)、[N0–N3记录](../design/unittest-discovery-minimal-convergence-design-2026-11-25.html#standards-implementation)及最新AGENTS.md/tests/README.md。批准依据使用实施前保存的HTML原件并校验授权SHA，没有拿改写后的实施页反推批准。

**rev.1.1追加 · NW1独立复核：通过，未发现新的可操作问题；原NW1措辞歧义已消除。见[§5](#nw1-review)。以下§1–4保留原N0–N3审查时点结论，其中暂存/HEAD不变仅针对原审查时点，不代表后续并行提交未发生。**

**rev.1.2追加 · 2026-11-30 Git自动维护排查：**直接权限阻断已定位，完整对象和commit-graph检查未发现损坏；仅提供最小处理建议，未执行修复，见[§6](#git-maintenance)。NW1关闭及此前审查记录保持原时点含义。

**rev.1.3 · 维护实施状态：**再次授权后六路径归属已修正，保留式维护及完整性复验通过，见§6.2；§6.1保留此前授权取消的历史记录。

**rev.1.4 · 提交独立核对：**13a8979范围及保全核对通过，未发现需处理的问题，见§6.3。

## 版本记录

| 版本 | 日期 | 变化 |
| --- | --- | --- |
| rev.1.4 | 2026-11-30 | 追加13a8979提交范围和历史/并行差量保全的独立核对；不改被审提交。 |
| rev.1.3 | 2026-11-30 | 记录实施授权、首次系统授权取消、再次授权后修复及维护复验通过；用户确认关闭，保留全过程历史证据。 |
| rev.1.2 | 2026-11-30 | 追加NW1提交后自动维护报错的只读权限/完整性诊断与最小建议；未改Git元数据或历史提交。 |
| rev.1.1 | 2026-11-26 | 追加NW1最小澄清独立复核及并行提交后补记一致性核对；保留原rev.1结论与证据，不改被审规则或历史证据。 |
| rev.1 | 2026-11-26 | 独立对照批准前像、四段规则/位置/保全、重复/冲突与退役边界；6项现行引用/索引回归通过，记录1项非阻断P3。 |

## 审查契约

| 对象 | 责任与边界 | 结果/交付 |
| --- | --- | --- |
| 两份现行mdc与实施前批准稿 | 只读，确认四段精确落位及旧条款未删改；语义审查区分真正冲突、互补复述和文字歧义 | 本HTML/生成MD/双索引与新证据；不修改被审规则 |
| 当前入口与历史 | 按最新AGENTS/README；不恢复已退役CLI、测试模块、旧plan/pin或替代批准器 | 当前引用2项及索引4项；旧证据/暂存/HEAD字节对照 |
| 验收层级 | 规则语义与文档层审查，不是产品、全量unit或未来Agent行为保证；无产品服务或资源操作 | HTTP/字节与可用的预览检查单列；无新框架/状态台账/逐命令卡 |

## 1. 审查发现

### NW1 · P3 · 查询优化表述缺少适用限定（非阻断）

**定位：**`.cursor/rules/cronpilot-project.mdc:271`（P-E2第二段新增文字）。其中“不扩大搜索或为单文件逐次启动外部工具”采用无条件禁止的表述，未明确指向“无依据扩大”及“可批量处理的清单”。

**风险：**必要的跨文件追查、新线索驱动的扩大查询或合理的单文件读取/语法检查，可能被过度约束。P08实际API读取、P24全仓引用搜索及P-E2依赖变化/补读义务仍在，实施页§18也明确这些范围继续适用；因此未证明强制义务实际丢失，不能把此项升格为已发生的验收削弱或执行故障。

**归因：**该句与批准稿完全一致，问题来自已批准表述本身，不是Agent额外加入或落地时删掉限定。原P-E2开头已允许交付、必需验证/清理及具体调查，并明确不要求逐命令新知识或留痕；这些原句未变。

**建议：**下次获准调整时，只将该句限定为：`先按本次操作所属profile核对前置，不无依据扩大搜索；对可批量处理的清单，不逐文件启动外部工具。`必要跨文件调查和单文件操作继续依当前义务执行。无需新增规范文件、测试框架、审批节点或全量重跑。本轮没有擅自修改该句。

## 2. 逐项结论

| 核对项 | 结论/依据 |
| --- | --- |
| 四段与批准稿一致 | PASS。从N0前HTML原件提取四段，并验证原件SHA等于authorization.json中的design\_sha256；P-E2两段、P-E3一段、T04一段均逐字一致且各出现一次。没有用当前页或当前规则生成批准期望。 |
| 原位与原条款保全 | PASS。剔除恰好四段新增文字后，两规则与N0前像逐字节相同；frontmatter、P-E1及全部原条款完整。未新建mdc、hook、CLI或校验器。 |
| 重复或冲突 | 没有新增重复审批/台账义务，也未发现实质性强制义务冲突。P-E2与P06的代价分析有少量语义呼应，分别作用于设计与修复决策；新增批量查询/profile是原“独立只读可批量”的具体化。T04末段重申收尾不自动触发重跑，与原复用条件一致。NW1是需要限定的措辞，不应借此次Review重新扩展规则数量。 |
| 逐命令填卡 | PASS，未引入。现行P-E2明确“不要求每个命令产生新知识”“也不增加逐条填写或留痕要求”完整保留；四段新增无命令卡或逐命令材料要求。设计§11–12/§14将卡限定为任务阶段/调查组可选摘要；原P-E1唯一状态及原长任务运行记录不是逐命令填卡。 |
| 强制验收/安全资源边界 | PASS。P05/P09/P15/P17/P18、T01–T04及其它原文均未删改；复用仍要求真实依赖/环境/场景/原件匹配，未知或改变依赖照常失效，不能用静态/HTTP或历史代签必要层级。此次未修改业务/测试工具实现，规则人工审查和当前文档检查没有被冒称为产品或完整unit验收。 |
| 退役工具边界 | PASS。最新AGENTS/README保持N0字节，明确旧工具和历史固定摘要协议已退役。两个旧文件仍不存在、两处暂存删除保持；本次未运行/导入旧模块，也未修改旧plan/overlay/pin来放行新规则。其它现行工具自身的输入稳定和受信基线约束仍保留。 |
| 历史与已有改动 | PASS。复核N0前3994个原有路径，差异只在两规则、设计HTML/MD和全局索引HTML/MD这6个已授权路径；其它原件保持。既有暂存完整binary diff与N0相同，HEAD不变；没有为“干净工作区”回退或清理别人的内容。历史保全是一次性审查输入核对，不恢复退役的运行期固定pin准入。 |
| 本次回归 | PASS。tests.test\_testing\_documentation 2项＋tests.test\_check\_doc\_completeness 4项，合计6项实际通过、无skip。现行命令引用有合法/缺失符号正反控，索引有结构正反控；未新建任何软件门禁。 |

## 3. 处理建议

1. 本轮N0–N3整体可验收，保持现有实现和退役边界；NW1作为非阻断措辞改进记录。
2. 若后续授权润色，只做上述限定词的局部文字修订并对照现行条款；不自动新开一轮大型修复设计，不恢复历史pin，不新增验证机制。仍按当时实际差量判定所需检查。
3. 继续不commit/push。明确提交授权、候选范围及现行必要验收另按用户指令处理；本报告不代签其它未完成任务或工作区全部业务。

## 4. 验证证据与限制

本次命令：`.venv-py311/bin/python -m unittest tests.test_testing_documentation tests.test_check_doc_completeness -v`；结果6项通过。规则精确比较及保全使用本次一次性执行器，归档只作审查原件，不注册为现行CLI或未来准入门禁。

- [批准/原位/保全核对摘要](evidence/behavior-workflow-n0-n3-independent-review-2026-11-26/audit.json) · [精确规则diff及NW1行号](evidence/behavior-workflow-n0-n3-independent-review-2026-11-26/rule-comparison.log) · [一次性核对原件](evidence/behavior-workflow-n0-n3-independent-review-2026-11-26/audit-executor.log)
- [6项当前引用及索引回归](evidence/behavior-workflow-n0-n3-independent-review-2026-11-26/current-reference-and-index-tests.log) · [本次文档门禁、交付及保全](evidence/behavior-workflow-n0-n3-independent-review-2026-11-26/delivery.json)

本次没有重跑全量unit、业务HTTP/浏览器或真实后端，没有调用已退役工具；不把本报告当作未来行为必然正确的保证。必要义务与可复用证据仍按T04判断。复现使用新/空拥有输出，不能覆盖本轮或历史证据。只新增本审查HTML/生成MD、索引条目与新证据，规则本体及原N0–N3证据不变。

## 5. NW1最小澄清独立Review（rev.1.1）

**结论：通过。未发现新的P1/P2/P3问题，原NW1可关闭。无需继续补规则或扩展验证框架。**本节依据用户明确确认的两个限定、实施前快照、当前规则及Git对象独立重新计算；没有调用实施执行器来覆盖原件。审查只补本既有审查HTML/生成MD与两份本节证据，既有双索引登记继续有效。

- **精确范围：**`.cursor/rules/cronpilot-project.mdc:271`只将“不扩大搜索或为单文件逐次启动外部工具。”替换为“不无依据扩大搜索；对可批量处理的清单，不逐文件启动外部工具。”；连词/语序变化服务于这两个限定，未增加第三项行为要求。逆替换与实施前完整文件逐字节一致，原件SHA及保存diff均匹配。
- **必要操作：**“无依据”限定不会禁止API实际实现、依赖线索或来源变化驱动的跨文件调查；“可批量处理的清单”限定不会禁止单文件读取、检查或操作。P-E2首句允许交付/强制验证/具体调查，P08-API、P11、P24及补读义务仍在。没有逐命令填卡或重复确认要求。
- **强制验收与退役：**除该短语外project字节未变；testing、AGENTS、README与实施起点SHA相同。P17、T04的验收层级、失效条件和安全资源约束未削弱；两个旧工具保持删除，没有运行或恢复旧pin。该结论是规则层审查，不代签产品、全量unit或未来执行行为。
- **历史保全：**逐一复核实施起点记录的2217份历史证据，SHA全部一致；本轮NW1原件也作为只读输入保留。原N0–N3批准前像、迁移记录及审查结论没有回写成新批准。
- **并行提交：**当前HEAD为`32cc631310d342d570da844e916341a8942effb2`，其父为实施起点`ab0ee9c112e69edcca479c0714027ca91a0faf5b`。当前规则与提交内规则相同；原两项暂存删除在父子提交间的binary diff SHA恰与起点暂存diff一致。当前暂存为空，不能宣称暂存/HEAD未变。
- **补记一致：**该提交内results.json确为IN\_PROGRESS；当前补记正确说明最终验证及并行提交事实发生于提交后，results.json明确HEAD\_unchanged/cached\_diff\_unchanged为false。当前三份已有未暂存改动仅为设计HTML/MD及最终results.json，本次审查不修改它们、不回滚或amend提交。可验证Git事实不用于推断外部提交的操作者。

**处理建议：**接受NW1澄清并关闭该发现；保留并行提交后的补记，今后若授权提交再将补记一并纳入。继续不commit/push，无需重开设计或增加框架。本次仅验证文档交付及规则差量，未重跑与文字澄清无关的产品/全量测试，不复活退役校验器。

**可复核依据：**[独立核对结果及输入摘要](evidence/behavior-workflow-n0-n3-independent-review-2026-11-26/nw1-review.json)、[本次一次性核对记录](evidence/behavior-workflow-n0-n3-independent-review-2026-11-26/nw1-review-executor.log)；实施补记见[设计§19](../design/unittest-discovery-minimal-convergence-design-2026-11-25.html#nw1-clarification)。文档交付使用现行同步、完整性、链接、术语、pending及diff检查；实际结果：同步/完整性/链接/术语/pending/diff六项检查均返回0；HTML/MD本地HTTP均为200。未做新的浏览器操作，沿用既有browser.user不可用限制，不冒称视觉验收。

**审查后决定（2026-11-26）：**用户确认关闭NW1，并授权仅提交本轮未提交的补记、独立Review及验证证据，不push；前述不commit建议为审查时点状态，不覆盖本次明确授权。既有规则、原迁移记录与历史审查结论保留。

## 6. Git自动维护权限报错排查（2026-11-30）

**结论：**当前直接阻断是六个远端跟踪引用/reflog路径归root所有、summer无写权限，导致创建origin/main.lock失败；本轮完整检查未发现对象、引用连接或commit-graph损坏。a811d764a3a21081deaea4854663a4c632a21fd1及其父提交仍可读，自动维护报错没有使该次commit失效。维护未完成与提交成功须分别报告。

**证据：**报错链为自动打包提示→refs/remotes/origin/main.lock Permission denied→failed to run reflog→gc task failed。当前用户uid=501（summer），.git/refs/remotes与其origin目录、main文件，以及.git/logs/refs/remotes与其origin目录、main文件共六个路径为root；目录0755、文件0644，无当前用户写权限，ls未显示ACL或不可变标记。锁文件创建需要父目录写权限，单改main文件权限不能解除此阻断。没有发现遗留.lock或gc.pid，当前无gc.log。不能据现有证据断言此前具体哪个程序或sudo命令造成root归属，也不能排除当时宿主沙箱同时限制；已确认的宿主文件权限本身足以阻断普通用户维护。

**完整性验证：**`git fsck --full --strict`返回0，仅365条dangling提示，无missing/broken/corrupt诊断；`git commit-graph verify`返回0；分支/标签等引用可解析，git count-objects报告garbage=0。dangling代表未被当前引用根使用的对象，不等于损坏；本轮未清理它们。现有7114个松散对象、一个pack，维护压力仍在，但本次不据此判定提交丢失。该检查不证明远端最新、不排除未来介质故障，也不是业务测试。

**最小处理建议（未执行）：**先保留引用/reflog内容和权限清单，确认无其它写入任务；由有权限的管理员仅把上述六个路径的owner改回summer:staff，保留模式和内容。不递归chown整仓库、不chmod 777、不删除lock/ref/reflog，不重写提交。确认后可按下列精确清单处理：

```
sudo chown summer:staff \
  .git/refs/remotes \
  .git/refs/remotes/origin \
  .git/refs/remotes/origin/main \
  .git/logs/refs/remotes \
  .git/logs/refs/remotes/origin \
  .git/logs/refs/remotes/origin/main
```

objects中另有五个root归属路径（pack/idx、commit-graph、objects/info/packs和一个松散对象）。只读pack/对象文件本来就可以是0444，相关目录归summer且可写；它们不是本次main.lock错误的直接证据，不预防性扩大chown。若后续出现指向这些路径的独立写入错误，再按实际操作判断。

**处理后验收建议：**首先核对六个路径owner及当前用户写权限，引用/reflog内容SHA不变、HEAD和暂存未变；然后在新/空的本任务临时目录设GIT\_TRACE\_REFS，执行一次`git -c gc.pruneExpire=never -c gc.reflogExpire=never -c gc.reflogExpireUnreachable=never gc --no-detach`，保留退出码和输出；该命令仍可能重打包、修改辅助元数据，应在明确批准后执行，不用于本轮只读排查。最后重新执行fsck与commit-graph verify并核对引用OID。无需修改全局gc设置或永久禁用自动维护，也不需要reset/amend/rebase、重新提交或push。

**本轮范围和原件：**仅本既有审查HTML/生成MD与本节新证据落盘；并行任务的索引及post-release审查文件保留，不触碰其差量。[权限/完整性诊断](evidence/behavior-workflow-n0-n3-independent-review-2026-11-26/git-maintenance-20261130/diagnosis.json)、[完整fsck原始输出](evidence/behavior-workflow-n0-n3-independent-review-2026-11-26/git-maintenance-20261130/fsck-full-strict.log)、[引用及对象统计](evidence/behavior-workflow-n0-n3-independent-review-2026-11-26/git-maintenance-20261130/refs-and-count.log)。未执行chown/chmod、gc/prune、commit/push；维护恢复尚未验收，不标为已修复。

本节文档交付：同步、完整性、链接、术语、pending及diff六项检查均通过；原并行索引/审查路径字节、HEAD和暂存保持。旧5891预览服务当前不可达，未启动或重启用户服务，交付使用本地HTML/MD文件；不声称本次浏览器视觉验收。

### 6.1 最小修复实施结果（2026-11-30）

用户明确批准仅修正六路径归属，再做保留对象/reflog的维护与完整性复验，禁止commit/push。已保存维护前所有12905个对象的OID/类型/大小清单、全部引用与reflog备份及摘要、2238份既有证据摘要和原并行差量定位。计划额外设置gc.packRefs=false以保留引用文件位置，其余对象/reflog过期均为never；命令尚未运行。

**实际阻塞：**sudo -n返回需要密码；随后相同六路径的macOS系统管理员授权框返回“用户已取消”（-128）。未收集密码、未改归属/权限，未运行GC、prune或维护后fsck/commit-graph，不以此前只读诊断代签修复完成。六个路径uid/gid/mode、现存引用/reflog内容及HEAD/暂存/index均与实施起点一致。并行既有路径与历史摘要逐项对照结果见[阻塞与保全结果](evidence/behavior-workflow-n0-n3-independent-review-2026-11-26/git-maintenance-20261130/repair/result.json)；不回退其它任务的变化。

下一步仅需管理员完成§6已列出的精确六路径chown，或在后续系统授权框中完成批准；此后才能继续本次已批准的维护与复验。此前授权范围不需重新设计，不扩大到整仓归属或旧pin。当前状态为未完成，未commit/push。

### 6.2 再授权后完成结果（2026-11-30）

用户再次明确授权同六路径，系统管理员授权成功，六路径归属已为summer:staff。Git 2.39不支持--no-detach，首次仅参数解析失败；改用gc.autoDetach=false，并保留gc.packRefs=false及三个过期配置never后，维护返回0。fsck --full --strict及commit-graph verify均返回0。原12905个对象全部仍在，原引用OID、reflog字节、HEAD、index与维护期间已有代码差量不变；宿主新增一个refs/codex快照引用，非原引用改写。未commit/push。

复盘：Git维护权限错误。①定位为六个root归属引用/reflog路径；②根因为普通账号不能在其父目录建锁，最初root写入来源未知；③盲区为提交成功未覆盖后置维护，且旧建议选项不兼容本机Git；④仅chown六路径并执行兼容保留式维护；⑤维护退出0、完整对象与commit-graph校验通过；⑥对照原对象集合、引用、reflog及代码差量保持，未扩大归属修改；⑦后续Git操作使用普通账号，维护前按本机git gc -h核对选项，权限报错先定位精确路径。先前阻塞记录保留历史时点，当前已完成。实际结果见[完成验证记录](evidence/behavior-workflow-n0-n3-independent-review-2026-11-26/git-maintenance-20261130/repair/completed.json)。

**关闭决定（2026-11-30）：**用户确认关闭本次Git权限问题，仅提交本轮排查、修复和验证的文档及证据，不纳入并行改动、不push。上文未commit等陈述保留各历史时点含义，本条记录最新提交授权。

### 6.3 对13a8979的独立核对

**审查结论：通过，未发现可操作问题。**提交父节点为a811d76，共15个文件：既有审查HTML/MD两份和本次Git维护专属证据13份。除两份审查文档外，父提交已有树路径无变化；没有代码、规则、API设计、索引或并行质量审查差量。

逐字节对照提交前保存的证据摘要，13份证据均匹配；原§1–5正文完整保留。引用/reflog归档8份原件逐项匹配维护前SHA，12905条对象清单的数量及排序摘要匹配，首次取消授权、选项兼容失败和最终成功结果均保留。并行文件与提交前摘要一致、未纳入本次提交；诊断清单中记录的并行路径/SHA是隔离依据，不代表纳入其源码内容。

建议接受该提交，无需修订或继续扩展流程。本次只核对提交与保留证据，不重复执行GC或完整fsck，不推断远端状态。核对结果见[独立核对摘要](evidence/behavior-workflow-n0-n3-independent-review-2026-11-26/git-maintenance-20261130/commit-review.json)；本节仅补既有审查载体，未commit/push。

**补充独立核对1d6e8cb（2026-11-30）：通过，未发现需处理的问题。**父提交为13a8979，差量严格为本审查HTML/生成MD与commit-review.json三份文件；提交字节与提交前范围快照匹配，原历史正文完整，核对摘要指向正确父提交。没有纳入API设计、索引或并行审查文件。当前并行的API设计及索引相对旧快照已有后续更新，不能宣称其当前字节仍等于旧快照；这些工作区变化未进入1d6e8cb，本次不回退或修改。本次仅核对既有提交并在原载体补记，不新增核对框架/证据文件，不commit/push。

[Markdown 版](behavior-workflow-n0-n3-independent-review-2026-11-26.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
