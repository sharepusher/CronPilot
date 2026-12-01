# 单一Redesign界面测试残留清理设计与准确性评估

> HTML 版：[single-ui-test-residue-cleanup-design-2026-11-13.html](single-ui-test-residue-cleanup-design-2026-11-13.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 单一 Redesign 界面：测试残留清理设计与清单准确性评估

rev.2 · 2026-11-13 · **用户已明确确认rev.1；C1–C7实施与本轮专项验收已完成，保留既有视觉审批及发布门禁未通过事实。**承接用户“梳理残留的测试用例，并评估清理列表的准确性，然后实施”。本次适用项目规则“本轮已确认”例外，按已确认清单实施；原设计与基线证据保留。最新实施、复盘与结果见[§8](#delivery)。

## 版本记录

rev.2：记录用户对rev.1的明确确认、C1–C7实施、断言保全与新增防护、七要素复盘和实际验证；没有扩展到产品字段退役或其他审查问题。

rev.1：根据生产消费者、测试方法和调用方逐项核对，确定双版本重复与无效状态注入的清理范围、替代方法ID、保留项、分批和验收；已有49条定向基线通过，源文件指纹未变。不把关键词命中直接视为删除依据。

## 交付契约与范围

| 对象 | 契约 | 验收边界 |
| --- | --- | --- |
| 路由冒烟 | 单一Redesign渲染链；每个声明请求场景一次；保留GET/POST/API/错误路径 | 按场景ID/定义集合核对，不把模式标签或重复次数当独立覆盖；现行--check入口保持。 |
| 详情页与局部刷新 | 真实路由、模板身份和业务断言保留；清除无消费者Cookie/g/Session注入 | 合并必须保留两份旧用例的断言并集、角色与失败场景；不为减少方法数削弱测试。 |
| 截图与浏览器 | 只移除无效UI版本Cookie，保留主题、角色、页面身份与独立基线审批 | 新目录执行既有14场景；比较基线不可更新，缺审批继续NOT\_RUN。 |
| 生产与历史证据 | 不改app/产品行为；不删除现行函数契约测试；历史文档/归档保全 | 产品文件本轮零主动修改；已有原件SHA保全；不连接GitHub、不运行外部后端或旧全量生命周期工具。 |

**无前端可见变更**，产品页面Before/After对比不适用。当前变更对象为测试、验收工具、门禁名称和现行维护说明。生产端点task\_detail\_v2与app.ui\_mode的字段清理另属产品改动，本设计不授权。

## 1. 问题与根因

旧界面退出后，测试与验收入口仍保留双版本开关和状态注入，导致相同模板重复运行并被称为v1/v2覆盖。当前40个模板全部位于redesign/；生产不读取cp\_ui\_version；ui\_mode.py仍返回ui\_mode，但当前模板/前端没有其消费者。测试写入g.ui\_version、session.ui\_version也没有生产消费点。

行为根因：退役完成标准只检查路由和模板，没有追踪“设置测试状态→生产读取→行为差异→验收说明”的完整链路；测试方法名称和模式循环被当成了覆盖证据。静态门禁也没有校准这些注入是否真正影响页面。本轮属于测试维护设计，不推断相关产品逻辑存在新业务Bug。

## 2. 清理列表与准确性评估

| ID/文件 | 发现与证据 | 拟动作/替代 | 准确性判断 |
| --- | --- | --- | --- |
| C1 scripts/smoke\_routes.py | \_run\_internal\_smoke按v1/v2循环，设置产品不读的cp\_ui\_version；43个请求定义各运行两轮；--live接收ui\_mode却未用来切换页面。 | 移除模式循环和Cookie，内存路径执行一次声明集合；去掉两个内部函数的ui\_mode参数和CLI --ui；帮助/输出改称单界面请求场景，不固定输出数量。 | 确认可清。保留原43场景的定义/顺序、测试数据、请求动作及断言；登录准备请求不计为场景。--ui的all/v1/v2均返回清晰参数错误，退出2，不静默忽略；仓库搜索未发现有效外部代码调用方，历史文档调用不改写为现行命令。 |
| C2 tests/test\_job\_log\_detail\_integration.py | 13个方法，11处cp\_ui\_mode Cookie；四个v1/v2方法实际经过同一详情模板链。两份存在记录测试各有独有断言。 | 4方法合并为2方法；移除该文件全部模式Cookie；保留其余9方法的角色/秒级cron/脱敏/时间线等断言。替代ID见§3。 | 确认可合并，不能只删v1：存在记录必须同时保留trace\_uuid与记录id；缺失记录必须保留“记录不存在”和无内部错误。增加目标模板身份断言。 |
| C3 tests/test\_dashboard\_partial.py、test\_exec\_logs\_partial.py、test\_oplog\_audit\_partial.py | 共3处before\_request函数只设置g.ui\_version=v2；当前生产路由无g.ui\_version消费者。 | 仅移除3处无效hook及其局部import，模块说明去除v2限定；保留所有局部刷新JSON、分页、过滤、未登录与角色断言。 | 确认可清状态注入，不能删整组AJAX测试。已有“全页可容忍错误”等弱断言另列后续问题，本轮不借去重把故障转skip或改变产品。 |
| C4 tests/test\_dashboard\_stats\_stability.py | 2处sess['ui\_version']写入；\_get\_v2\_dashboard被7处调用；所有统计口径断言仍有业务意义。 | 移除2处无效Session写入，helper改\_get\_dashboard并同步7个调用；保留5方法及过滤/统计断言。 | 确认可清。跨重命名全仓搜索旧helper名，避免调用方遗漏；不合并统计用例。 |
| C5 scripts/capture\_visual\_baseline.py、compare\_visual\_regression.py、verify\_test\_governance\_browser.py | 4处cp\_ui\_version写入：两个旧校准函数各1处，现行浏览器admin/viewer各1处。两个校准函数仍被test\_test\_governance\_validators调用，并非无调用死代码。 | 仅移除版本Cookie；保留cp\_theme、登录/角色、截图/像素、目录拥有和审批逻辑。viewer仅为移除Cookie而清理空列表调用，不改变上下文配置。 | 确认可清Cookie；拒绝顺手删除旧校准函数或覆盖现有基线。页面场景集合和浏览器行为边界不变。 |
| C6 .github/workflows/smoke-routes.yml、AGENTS.md、.cursor/rules/cronpilot-project.mdc、tests/README.md | 现行门禁名称/指引仍称86路由和v1+v2；README现行测试入口需说明新计数及无版本参数。 | 仅同步现行冒烟名称、适用范围和复验方式；不以固定43替换固定86，应引用实际场景集合/运行输出。历史交互等价约束保留价值，改为现行AJAX不退化要求，历史出处仍保留。 | 确认需随行为同步。历史Release Notes、设计/复盘原文和已冻结证据不批量替换；新实施报告解释旧计数。 |
| C7 tests/test\_ui\_mode.py | 11个TestCase方法直接调用现存inject\_ui\_mode；测试默认、非法/空值、theme及sidebar\_collapsed。人工模板字符串可消费ui\_mode，但它不代表真实产品页面支持两套UI。 | 本轮保留11方法，仅澄清模块说明“生产context processor返回契约，不是页面模式E2E”。不改app/ui\_mode.py，不删除该文件。 | **从删除清单排除。**删掉这些用例会在生产函数仍存在时丢失覆盖；将来退役字段必须以单独产品设计迁移测试，theme/sidebar测试仍须保留。 |

### 2.1 关键词误报与保留清单

- tests/test\_status\_postcommit\_snapshot.py的cron-status-retry-v1与cron-status-api-retry-v1：签名协议salt，与UI无关，保持字节不变。
- tests/test\_api\_scope\_s6.py的username='v1'：测试主体名称，不是界面版本。
- tests/test\_timestamp\_utils.py的v1/v2：时间采样变量，保护先后关系。
- tests/test\_p0\_phase\_a.py中的URL路径/v1：SSRF输入样本，不是CronPilot旧界面入口。
- scripts/benchmark\_registration\_scope.py的benchmark-v2/schema版本：证据格式或种子版本，保留。
- 注册关联表dual-write测试：数据迁移双写，不是双UI；不得清理。
- console-theme.css、console-filters、window.console与Classic Column术语：样式/控制台/ORM语义，不是版本分支。
- app/main/views.py的task\_detail\_v2端点及模板url\_for消费者：现行生产路由命名，本轮不重命名。
- 历史版本说明、设计/复盘与归档截图、visual\_baseline\_contract审批记录：保留原始事实和SHA。

### 2.2 准确性结论

清理判定同时要求：①生产无消费者或两测试落入同一生产分支；②旧断言逐项映射到替代ID；③调用方与现行说明能同步；④否定/角色/副作用边界不丢失。只满足“出现v1/v2”不允许删除。清单在设计阶段通过生产消费者搜索、AST方法/作用域盘点及49条原有用例实测复核；实施后的差分实验、断言保全与当前验收结果见§8，设计阶段基线不代替实施验收。

## 3. 断言保全与替代ID

| 旧方法 | 计划替代方法（同类TestJobLogDetailIntegration） | 必须保留的断言 |
| --- | --- | --- |
| test\_v1\_detail\_renders\_without\_error + test\_v2\_detail\_renders\_without\_error | test\_detail\_renders\_current\_template | 真实登录后200、Trace ID标题、trace\_uuid、记录id、无Internal Server Error；记录实际模板身份为redesign/run\_inspector.html。两个旧方法独有断言取并集。 |
| test\_v1\_detail\_not\_found + test\_v2\_detail\_not\_found | test\_detail\_not\_found | 200、记录不存在、无Internal Server Error；缺失记录分支保持，不以成功记录代替。 |

详情模块13→11只去掉两份无模式差异的重复动作；其余9方法不删除。49条定向基线对应模块实施后为47条既有契约方法（新增防护方法另计），仅为覆盖映射验算，不作为总方法数KPI。完整方法名与行号见原始inventory；全部断言在实施时逐项对照，不仅比较方法数量。

## 4. 方案、范围与结构约束

推荐仅清理测试层残留，暂不删除生产context processor字段。另一方案是同步删除ui\_mode并修改生产模块；这会扩大到产品契约退役和运行环境验证，当前测试清理没有必要承担，故本轮不选。新增依赖、全局UI规范迁移、路由重命名、旧全量脚本资源改造、live冒烟的宽状态修复和全仓弱断言重构均不在本批。

已读smoke\_routes内部/实时/CLI三个执行层、详情夹具与13方法、三个局部刷新夹具、统计helper及全部调用、两个校准工具/调用方、真实浏览器账号与Cookie路径。大文件作用域已用AST盘点：smoke\_routes.py 495行；详情343行。实施前重新核对实际作用域，去除外层循环后检查client上下文和两类请求循环归属；编译只是前置，必须真实运行冒烟确认每场景一次。不在设计中引入未读取实现的scheduler/DB API调用假设。

不删除任何文件；如实施发现需要删除文件或扩大白名单，先补清单与依据。基线PNG和历史归档本轮只读。工作区已有大量他人改动，只编辑本清单范围中的必要行并保存改前字节；源漂移不覆写、不回滚他人修改，重核清单后再继续。

## 5. 分批实施与验收（已确认设计）

| 批次 | 改动与出口 | 可复现验收 |
| --- | --- | --- |
| B1 去重详情与局部夹具 | C2/C3/C4/C7；保留映射、角色和所有独立方法；先记录改前快照。 | 现有六模块定向回归；逐项核对断言并集；新名称旧调用全仓排查；开发SQLite表完整性只读检查。 |
| B2 冒烟单界面与现行指引 | C1/C6；43定义集合全部保留、每项一次；--ui显式拒绝。 | 真实内存工厂--check运行；独立观察声明场景集合与实际执行标签一一对应，登录准备单列；--help无版本参数，--ui v1/v2/all均错误退出且不创建应用/服务。 |
| B3 截图与浏览器Cookie | C5；保留主题/角色/页面身份及审批保护；不得删除校准函数。 | 判定器与runner定向回归；js/http/browser新空目录执行；截图记录页面身份和当前模板，Viewer两条拒绝仍通过；缺审批视觉比较继续非零NOT\_RUN，不更新基线。 |
| B4 防护、复盘、全量与文档 | 新增tests/test\_ui\_test\_contract.py（原设计planned；rev.2已落地）；七要素复盘、源指纹/旧断言映射与HTML/MD/索引。 | 新门禁进入现有discovery，无新独立workflow；目标负控必须检出，合法协议版本不误报；全量unit及文档/lint门禁；清理后产品文件零主动变化，保持用户环境。 |

### 5.1 新防护的实际价值与校准

计划门禁只识别语义上的旧UI输入：测试/验收代码中写cp\_ui\_version、g.ui\_version或session['ui\_version']；cp\_ui\_mode的允许位置仅为test\_ui\_mode生产契约测试。不用全仓v1/v2关键词禁令，不把盐值、URL、用户名、基线数据版本号误判为残留。允许位置固定到相关测试模块/作用域并注明原因，不允许以任意注释绕过。

静态识别器必须有合法正控、针对每类写入的私有源码负控、协议/变量同名正控及语法错误独立ERROR；再对实际冒烟执行路径观察一次性场景集合。真实运行已证明去掉循环没有丢场景，静态守卫只防未来重新注入死开关，不能冒称浏览器行为证明。以下保留原设计计划入口；rev.2中该模块已落地，实际执行命令和结果见§8及运行清单。不可仅凭命令存在声称通过。

```
# 原设计复验入口；当前可执行，目标目录须新/空
.venv-py311/bin/python -m unittest tests.test_ui_test_contract tests.test_ui_mode tests.test_job_log_detail_integration tests.test_dashboard_partial tests.test_exec_logs_partial tests.test_oplog_audit_partial tests.test_dashboard_stats_stability -v
.venv-py311/bin/python scripts/smoke_routes.py --check
.venv-py311/bin/python -m unittest tests.test_test_governance_validators tests.test_run_test_gates -v
.venv-py311/bin/python scripts/run_test_gates.py --gates unit --output-dir /private/tmp/ui-clean-unit-new-empty
.venv-py311/bin/python scripts/run_test_gates.py --gates js http browser --output-dir /private/tmp/ui-clean-browser-new-empty
.venv-py311/bin/python scripts/run_test_gates.py --gates visual --output-dir /private/tmp/ui-clean-visual-new-empty
.venv-py311/bin/ruff check app/
sqlite3 -readonly datas/job_log.sqlite '.tables'
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
```

本机Chrome可显式传--executable-path，工具/浏览器版本记录在新证据；仅使用既有拥有的内存服务，若监听被沙盒拒绝按权限流程运行，不转向开发服务。测试工具变更无产品页面差异，不重启用户调度服务；文档URL/文件与开发库完整性照常验证。截图/浏览器自动执行，验证账号与数据由Agent自行准备。

## 6. 风险与回滚

- 合并丢独有断言：用§3映射逐项签收；缺失记录、脱敏、角色和Scope仍独立。
- CLI外部调用者未知：移除--ui是测试工具参数变化，不是产品API字段变化；仓库现行命令同步并明确旧参数报错，不保留伪双版本兼容。
- 计数由86降到单轮声明数可能被误认减覆盖：比较定义集合、请求动作和断言，而非要求保留旧总数。
- 移除Cookie改变截图环境：保留theme/viewport/locale/账号，实际浏览器复验；当前无消费点是强依据但不代替实施后执行。
- 现存ui\_mode生产契约仍保留：这是本轮范围边界，不宣称产品残留全部清零；若要退役该字段，另起正式产品设计。
- 回滚只针对本轮精确补丁和记录的源字节；不git reset、不恢复旧基线、不修改用户配置/数据库或覆盖他人工作。

## 7. 设计阶段基线与确认记录

设计阶段仅完成梳理与设计，已运行下列六模块，**49条通过、0失败、0跳过，耗时27.173秒**；盘点所列十个测试/脚本文件在基线运行前后SHA未变化。这是清理前基线，不是清理后验收，不表示B1–B4已经完成。

```
.venv-py311/bin/python -m unittest tests.test_ui_mode tests.test_job_log_detail_integration tests.test_dashboard_partial tests.test_exec_logs_partial tests.test_oplog_audit_partial tests.test_dashboard_stats_stability -v
```

源代码/方法清单/搜索与基线原件：[完整归档](../qa/evidence/single-ui-test-residue-design-2026-11-13/originals.tar.gz)，[成员SHA台账](../qa/evidence/single-ui-test-residue-design-2026-11-13/ledger.json)；文档检查：[最新命令与结果](../qa/evidence/single-ui-test-residue-design-2026-11-13/design-checks.json)。原归档已逐成员回读核验。

依据：[当前测试与门禁评估rev.2](../qa/test-suite-and-gates-assessment-2026-11-13.html)及[测试质量与验收规范](../qa/测试质量与验收规范.html)。本设计不是对前一报告全部8项问题的修复授权，仅覆盖旧界面测试残留。

**已确认：**用户明确回复“确认，按 rev.1 设计实施清理，保留有效断言和排除项，完成验证与复盘。”实施范围、排除项与验收按rev.1执行；当前结果见下节。

## 8. 实施、验收与七要素复盘

rev.2 · 2026-11-13 · **已按确认范围完成；全量unit、定向、JS/HTTP/browser与文档检查结果分别记录。**本轮仅修改测试、验收工具和现行指引；没有修改产品app/、生产UI、协议、依赖或业务数据库结构。任务详情现行端点与context processor字段均保留。未提交Git、未连接GitHub、未发布。

### 8.1 实施与准确性复核

C1：去除冒烟的版本循环、Cookie、两个内部函数的ui\_mode参数和CLI --ui；保留全部请求定义/顺序/断言；统计名改为请求场景。C2：4个详情方法合为2个，13→11；移除11处无效Cookie，保留Trace ID、trace\_uuid、记录id、缺失记录提示、无内部错误，并观察实际模板redesign/run\_inspector.html。其余9方法的断言AST逐项相同。

C3/C4：去除3个版本hook与2处无效Session写入，统计helper及7调用同步改名；AJAX/统计的独立方法保留。C5：去除4处版本Cookie，主题、viewport、locale、角色、校准函数与审批逻辑保留。C6：同步CI名称、AGENTS与项目规则的现行冒烟/交互指引、tests/README；没有改写历史Release章节或归档。C7：只澄清test\_ui\_mode说明，11个TestCase方法AST完全相同。

机器核对：七组ROUTES\_\*定义的AST（含状态/正文期望）与改前相同；详情两组断言并集保留，缺失记录中原r.data.decode()改绑定html属于等价表达；九个未合并方法的断言相同；模式契约11方法相同。排除项、app源文件、基线与此前审查原件逐路径SHA核验。见[当前摘要](../qa/evidence/single-ui-test-residue-cleanup-2026-11-13/summary.json)及原始conservation-and-calibration.json。

### 8.2 七要素复盘

| 要素 | 事实、修复与可复验依据 |
| --- | --- |
| Bug定位 | smoke\_routes的旧模式循环与CLI、详情重复方法、三个partial夹具、统计helper、三个视觉工具及现行维护说明，仍写入没有产品消费者的UI版本状态；无差异重复运行被表述为双版本覆盖。 |
| 行为层根因 | 界面退役验收以路由/模板切换完成为出口，未将测试状态生产者、消费者、用例命名、请求计数和维护指引一起对账；把设置Cookie/标签当成确实覆盖不同产品行为。 |
| 原测试漏洞 | 测试只检查正文/状态，未证明模式输入影响模板选择；43定义运行两遍仍能全部通过。缺少“声明集合每项一次”和无效状态输入的负控；全量绿也无法证明双模式声明真实。 |
| 本轮修复 | 单轮冒烟、显式拒绝旧参数、详情断言并集合并并加实际模板身份、移除死状态注入、同步现行说明。保留context processor返回契约、协议版本和历史资产，不用删整组测试解决命名残留。 |
| 防护测试 | 新增tests/test\_ui\_test\_contract.py的8条TestCase：全仓Python输入扫描、9类写入负控、无关协议/主题/变量正控、精确例外、语法错误独立抛出、旧CLI创建应用前拒绝、help契约、真实内存工厂逐场景一次。另在私有校准中关闭检测器，9个目标反例均失败且0无关异常，证明负控实际依赖检测器。 |
| 同类排查 | 搜索tests/scripts/workflow与消费者；旧helper/方法名在现行调用方归零（设计/历史证据保留）。测试源码中旧状态名只剩守卫识别逻辑与私有反例字符串；cp\_ui\_mode允许范围仅精确模块/类/既有方法。盐值、URL/v1、用户名、时间变量、benchmark格式及注册双写排除项SHA保持。 |
| 预防方案 | **新增可执行守卫**进入既有discovery，路径tests/test\_ui\_test\_contract.py；命令见下。它按AST识别直接/别名g赋值、Session事务别名与update、字面量Cookie写入；合法版本字符串不拦截，例外固定到现存函数契约测试，无注释豁免。实际smoke观察声明集合与执行集合一一对应，未来恢复双轮或删场景会失败。该静态守卫不宣称任意跨函数数据流分析或浏览器行为证明。 |

```
.venv-py311/bin/python -m unittest tests.test_ui_test_contract -v
.venv-py311/bin/python scripts/smoke_routes.py --check
.venv-py311/bin/python scripts/smoke_routes.py --ui v1
```

复验期望：首条8个方法通过；第二条每个声明请求场景一次，当前集合43项全部通过；第三条明确unrecognized arguments并退出2，且不创建测试应用或访问实时服务。该命令是预期拒绝校准，不应改称功能失败或恢复伪版本兼容。

### 8.3 最新执行结果

全量统一unit：1416项收集，1392通过、24跳过、0失败、0错误；源码前后稳定，外层PASS。定向六模块47通过；守卫/判定器40通过；真实内存冒烟43个声明场景全部一次通过。JS 6文件、HTTP 11场景、真实Chrome 14场景全部PASS（含两条Viewer 403）。视觉比较按预期NOT\_RUN，原因visual\_baseline\_review\_missing，外层退出1；未更新基线。Ruff app/及本轮测试文件通过；本任务diff无空白错误。既有版本门禁因实质Unreleased内容仍非零，不宣称所有门禁全绿。

定向回归、全量discovery、JS文件数、HTTP/浏览器场景、请求观察数分别记录，不跨层相加。全量的skip原因单列，11项HTTP在拥有内存服务中独立复验；本机缺jq的发布shell方法仍未执行。缺审批视觉比较应保持NOT\_RUN/非零，不更新或伪批基线。版本一致性对既有Unreleased的拒绝保留，不将未发布内容搬进正式版本消警。

### 8.4 证据、运行环境与边界

[逐批结果及最新命令](../qa/evidence/single-ui-test-residue-cleanup-2026-11-13/summary.json) · [改前/改后源码、日志、运行清单、截图及校准原件](../qa/evidence/single-ui-test-residue-cleanup-2026-11-13/originals.tar.gz) · [可还原路径与逐成员SHA](../qa/evidence/single-ui-test-residue-cleanup-2026-11-13/ledger.json) · [最终文档/代码门禁](../qa/evidence/single-ui-test-residue-cleanup-2026-11-13/final-checks.json)。归档已逐成员回读验证，不覆盖此前设计/审查证据。源字节变化时整轮结果按统一runner拒绝，不把不同版本结果拼成一次全量。

本地HTML与Markdown文档HTTP状态均按最终检查记录；HTML已在内置浏览器打开并确认rev.2及§8验收内容，无需登录。仅测试工具变更，按测试规范保留既有产品服务；本轮未restart或修改开发库。上述复验命令无须登录产品，测试自行准备内存数据库与账号；真实Chrome登录由拥有服务提供的gov-admin/gov-viewer执行，截图及最终URL在归档。开发SQLite仅以只读表清单核对，不宣称数据逐字节保全。未验证真实MySQL/Redis、远端Actions或生产发布，这些属于既有独立专项。

本轮完成的是已确认测试清理。原评估中的live宽状态断言、旧全量脚本资源风险、源码指纹扩展、真实后端签收等仍按原报告处理，没有趁清理修改它们。现存ui\_mode返回字段仍属产品遗留接口，但本轮保留其测试是有意边界。

[Markdown版](single-ui-test-residue-cleanup-design-2026-11-13.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
