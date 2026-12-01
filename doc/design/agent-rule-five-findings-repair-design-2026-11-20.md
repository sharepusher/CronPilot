# Agent规则治理五项审查修复设计 rev.1（2026-11-20）

> HTML 版：[agent-rule-five-findings-repair-design-2026-11-20.html](agent-rule-five-findings-repair-design-2026-11-20.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Agent规则治理五项审查修复设计

rev.1 · 首稿2026-11-20，补充校核2026-11-23 · 状态：rev.1已确认；B0–B4本轮隔离候选验收完成

**确认门禁：**2026-11-23用户明确确认按rev.1的B0–B4实施R1–R5；已完成本设计范围的隔离候选验收。本轮不commit。原确认前设计时态保留，实际结果以§13为准。

## 版本记录

| 版本 | 日期 | 内容与确认状态 |
| --- | --- | --- |
| rev.1 | 2026-11-23（首稿2026-11-20） | 首次修复设计于2026-11-23获明确确认，按B0–B4落地；§1–§12保留确认方案，§13登记当前真实结果与七要素复盘。 |

## 交付契约矩阵

| 对象/传输 | 调用方/认证 | 唯一性与责任 | 缺失/非法处理 | 结果与证据关联 | 验收及交付 |
| --- | --- | --- | --- | --- | --- |
| 规则mdc/AGENTS文本 | Agent/Reviewer，本地仓库授权；不改变加载元数据 | 每一义务只有一个展开处；跨域仅触发和定位 | 少任一触发/禁止/验收子句即不能签收 | 原源文件+行段+SHA→义务ID→当前正文位置 | 逐项正反核对；不以目标页浏览器代替smoke全矩阵 |
| 旧台账与历史HTML/MD/证据，文件只读 | 历史审计消费者；与产品认证无关 | 本设计的source-baseline固定既有文件路径和字节；旧结论保留历史身份 | 缺件或变字节为FAIL；不能重算历史SHA掩盖漂移 | 原件不变，现行勘误另加新文件及parent\_sha256 | 连接前后清单核对；原路径继续可读但不执行旧危险复验脚本 |
| 新增migration-overlay.json，拟议修复批次产物 | 修复Agent与Reviewer；不授权业务演进 | 原台账+一个显式修订层形成当前视图；不是另一份平行全量台账 | 父SHA不符、重复覆盖键、漏义务/坏目标或未说明消失均失败 | 稳定源键、子义务、现行目标、理由、R编号与验收证据 | 独立解析旧源/目标正文，不能只验证标题存在 |
| 新专项复验CLI，计划scripts/verify\_agent\_rule\_repair.py | 本地验证者；无登录、无网络/DB/应用导入 | 显式source-root/保全基线/overlay/output-dir；每次拥有新空输出目录 | 写前拒绝历史路径、输入重叠、符号链接及非空目录；前置错误非零 | run\_id、命令、输入前后SHA、逐项结果/退出码、日志路径；不回填旧目录 | 真实CLI正控/负控/关键守卫变异校准；source未知不能PASS |
| 设计/后续交付HTML与MD，docs GET | Reviewer；无登录文档GET，业务服务/docs/或独立文档预览 | 本文状态与未来实际结果分开；双索引登记 | 仅设计检查通过不等于R1–R5修复通过 | 版本记录、确认原文、分批状态、复盘与新证据 | 完整URL、HTTP字节一致、浏览器打开；纯文档不启动业务应用；当前5002文档预览 |

## 1. 问题、根因与来源边界

本设计承接[独立审查rev.1](../qa/agent-rule-consolidation-independent-review-2026-11-20.html)的R1–R5（4项P2、1项P3），父方案为[G1–G4治理设计rev.1及历史实施记录](agent-rule-consolidation-and-execution-efficiency-design-2026-11-20.html)。目标是补回义务、修正当前定位、消除冲突与重复，并使复验不再写入历史证据。保留旧台账与历史报告，不把旧PASS改写成新的签收。

| 发现 | 当前事实 | 行为层根因/现有验证漏洞 |
| --- | --- | --- |
| R1/P2 | P17从旧AGENTS:50合并时漏掉模板语法与其它渲染链路改动触发 | 用较窄通则覆盖较宽条目，没有取触发条件并集；原检查只确认源行有归属和smoke字样 |
| R2/P2 | 原颜色节的Vue构建/产物义务实际在F02-BUILD，台账仅指F02 | 把含多个义务的段落当原子条目；分句账继承段落目标，未独立核对落点；标题存在不证明语义覆盖 |
| R3/P2 | P16全局要求control-group，Redesign现行CI将其判legacy-class | 逐字保留历史通则时没有限定模板体系；检查读取了规则却未交叉验证现行门禁 |
| R4/P2 | 旧reproduce-audit.log固定向implementation写4类结果文件 | 把原证据存放目录复用为输出目录，缺少写前路径/所有权边界；复验可改变被复验记录 |
| R5/P3 | T02/B-LINT重复Ruff；B22/B-AJAX重复前端字段规则 | 逐原段保留而未对共同义务与独有义务做分拆，唯一展开处未真正落实 |

设计写入前已读取相关规则、原migration/reproduce脚本、审查证据、check\_ui\_contract.py的真实legacy-class逻辑、audit\_hardcoded\_colors.py现有参数以及测试文档引用检查。来源指纹见[source-baseline.json](../qa/evidence/agent-rule-five-findings-repair-design-2026-11-20/source-baseline.json)，带行号输入见[design-inputs.log](../qa/evidence/agent-rule-five-findings-repair-design-2026-11-20/design-inputs.log)。本轮不调用旧复验脚本，不再复跑已明确的旧缺陷探针。

## 2. 历史保全与增量勘误方案

**推荐保全后另建修订层。**直接修写原migration.json/obligation-clauses.log可让历史映射看似一直正确，无法满足本次保全要求；完整复制再维护第二份全量账又会制造新的并行真相。因此旧文件保持字节，新账只记录差量，当前视图必须显式组合且验证父指纹。

| 对象 | 本次设计轮 | 确认后修复轮 |
| --- | --- | --- |
| 原治理/审查报告HTML/MD及两套原证据树 | 只读保护，不修改 | 继续只读；不覆写migration、原子分句、验证结果、原脚本及历史指纹；旧错误作为历史事实保留 |
| 新修复设计/HTML生成MD及双索引 | 只允许这些设计向写入和新的设计输入/检查证据 | 在本文唯一执行状态记录当前进度；索引注明当前修复入口，旧条目不删除 |
| 新修复批次证据目录 | 本轮不创建overlay/current结果以免冒称生效 | 使用本设计证据目录下新的implementation/目录且须不存在或空；拟议migration-overlay.json与独立运行归档放这里，不复用旧树 |
| 父台账完整性 | 记录原文件SHA，查阅不执行 | 读取旧源键与所有原记录；未被覆盖记录沿用；显式替换受影响映射，不能删除未处理源行 |
| 历史复验脚本/旧文档危险命令 | 保留原件，仅指出危险 | 不改字节/权限，不在真实根运行。AGENTS与tests/README及新索引清楚指向新入口，旧脚本只作历史样本，覆写风险只在拥有的临时副本复现；不能承诺历史命令物理消失 |

**基线分区：**source-baseline.json的protected\_sha256用于本次设计轮，全部文件必须未变。确认后，immutable\_sha256分区（历史原件和范围外文件）继续逐字节保护；approved\_rule\_inputs\_sha256仅包含§8批准的六个现行规则/入口文件，记录其实施前指纹，允许按已确认修复差量改变，不能要求修复后的规则仍等于旧指纹。每项获准变化须有差量、义务与验收证据，未授权部分仍受范围审查。新设计/索引/工具/overlay独立记新产物，不加入旧证据清单冒充历史。验证器须校验分区无重叠、并集等于完整基线，且获准路径精确匹配白名单；不能靠移动文件到可变分区绕开保全。

修复准入应先将本设计基线与现工作区逐项比对。有不相关并行变化时按归属排除并记录；被保护输入变动则核实原因并修订设计，不覆盖回旧字节。保护清单中缺件/内容漂移阻断历史保全签收；不通过重算原账摘要解决。

## 3. R1：恢复完整冒烟触发，不降低矩阵

拟改project P17冒烟行，采用原义务并集：

> 凡跨层重命名、Jinja2 filter注册变更、模板语法变更以及其它影响model→service→repo→view→template渲染链路的改动，实现完成后必须执行python scripts/smoke\_routes.py --check，对当前Redesign全部声明请求场景（GET/POST/API/错误路径）逐项运行并确认无500；数量从当次声明集合与输出取。已有真实浏览器、角色正反与其它适用门禁继续叠加，不能替代此矩阵。

只改Jinja条件/宏/include、渲染上下文也属于触发示例，不要求同时发生命名或filter变化。纯文档、mdc或复验工具改动没有产品渲染链路字节变化时，不凭文字恢复这一规则就运行产品全量；它们仍须本身的规则/工具验收。live是有限探针，其使用与保证范围沿用现有README，不把它扩大为完整业务成功验收。

验收必须包含“仅模板语法变更、无filter/重命名”的正向触发案例，以及在临时规则副本删除模板触发、删除其它渲染链路、把必须改为可选、把完整声明集合改为仅目标页的负控。人工核对语义与原源条款，专项检查的文字/位置断言只作辅助。

## 4. R2：把复合条目拆成可追溯义务

旧project颜色节的独立义务须逐一核对：模板/Vue颜色禁令、语义变量及定义位置、颜色审计和现有输出入口、Vue构建、构建产物随源码提交、对应CI职责。具体源数值不抄到本设计；从原源与现规范直接读取。

F02继续负责颜色；F02-BUILD提升为与F02同级、紧邻F02的独立章节，ID保持不变，F02显式链接该构建章节。新overlay针对原project:514–522源条目逐子义务列F02/F02-BUILD全部去向；不是把两个ID随便写进targets就算完整。

| 新勘误记录字段（拟议） | 最小语义 |
| --- | --- |
| schema\_version / parent\_ledger\_sha256 / source\_snapshot\_sha256 | 绑定旧migration文件与原源快照；不可将重算过的父文件当同一历史 |
| entry\_key | 原source路径、行段、源段SHA；旧记录无source\_sha时用已冻结源快照和精确行段计算段指纹；禁止仅靠标题或数组下标 |
| finding\_id / disposition / reason | R编号、修订理由及替换/别名语义；不能隐式吞掉旧记录 |
| obligations[] | 每项稳定ID、旧源子句定位/指纹、触发条件、必须/禁止/例外、验收要求、目标文件+准确章节ID+正文定位、人工核对结论与证据 |
| target\_aliases / effective\_mapping | 例如T02的Ruff义务指向唯一B-LINT，原T02其它职责保留；只能覆盖指定子义务，不能删除整段其它义务 |
| source\_before / source\_after / run\_reference | 当前批规则字节与验证来源；旧报告不重新签成当前；开始/结束输入变化则ERROR |

R1、R3和R5同样产生必要的子义务勘误；其余条目读取旧台账，不复制全量账。关联旧原子分句时按旧源定位生成当前视图，不改旧obligation-clauses.log。当前有效映射说明放本设计实施节与新入口，历史表仍称历史。

## 5. R3：以模板体系限定旧风格要求

拟将P16的方案要求拆成明确适用分支：旧Simpleboot模板沿用其既有风格；Redesign必须对齐已确认Mockup对应节、现有组件/作用域及UI契约，不使用旧control-group/controls。其余设计七要素、页面对比、选项排序、表单契约与角色验收不变。

不修改任何模板、CSS、UI门禁、legacy-class列表或豁免。现有check\_ui\_contract.py的check\_legacy\_classes已读取确认：真实class token命中control-group会返回legacy-class。确认后只在临时样本/模块级调用中验证：合法Redesign样本通过；含control-group的Redesign样本继续失败；无关非法class依旧失败。该探针不代表实际产品浏览器验收，也不授权实施新页面。

## 6. R4：新复验入口与写前边界

拟新增专用于本次规则修复的scripts/verify\_agent\_rule\_repair.py，保留旧脚本原件。该入口只读取规则、旧源/台账、保全清单与新overlay，产生本次专项结果；不设计通用规则推理引擎、不修改现有runner/CI、不启动应用、浏览器、Hook宿主、DB或Docker，不导入manage/app。

CLI拟要求显式--source-root、--preservation-manifest、--overlay和--output-dir。历史根目录由已确认本设计保护清单确定，不允许调用方用空保护清单绕开；manifest自身需匹配本设计登记的预期SHA，实施时再固定具体值，不能自签历史。源根可为受控临时副本以支持反例；路径必须在该根内解析，不接受越界或符号链接目标。

| 阶段 | 拟议行为与失败边界 |
| --- | --- |
| 写前预检 | 解析全部输入/保护树与输出路径，检查非空目录、文件、符号链接及祖先符号链接、输入输出相交或包含关系、输出落历史树；拒绝时非零且不创建/覆盖指定目标，不先写日志再拒绝 |
| 取得输出所有权 | 只接受调用者指定的新或空目录；通过预检后用排他创建的run标识取得本次所有权。冲突/并发抢占非零，失败进程不删除胜出进程的文件；不清空非空目录 |
| 只读收集 | immutable分区全部原件校验；获准规则变化按确认差量和义务核对，不与旧SHA强行相等；台账父SHA/源段/目标ID与正文范围/分句去向检查；检测标题同名却无义务、坏别名与悬空引用。未知/遗漏/未经人工语义核对不报完整通过 |
| 输出与退出 | 保存命令、run\_id、输入前后SHA、逐R义务/正反校准/执行边界、原始日志。断言不符FAIL非零，收集/IO/输入变化ERROR非零；不得捕获异常后打印PASS。未执行前置能力NOT\_RUN，必需项仍非零 |
| 历史与现场 | 无论成功失败仅写本次拥有输出，不修改输入/旧证据/旧摘要/配置。失败保留本次输出便于诊断；重跑必须新目录，禁止覆盖。任何旧证据变字节均阻断 |
| 已确认的最终结果 | 专项通过仅代表本次规则/台账/复验边界；不代签产品smoke、浏览器、双后端、部署或Hook宿主；人工语义记录与CLI机械核对分开声明 |

实现单元测试必须针对真实新CLI/真实文件IO与生产检查函数，不复制其判断算法；不靠仅Mock write\_text宣称零覆写。历史目录设可写哨兵，指定其作为输出仍应在第一次写入前拒绝；不只依赖操作系统只读权限。并发、异常及guard变异均在拥有临时副本中完成，禁止在真实旧树试错。

替代方案是只保留临时脚本、让用户手动复制到新目录；该方式难以稳定限制实际输入/输出，且容易再次复用旧目录。因此推荐一个窄专项CLI与明确失败契约，代码只在确认后编写。

## 7. R5：指定唯一展开处，保留独有约束

| 义务 | 拟议唯一展开处 | 其它位置处理与保留项 |
| --- | --- | --- |
| Ruff门禁 | backend B-LINT | testing T02仅写触发→B-LINT；保留ruff check app/、零违规、提交前变量/import移除等触发、现有E/W/F/I与Python基线以及CI定位；不放宽配置 |
| AJAX响应结构/前端字段名 | backend B22 | B-AJAX仅引用B22公共字段义务；其错误code=1不得带url、表单数据保留原因、仅顶部非提交资源守卫例外、自检范围独立完整保留 |
| F02-BUILD | format稳定独立章节 | 不在多个规则重复构建全文；从颜色及Vue任务入口可定位；不删构建产物/CI义务 |
| 旧ID和入口 | 原ID保留为准确定位/别名 | 不删其它不相关章节，不改globs/alwaysApply；新overlay记录子义务去重后去向。AGENTS只追加必要修复/现行复验定位和历史命令警告 |

同类排查检查本轮涉及全文是否仍有相同义务多处完整展开；仅有短触发引用不算重复。同义重复的判定由Reviewer对正文核对，不以全文搜索某个词出现次数替代语义判断。若出现本次五项以外的新冲突，先记录，不顺手扩大规则整理。

## 8. 范围、文件白名单与明确排除

**无产品前端可见变更。**仅规则文本、修订记录与专项测试工具，不改产品模板、CSS/JS、业务/API/DB/配置或部署行为；本设计不需要产品Before/After Demo。文档索引新入口属于文档登记；若后续要改产品或展示行为，须先补设计/页面对比并再次确认。

| 路径 | 允许变化（确认后） |
| --- | --- |
| .cursor/rules/cronpilot-project.mdc | 仅P17触发恢复、P16模板体系边界及必要修复定位 |
| .cursor/rules/cronpilot-format-guard.mdc | F02-BUILD章节位置/层级和F02准确定位；对复合源原条款有遗漏时在对应所有者补回，不复制数值 |
| .cursor/rules/cronpilot-backend.mdc、cronpilot-testing.mdc | Ruff/AJAX公共/独有义务拆分及新验证入口定位；其余门禁保持 |
| AGENTS.md、tests/README.md | 仅新增当前修复/有效复验入口与危险历史脚本只作历史样本的说明，不恢复大段重复命令 |
| scripts/verify\_agent\_rule\_repair.py（新）、tests/test\_agent\_rule\_repair.py（新） | 仅本设计专项只读核对/新输出及真实CLI回归，无通用平台或应用/资源副作用 |
| 本文/同名MD、双索引、新修复implementation证据 | 新增勘误overlay、逐义务核对/结果/复盘；不删除旧条目，不覆写历史源或旧证据 |

禁止改原两套证据树、原治理/审查HTML/MD、旧脚本、Hook文本/事件/批准机制、pre-commit、现有CI/runner/smoke/UI/术语/图片门禁、测试基线/pin、requirements、Release或产品。当前方案无用户可感知产品变化，不虚构Release条目。保全或验收需超出此范围时先修订再确认。

## 9. 分批与准入

| 批次 | 内容 | 当批验收与继续条件 |
| --- | --- | --- |
| D0 本轮设计 | 落盘本文/MD、索引、来源与历史指纹 | 仅文档门禁、URL/浏览器、原规则/原台账/历史树字节未变；当前停在待确认 |
| B0 确认后准入 | 保存确认原文及范围，复核工作区归属/全部保护清单，建立新的修复implementation目录 | 源变化/保护清单异常不能用旧批准直接覆盖；给出实际差量与需重开内容 |
| B1 安全复验与测试（R4） | 先有拒绝旧目录/新空输出/失败保全的反例，再实现窄CLI与真实IO回归；首次使用只校验已实现的本批义务 | A4全矩阵及守卫变异校准；R1/R2/R3/R5未完成仍NOT\_RUN/FAIL，不给整体PASS |
| B2 规则义务恢复与范围（R1/R3） | P17并集触发与P16模板体系限定；新增对应反例，保留真实UI门禁 | A1/A3及不削弱公共约束矩阵；无产品字节变化不执行产品smoke或重启用户服务 |
| B3 落点/去重/勘误（R2/R5） | F02-BUILD整理、唯一所有者、增量overlay及逐源子义务/引用核对；更新当前入口 | A2/A5、全账当前视图完整性与所有旧源项仍可追踪；不回写旧台账 |
| B4 整体验证与同批复盘 | 在最终候选上执行新专项全矩阵、文档检查、范围外保护、浏览器文档复验；本设计记七要素实际结果 | A0–A6与范围检查全部实际满足才关闭R1–R5；缺必需能力继续阻断；保留服务与全部失败；不commit |

B1存在工具依赖，不能拿历史坏样本当完整产品合规，也不能提前要求尚未修复的条款PASS。只有已实现的验证器安全能力可单批签收；B4必须用不裁剪的完整矩阵。每批记录定位/根因/测试漏洞/修复/防护/同类排查/预防措施的实际内容，不以设计计划冒充完成复盘。

## 10. 逐项验收与反例矩阵

| ID/对象 | 正控/正常路径 | 负控/故障/变异 | 必须观察的断言 |
| --- | --- | --- | --- |
| A0 历史/范围 | 合法旧清单和源根读入，新源/证据按修复批独立记录 | 旧migration/分句/脚本/报告或任一冻结证据少一件、变一字节；父SHA不符；输入前后变化 | immutable旧件逐文件SHA全相等；获准规则差量必须可追溯且通过对应义务验收；越界变化必需FAIL/ERROR；新输出不得污染旧树；frontmatter及产品/CI/基线字节不变 |
| A1 R1触发并集 | 跨层重命名、filter注册、仅模板语法、仅渲染上下文四类分别要求完整smoke；只改文档不误触发产品验证 | 临时规则副本删除任一触发、把must变optional、完整集合缩为目标页或用浏览器抵扣 | 不能只匹配smoke字样；各负控须具体指出触发/强制性/完整性哪项失效；无关错误不能冒充识别到R1 |
| A2 R2义务落点 | 原颜色节逐子义务映射F02或F02-BUILD，构建/产物/CI都在实际正文；旧台账原字节保留 | 仅目标标题在但正文缺构建；target仅F02；少产物同提交或CI；坏/重叠源键；重复覆盖；别名环；仅伪字符串提到章节 | 每项可追到精确源子句与唯一所有者；遗漏/悬空/无效引用非零；同一规则ID只能有一个当前定义，引用允许多处 |
| A3 R3模板体系 | 人工依据Redesign样例选择现行Mockup/UI契约；旧模板分支仍保留原风格范围 | 恢复无条件control-group要求；合法Redesign样本不误报，control-group/controls非法样本由现有UI检查继续拒绝 | 范围说明和真实现有检查一致；不改legacy列表/豁免；页面对比与表单/角色约束未变；不冒称产品UI已跑 |
| A4-a 输出与失败 | 新目录/空目录可拥有；连续两次用两个不同目录，输入/历史不变，run\_id独立 | 历史目录/其新子目录/输入所在目录/非空目录/已有文件/符号链接路径/并发相同输出 | 首次写之前拒绝非法路径且哨兵不变；并发最多一方拥有；失败方不删除其它运行输出；已有结果永不覆盖 |
| A4-b 故障与校准 | 普通成功、语义FAIL、收集ERROR均只写本次拥有输出并保留记录 | 检查中异常/写输出失败/源变化；在临时副本移除历史路径拒绝或非空守卫；制造无关异常 | 真实CLI/真实IO测试识别目标守卫失活；无关异常为ERROR非零而不是负控PASS；测试不调用危险旧脚本于真实根 |
| A5 R5唯一归属 | B-LINT全量Ruff义务，T02只触发引用；B22字段契约，B-AJAX只展开独有错误url语义 | 删零违规/提交前触发/CI定位任一；删错误url禁止/资源守卫例外/既有自检；复制全文再放一个新ID | 去重后公共/独有义务逐条与原源对应；目标失效可检出，重复展开由人工复核指出，不能整段删B-AJAX |
| A6 交付与证据边界 | 当前完整专项结果、文档URL、HTML/MD/索引和同批七要素复盘 | 仅B1/定向通过冒称全部修复；缺项/NOT\_RUN/SKIP当PASS；旧结果重签；宿主配置当触发 | 最终完整矩阵required实际PASS；旧与新运行分开；浏览器/真后端/部署要求未减少，未执行不代签 |

不在真实仓库里删除规则或改历史文件来做负控；所有变异基于有归属的临时副本。对只读检查器的测试须调用其实际实现/CLI，不另造一份判断算法。机械检查验证特定明示不变量，完整语义仍需按原子义务清单人工独立核对并记录证据，不能将字面量存在升级为“全规则语义正确”。

## 11. 命令、结果与实现前置

**以下新脚本/测试命令为planned，确认后才创建并执行，当前不存在不算失败。**实施时先核实新模块/符号真实存在再使用import。专项仅按源契约记录层级；unit、CLI、人工规则核对、浏览器文档展示各自声明。

```
# planned：B1–B4实施后，固定完整专项矩阵
.venv-py311/bin/python -m unittest tests.test_agent_rule_repair -v
# planned：路径必须显式给出；本设计implementation目录的具体文件在实施后才生成
.venv-py311/bin/python scripts/verify_agent_rule_repair.py --source-root /Users/summer/projects/opensource/CronPilot --preservation-manifest doc/qa/evidence/agent-rule-five-findings-repair-design-2026-11-20/source-baseline.json --overlay doc/qa/evidence/agent-rule-five-findings-repair-design-2026-11-20/implementation/migration-overlay.json --output-dir /private/tmp/cronpilot-rule-repair-final-new-empty
```

输出原始目录先在文档树外新空路径生成，完成后按原字节归档为.log/.tar.gz并核对归档成员路径与SHA；文档树中的JSON摘要只列状态/命令/链接/指纹，不嵌入完整机器诊断或借此放宽术语扫描。原始失败与重试都保留。上面的output-dir示例用过后必须换新路径。

现有文档检查在设计轮与最终交付均适用：

```
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
.venv-py311/bin/python scripts/check_terminology.py --check
bash scripts/check_pending_sync.sh
.venv-py311/bin/python -m unittest tests.test_check_doc_completeness -v
```

确认后的工具/规则修复另执行ruff check app/作为既有门禁，新增Python文件按项目现有lint规则检查。pytest/新依赖/新CI不在授权中；不重启用户服务或重复产品全量来凑“验收充分”。如果实施实际触及产品渲染链路，必须停下扩范围设计，不能利用本设计跳过恢复后的P17。

## 12. 风险、降级与回滚

- **源复合义务遗漏：**不能只修审查举出的一个短句；B3对全部受影响源行分拆，原账未覆盖条款必须说明，未知不能签收；这不授权任意扩大规则整理。
- **修订层变成第二份全量账：**只保存带父指纹的差量，一个当前视图；原记录不能静默丢失。父账变化暂停，不自动迁移到新SHA。
- **形式化检查自证：**具体验收反例和守卫失活校准独立于实现分支；人工核对与CLI结果分列，不能以全部marker都在判无遗漏。
- **输出路径竞态：**写前相交/符号链接检查与排他所有权结合；本批不承诺对恶意管理员并发替换整个文件系统的安全保证，但本工具不得默认写历史树。
- **旧危险命令仍可被手工调用：**保留原件意味着物理上仍存在；现行入口明确弃用并给新命令，不把历史报告改成已修复；不为消除此风险偷偷改原件。
- **回滚：**仅撤销本批有归属的规则/工具差量；新旧证据保留。回滚导致义务或安全入口失效时将当前状态标未关闭，停止该复验入口，不能恢复旧危险命令。禁止reset/checkout覆盖其它工作区改动。

未来同批复盘以R1–R5定位：根因为复合义务/适用边界/证据所有权缺口；防护为A0–A6；预防落在新专项回归、唯一展开处与显式修订层。实际测试结果、同类排查与最终差量须实施后填写，当前不写已修复或已关闭。

## 13. 当前执行状态、逐项验收与七要素复盘

**2026-11-23：B0–B4本轮隔离候选验收完成，R1–R5本设计范围已修复；未commit/stage/push。**用户确认原文见新implementation/confirmation.log。§1–§12为保留的已确认设计方案，不重新解释为待批准；具体实际结果以本节及原始证据为准。

**当前工作区直接复验未通过：**并行任务在同一testing规则的T-EDIT追加了三项P2防护，并在tests/README追加了接口门禁及资源防护两节。严格复验器返回`FAIL / unapproved_section_changed:T-EDIT`；首个直接FAIL与完整回归失败原始记录保留。未移除这些追加、未放宽守卫、未把旧PASS重签为当前工作区通过。

**本轮签收对象：**B0起点加本轮R1–R5差量的148文件隔离候选；仅在该临时副本排除上述并行追加，真实工作区原样保留。最终16项与CLI均在同一个候选上运行；正文与工具除这些明确外部追加外对应当前本轮差量。候选清单见implementation/candidate-inputs.json，原字节可从implementation/owned-candidate.tar.gz还原至另一个新空目录。该结论不是整个并行工作区的完整验收；直接复验的来源漂移必须另行审查后建立新批准起点，不能自动豁免。

```
cd /private/tmp/cronpilot-rule-repair-candidate-v3-20261123
/Users/summer/projects/opensource/CronPilot/.venv-py311/bin/python -m unittest tests.test_agent_rule_repair -v
/Users/summer/projects/opensource/CronPilot/.venv-py311/bin/python scripts/verify_agent_rule_repair.py --source-root /private/tmp/cronpilot-rule-repair-candidate-v3-20261123 --preservation-manifest /private/tmp/cronpilot-rule-repair-candidate-v3-20261123/doc/qa/evidence/agent-rule-five-findings-repair-design-2026-11-20/source-baseline.json --overlay /private/tmp/cronpilot-rule-repair-candidate-v3-20261123/doc/qa/evidence/agent-rule-five-findings-repair-design-2026-11-20/implementation/migration-overlay.json --output-dir /private/tmp/cronpilot-rule-repair-reproduce-next-new-empty
```

B0保存138项设计基线和2616项工作区起点；B1安全专项9项PASS；B2恢复触发与模板分支并定向核对；B3落点、去重及增量勘误；B4最终隔离候选完整16项专项和实际CLI PASS。旧账183条不变，显式差量覆盖9条、49源行/59核对单元，其余174条继承；这些是规则审计计数，不是产品测试数。

| 发现/批次 | 实际修复 | 实际验收 | 层级与限制 |
| --- | --- | --- | --- |
| R1 / B2 | P17恢复跨层重命名/filter/模板语法/其它渲染链路触发并集；完整声明矩阵、无500和其它门禁叠加 | full-isolated-final.log的规则负控：四触发逐个删除、必须改可选、完整集合缩为目标页均拒绝；最终CLI R1 PASS | 规则文本和真实CLI层；本次未改产品，不冒称已执行产品smoke |
| R2 / B3 | F02与紧邻同级F02-BUILD；补回颜色报告/映射/导出与CI；旧账+9项差量 | 完整专项拒绝空正文/构建缺失/产物同提交缺失/CI缺失/仅F02假落点/坏源键/父指纹/正文/重叠/别名环；CLI映射PASS | 人工逐源语义记录见semantic-review.log；机械位置/指纹不是独立语义证明 |
| R3 / B2 | 旧Simpleboot与Redesign分支；未改UI门禁或模板 | 完整专项调用真实check\_legacy\_classes：合法样本通过，control-group/controls/form-control继续legacy-class；无条件旧风格负控被拒绝 | 真实现有检查函数层；不以样本代签产品浏览器 |
| R4 / B1+B4 | 新只读CLI、固定保全基线、新空输出、历史/符号链接/输入/非空拒绝、排他所有权 | 9项安全回归及最终16项完整专项PASS；真实并发两CLI仅一方拥有，异常/IO/漂移非零，两项关闭守卫校准均检出；final CLI输入前后相同 | 旧危险脚本物理保留；当前入口警告禁用，不在真实根运行。CLI PASS需同时引用安全测试 |
| R5 / B3 | Ruff唯一B-LINT、公共AJAX字段唯一B22，T02/B-AJAX为触发引用，错误url独有义务保留 | 完整专项拒绝零违规/提交前/CI丢失、重复展开、错误url和资源守卫例外丢失；B-LINT/B22正文与B0完全相同 | 去重只移公共展开；全库规则查同类，不扩其它冲突修复 |

### 复盘：规则迁移义务与证据所有权缺口

| 七要素 | 实际记录 |
| --- | --- |
| ①定位 | 独立审查R1–R5：旧AGENTS:50/145/207、旧project:286–314/485–493/514–522、旧format:34–39、旧backend:255–262；实际唯一落点P16/P17/F02/F02-BUILD/B22/B-AJAX/B-LINT/T02。各B0差量日志和增量台账可逐行定位。 |
| ②根因 | 按段落迁移没有分拆触发、约束、例外和验收；误用较窄P17代替较宽源义务；沿用全局旧模板风格；复验输出所有权与历史输入混用；保留原段时未拆公共/独有契约。 |
| ③测试漏洞 | 旧检查确认源行有去向、目标标题存在和关键词出现，不能发现复合条款落错正文或触发变窄；缺真实IO拒写和守卫失活反例。首轮新测试还暴露了整文件变异污染其它子用例、恢复不在finally和误用UI结果键，原始失败已保留。 |
| ④实际最小修复 | 仅六个批准规则/入口文件、新CLI/测试与本文/双索引/新证据。R1恢复触发并集；R2独立构建落点和增量勘误；R3模板体系限定；R4显式新输出与安全契约；R5唯一展开处。旧两套证据、旧设计/审查和原migration/分句账不动。 |
| ⑤新增防护与真实结果 | tests.test\_agent\_rule\_repair完整16项PASS（无skip），含四触发、正文/映射、真实UI函数、实际CLI/IO/并发、错误与输入漂移、两项guard关闭校准；隔离候选新CLI全矩阵PASS且前后输入相同。既有ruff check app/及新文件lint PASS。失败首轮与修复条件详iteration-observations.log，不以单元/机械检查代签产品层。 |
| ⑥同类模式排查 | 逐受影响源非空行49项和59个核对单元（含标题/上下文）；全183旧条目仍可读，174条未受影响映射继续继承。四个已改mdc其它规范正文/frontmatter逐字未变；F02-BUILD移走后F14分隔空行仅规范为文件末尾单换行；B-LINT/B22完整正文保留。全文搜索确认公共Ruff/字段义务唯一展开、F02-BUILD无重复定义。范围外和旧证据指纹核对另附，不把实现Agent自查称独立Review。 |
| ⑦可落地预防 | 新增scripts/verify\_agent\_rule\_repair.py读取固定SHA保全清单、按稳定源键与实际正文核对显式overlay，每次只写新空目录。新增16项真实回归，变异限定目标章节并finally还原。第三方可按tests/README.md两条命令复现；不执行旧reproduce-audit.log，不复制第二份全量台账，不更改现有门禁配置。 |

保全清单的预期SHA：`8a51e032d18decb2805bbbd338c9be01dd99ca598d5f68866047ac4d997b1419`。本轮设计基线分区沿用原件；实施只允许六个获准输入按确认差量改变，132项immutable文件继续原字节保护。旧reproduce-audit.log仍然存在，仅作历史样本；禁止在真实根执行。完整CLI/安全回归是现行入口，不依赖旧脚本。

首个B3运行因EDIT条目是规范列表而非标题返回FAIL，随后只修正新工具的真实定位方式；完整回归首轮失败和后续修复均保留。最终结果不覆盖历史NOT\_RUN/ERROR，不把Hook配置存在视为宿主事件通过。本轮差量没有产品字节变化，产品smoke/浏览器角色/双后端/部署不触发，不以本专项代签任何现有产品验收。

证据入口：[逐项验收摘要](../qa/evidence/agent-rule-five-findings-repair-design-2026-11-20/implementation/validation.json) · [唯一增量勘误](../qa/evidence/agent-rule-five-findings-repair-design-2026-11-20/implementation/migration-overlay.json) · [逐义务人工核对](../qa/evidence/agent-rule-five-findings-repair-design-2026-11-20/implementation/semantic-review.log) · [完整16项日志](../qa/evidence/agent-rule-five-findings-repair-design-2026-11-20/implementation/full-isolated-final.log) · [原始运行归档与逐成员SHA](../qa/evidence/agent-rule-five-findings-repair-design-2026-11-20/implementation/archive-index.json) · [失败与重试条件](../qa/evidence/agent-rule-five-findings-repair-design-2026-11-20/implementation/iteration-observations.log)。

文档门禁、HTTP/浏览器展示、开发库表清单及工作区范围检查的实际结果记录在validation.json；其PASS只代表各自边界。预览使用既有5002纯文档服务，不启动业务应用。

[Markdown 版](agent-rule-five-findings-repair-design-2026-11-20.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
