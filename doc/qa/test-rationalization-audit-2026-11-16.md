# CronPilot测试必要性与去重审计（2026-11-16）

> HTML 版：[test-rationalization-audit-2026-11-16.html](test-rationalization-audit-2026-11-16.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 测试用例与门禁必要性、重复及退出审计

2026-11-16（Asia/Shanghai）· rev.1 · 对象为当前工作区，含未提交文件。性质：专业评估与清理建议；未修改测试、产品或 CI，未实施优化，未提交。

## 版本记录

rev.1：首轮1,490方法后，并行工作修改3个生命周期/资源测试文件；刷新清单为1,492方法。新增Popen失败句柄关闭与Compose变量转义保护有独立失败边界，静态复核保留，未算入107项运行。首轮原件和刷新清单分别归档。全量静态盘点与执行关系核查、关键语义深读、107项定向运行及两项弱断言的故障注入。既往报告只作线索，不复用其过期结论。

## 1. 直接结论

**不能认定现有测试全部合理且必要。已经存在可以合并的同层重复覆盖、应退出现行产品覆盖统计的历史实验、只保护无现行消费者代码的测试，以及会放过错误结果的弱断言。另一方面，未发现支持“大批删除安全回归”或固定削减比例的证据。**

项目的页面数量少，风险维度并不少：远程 HTTP 调度、多角色与组权限、局部更新及并发、SQLite/MySQL/Redis、会话撤销、日志与部署生命周期。测试规模应由这些契约决定，不能按页面数定额。当前膨胀主要来自按历史批次追加文件、同一契约缺少唯一归属、工具自测进入全量 discovery、四版本重复执行，以及大量历史证据与临时专项没有明确退出阶段。

**更值得削减的是重复执行、无消费者契约和重复夹具，而不是独立业务边界。**参数化可以让方法数量下降，但若仍执行相同数据行，并不会自动减少测试工作量；减少昂贵初始化、缩窄执行阶段才能降低成本。

## 2. 全量范围与计数口径

本轮读取全部匹配 Python 测试的 AST，输出每个方法 ID、位置、调用、断言线索、装饰器和文件哈希；盘点全部 workflow 和 75 个命名匹配的检查/验收入口，建立代码/测试/CI 文本引用关系。附录逐文件列出处理建议，机器清单包含全部方法。**全量盘点不等于逐条语义认证：没有逐条人工证明全部方法都必要，也没有运行全量 discovery、真实后端或远端 Actions。**文本引用不是完整调用图；动态导入、shell变量和文档手工执行需另判。零引用不能直接判死代码。

本轮归档快照计数：123 个 Python 测试文件，1,492 个顶层类直接声明的 test\_\* 方法，28,838 行；6 个 CJS 文件；14 个 workflow；75 个检查/验收入口文件。入口数量按命名匹配，包含包装器、实验及人工工具，**不是75个独立必需门禁**。AST未发现同类重复方法名覆盖；去掉方法名与首部文档字符串后，未发现完全相同方法体。该检查保留参数、变量和装饰器外的调用差异，不能排除语义重复。

unit-tests.yml 对 Python 3.8/3.9/3.10/3.11 各跑 discovery；按本次声明数粗算为 1,492×4=5,968 个方法执行槽位，实际发现/跳过/导入结果以各job报告为准。这不是5,968项独立需求。HTTP另有11场景、浏览器14场景、视觉12页面；不能与方法数混加，HTTP选中的方法本身就在Python声明清单里。

## 3. 如何判断必要、重复与无效

- **保留：**有现行产品消费者，能检出独立风险；角色、数据范围、失败阶段、历史数据语义、副作用或实际后端不同，就不因名称相似认定重复。
- **合并：**同一生产对象、同层边界、等价输入和预期、同等副作用观察；以统一数据矩阵保留旧输入与诊断ID。结构相似但边界不同，只共享夹具。
- **退出：**支持能力已正式取消、无生产消费者或仅冻结历史实验。先确认外部/动态消费者与兼容承诺；删除产品残留和测试应同批，历史证据归档仍可保留。
- **修强：**错误状态、错误页面或错误主体能通过测试。优先修判定，不能靠删测试消除假绿。
- **分流：**有价值但与本次变更无关的归档回放、部署矩阵、真实后端或性能验收，按依赖/风险触发和发布阶段运行；保留必要的快速校准。

参考 [Python 3.11 subTest文档](https://docs.python.org/3.11/library/unittest.html#distinguishing-test-iterations-using-subtests)：参数差异可以组织成可区分的子例；[skip文档](https://docs.python.org/3.11/library/unittest.html#skipping-tests-and-expected-failures)说明跳过不等于执行成功。以下结论来自本仓代码和定向校准，而非依据通用金字塔比例推断。

## 4. 已定位的合并、退出与修强项

### A01 · P1 · 两项允许路径存在明确假阳性

test\_operator\_allowed\_cron\_add 接受[200,302]，test\_job\_log\_item\_list\_by\_trace\_id 同样接受302且仅200时排除500文本。本轮直接调用现有测试方法，分别注入302→/rbac/login与无关200正文，四次均被接受。此实验绕过setUp，只校准现有判定能力，不表示产品实际发生了重定向故障。

**建议：**保留业务用例，改为精确状态、目标页面/身份及预期数据；为两个断言各留302到登录和错误200正文负控。仅以“没500”命名的探针也必须另外保留真正成功契约，不能宣称业务已验。

依据：`tests/test_redesign_sidebar.py` · `tests/test_job_log_detail_integration.py`

### A02 · P2 · 9项Bootstrap徽章测试保护无当前模板消费者的分支

TestJobLogStatusBadgeClass有9个方法，保护返回label-success等Bootstrap类名的job\_log\_status\_badge\_class。全仓产品搜索发现其定义、工厂filter注册，却未发现实际模板/生产调用；当前列表使用job\_log\_badge，呈现器也使用该新接口。这是比“测试看起来多”更具体的历史残留证据。注册filter本身不是业务消费者。

**建议：**列为优先下线候选：先确认无外部模板/动态filter契约，再同批移除旧helper、filter注册、测试夹具注册与9项测试；保留job\_log\_badge的新状态与未知值矩阵。尚未确认兼容边界，不在本轮直接删。

依据：`tests/test_b1_execution_status.py` · `app/services/job_log_display.py` · `app/__init__.py` · `app/templates/redesign/_exec_logs_rows.html`

### A03 · P2 · ui\_mode的旧界面字段仍有合成模板测试

11个方法中，classic/console Cookie及组合仍被测试；现行产品模板/JS未发现消费ui\_mode，工厂仍注入这个字段。test\_ui\_mode已明确只测context processor返回契约，因此不是虚构双页面验收，但其中旧字段的产品价值很低。theme与sidebar\_collapsed仍有现行消费者，不能删除整文件。

**建议：**随旧ui\_mode产品字段的生命周期决策一起退出相关输入与断言，保留主题/侧栏、非法值和默认值；混合默认值/组合测试须拆出仍有效部分。不得将11项整体判废。test\_ui\_test\_contract防止旧模式重跑的校准应保留。

依据：`tests/test_ui_mode.py` · `app/ui_mode.py` · `tests/test_ui_test_contract.py`

### A04 · P2 · should\_alert存在同函数、同层、同输入重复

test\_job\_log\_outcome.TestJobLogOutcome.test\_should\_alert只断言FAIL→True与SUCCESS→False；两条断言已分别由TestShouldAlert.test\_fail\_alerts和test\_success\_no\_alert覆盖。对象、输入、预期及边界相同，且都是纯函数，没有独立副作用。这是已确认的语义重复，虽然AST方法体不相同。

**建议：**统一到一个状态→是否告警矩阵，覆盖fail/error/timeout/success/pending/running；原两个FAIL/SUCCESS断言可映射到矩阵行后取消重复。HTTP、异常分类和历史文案用例不随之删除。

依据：`tests/test_job_log_outcome.py` · `tests/test_b1_execution_status.py`

### A05 · P2 · 徽章和状态机测试按历史批次分散

三个文件反复覆盖成功/失败、徽章pending/None及HTTP响应分类。TestJobLogBadge单状态7方法之外，又有遍历六状态的非空测试；全状态精确文本/色调表可以同时表达精确值和非空约束。test\_job\_log\_display.test\_badge的精确中文文本目前比部分逐状态测试更强，不能只保留后者。

**建议：**按outcome/display两类生产契约归并，统一精确预期矩阵并保存4xx开关、多关键字、3xx、未知值、错误类型的不同输入；不要整文件删或只合并方法数。job\_log\_outcome\_filter保护SQL筛选语义，不能被纯Python状态测试替代。

依据：`tests/test_b1_execution_status.py` · `tests/test_job_log_display.py` · `tests/test_job_log_outcome.py`

### A06 · P3 · 时间工具适合表驱动组织，数据边界必须保全

46项方法中存在同函数不同输入的空值/非法值和零值组合，例如hms\_to\_display的0、字符串0、None、负数和字符串负数。它们并非无效重复：SQLite数值字符串与整数行为不同，确有风险。跨天/月/年、闰年和历史迁移也有独立语义。

**建议：**同函数、同预期族整理为subTest输入表，集中预期、减少样板；保留所有输入类型和迁移边界。参数化只改善维护，不能拿减少方法数冒充减少覆盖或必然提速。

依据：`tests/test_timestamp_utils.py`

### A07 · P3 · Metrics fallback的部分操作已被全导出矩阵覆盖

test\_noop\_inc/observe/set分别启动独立解释器；test\_all\_production\_fallback\_exports\_are\_usable已对全部导出执行labels/inc/observe/set。前三项操作有包含关系。test\_noop\_chained\_labels还覆盖额外链式调用，不与一次labels完全等价；broken\_export/method负控有独立价值。普通指标API不抛异常是兼容性保护，不是计数正确性证明。

**建议：**将简单操作与全导出矩阵合并为少数隔离解释器场景，保留缺依赖分支、链式行为、损坏导出负控；若要验证指标数值应单列registry隔离用例，而非扩充空调用。

依据：`tests/test_metrics.py`

### A08 · P2 · 历史退役基线仍断言坏状态，不是现行正确性门禁

该脚本在commit失败后断言调度job消失且数据库任务仍启用，并打印REPRODUCED；当前服务实现仍是remove\_job后commit。本轮只读代码，未运行脚本、未声称此问题已修复。脚本未发现scripts/tests/workflows代码引用，仍可有文档手工用途。

**建议：**明确标为已知缺陷的诊断/characterization入口，排除当前正确性PASS统计；后续真正修复该问题时转为“提交失败后状态保持一致”的回归。现在不能因名字baseline或年代旧就删，否则抹掉未解决风险。

依据：`scripts/verify_cron_retire_baseline.py` · `app/services/cron_service.py`

### A09 · P2 · 历史证据工具有保全价值，但不应全部算现行产品覆盖

B0证据脚本核对冻结调用清单、批次和Git对象；controlled脚本有故意保留的旧日志轮转反例。它们不是当前实现通过证明。证据guard自测具有原因/主体/禁用守卫校准，不能称无效；归档完整性也有独立契约。

**建议：**按historical/diagnostic明确标识，当前覆盖统计与历史回放分离；稳定通用判定器的快速负控可保留PR，重资产回放按档案/工具变更和发布执行。是否删除任何归档须由保全政策决定，不能为了测试数字好看删除证据。

依据：`scripts/verify_request_id_evidence.py` · `scripts/verify_request_id_controlled.py` · `tests/test_request_id_evidence_guards.py` · `tests/test_doc_debt_reconciliation.py`

### A10 · P2 · 术语扫描与判定器自测有重复执行

术语扫描在unit四版本job各执行一次，docs-sync另执行一次；当两workflow都触发，存在五次相同仓库政策扫描。test\_check\_ui\_contract在discovery四版本收集，又被ui-contract单独执行；doc\_debt自测也可能在安装专用依赖的doc job和discovery重叠，但后者可能因依赖缺失skip，不能武断说总是跑五遍。扫描生产仓库与测试扫描器的夹具负控是不同动作，不应互删。

**建议：**同一源码政策扫描收敛到一个有完整触发依赖的3.11政策job；判定器自测只保留一处必需执行，支持版本兼容性通过明确的精简矩阵维护。先调整paths/required-check契约再撤销重复步骤。

依据：`.github/workflows/unit-tests.yml` · `.github/workflows/docs-sync.yml` · `.github/workflows/ui-contract.yml` · `.github/workflows/doc-completeness.yml`

### A11 · P2 · 门禁入口碎片与规则覆盖互补，不能按名字互替

按钮旧类扫描检查btn-mini/btn-small，UI契约的LEGACY\_CLASSES并不含这两项，直接删前者会丢规则。ORM app调用约束与datas/model声明约束扫描目录不同。CSS死代码、token可达、品牌include、路由装饰器等在机器引用盘点中无代码消费者；AGENTS/文档存在手工命令，因此只证明未接入该代码执行图，不能证明完全失效。

**建议：**把按钮两规则并入UI检查器并带旧输入负控后，旧CLI可薄包装或退出；CSS/品牌/路由归入政策目录，逐项登记触发与负责人。可合并工作流/环境安装/结果展示，不必把所有规则糅成一个大Python文件。

依据：`scripts/audit_button_classes.py` · `scripts/check_ui_contract.py` · `scripts/check_dead_css.py` · `scripts/check_css_token_reachability.py` · `scripts/check_route_completeness.py`

### A12 · P2 · “unit”混入多个边界，skip策略和覆盖承诺不对应

unit实际是全量discovery，包含静态规则、内存应用、临时文件、子进程和工具校准，不是1,492个纯单元。runner明确记录methods\_skipped，但顶层skipped=0；整体wasSuccessful且至少一项非skip即可PASS，没有关键方法允许skip/必需策略。统一runner默认仅js/http/browser，不包含unit/visual/真实后端/所有专项。

**建议：**分开suite成功与必需契约满足，显示关键skip；建立契约ID→拥有测试→阶段→后端→替代关系目录。四版本支持仍需兼容性验证，是否减少全套四跑应先量化时长和版本独有风险，不直接降为仅3.11。

依据：`scripts/run_unittest_gate.py` · `scripts/run_test_gates.py` · `.github/workflows/unit-tests.yml`

### A13 · P2 · 覆盖触发遗漏与源码指纹缺项仍需保留为独立问题

preflight输入集仍未纳入manage.py/gun.py/pyproject.toml/conf.ini.example等部分运行输入。unit/visual对frontend源码的触发不完整，构建job只做dist同步不证明行为/视觉。前后指纹一致只能证明已纳入集合；git diff dist只观察已跟踪文件变化，新未跟踪产物不是等价保护。本轮代码复核，不重复声称已执行旧报告的所有变异实验。

**建议：**补输入→门禁依赖契约及私有仓库变异校准；这是加强可靠性，不能通过合并或减少门禁掩盖。实际远端必需检查/路径过滤状态本轮未查询。

依据：`scripts/test_preflight.py` · `.github/workflows/unit-tests.yml` · `.github/workflows/visual-regression.yml` · `.github/workflows/frontend-build.yml`

## 5. 哪些看似重复，实际上应保留

- 权限策略纯函数、服务写前授权、HTTP拒绝及侧栏隐藏：分别保护决策、入口、防越权与暴露面，不能互替；组1与组10、范围外组保留、资料-only零DML均是独立边界。
- 旧Cookie缺键、版本不匹配、一次性bump幂等是三种不同状态；普通登录成功不能覆盖。
- 内存SQLite与真实MySQL事务/锁、FakeRedis与真实TTL/Lua、模拟清理与真实进程/容器信号：测试层和后端行为不同，不能只保留便宜一层。
- JS组件、服务HTTP、浏览器动作与视觉基线各自保护不同故障。浏览器14场景主要是页面身份与两条拒绝，并非完整CRUD；视觉重复访问12页面，是独立像素比较，不能简单删browser或visual。若复用采集，必须保持可信基线独立、源/环境一致与原必需断言。
- 新旧持久化文案、数字0与字符串0、超时发生阶段、范围外数据与无变化副作用：都是历史真实故障来源，应保留具体输入。
- 正控、目标负控、关闭守卫校准、无关异常不冒充成功：防的是判定器失效，不是“测试测试太多”就应取消。只有同判定器、同故障分支、同层重复才有合并依据。

## 6. 与11月13日报告相比，不能继续当成现状的问题

四个旧shell验收入口现已委托verify\_acceptance资源控制器，旧verify\_all无条件停外部服务的代码已不在当前包装器中；live冒烟已走明确主体/角色和精确判定；旧v1/v2重复页面循环已清理，当前smoke没有旧Cookie双跑。MySQL六场景、Redis和生命周期分支也已有实现，不能再说batch\_not\_implemented。本轮未重跑这些完整矩阵，只确认代码与最新交付记录，不能因此声称全部后端/部署已签收。wheelhouse缺失和生产命令/pins未完备仍以NOT\_RUN阻断相应入口，这种诚实失败不应作为无效门禁删掉。

仍在现状中的事项包括A01弱断言、部分旧字段/旧helper、输入指纹与触发依赖、skip必需策略、专项调度和执行成本缺少持续度量。旧报告和当时运行证据维持历史，不回写成今天结果。

## 7. 推荐的收敛顺序与退出标准

1. **先修有效性：**为A01两例增加故障负控，再精确成功断言；为关键skip明确必须在哪个job实际执行。没有强判定，删重会把薄弱保护误当替代。
2. **再消除已确认重复：**should\_alert归属统一、badge精确矩阵、时间工具表驱动、metrics隔离子进程归并、术语扫描与判定器自测去重。保留每个旧输入到新行ID映射。
3. **再退役无消费者契约：**确认job\_log\_status\_badge\_class与ui\_mode旧字段的兼容边界，同批清理产品残留、filter/夹具及测试。历史退役缺陷实验必须等相应问题决策后处理。
4. **最后优化执行阶段：**普通PR跑便宜核心与受影响政策/行为；数据库/锁/资源工具变更触发真实后端；归档与安装矩阵按归档/部署变更和发布。保留周期性全量校验，避免paths遗漏长期不测。

建议后续设计以现有runner为基础，不再建立平行“总门禁”。每个契约登记生产消费者、测试ID、层级、必需阶段、后端、允许skip原因、替代ID和退出条件。合并验收至少验证旧输入集合不减少、关键变异仍检出、DB/调度/Token/审计副作用断言不丢、必需结果未被skip替代。优化前后记录相同环境的总耗时、慢例分布、错误/跳过和重试；本轮没有数据支持承诺削减百分比或分钟数。

以上是审查建议，尚非实施授权。本轮未修复产品或测试问题，所以不提供虚构的“已落实预防措施”或修复复盘；后续测试/CI行为变更须遵循仓库正式设计确认流程。

## 8. 本轮实际执行与局限

**并行写入边界：**刷新盘点后，其他工作仍继续修改tests/test\_b44\_lifecycle\_contracts.py与scripts/verify\_acceptance.py。故1,492是refreshed-inventory归档快照的方法数，不声称为后续工作区实时计数；这两个文件的新字节不属于该快照语义结论。最终检查分开记录文档通过与source\_drift，未把漂移抹成全量验收通过。A01—A07所依据文件与107项运行模块未见本轮指纹漂移。源码检查仅覆盖清单内212文件，不能外推整个仓库无变化。

AST盘点脚本成功；run\_test\_gates --list成功（只列目录）；六模块定向运行107项，退出0、无skip，unittest报告8.504秒（含进程外开销9.121秒）。模块为timestamp\_utils、metrics、ui\_mode、ui\_test\_contract、run\_test\_gates、test\_preflight。弱断言注入的四个错误响应全部被现有测试方法接受，见probes.json。只读开发SQLite仍有18张表，前后表名一致；这不是逐字节数据保全证明。

未执行全量方法、HTTP/browser/visual统一矩阵、Docker/MySQL/Redis、安装发布、覆盖率或耗时趋势；未连接GitHub远端检查必需check。已有5001入口起始curl退出7/HTTP000，纯审查未启动或重启产品服务、未运行产品调度。HTML文件存在且结构/链接已检查；自动打开file URL被浏览器安全策略拒绝（仅允许http/https），未绕过该限制，未完成浏览器画面验证。不提供虚假登录步骤。本轮只新增审查文档/证据与索引登记，没有修改业务或测试实现。

复验：定向测试命令与四条故障注入结果见probes.json；首轮盘点JSON、盘点脚本、故障校准脚本及原始日志保存在raw-audit.tar.gz；刷新清单另存refreshed-inventory.tar.gz，成员路径与逐文件SHA见raw-audit-manifest.json。解压至仓库外目录后可阅读原始ID；测试名包含历史术语的两个方法在附录以文件行号定位，归档原件保持原字节。重跑盘点脚本前请将其OUT改为仓库外新目录，避免覆盖原审计产物。文档门禁最新结果另见final-checks.json。工作区初始已有大量未提交更改，未代为提交、重置或清理。

机器清单：[全部文件/方法/入口/引用与源码SHA](evidence/test-rationalization-audit-2026-11-16/refreshed-inventory.tar.gz)；[本轮执行与故障注入](evidence/test-rationalization-audit-2026-11-16/probes.json)。计数是本审查直接观察，不能将其当成产品覆盖率。

## 附录A · 全部14个workflow的必要性与归并方向

| 工作流 | 建议 | 静态命令位置 |
| --- | --- | --- |
| `.github/workflows/color-audit.yml` | 保留令牌规则，可与UI政策同job，规则本身不能由UI契约替代。 | 32: `run: python scripts/audit_hardcoded_colors.py --check` |
| `.github/workflows/doc-completeness.yml` | 保留索引/链接/图片/历史证据不同契约；可共用一次安装，归档回放按依赖分流。 | 54: `run: python -m pip install -r requirements-doc-evidence.txt` 57: `run: python scripts/check_doc_completeness.py --check` 60: `run: python scripts/check_doc_links.py --check` 63: `run: python scripts/check_doc_image_assets.py --check` 66: `run: python scripts/check_qa_image_migration.py` 69: `run: python scripts/check_opt_consistency.py --check` 72: `run: |` 73: `python scripts/check_doc_debt_reconciliation.py --check` 74: `python -m unittest tests.test_doc_debt_reconciliation -v` |
| `.github/workflows/docker-install-verify.yml` | 保留真实目标OS安装，按部署变更/周期/发布触发；不等于MySQL/Redis验证。 | 47: `run: bash scripts/docker/verify_all.sh ${{ matrix.target }}` |
| `.github/workflows/docs-sync.yml` | 保留双格式与pending；术语扫描统一归属，避免与四版本job重复。 | 49: `run: pip install markdownify` 52: `run: bash scripts/check_pending_sync.sh` 55: `run: python scripts/html_docs_to_markdown.py --check` 58: `run: python scripts/check_terminology.py --check` |
| `.github/workflows/frontend-build.yml` | 保留产物同步，校准新增未跟踪文件；补行为触发依赖。 | 31: `run: npm ci` 35: `run: npm run build` 38: `run: |` |
| `.github/workflows/install-full.yml` | 保留支持版本依赖安装/import；与unit依赖少而目标不同，可共用缓存不能互替。 | 33: `run: sudo apt-get update && sudo apt-get install -y python3-dev libev-dev` 36: `run: |` 41: `run: |` |
| `.github/workflows/release-asset.yml` | 保留标签资产重建/校验/发布边界；发布义务不能用PR单测替代。 | 36: `run: |` 61: `run: |` 67: `run: python scripts/check_version_consistency.py --check --tag "$RELEASE_TAG"` 70: `run: |` 76: `run: python scripts/check_doc_image_assets.py --check` 79: `run: python scripts/check_qa_image_migration.py` 82: `run: |` 83: `python scripts/build_release_asset.py --version "$VERSION" --ref "$RELEASE_TAG" --output "dist/cronpilot-$VERSION.tar.gz"` 84: `python scripts/build_release_asset.py --version "$VERSION" --ref "$RELEASE_TAG" --output "dist/rebuild-cronpilot-$VERSION.tar.gz"` 89: `run: python scripts/check_release_asset.py --archive "dist/cronpilot-$VERSION.tar.gz" --version "$VERSION"` 92: `run: python scripts/extract_release_notes.py --version "$VERSION" --output dist/release-notes.md --require-version-section` 95: `run: |` 99: `bash scripts/bootstrap_venv.sh` 100: `bash scripts/verify_golden_path.sh --output-dir "$RUNNER_TEMP/cronpilot-release-golden"` 134: `run: |` |
| `.github/workflows/ruff-lint.yml` | 保留lint；可归并政策job安装，不能替代行为/权限验证。 | 28: `run: pip install ruff` 30: `- name: Run ruff check` 31: `run: ruff check app/` |
| `.github/workflows/smoke-routes.yml` | 保留模板工厂渲染全链路；仅在同身份/种子/错误场景被替代时才缩减。 | 38: `run: |` 43: `run: cp conf.ci.ini conf.ini` 46: `run: python scripts/smoke_routes.py --check` |
| `.github/workflows/ui-contract.yml` | 保留UI政策及负控；合并按钮旧类规则后统一结果；自测与discovery去重。 | 32: `run: pip install beautifulsoup4` 35: `run: python scripts/check_ui_contract.py --check` 38: `run: python -m unittest tests.test_check_ui_contract -v` |
| `.github/workflows/unit-tests.yml` | 保留Python兼容与业务层；政策扫描/工具自测去重，明确skip必需策略；默认behavior非全业务动作。 | 54: `run: |` 59: `run: cp conf.ci.ini conf.ini` 62: `run: python scripts/run_test_gates.py --gates unit --output-dir artifacts/unit` 73: `run: python scripts/check_terminology.py --check` 87: `run: |` 92: `run: python scripts/run_test_gates.py --gates js http browser --output-dir artifacts/behavior` 94: `run: python scripts/verify_acceptance.py --profile live-contract --output-dir artifacts/acceptance-live` |
| `.github/workflows/version-consistency.yml` | 保留发版一致性；开发Unreleased与发布禁残留应分阶段澄清。 | 34: `run: python scripts/check_version_consistency.py --check` |
| `.github/workflows/visual-baseline-candidate.yml` | 保留人工候选工作流；不计产品PASS，不与比较或批准合并语义。 | 18: `run: |` 23: `run: python scripts/run_test_gates.py --candidate --output-dir artifacts/candidate` |
| `.github/workflows/visual-regression.yml` | 保留独立批准基线与只读比较，按UI依赖触发；不冒称交互测试。 | 48: `run: python -c "import os; from scripts.visual_baseline_contract import require_baseline_ref; require_baseline_ref(os.environ.get('BASELINE_REF'))"` 55: `run: |` 60: `run: >-` 61: `python scripts/run_test_gates.py --gates visual` |

## 附录B · 全部123个Python测试文件及逐方法导航

风险族按文件名关键词机械分组，仅用于导航；“保留”指未发现可直接退役依据，不代表全部方法逐条通过语义认证。A01—A13是有具体代码/校准证据的处置项。

tests/test\_acceptance\_lifecycle.py · 12方法 · 验收工具与判定器

Lifecycle composition/failure controls. Real app/container runs require explicit CLI.

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_acceptance_lifecycle.TestOwnedLocalLifecycle.test_conflicting_selection_rejected_before_allocating` · L17
- `tests.test_acceptance_lifecycle.TestOwnedLocalLifecycle.test_primary_failure_and_cleanup_error_both_preserved` · L24
- `tests.test_acceptance_lifecycle.TestOwnedLocalLifecycle.test_cancel_code_preserved_and_owned_workspace_removed` · L45
- `tests.test_acceptance_lifecycle.TestOwnedLocalLifecycle.test_local_only_never_selects_docker` · L57
- `tests.test_acceptance_lifecycle.TestOwnedLocalLifecycle.test_required_not_run_never_total_pass` · L68
- `tests.test_acceptance_lifecycle.TestOwnedLocalLifecycle.test_four_wrappers_are_only_readonly_selection_and_exec` · L78
- `tests.test_acceptance_lifecycle.TestOwnedComposeLifecycle.test_positive_identity_and_independent_mismatch_refusals` · L104
- `tests.test_acceptance_lifecycle.TestOwnedComposeLifecycle.test_preexisting_name_is_never_adopted_during_failure_cleanup` · L118
- `tests.test_acceptance_lifecycle.TestOwnedComposeLifecycle.test_cleanup_wrong_identity_never_rm` · L127
- `tests.test_acceptance_lifecycle.TestOwnedComposeLifecycle.test_cleanup_uses_exact_verified_id` · L134
- `tests.test_acceptance_lifecycle.TestOwnedComposeLifecycle.test_external_network_attachment_refuses_network_removal` · L141
- `tests.test_acceptance_lifecycle.TestComposeVariableTransport.test_compose_model_escapes_container_variables_before_host_interpolation` · L153
tests/test\_acceptance\_live\_contract.py · 9方法 · 验收工具与判定器

Pure transport/DOM contract calibration, separate from explicitly owned real HTTP.

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_acceptance_live_contract.TestLiveWebContract.test_page_positive_and_independent_identity_negatives` · L28
- `tests.test_acceptance_live_contract.TestLiveWebContract.test_cross_origin_redirect_stops_before_second_request` · L38
- `tests.test_acceptance_live_contract.TestLiveWebContract.test_login_page_200_or_302_is_never_success` · L46
- `tests.test_acceptance_live_contract.TestLiveWebContract.test_subject_role_from_profile_not_requested_role` · L55
- `tests.test_acceptance_live_contract.TestLiveWebContract.test_preconditions_before_session_creation` · L65
- `tests.test_acceptance_live_contract.TestLiveWebContract.test_plaintext_password_rejected_without_echo_or_network` · L72
- `tests.test_acceptance_live_contract.TestLiveWebContract.test_session_never_inherits_proxy_or_netrc` · L78
- `tests.test_acceptance_live_contract.TestLiveApiContract.test_legal_response_and_all_business_media_shape_negative_controls` · L84
- `tests.test_acceptance_live_contract.TestLiveApiContract.test_query_shape_guard_calibration_disabling_guard_lets_target_mutant_through` · L99
tests/test\_acceptance\_resources.py · 13方法 · 验收工具与判定器

Cause-specific controls for owned resource admission; never touch developer services.

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_acceptance_resources.TestAcceptanceOwnership.test_positive_allocation_and_exact_child_cleanup_preserves_external_process` · L28
- `tests.test_acceptance_resources.TestAcceptanceOwnership.test_marker_missing_forged_symlink_and_hardlink_refused_before_spawn` · L40
- `tests.test_acceptance_resources.TestAcceptanceOwnership.test_unknown_child_never_signalled` · L62
- `tests.test_acceptance_resources.TestAcceptanceOwnership.test_recursive_links_block_removal_without_touching_target` · L68
- `tests.test_acceptance_resources.TestAcceptanceOwnership.test_inode_replacement_refused` · L79
- `tests.test_acceptance_resources.TestAcceptanceOwnership.test_output_admission_before_creation` · L90
- `tests.test_acceptance_resources.TestAcceptanceOwnership.test_private_snapshot_excludes_runtime_and_detects_source_drift` · L104
- `tests.test_acceptance_resources.TestAcceptanceOwnership.test_source_symlink_refused` · L122
- `tests.test_acceptance_resources.TestOwnedChildLogs.test_creation_receipt_precedes_effect_and_exports_without_secrets` · L132
- `tests.test_acceptance_resources.TestOwnedChildLogs.test_journal_error_still_stops_only_registered_child` · L154
- `tests.test_acceptance_resources.TestOwnedChildLogs.test_registered_child_receives_int_and_term_without_pid_change` · L164
- `tests.test_acceptance_resources.TestOwnedChildLogs.test_redacted_before_persistence_and_exported_before_cleanup` · L186
- `tests.test_acceptance_resources.TestOwnedChildLogs.test_failed_popen_closes_log_handles_and_preserves_original_error` · L213
tests/test\_ajax\_form\_guard.py · 4方法 · 文档发布部署与静态规则

静态门禁：Redesign js-ajax-form 必须配对 js-ajax-submit。

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_ajax_form_guard.TestAjaxFormGuard.test_every_js_ajax_form_has_js_ajax_submit` · L43
- `tests.test_ajax_form_guard.TestAjaxFormGuard.test_known_ajax_pages_still_guarded` · L60
- `tests.test_ajax_form_guard.TestAntiDoubleSubmitGuard.test_common_redesign_js_has_global_guard` · L91
- `tests.test_ajax_form_guard.TestAntiDoubleSubmitGuard.test_standalone_post_forms_include_guard` · L99
tests/test\_api\_path\_guard.py · 1方法 · 其他业务与配置

静态门禁：模板中硬编码的 /api/ 路径必须在实际路由中存在。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_api_path_guard.TestTemplateApiPathGuard.test_all_template_api_paths_are_registered` · L59
tests/test\_api\_scope\_e2e.py · 5方法 · 身份权限与作用域

L2 persistent-DB integration tests for API /api/cron scope persistence.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_api_scope_e2e.TestApiGlobalScope.test_admin_global_task` · L90
- `tests.test_api_scope_e2e.TestApiGroupScopeAdmin.test_admin_group_task` · L117
- `tests.test_api_scope_e2e.TestApiSingleGroupOperator.test_single_group_auto_assign` · L145
- `tests.test_api_scope_e2e.TestApiMultiGroupNoName.test_multi_group_must_specify` · L177
- `tests.test_api_scope_e2e.TestApiOperatorOutOfScope.test_out_of_scope_rejected` · L196
tests/test\_api\_scope\_min.py · 13方法 · 身份权限与作用域

API 层最小 Scope 止损（见 doc/RBAC与群组权限管理评审报告.html）。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_api_scope_min.TestIsApiTokenRequiredButMissing.test_default_off_never_blocks` · L33
- `tests.test_api_scope_min.TestIsApiTokenRequiredButMissing.test_enabled_but_empty_token_blocks` · L40
- `tests.test_api_scope_min.TestIsApiTokenRequiredButMissing.test_enabled_with_token_passes` · L46
- `tests.test_api_scope_min.TestProductionInitAppApiToken.test_rejects_when_required_but_empty` · L55
- `tests.test_api_scope_min.TestProductionInitAppApiToken.test_accepts_when_required_and_token_set` · L75
- `tests.test_api_scope_min.TestProductionInitAppApiToken.test_accepts_when_disabled_regardless_of_token` · L92
- `tests.test_api_scope_min.TestCheckConfProductionApiToken.test_default_off_passes` · L127
- `tests.test_api_scope_min.TestCheckConfProductionApiToken.test_required_but_empty_blocks` · L134
- `tests.test_api_scope_min.TestCheckConfProductionApiToken.test_required_with_token_passes` · L143
- `tests.test_api_scope_min.TestCheckConfProductionApiToken.test_main_flow_blocks_before_secret_key_check` · L152
- `tests.test_api_scope_min.TestApiDenyAudit.test_wrong_token_denied_and_audited` · L188
- `tests.test_api_scope_min.TestApiDenyAudit.test_empty_configured_token_not_audited` · L211
- `tests.test_api_scope_min.TestAuditLabels.test_api_deny_labels` · L231
tests/test\_api\_scope\_s6.py · 53方法 · 身份权限与作用域

S6：用户级 API Token + 自动过期 + Scope 隔离。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_api_scope_s6.TestAuthTokenEndpoint.test_form_auth_issues_token` · L61
- `tests.test_api_scope_s6.TestAuthTokenEndpoint.test_basic_auth_issues_token` · L71
- `tests.test_api_scope_s6.TestAuthTokenEndpoint.test_wrong_password_401` · L81
- `tests.test_api_scope_s6.TestAuthTokenEndpoint.test_disabled_user_401` · L88
- `tests.test_api_scope_s6.TestTokenExpiry.test_expired_token_rejected` · L135
- `tests.test_api_scope_s6.TestTokenExpiry.test_valid_token_accepted` · L140
- `tests.test_api_scope_s6.TestScopeIsolation.test_own_group_allowed` · L205
- `tests.test_api_scope_s6.TestScopeIsolation.test_global_task_allowed` · L211
- `tests.test_api_scope_s6.TestScopeIsolation.test_other_group_denied` · L217
- `tests.test_api_scope_s6.TestScopeIsolation.test_anti_enumeration` · L223
- `tests.test_api_scope_s6.TestScopeIsolation.test_global_token_all_access` · L228
- `tests.test_api_scope_s6.TestScopeIsolation.test_group_change_immediate` · L234
- `tests.test_api_scope_s6.TestScopeIsolation.test_empty_global_passthrough` · L253
- `tests.test_api_scope_s6.TestScopeIsolation.test_wrong_token_401` · L261
- `tests.test_api_scope_s6.TestAutoResetOnMutation.test_create_user_auto_generates_token` · L287
- `tests.test_api_scope_s6.TestAutoResetOnMutation.test_password_change_resets_token` · L298
- `tests.test_api_scope_s6.TestAutoResetOnMutation.test_group_change_resets_token` · L313
- `tests.test_api_scope_s6.TestReadonlyQueryApis.test_cron_query_respects_scope` · L391
- `tests.test_api_scope_s6.TestReadonlyQueryApis.test_cron_query_global_token_can_view_all` · L401
- `tests.test_api_scope_s6.TestReadonlyQueryApis.test_cron_query_filter_req_method` · L410
- `tests.test_api_scope_s6.TestReadonlyQueryApis.test_cron_logs_requires_task_name` · L418
- `tests.test_api_scope_s6.TestReadonlyQueryApis.test_cron_logs_respects_scope_and_anti_enumeration` · L423
- `tests.test_api_scope_s6.TestReadonlyQueryApis.test_cron_logs_returns_visible_logs` · L429
- `tests.test_api_scope_s6.TestReadonlyQueryApis.test_cron_logs_status_filter` · L439
- `tests.test_api_scope_s6.TestReadonlyQueryApis.test_cron_detail_respects_scope` · L448
- `tests.test_api_scope_s6.TestReadonlyQueryApis.test_cron_log_detail_respects_scope` · L454
- `tests.test_api_scope_s6.TestCacheMechanics.test_ttl_expiry` · L477
- `tests.test_api_scope_s6.TestCacheMechanics.test_invalidate_user` · L485
- `tests.test_api_scope_s6.TestCacheMechanics.test_cache_shape_matches_fresh_scope` · L494
- `tests.test_api_scope_s6.TestApiRolePermission.test_viewer_denied_cron_write` · L544
- `tests.test_api_scope_s6.TestApiRolePermission.test_viewer_denied_cron_retire` · L550
- `tests.test_api_scope_s6.TestApiRolePermission.test_viewer_allowed_cron_read` · L555
- `tests.test_api_scope_s6.TestApiRolePermission.test_viewer_allowed_log_read` · L559
- `tests.test_api_scope_s6.TestApiRolePermission.test_operator_allowed_cron_write` · L563
- `tests.test_api_scope_s6.TestApiRolePermission.test_operator_denied_cron_retire` · L567
- `tests.test_api_scope_s6.TestApiRolePermission.test_operator_denied_user_manage` · L572
- `tests.test_api_scope_s6.TestApiRolePermission.test_admin_allowed_cron_retire` · L577
- `tests.test_api_scope_s6.TestApiRolePermission.test_admin_allowed_user_manage` · L581
- `tests.test_api_scope_s6.TestApiRolePermission.test_global_token_bypasses_all` · L585
- `tests.test_api_scope_s6.TestApiRolePermission.test_seed_admin_denied_cron_write` · L589
- `tests.test_api_scope_s6.TestApiRolePermission.test_seed_admin_allowed_user_manage` · L595
- `tests.test_api_scope_s6.TestApiRolePermission.test_error_message_contains_hint` · L599
- `tests.test_api_scope_s6.TestApiAuthLimiter.test_lockout_returns_429` · L633
- `tests.test_api_scope_s6.TestApiAuthLimiter.test_failure_increments_counter` · L651
- `tests.test_api_scope_s6.TestApiAuthLimiter.test_success_clears_counter` · L666
- `tests.test_api_scope_s6.TestApiAuthLimiter.test_web_and_api_share_limiter` · L684
- `tests.test_api_scope_s6.TestApiCreateScope.test_global_token_no_group` · L729
- `tests.test_api_scope_s6.TestApiCreateScope.test_global_token_with_group` · L736
- `tests.test_api_scope_s6.TestApiCreateScope.test_operator_single_group_auto` · L744
- `tests.test_api_scope_s6.TestApiCreateScope.test_operator_multi_group_no_name` · L755
- `tests.test_api_scope_s6.TestApiCreateScope.test_operator_foreign_group` · L764
- `tests.test_api_scope_s6.TestApiCreateScope.test_operator_own_group` · L773
- `tests.test_api_scope_s6.TestApiCreateScope.test_nonexistent_group` · L784
tests/test\_b1\_execution\_status.py · 39方法 · 执行调度与安全

B1 执行状态机单元测试（OPT-P1-01 Phase B1）。

A02旧class分支退出候选；A04/A05统一状态矩阵，其余保留。

- `tests.test_b1_execution_status.TestStatusConstants.test_constants_distinct` · L30
- `tests.test_b1_execution_status.TestStatusConstants.test_constants_are_strings` · L34
- `tests.test_b1_execution_status.TestEvaluateHttpResponse.test_2xx_no_keywords` · L40
- `tests.test_b1_execution_status.TestEvaluateHttpResponse.test_3xx_is_fail_even_when_http_failure_flag_disabled` · L45
- `tests.test_b1_execution_status.TestEvaluateHttpResponse.test_5xx_fail` · L50
- `tests.test_b1_execution_status.TestEvaluateHttpResponse.test_4xx_fail_when_flag_enabled` · L55
- `tests.test_b1_execution_status.TestEvaluateHttpResponse.test_4xx_success_when_flag_disabled` · L60
- `tests.test_b1_execution_status.TestEvaluateHttpResponse.test_keyword_match_gives_fail` · L64
- `tests.test_b1_execution_status.TestEvaluateHttpResponse.test_keyword_no_match` · L69
- `tests.test_b1_execution_status.TestEvaluateHttpResponse.test_multiple_keywords_one_match` · L73
- `tests.test_b1_execution_status.TestIsTimeoutException.test_requests_timeout` · L79
- `tests.test_b1_execution_status.TestIsTimeoutException.test_non_timeout_exception` · L85
- `tests.test_b1_execution_status.TestIsTimeoutException.test_exception_fail_reason_timeout` · L90
- `tests.test_b1_execution_status.TestIsTimeoutException.test_exception_fail_reason_connection` · L94
- `tests.test_b1_execution_status.TestIsTimeoutException.test_exception_fail_reason_internal` · L98
- `tests.test_b1_execution_status.TestShouldAlert.test_fail_alerts` · L103
- `tests.test_b1_execution_status.TestShouldAlert.test_error_alerts` · L106
- `tests.test_b1_execution_status.TestShouldAlert.test_success_no_alert` · L109
- `tests.test_b1_execution_status.TestShouldAlert.test_timeout_alerts` · L112
- `tests.test_b1_execution_status.TestShouldAlert.test_running_no_alert` · L115
- `tests.test_b1_execution_status.TestShouldAlert.test_pending_no_alert` · L118
- `tests.test_b1_execution_status.TestJobLogBadge.test_success` · L123
- `tests.test_b1_execution_status.TestJobLogBadge.test_fail` · L128
- `tests.test_b1_execution_status.TestJobLogBadge.test_error` · L133
- `tests.test_b1_execution_status.TestJobLogBadge.test_timeout` · L138
- `tests.test_b1_execution_status.TestJobLogBadge.test_running` · L143
- `tests.test_b1_execution_status.TestJobLogBadge.test_pending` · L148
- `tests.test_b1_execution_status.TestJobLogBadge.test_unknown_returns_none` · L153
- `tests.test_b1_execution_status.TestJobLogBadge.test_all_statuses_have_text` · L158
- `tests.test_b1_execution_status.TestJobLogStatusBadgeClass.test_success_label` · L166
- `tests.test_b1_execution_status.TestJobLogStatusBadgeClass.test_fail_label` · L169
- `tests.test_b1_execution_status.TestJobLogStatusBadgeClass.test_error_label` · L172
- `tests.test_b1_execution_status.TestJobLogStatusBadgeClass.test_timeout_label` · L175
- `tests.test_b1_execution_status.TestJobLogStatusBadgeClass.test_running_label` · L178
- `tests.test_b1_execution_status.TestJobLogStatusBadgeClass.test_pending_label` · L181
- `tests.test_b1_execution_status.TestJobLogStatusBadgeClass.test_none_fallback` · L184
- `tests.test_b1_execution_status.TestJobLogStatusBadgeClass.test_unknown_fallback` · L187
- `tests.test_b1_execution_status.TestJobLogStatusBadgeClass.test_all_statuses_return_nonempty_class` · L190
- `tests.test_b1_execution_status.TestJobLogModelColumns.test_b1_columns_exist` · L199
tests/test\_b2\_timeout\_config.py · 14方法 · 其他业务与配置

B2 per-task timeout\_sec 配置单元测试

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_b2_timeout_config.TestTimeoutSecValidator.test_valid_timeout_1` · L57
- `tests.test_b2_timeout_config.TestTimeoutSecValidator.test_valid_timeout_60` · L62
- `tests.test_b2_timeout_config.TestTimeoutSecValidator.test_valid_timeout_120` · L67
- `tests.test_b2_timeout_config.TestTimeoutSecValidator.test_empty_timeout_becomes_none` · L73
- `tests.test_b2_timeout_config.TestTimeoutSecValidator.test_none_timeout_becomes_none` · L78
- `tests.test_b2_timeout_config.TestTimeoutSecValidator.test_invalid_timeout_zero` · L86
- `tests.test_b2_timeout_config.TestTimeoutSecValidator.test_invalid_timeout_negative` · L91
- `tests.test_b2_timeout_config.TestTimeoutSecValidator.test_invalid_timeout_over_max` · L96
- `tests.test_b2_timeout_config.TestTimeoutSecValidator.test_invalid_timeout_non_integer` · L101
- `tests.test_b2_timeout_config.TestTimeoutSecValidator.test_invalid_timeout_float` · L106
- `tests.test_b2_timeout_config.TestCronInfosTimeoutSecColumn.test_model_has_timeout_sec` · L115
- `tests.test_b2_timeout_config.TestCronInfosTimeoutSecColumn.test_ensure_tables_ddl_contains_timeout_sec` · L122
- `tests.test_b2_timeout_config.TestApplyNormalizedTimeout.test_apply_timeout_value` · L142
- `tests.test_b2_timeout_config.TestApplyNormalizedTimeout.test_apply_timeout_none` · L149
tests/test\_b44\_lifecycle\_contracts.py · 6方法 · 验收工具与判定器

B4.4 controls only; explicit lifecycle CLI supplies real service/container evidence.

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_b44_lifecycle_contracts.TestLifecycleMatrix.test_direct_create_explicitly_disables_implicit_image_pull` · L18
- `tests.test_b44_lifecycle_contracts.TestLifecycleMatrix.test_docker_transport_does_not_mask_cancellation_as_os_error` · L33
- `tests.test_b44_lifecycle_contracts.TestLifecycleMatrix.test_complete_positive_missing_duplicate_and_not_run_controls` · L41
- `tests.test_b44_lifecycle_contracts.TestLifecycleMatrix.test_known_id_cannot_be_replaced_by_label_reconciliation` · L49
- `tests.test_b44_lifecycle_contracts.TestLifecycleMatrix.test_log_drain_failure_blocks_cleanup_pass_and_retains_owned_directory` · L69
- `tests.test_b44_lifecycle_contracts.TestLifecycleMatrix.test_container_log_error_does_not_skip_exact_cleanup` · L85
tests/test\_backend\_mysql\_contracts.py · 15方法 · 验收工具与判定器

B4.2 tool admission, result-oracle calibration and TLS configuration.

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_backend_mysql_contracts.TestMigratedMysqlTools.test_disabled_admission_check_reaches_factory_without_opening_external_database` · L17
- `tests.test_backend_mysql_contracts.TestMigratedMysqlTools.test_all_six_reject_unowned_target_before_factory_or_engine` · L30
- `tests.test_backend_mysql_contracts.TestMigratedMysqlTools.test_worker_without_explicit_parent_lease_never_opens_engine` · L49
- `tests.test_backend_mysql_contracts.TestMigratedMysqlTools.test_worker_connection_initialization_failure_still_disposes_engine` · L56
- `tests.test_backend_mysql_contracts.TestMysqlOracle.test_disabled_scene_check_does_not_disable_matrix_check` · L99
- `tests.test_backend_mysql_contracts.TestMysqlOracle.test_realistic_positive_and_specific_negative_for_each_scene` · L110
- `tests.test_backend_mysql_contracts.TestMysqlOracle.test_one_tool_pass_never_satisfies_required_matrix` · L132
- `tests.test_backend_mysql_contracts.TestMysqlOracle.test_unrelated_exception_cannot_be_counted_as_contract_rejection` · L137
- `tests.test_backend_mysql_contracts.TestMysqlTransportAndDiagnostics.test_final_cleanup_record_retains_nonsecret_instance_identity` · L143
- `tests.test_backend_mysql_contracts.TestMysqlTransportAndDiagnostics.test_readiness_plugin_query_binds_percent_host_before_driver_formatting` · L158
- `tests.test_backend_mysql_contracts.TestMysqlTransportAndDiagnostics.test_tls_control_requires_the_certificate_specific_failure` · L193
- `tests.test_backend_mysql_contracts.TestMysqlTransportAndDiagnostics.test_tls_control_rejects_unrelated_failure_or_untrusted_success` · L203
- `tests.test_backend_mysql_contracts.TestMysqlTransportAndDiagnostics.test_per_instance_ca_keeps_certificate_verification_required` · L215
- `tests.test_backend_mysql_contracts.TestMysqlTransportAndDiagnostics.test_failed_docker_command_retains_redacted_diagnostics` · L234
- `tests.test_backend_mysql_contracts.TestMysqlTransportAndDiagnostics.test_spawn_receipt_binds_database_and_live_container` · L248
tests/test\_backend\_redis\_contracts.py · 10方法 · 验收工具与判定器

B4.3 ownership and cause-specific oracle calibration; real Redis is separate.

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_backend_redis_contracts.TestRedisOwnership.test_missing_owner_never_initializes_redis` · L16
- `tests.test_backend_redis_contracts.TestRedisOwnership.test_mysql_owner_rejected_before_docker_or_driver` · L22
- `tests.test_backend_redis_contracts.TestRedisOwnership.test_unregistered_redis_never_initializes_driver` · L30
- `tests.test_backend_redis_contracts.TestRedisOwnership.test_disabled_admission_reaches_next_stage` · L38
- `tests.test_backend_redis_contracts.TestRedisOracle.test_nx_positive_negative_and_disabled_check` · L47
- `tests.test_backend_redis_contracts.TestRedisOracle.test_successor_positive_negative_and_disabled_check` · L58
- `tests.test_backend_redis_contracts.TestRedisOracle.test_unrelated_network_error_cannot_count_as_detected_mutation` · L71
- `tests.test_backend_redis_contracts.TestRedisOracle.test_wrong_failure_and_undetected_mutation_are_rejected` · L80
- `tests.test_backend_redis_contracts.TestRedisOracle.test_missing_duplicate_or_failed_scene_blocks_complete_matrix` · L88
- `tests.test_backend_redis_contracts.TestRedisOracle.test_redis_selector_rejects_partial_real_verifier_result` · L95
tests/test\_backend\_test\_resources.py · 16方法 · 验收工具与判定器

B4.1 allocation capability, before-connect rejection and failed class setup.

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_backend_test_resources.TestSQLiteOwnership.test_body_error_is_preserved_while_owned_directory_is_cleaned` · L25
- `tests.test_backend_test_resources.TestSQLiteOwnership.test_real_allocated_directory_accepts_and_cleans_only_its_files` · L32
- `tests.test_backend_test_resources.TestSQLiteOwnership.test_missing_owner_rejects_before_engine_or_jobstore` · L46
- `tests.test_backend_test_resources.TestSQLiteOwnership.test_plausible_sentinel_without_allocation_capability_is_rejected` · L58
- `tests.test_backend_test_resources.TestSQLiteOwnership.test_owner_marker_tamper_rejects_connection_and_cleanup` · L66
- `tests.test_backend_test_resources.TestSQLiteOwnership.test_other_directory_uri_traversal_and_symlink_rejected_before_connection` · L82
- `tests.test_backend_test_resources.TestSQLiteOwnership.test_jobstore_reopens_real_file_and_executes_zero_jobs` · L97
- `tests.test_backend_test_resources.TestSQLiteOwnership.test_required_matrix_cannot_be_empty_partial_duplicate_or_failed` · L104
- `tests.test_backend_test_resources.TestSQLiteOwnership.test_hardlink_to_external_file_is_rejected` · L111
- `tests.test_backend_test_resources.TestSQLiteOwnership.test_initial_marker_write_failure_removes_only_new_directory` · L122
- `tests.test_backend_test_resources.TestPersistentSetupCleanup.test_seed_failure_cleans_owned_directory_via_real_unittest_lifecycle` · L142
- `tests.test_backend_test_resources.TestPersistentSetupCleanup.test_database_init_failure_also_cleans_directory` · L158
- `tests.test_backend_test_resources.TestMysqlAllocationGuard.test_plausible_database_without_owner_never_initializes_app` · L173
- `tests.test_backend_test_resources.TestMysqlAllocationGuard.test_unregistered_container_capability_never_calls_docker_or_driver` · L181
- `tests.test_backend_test_resources.TestMysqlAllocationGuard.test_create_failure_does_not_remove_any_existing_container` · L189
- `tests.test_backend_test_resources.TestMysqlAllocationGuard.test_owned_container_with_changed_mapping_is_rejected` · L210
tests/test\_check\_conf\_production.py · 4方法 · 文档发布部署与静态规则

无模块首段说明；详下列方法

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_check_conf_production.TestCheckConfProduction.test_rejects_memory_sqlite` · L28
- `tests.test_check_conf_production.TestCheckConfProduction.test_accepts_file_sqlite` · L40
- `tests.test_check_conf_production.TestCheckConfProduction.test_secret_key_rejects_default_and_short` · L52
- `tests.test_check_conf_production.TestCheckConfProduction.test_secret_key_accepts_strong` · L57
tests/test\_check\_doc\_completeness.py · 4方法 · 文档发布部署与静态规则

Regression tests for the doc index structure gate.

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_check_doc_completeness.TestIndexStructureGate.test_detects_cut_paste_corruption` · L35
- `tests.test_check_doc_completeness.TestIndexStructureGate.test_accepts_well_formed_list` · L42
- `tests.test_check_doc_completeness.TestIndexStructureGate.test_detects_unclosed_block_tag` · L45
- `tests.test_check_doc_completeness.TestIndexStructureGate.test_ignores_attribute_text_inside_code_samples` · L49
tests/test\_check\_terminology.py · 13方法 · 文档发布部署与静态规则

Regression tests for the business terminology gate.

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `历史术语判定器方法（完整ID见归档原件）` · L18
- `历史术语判定器方法（完整ID见归档原件）` · L22
- `tests.test_check_terminology.TestTerminologyGate.test_allows_historical_citations` · L27
- `tests.test_check_terminology.TestTerminologyGate.test_allows_unrelated_trigger_wording` · L38
- `tests.test_check_terminology.TestPreciseEvidenceExceptions.test_exact_identifier_is_technical_but_not_a_line_exemption` · L58
- `tests.test_check_terminology.TestPreciseEvidenceExceptions.test_frozen_diagnostic_value_is_allowed_in_both_json_encodings` · L65
- `tests.test_check_terminology.TestPreciseEvidenceExceptions.test_other_paths_commands_and_success_records_remain_checked` · L71
- `tests.test_check_terminology.TestPreciseEvidenceExceptions.test_adjacent_record_is_checked_and_keeps_original_line_number` · L80
- `tests.test_check_terminology.TestPreciseEvidenceExceptions.test_other_fields_and_malformed_records_are_not_hidden` · L89
- `tests.test_check_terminology.TestPreciseEvidenceExceptions.test_duplicate_json_keys_do_not_create_an_exemption` · L99
- `tests.test_check_terminology.TestPreciseEvidenceExceptions.test_real_cli_exit_code_with_a_business_violation` · L104
- `tests.test_check_terminology.TestPreciseEvidenceExceptions.test_current_repository_has_no_business_terminology_violations` · L117
- `tests.test_check_terminology.TestPreciseEvidenceExceptions.test_request_evidence_masks_only_exact_registered_tokens_and_bytes` · L120
tests/test\_check\_ui\_contract.py · 33方法 · 文档发布部署与静态规则

Unit tests for scripts/check\_ui\_contract.py

保留规则负控；A10避免同一变更重复五处运行。

- `tests.test_check_ui_contract.TestLegacyClassDetection.test_no_false_positive_btn_danger_c` · L29
- `tests.test_check_ui_contract.TestLegacyClassDetection.test_no_false_positive_btn_primary_c` · L35
- `tests.test_check_ui_contract.TestLegacyClassDetection.test_no_false_positive_btn_success_c` · L41
- `tests.test_check_ui_contract.TestLegacyClassDetection.test_no_false_positive_btn_default_c` · L47
- `tests.test_check_ui_contract.TestLegacyClassDetection.test_detect_btn_danger` · L55
- `tests.test_check_ui_contract.TestLegacyClassDetection.test_detect_btn_primary` · L64
- `tests.test_check_ui_contract.TestLegacyClassDetection.test_detect_control_group` · L71
- `tests.test_check_ui_contract.TestLegacyClassDetection.test_detect_form_control` · L78
- `tests.test_check_ui_contract.TestLegacyClassDetection.test_detect_controls` · L85
- `tests.test_check_ui_contract.TestLegacyClassDetection.test_line_number_reported_correctly` · L92
- `tests.test_check_ui_contract.TestLegacyClassDetection.test_cp_btn_classes_not_flagged` · L100
- `tests.test_check_ui_contract.TestInlineStyleAllowlist.test_css_var_allowed` · L109
- `tests.test_check_ui_contract.TestInlineStyleAllowlist.test_display_none_allowed` · L112
- `tests.test_check_ui_contract.TestInlineStyleAllowlist.test_width_100pct_allowed` · L115
- `tests.test_check_ui_contract.TestInlineStyleAllowlist.test_position_allowed` · L118
- `tests.test_check_ui_contract.TestInlineStyleAllowlist.test_font_weight_not_allowed` · L121
- `tests.test_check_ui_contract.TestInlineStyleAllowlist.test_font_size_not_allowed` · L124
- `tests.test_check_ui_contract.TestInlineStyleAllowlist.test_margin_not_allowed` · L127
- `tests.test_check_ui_contract.TestInlineStyleAllowlist.test_width_px_not_allowed` · L130
- `tests.test_check_ui_contract.TestInlineStyleCheck.test_detect_font_weight_inline` · L137
- `tests.test_check_ui_contract.TestInlineStyleCheck.test_allow_display_none` · L143
- `tests.test_check_ui_contract.TestInlineStyleCheck.test_allow_css_var_only` · L148
- `tests.test_check_ui_contract.TestHexInStyleAttr.test_detect_hex_color_in_style` · L159
- `tests.test_check_ui_contract.TestHexInStyleAttr.test_no_hex_in_class_attr` · L165
- `tests.test_check_ui_contract.TestHexInStyleAttr.test_css_var_in_style_not_flagged` · L171
- `tests.test_check_ui_contract.TestInlineCssVolume.test_exceeds_threshold` · L180
- `tests.test_check_ui_contract.TestInlineCssVolume.test_within_threshold` · L196
- `tests.test_check_ui_contract.TestInlineCssVolume.test_exactly_at_threshold` · L206
- `tests.test_check_ui_contract.TestInlineCssVolume.test_comments_excluded` · L215
- `tests.test_check_ui_contract.TestInlineCssVolume.test_empty_block` · L229
- `tests.test_check_ui_contract.TestInlineCssVolume.test_empty_lines_excluded` · L238
- `tests.test_check_ui_contract.TestInlineCssVolume.test_multiple_style_blocks` · L252
- `tests.test_check_ui_contract.TestInlineCssVolume.test_line_number_points_to_style_open` · L270
tests/test\_codex\_runtime.py · 3方法 · 其他业务与配置

无模块首段说明；详下列方法

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_codex_runtime.TestCodexRuntimeScript.test_shell_syntax` · L16
- `tests.test_codex_runtime.TestCodexRuntimeScript.test_offline_check_does_not_require_network` · L20
- `tests.test_codex_runtime.TestCodexRuntimeScript.test_unknown_command_has_usage_exit_code` · L25
tests/test\_config\_keys.py · 2方法 · 其他业务与配置

Guard tests: conf.ini.example keys must actually reach runtime config.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_config_keys.TestExampleConfigReachable.test_every_example_key_reaches_runtime_config` · L46
- `tests.test_config_keys.TestExampleConfigReachable.test_ssrf_keys_present_in_runtime_config` · L61
tests/test\_cron\_edit\_apply.py · 15方法 · 任务编辑与状态

无模块首段说明；详下列方法

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_cron_edit_apply.TestEditApply.test_success_does_not_query_jobstore` · L17
- `tests.test_cron_edit_apply.TestEditApply.test_uncertain_exception_queries_and_accepts_confirmed_target` · L24
- `tests.test_cron_edit_apply.TestEditApply.test_query_mismatch_and_query_failure_are_safe_errors` · L31
- `tests.test_cron_edit_apply.TestEditApply.test_conflict_before_application_stops_write` · L40
- `tests.test_cron_edit_apply.TestEditApply.test_conflict_after_normal_return_is_not_scheduler_failure` · L47
- `tests.test_cron_edit_apply.TestEditApply.test_stopped_and_pending_are_not_persistent_success` · L58
- `tests.test_cron_edit_apply.TestEditApply.test_version_query_failure_does_not_claim_unsaved` · L69
- `tests.test_cron_edit_apply.TestEditApply.test_query_exception_preserves_uncertain_result` · L76
- `tests.test_cron_edit_apply.TestEditApply.test_post_success_read_failure_preserves_known_scheduler_success` · L83
- `tests.test_cron_edit_apply.TestEditApply.test_commit_failure_does_not_apply_even_if_target_would_match` · L92
- `tests.test_cron_edit_apply.TestEditApply.test_exhausted_connection_pool_fails_safely_without_scheduler_write` · L100
- `tests.test_cron_edit_apply.TestEditApply.test_query_missing_and_full_trigger_comparison` · L117
- `tests.test_cron_edit_apply.TestEditApply.test_api_upsert_and_legacy_web_preserve_committed_error_message` · L145
- `tests.test_cron_edit_apply.TestEditApply.test_register_paused_supplies_none_in_single_call` · L157
- `tests.test_cron_edit_apply.TestEditApply.test_real_sqlalchemy_jobstore_success_and_lost_ack` · L164
tests/test\_cron\_edit\_baseline.py · 6方法 · 任务编辑与状态

Exercise the actual baseline command and detect injected observable regressions.

已是当前六契约+真实变异，不因baseline名字退出。

- `tests.test_cron_edit_baseline.TestCurrentBaselineCommand.test_subprocess_executes_all_six_contracts` · L21
- `tests.test_cron_edit_baseline.TestCurrentBaselineCommand.test_real_noop_commit_mutation_makes_command_fail` · L32
- `tests.test_cron_edit_baseline.TestCurrentBaselineCommand.test_real_partial_save_on_conflict_is_detected` · L47
- `tests.test_cron_edit_baseline.TestCurrentBaselineCommand.test_real_unpaused_registration_is_detected` · L61
- `tests.test_cron_edit_baseline.TestCurrentBaselineCommand.test_missing_case_cannot_claim_complete_success` · L76
- `tests.test_cron_edit_baseline.TestCurrentBaselineCommand.test_unknown_case_is_rejected` · L85
tests/test\_cron\_edit\_concurrency.py · 22方法 · 任务编辑与状态

并发编辑契约：有效差异、原始基线与数据库版本条件。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_unrelated_update_is_preserved_and_no_relation_dml` · L40
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_non_schedule_edits_succeed_when_scheduler_unavailable` · L52
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_schedule_or_resume_change_still_applies_scheduler_once` · L74
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_group_change_does_not_touch_scheduler` · L95
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_same_field_conflict_rejects_entire_submission` · L112
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_equivalent_update_has_no_writes_or_success_audit` · L124
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_untouched_fields_preserve_concurrent_tag_removal` · L134
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_relation_intent_conflicts_with_concurrent_relation_change` · L143
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_tag_rename_preserves_unedited_relation_and_conflicts_on_tag_edit` · L149
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_tag_delete_without_force_rechecks_new_association` · L158
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_current_actor_downgrade_rejects_stale_form` · L178
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_group_change_locks_user_before_group_writes` · L187
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_missing_bad_and_wrong_subject_tokens_fail_closed` · L216
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_snapshot_has_no_secret_values` · L224
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_explicit_resume_is_required_and_pause_is_preserved` · L232
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_retired_task_cannot_be_overwritten` · L240
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_scope_target_requires_current_permission` · L246
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_mapper_cas_detects_write_after_read` · L252
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_stale_write_retries_once_then_reports_conflict` · L266
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_orm_status_and_tag_delete_both_advance_revision` · L286
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_validation_failure_does_not_rebase_token` · L296
- `tests.test_cron_edit_concurrency.TestTaskEditConcurrency.test_scheduler_fallback_never_retires_a_newer_revision` · L303
tests/test\_cron\_edit\_noop.py · 18方法 · 任务编辑与状态

验证无变更的实际 SQL/事务/外部副作用，以及真实变化不被误吞。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_cron_edit_noop.TestCronEditNoop.test_direct_service_preserves_model_return_and_zero_side_effects` · L85
- `tests.test_cron_edit_noop.TestCronEditNoop.test_web_noop_skips_dynamic_validation_and_preserves_legacy_tuple` · L89
- `tests.test_cron_edit_noop.TestCronEditNoop.test_explicit_outcome` · L94
- `tests.test_cron_edit_noop.TestCronEditNoop.test_api_omitted_scope_and_tags_keep_existing_relations` · L99
- `tests.test_cron_edit_noop.TestCronEditNoop.test_tag_duplicates_case_and_order_noop` · L105
- `tests.test_cron_edit_noop.TestCronEditNoop.test_expired_unchanged_one_shot_has_no_dynamic_validation` · L110
- `tests.test_cron_edit_noop.TestCronEditNoop.test_every_field_and_command_change_is_not_noop` · L117
- `tests.test_cron_edit_noop.TestCronEditNoop.test_invalid_timeout_and_body_do_not_reach_writes` · L128
- `tests.test_cron_edit_noop.TestCronEditNoop.test_legacy_group_only_input_is_not_swallowed` · L135
- `tests.test_cron_edit_noop.TestCronEditNoop.test_read_only_comparison_does_not_flush_unrelated_pending_work` · L139
- `tests.test_cron_edit_noop.TestCronEditNoop.test_real_change_still_runs_full_validation` · L147
- `tests.test_cron_edit_noop.TestCronEditNoop.test_description_change_writes_without_scheduling` · L155
- `tests.test_cron_edit_noop.TestCronEditNoop.test_api_update_description_without_scheduler` · L164
- `tests.test_cron_edit_noop.TestCronEditNoop.test_shared_schedule_change_still_schedules` · L174
- `tests.test_cron_edit_noop.TestCronEditNoop.test_anomalous_group_associations_rejected_without_dml` · L182
- `tests.test_cron_edit_noop.TestCronEditNoop.test_wrong_tag_namespace_rejected` · L188
- `tests.test_cron_edit_noop.TestCronEditNoop.test_global_and_running_noop` · L194
- `tests.test_cron_edit_noop.TestCronEditNoop.test_route_ajax_and_native_noop` · L203
tests/test\_cron\_edit\_status.py · 2方法 · 任务编辑与状态

编辑任务不得默认把暂停态改成运行中。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_cron_edit_status.TestCronEditPreservesPause.test_edit_without_resume_keeps_paused` · L65
- `tests.test_cron_edit_status.TestCronEditPreservesPause.test_edit_with_resume_starts_job` · L88
tests/test\_cron\_execution\_transport.py · 3方法 · 执行调度与安全

Task trigger transport contract: a first-hop redirect is a failed run.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_cron_execution_transport.TestCronExecutionTransport.test_redirect_statuses_are_logged_as_failed_without_requesting_location` · L89
- `tests.test_cron_execution_transport.TestCronExecutionTransport.test_execution_uses_the_only_checked_dns_answer_for_pinning` · L129
- `tests.test_cron_execution_transport.TestCronExecutionTransport.test_execution_hard_block_creates_no_http_session_even_when_legacy_switches_are_set` · L150
tests/test\_cron\_ops\_integration.py · 7方法 · 任务编辑与状态

Redesign Dashboard 任务操作全链路集成测试。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_cron_ops_integration.TestRunNowIntegration.test_dashboard_run_action_has_one_task_id` · L209
- `tests.test_cron_ops_integration.TestRunNowIntegration.test_run_now_without_csrf_is_rejected` · L217
- `tests.test_cron_ops_integration.TestRunNowIntegration.test_run_now_with_csrf_header_passes_csrf_check` · L226
- `tests.test_cron_ops_integration.TestUpdateStatusIntegration.test_dashboard_toggle_action_has_one_task_id` · L247
- `tests.test_cron_ops_integration.TestUpdateStatusIntegration.test_update_status_without_csrf_is_rejected` · L255
- `tests.test_cron_ops_integration.TestUpdateStatusIntegration.test_update_status_with_csrf_header_passes_csrf_check` · L267
- `tests.test_cron_ops_integration.TestUpdateStatusIntegration.test_viewer_cannot_toggle` · L273
tests/test\_cron\_persistence.py · 5方法 · 任务编辑与状态

L2 persistent-DB integration tests for cron CRUD lifecycle.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_cron_persistence.TestCreateGroupTask.test_group_task_persisted` · L59
- `tests.test_cron_persistence.TestCreateGlobalTask.test_global_task_no_task_groups` · L87
- `tests.test_cron_persistence.TestUpdateGroupAffiliation.test_group_switch` · L120
- `tests.test_cron_persistence.TestRetireAndRecreateIdentity.test_retire_then_create_keeps_distinct_persistent_identities` · L169
- `tests.test_cron_persistence.TestRetirePersistence.test_retire_persists` · L226
tests/test\_cron\_run\_now.py · 11方法 · 执行调度与安全

任务列表「立即执行」接口。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_cron_run_now.TestCronRunNow.test_admin_run_now_success` · L75
- `tests.test_cron_run_now.TestCronRunNow.test_retired_task_rejected` · L84
- `tests.test_cron_run_now.TestCronRunNow.test_paused_task_rejected` · L91
- `tests.test_cron_run_now.TestCronRunNow.test_missing_url_rejected` · L111
- `tests.test_cron_run_now.TestCronRunNow.test_busy_task_rejected` · L119
- `tests.test_cron_run_now.TestCronRunNow.test_viewer_forbidden` · L126
- `tests.test_cron_run_now.TestCronListRunNowButton.test_list_shows_run_now_for_admin` · L205
- `tests.test_cron_run_now.TestCronListRunNowButton.test_vue_mount_point_data_attrs_present` · L214
- `tests.test_cron_run_now.TestCronListRunNowButton.test_vue_mount_point_viewer_no_write_or_retire_url` · L229
- `tests.test_cron_run_now.TestCronListRunNowButton.test_run_url_already_contains_id_param` · L239
- `tests.test_cron_run_now.TestCronListRunNowButton.test_viewer_no_run_now_button` · L254
tests/test\_cron\_schedule\_display.py · 9方法 · 执行调度与安全

无模块首段说明；详下列方法

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_cron_schedule_display.TestCronScheduleDisplay.test_every_five_minutes` · L29
- `tests.test_cron_schedule_display.TestCronScheduleDisplay.test_seconds_expression_is_preserved` · L34
- `tests.test_cron_schedule_display.TestCronScheduleDisplay.test_explicit_second_is_preserved_with_period` · L38
- `tests.test_cron_schedule_display.TestCronScheduleDisplay.test_hour_only_shows_minute_zero_not_star` · L42
- `tests.test_cron_schedule_display.TestCronScheduleDisplay.test_weekly_tuesday` · L47
- `tests.test_cron_schedule_display.TestCronScheduleDisplay.test_daily` · L51
- `tests.test_cron_schedule_display.TestCronScheduleDisplay.test_one_shot` · L55
- `tests.test_cron_schedule_display.TestCronScheduleDisplay.test_empty_schedule` · L60
- `tests.test_cron_schedule_display.TestCronScheduleDisplay.test_schedule_empty_hint_skips_paused_and_retired` · L66
tests/test\_cron\_status\_apply\_d2.py · 6方法 · 任务编辑与状态

真实 JobStore 下验证启停结果、同目标重试和版本冲突。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_cron_status_apply_d2.TestStatusApplyD2.test_normal_success_has_no_jobstore_query` · L40
- `tests.test_cron_status_apply_d2.TestStatusApplyD2.test_uncertain_failure_preserves_target_and_retry_applies` · L44
- `tests.test_cron_status_apply_d2.TestStatusApplyD2.test_stale_retry_cannot_override_later_change` · L59
- `tests.test_cron_status_apply_d2.TestStatusApplyD2.test_applied_then_exception_is_observed_without_compensation` · L69
- `tests.test_cron_status_apply_d2.TestStatusApplyD2.test_noop_releases_authorization_transaction` · L81
- `tests.test_cron_status_apply_d2.TestStatusApplyD2.test_invalid_targets_do_not_write` · L87
tests/test\_cron\_status\_logging\_d2.py · 1方法 · 任务编辑与状态

日志故障不能反向撤销已完成的真实调度操作。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_cron_status_logging_d2.TestStatusLoggingD2.test_successful_pause_survives_success_log_failure` · L22
tests/test\_cron\_timeout\_types.py · 5方法 · 执行调度与安全

共享规范化必须接受真实 Schema 的 int 输出，拒绝非法类型而非截断。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_cron_timeout_types.TestCronTimeoutTypes.test_real_schema_integer_and_repeated_normalization` · L16
- `tests.test_cron_timeout_types.TestCronTimeoutTypes.test_missing_and_schema_default` · L25
- `tests.test_cron_timeout_types.TestCronTimeoutTypes.test_valid_shared_values` · L31
- `tests.test_cron_timeout_types.TestCronTimeoutTypes.test_invalid_shared_values_are_field_errors` · L40
- `tests.test_cron_timeout_types.TestCronTimeoutTypes.test_modern_schema_still_rejects_invalid_and_empty` · L48
tests/test\_cronpilot\_sign.py · 2方法 · 执行调度与安全

签名函数测试：直接加载模块，避免 import app 触发 Flask/APScheduler 初始化。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_cronpilot_sign.TestCronpilotSign.test_sign_stable` · L27
- `tests.test_cronpilot_sign.TestCronpilotSign.test_sign_changes_with_trace_id` · L34
tests/test\_csrf.py · 8方法 · 身份权限与作用域

OPT-P0-11 CSRF unit tests (bypass disabled).

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_csrf.TestCsrfHelpers.test_validate_accepts_matching_token` · L18
- `tests.test_csrf.TestCsrfHelpers.test_validate_rejects_mismatch_and_missing` · L26
- `tests.test_csrf.TestCsrfHelpers.test_ensure_creates_token` · L38
- `tests.test_csrf.TestCsrfOnUpdateStatus.test_get_update_status_method_not_allowed` · L104
- `tests.test_csrf.TestCsrfOnUpdateStatus.test_post_without_token_rejected` · L109
- `tests.test_csrf.TestCsrfOnUpdateStatus.test_post_wrong_token_rejected_without_writes` · L121
- `tests.test_csrf.TestCsrfOnUpdateStatus.test_post_with_token_ok` · L133
- `tests.test_csrf.TestCsrfOnUpdateStatus.test_login_page_has_csrf_fields` · L147
tests/test\_csrf\_integration.py · 4方法 · 身份权限与作用域

CSRF 全链路集成测试（requests.Session，不依赖浏览器）。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_csrf_integration.TestCsrfGroupsAdd.test_post_without_csrf_token_is_rejected` · L105
- `tests.test_csrf_integration.TestCsrfGroupsAdd.test_post_with_csrf_token_passes_csrf_check` · L116
- `tests.test_csrf_integration.TestCsrfUsersAdd.test_post_without_csrf_token_is_rejected` · L147
- `tests.test_csrf_integration.TestCsrfUsersAdd.test_post_with_csrf_token_passes_csrf_check` · L156
tests/test\_dashboard\_next\_run.py · 6方法 · 执行调度与安全

下次执行 / 有效 crontab 与 APScheduler CronTrigger 对齐。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_dashboard_next_run.TestEffectiveCronAlignedWithApscheduler.test_empty_minute_with_hour_star_slash_2` · L38
- `tests.test_dashboard_next_run.TestEffectiveCronAlignedWithApscheduler.test_minute_only_star_slash_2` · L44
- `tests.test_dashboard_next_run.TestEffectiveCronAlignedWithApscheduler.test_next_fire_matches_cron_trigger` · L49
- `tests.test_dashboard_next_run.TestEffectiveCronAlignedWithApscheduler.test_hour_only_next_not_under_one_minute` · L63
- `tests.test_dashboard_next_run.TestEffectiveCronAlignedWithApscheduler.test_interval_for_hour_star_slash_2_is_two_hours` · L73
- `tests.test_dashboard_next_run.TestEffectiveCronAlignedWithApscheduler.test_overdue_threshold_uses_two_hour_interval` · L79
tests/test\_dashboard\_partial.py · 4方法 · 日志展示与页面行为

OPT-P1-17: Test AJAX partial refresh for Redesign dashboard filters.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_dashboard_partial.TestDashboardPartial.test_partial_returns_json_keys` · L86
- `tests.test_dashboard_partial.TestDashboardPartial.test_partial_with_filters` · L103
- `tests.test_dashboard_partial.TestDashboardPartial.test_full_page_returns_html` · L113
- `tests.test_dashboard_partial.TestDashboardPartial.test_unauthenticated_redirects` · L123
tests/test\_dashboard\_stats\_stability.py · 5方法 · 日志展示与页面行为

Tests: Dashboard stats should NOT vary with display filters.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_dashboard_stats_stability.TestDashboardStatsStability.test_total_task_count_stable_across_status_filter` · L103
- `tests.test_dashboard_stats_stability.TestDashboardStatsStability.test_stat_line_shows_status_and_attention_only` · L115
- `tests.test_dashboard_stats_stability.TestDashboardStatsStability.test_partial_stats_include_running_and_paused` · L135
- `tests.test_dashboard_stats_stability.TestDashboardStatsStability.test_stats_stable_with_search_filter` · L145
- `tests.test_dashboard_stats_stability.TestDashboardStatsStability.test_scope_filters_exclude_display_filters` · L154
tests/test\_doc\_debt\_reconciliation.py · 20方法 · 文档发布部署与静态规则

Preservation, independent negative controls and recovery on disposable repositories.

保留原件/负控；A09/A10按依赖与专用环境分流。

- `tests.test_doc_debt_reconciliation.PreservationTests.test_dry_run_does_not_touch_live_files` · L66
- `tests.test_doc_debt_reconciliation.PreservationTests.test_preserves_every_occurrence_and_exact_pixels` · L75
- `tests.test_doc_debt_reconciliation.PreservationTests.test_existing_identical_png_reused_without_rewriting_review_metadata` · L84
- `tests.test_doc_debt_reconciliation.PreservationTests.test_all_seven_interruption_boundaries_resume_without_evidence_loss` · L106
- `tests.test_doc_debt_reconciliation.PreservationTests.test_concurrent_document_edit_rejects_before_first_live_write` · L120
- `tests.test_doc_debt_reconciliation.PreservationTests.test_changed_original_rejects_before_first_live_write` · L128
- `tests.test_doc_debt_reconciliation.PreservationTests.test_corrupt_stage_and_wrong_root_rejected` · L135
- `tests.test_doc_debt_reconciliation.PreservationTests.test_archive_missing_extra_duplicate_unsafe_and_symlink_rejected` · L144
- `tests.test_doc_debt_reconciliation.PreservationTests.test_size_mime_and_pixel_changes_are_not_hidden_by_new_hash` · L173
- `tests.test_doc_debt_reconciliation.PreservationTests.test_mapping_missing_duplicate_and_original_hash_as_derived_fail` · L200
- `tests.test_doc_debt_reconciliation.PreservationTests.test_missing_manifest_derivation_and_old_active_link_fail` · L209
- `tests.test_doc_debt_reconciliation.PreservationTests.test_no_silent_skip_for_missing_pillow` · L222
- `tests.test_doc_debt_reconciliation.PreservationTests.test_unreviewed_original_refused_without_live_changes` · L227
- `tests.test_doc_debt_reconciliation.PreservationTests.test_capacity_failure_leaves_live_repository_unchanged` · L236
- `tests.test_doc_debt_reconciliation.PreservationTests.test_existing_png_gate_keeps_legacy_and_hash_rejections` · L247
- `tests.test_doc_debt_reconciliation.PreservationTests.test_symlink_and_parent_escape_refused` · L257
- `tests.test_doc_debt_reconciliation.CitationTests.test_migration_cli_rejects_changed_frozen_inventory_before_staging` · L282
- `tests.test_doc_debt_reconciliation.CitationTests.test_real_links_and_historical_limitations_pass` · L295
- `tests.test_doc_debt_reconciliation.CitationTests.test_string_comment_code_hidden_and_missing_link_cannot_pass` · L299
- `tests.test_doc_debt_reconciliation.CitationTests.test_pending_replaced_by_shipped_and_source_rewrite_fail` · L315
tests/test\_doc\_image\_assets.py · 3方法 · 文档发布部署与静态规则

无模块首段说明；详下列方法

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_doc_image_assets.DocImageAssetCheckTest.test_valid_content_addressed_asset_passes` · L61
- `tests.test_doc_image_assets.DocImageAssetCheckTest.test_real_data_uri_fails_but_explanatory_text_does_not` · L66
- `tests.test_doc_image_assets.DocImageAssetCheckTest.test_hash_filename_mismatch_fails` · L78
tests/test\_ensure\_business\_tables.py · 13方法 · 其他业务与配置

无模块首段说明；详下列方法

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_ensure_business_tables.TestEnsureBusinessTablesBackend.test_backend_detection` · L25
- `tests.test_ensure_business_tables.TestEnsureRbacUsersColumns.test_alter_ddl_is_sqlite_and_mysql_compatible` · L39
- `tests.test_ensure_business_tables.TestEnsureRbacUsersColumns.test_adds_must_reset_password_column` · L57
- `tests.test_ensure_business_tables.TestEnsureCronInfosColumns.test_adds_missing_task_columns_for_legacy_table` · L97
- `tests.test_ensure_business_tables.TestEnsureCronInfosColumns.test_does_nothing_when_columns_already_exist` · L139
- `tests.test_ensure_business_tables.TestEnsureCronInfosColumns.test_mysql_uses_text_without_default_for_req_body` · L181
- `tests.test_ensure_business_tables.TestEnsureCronInfosColumns.test_sqlite_revision_migration_preserves_rows_defaults_and_is_idempotent` · L221
- `tests.test_ensure_business_tables.TestEnsureCronInfosColumns.test_invalid_existing_revision_column_blocks_startup` · L250
- `tests.test_ensure_business_tables.TestEnsureEmptyDbReplay.test_empty_sqlite_replay_idempotent` · L284
- `tests.test_ensure_business_tables.TestEnsureEmptyDbReplay.test_trace_migration_replaces_duplicates_before_unique_index` · L329
- `tests.test_ensure_business_tables.TestEnsureEmptyDbReplay.test_trace_migration_fails_closed_for_ambiguous_dependents` · L359
- `tests.test_ensure_business_tables.TestModelMigrationSync.test_rbac_user_model_columns_covered_by_migration` · L402
- `tests.test_ensure_business_tables.TestCorrectSubthresholdHealthOk.test_correct_subthreshold_health_ok` · L443
tests/test\_exec\_logs\_partial.py · 6方法 · 日志展示与页面行为

OPT-P1-18: Test AJAX partial refresh for Redesign execution logs filters.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_exec_logs_partial.TestExecLogsPartial.test_all_list_partial_returns_json` · L89
- `tests.test_exec_logs_partial.TestExecLogsPartial.test_all_list_partial_with_outcome_filter` · L100
- `tests.test_exec_logs_partial.TestExecLogsPartial.test_single_task_partial_returns_json` · L110
- `tests.test_exec_logs_partial.TestExecLogsPartial.test_unauthenticated_redirects` · L120
- `tests.test_exec_logs_partial.TestExecLogsPartial.test_full_page_not_json` · L126
- `tests.test_exec_logs_partial.TestExecLogsPartial.test_pending_badge_and_in_progress_filter` · L140
tests/test\_execution\_context\_executor.py · 1方法 · 执行调度与安全

无模块首段说明；详下列方法

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_execution_context_executor.TestContextThreadPoolExecutor.test_passes_current_run_time_to_worker_only` · L31
tests/test\_execution\_observability\_contract.py · 11方法 · 执行调度与安全

B0 / R3 observability contract gate.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_execution_observability_contract.TestObservabilityContractC1Labels.test_emitted_event_types_have_labels` · L24
- `tests.test_execution_observability_contract.TestObservabilityContractC2WriteDisplay.test_summary_keys_subset_of_detail_keys` · L30
- `tests.test_execution_observability_contract.TestObservabilityContractC2WriteDisplay.test_summary_never_leaks_forbidden_detail_values` · L40
- `tests.test_execution_observability_contract.TestObservabilityContractC2WriteDisplay.test_unregistered_event_type_summary_empty` · L59
- `tests.test_execution_observability_contract.TestObservabilityContractC3TemplateHardBan.test_run_inspector_template_forbids_raw_detail_paths` · L67
- `tests.test_execution_observability_contract.TestObservabilityContractC3TemplateHardBan.test_run_inspector_meta_uses_http_status_label` · L80
- `tests.test_execution_observability_contract.TestObservabilityContractC3TemplateHardBan.test_timeline_rows_have_no_detail_key` · L87
- `tests.test_execution_observability_contract.TestObservabilityContractC4RoleMatrix.test_role_matrix_smoke` · L102
- `tests.test_execution_observability_contract.TestObservabilityContractC5OutcomeFilter.test_in_progress_in_known_outcomes` · L149
- `tests.test_execution_observability_contract.TestObservabilityContractC5OutcomeFilter.test_pending_running_not_in_not_success` · L152
- `tests.test_execution_observability_contract.TestObservabilityContractC6LockSuite.test_lock_primitive_suite_present` · L171
tests/test\_execution\_tracer.py · 4方法 · 执行调度与安全

无模块首段说明；详下列方法

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_execution_tracer.TestExecutionTracer.test_emits_epoch_millisecond_event_with_incrementing_sequence` · L21
- `tests.test_execution_tracer.TestExecutionTracer.test_emits_run_id_for_strong_parent_link` · L38
- `tests.test_execution_tracer.TestExecutionTracer.test_drops_unapproved_detail_fields_and_stops_at_event_budget` · L49
- `tests.test_execution_tracer.TestExecutionTracer.test_redirect_location_is_sanitized_before_persistence` · L66
tests/test\_form\_name\_guard.py · 2方法 · 文档发布部署与静态规则

静态门禁：cron\_add/cron\_edit 表单的 name 属性必须与 CronFormValidator.vue 的选择器一致。

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_form_name_guard.TestCronFormNameGuard.test_task_form_has_required_names` · L75
- `tests.test_form_name_guard.TestVueSelectorsMatchGuardList.test_vue_selectors_covered` · L83
tests/test\_ghost\_job\_cleanup.py · 10方法 · 执行调度与安全

Tests for OPT-P0-20: ghost job cleanup and retire flow hardening.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_ghost_job_cleanup.TestRetireFlowHardened.test_retire_normal_success` · L54
- `tests.test_ghost_job_cleanup.TestRetireFlowHardened.test_retire_job_already_absent` · L71
- `tests.test_ghost_job_cleanup.TestRetireFlowHardened.test_retire_remove_job_fails` · L89
- `tests.test_ghost_job_cleanup.TestRetireByTaskNameHardened.test_by_name_normal_success` · L119
- `tests.test_ghost_job_cleanup.TestRetireByTaskNameHardened.test_by_name_remove_job_fails` · L134
- `tests.test_ghost_job_cleanup.TestRetireByTaskNameHardened.test_by_name_job_lookup_error` · L150
- `tests.test_ghost_job_cleanup.TestCronCheckReverseScan.test_ghost_retired_cleaned` · L184
- `tests.test_ghost_job_cleanup.TestCronCheckReverseScan.test_stale_job_only_warns` · L205
- `tests.test_ghost_job_cleanup.TestCronCheckReverseScan.test_active_job_untouched` · L225
- `tests.test_ghost_job_cleanup.TestCronCheckReverseScan.test_paused_job_untouched` · L245
tests/test\_id\_autoincrement.py · 3方法 · 其他业务与配置

Database-owned ID allocation regression tests (OPT-P0-21).

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_id_autoincrement.TestDatabaseOwnedIds.test_orm_primary_keys_are_database_generated` · L35
- `tests.test_id_autoincrement.TestDatabaseOwnedIds.test_task_id_references_compile_as_mysql_bigint` · L63
- `tests.test_id_autoincrement.TestDatabaseOwnedIds.test_existing_bigint_event_table_switches_without_changing_rows` · L82
tests/test\_id\_generator.py · 10方法 · 其他业务与配置

tests/test\_id\_generator.py — 50-bit ID 生成器测试（OPT-P0-21）。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_id_generator.TestNextId.test_returns_positive_int` · L21
- `tests.test_id_generator.TestNextId.test_12_digit_decimal` · L26
- `tests.test_id_generator.TestNextId.test_js_safe` · L31
- `tests.test_id_generator.TestNextId.test_monotonic_increasing` · L35
- `tests.test_id_generator.TestNextId.test_unique` · L41
- `tests.test_id_generator.TestThreadSafety.test_concurrent_unique` · L53
- `tests.test_id_generator.TestSequenceOverflow.test_overflow_waits_next_second` · L82
- `tests.test_id_generator.TestClockBeforeEpoch.test_raises_on_past_clock` · L100
- `tests.test_id_generator.TestIdStructure.test_decompose` · L115
- `tests.test_id_generator.TestIdStructure.test_second_id_has_seq_1` · L127
tests/test\_import\_smoke.py · 9方法 · 其他业务与配置

Import 冒烟测试：确保所有 Blueprint 路由模块可成功 import。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_import_smoke.TestImportSmoke.test_import_main_views` · L17
- `tests.test_import_smoke.TestImportSmoke.test_import_rbac_views` · L20
- `tests.test_import_smoke.TestImportSmoke.test_import_api_views` · L23
- `tests.test_import_smoke.TestImportSmoke.test_import_rbac_scope` · L26
- `tests.test_import_smoke.TestImportSmoke.test_import_rbac_policy` · L29
- `tests.test_import_smoke.TestImportSmoke.test_import_rbac_services` · L32
- `tests.test_import_smoke.TestImportSmoke.test_import_cron_service` · L35
- `tests.test_import_smoke.TestImportSmoke.test_import_tag_service` · L38
- `tests.test_import_smoke.TestImportSmoke.test_import_cron_validator` · L41
tests/test\_job\_health.py · 12方法 · 日志展示与页面行为

OPT-P2-13 job\_health 写路径单测。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_job_health.TestFailingThreshold.test_default_and_parse` · L27
- `tests.test_job_health.TestUpdateJobHealth.test_three_fails_marks_failing_when_n_is_3` · L50
- `tests.test_job_health.TestUpdateJobHealth.test_single_fail_is_not_healthy` · L67
- `tests.test_job_health.TestUpdateJobHealth.test_success_clears_streak` · L76
- `tests.test_job_health.TestUpdateJobHealth.test_error_counts_as_failure` · L86
- `tests.test_job_health.TestNewIdStrategy.test_cron_infos_gets_database_generated_id` · L116
- `tests.test_job_health.TestNewIdStrategy.test_job_log_gets_database_generated_id` · L127
- `tests.test_job_health.TestNewIdStrategy.test_new_task_no_inherited_health` · L135
- `tests.test_job_health.TestNewIdStrategy.test_two_tasks_get_different_ids` · L148
- `tests.test_job_health.TestCronListHealthFilters.test_today_fail_lists_tasks_with_today_fail_runs` · L306
- `tests.test_job_health.TestCronListHealthFilters.test_failing_filter_requires_health_status` · L319
- `tests.test_job_health.TestCronListHealthFilters.test_attention_panel_excludes_retired_failing_task` · L325
tests/test\_job\_log\_detail\_integration.py · 11方法 · 日志展示与页面行为

执行记录详情页端到端渲染测试。

保留渲染/脱敏/角色；A01修强进度列表。

- `tests.test_job_log_detail_integration.TestJobLogDetailIntegration.test_detail_renders_current_template` · L169
- `tests.test_job_log_detail_integration.TestJobLogDetailIntegration.test_task_detail_preserves_seconds_expression` · L190
- `tests.test_job_log_detail_integration.TestJobLogDetailIntegration.test_execution_detail_never_renders_configured_url_credentials` · L200
- `tests.test_job_log_detail_integration.TestJobLogDetailIntegration.test_timeline_before_request_and_no_raw_detail_json` · L220
- `tests.test_job_log_detail_integration.TestJobLogDetailIntegration.test_pending_shows_incomplete_banner` · L239
- `tests.test_job_log_detail_integration.TestJobLogDetailIntegration.test_transport_state_fallbacks_render_for_all_roles` · L251
- `tests.test_job_log_detail_integration.TestJobLogDetailIntegration.test_viewer_hides_business_logs_and_response_body` · L273
- `tests.test_job_log_detail_integration.TestJobLogDetailIntegration.test_template_has_no_raw_orm_access` · L282
- `tests.test_job_log_detail_integration.TestJobLogDetailIntegration.test_detail_not_found` · L289
- `tests.test_job_log_detail_integration.TestJobLogDetailIntegration.test_job_log_item_list_by_trace_id` · L299
- `tests.test_job_log_detail_integration.TestJobLogDetailIntegration.test_repo_method_names_consistent` · L308
tests/test\_job\_log\_display.py · 5方法 · 日志展示与页面行为

无模块首段说明；详下列方法

A05精确文案/色调归并；历史显示与截断保留。

- `tests.test_job_log_display.TestJobLogDisplay.test_status_from_http_code` · L8
- `tests.test_job_log_display.TestJobLogDisplay.test_status_from_error_content` · L13
- `tests.test_job_log_display.TestJobLogDisplay.test_status_from_legacy_blocked_url_wording` · L23
- `tests.test_job_log_display.TestJobLogDisplay.test_badge` · L29
- `tests.test_job_log_display.TestJobLogDisplay.test_content_preview_truncates` · L35
tests/test\_job\_log\_id.py · 3方法 · 日志展示与页面行为

执行记录 trace\_id 必填（与触发请求 / add\_log 可追溯）。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_job_log_id.TestJobLogAlwaysHasLogId.test_save_job_log_generates_trace_id_when_missing` · L26
- `tests.test_job_log_id.TestJobLogAlwaysHasLogId.test_save_job_log_keeps_provided_trace_id` · L38
- `tests.test_job_log_id.TestJobLogAlwaysHasLogId.test_terminal_record_is_not_rewritten_by_late_save` · L53
tests/test\_job\_log\_outcome.py · 19方法 · 日志展示与页面行为

无模块首段说明；详下列方法

A04同层重复合并；异常阶段/历史输入保留。

- `tests.test_job_log_outcome.TestJobLogOutcome.test_http_502_default_fail` · L22
- `tests.test_job_log_outcome.TestJobLogOutcome.test_http_502_disabled` · L27
- `tests.test_job_log_outcome.TestJobLogOutcome.test_all_redirect_statuses_are_blocked` · L32
- `tests.test_job_log_outcome.TestJobLogOutcome.test_keyword_on_200` · L39
- `tests.test_job_log_outcome.TestJobLogOutcome.test_success_200` · L44
- `tests.test_job_log_outcome.TestJobLogOutcome.test_pre_request_blocked` · L49
- `tests.test_job_log_outcome.TestJobLogOutcome.test_pre_request_blocked_legacy_wording` · L54
- `tests.test_job_log_outcome.TestJobLogOutcome.test_exception_timeout` · L59
- `tests.test_job_log_outcome.TestJobLogOutcome.test_connect_timeout_is_distinct_from_read_timeout` · L62
- `tests.test_job_log_outcome.TestJobLogOutcome.test_proxy_error_reports_connect_failure` · L68
- `tests.test_job_log_outcome.TestJobLogOutcome.test_generic_connection_error_does_not_claim_connect_failed` · L72
- `tests.test_job_log_outcome.TestJobLogOutcome.test_ssl_error_does_not_claim_connect_failed` · L76
- `tests.test_job_log_outcome.TestJobLogOutcome.test_too_many_redirects_with_response_is_remote_response` · L80
- `tests.test_job_log_outcome.TestJobLogOutcome.test_too_many_redirects_without_response_is_not_connect_failure` · L95
- `tests.test_job_log_outcome.TestJobLogOutcome.test_outer_fatal_stage_depends_on_execution_boundary` · L99
- `tests.test_job_log_outcome.TestJobLogOutcome.test_client_incompatibility_is_not_connection_failure` · L107
- `tests.test_job_log_outcome.TestJobLogOutcome.test_should_alert` · L119
- `tests.test_job_log_outcome.TestJobLogOutcome.test_fail_on_flag` · L123
- `tests.test_job_log_outcome.TestJobLogOutcome.test_keyword_matched_case_insensitive` · L127
tests/test\_job\_log\_outcome\_filter.py · 9方法 · 日志展示与页面行为

OPT-P1-01c outcome 筛选。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_job_log_outcome_filter.TestJobLogOutcomeClause.test_all_empty` · L15
- `tests.test_job_log_outcome_filter.TestJobLogOutcomeClause.test_not_success` · L20
- `tests.test_job_log_outcome_filter.TestJobLogOutcomeClause.test_not_success_excludes_pending_and_running` · L23
- `tests.test_job_log_outcome_filter.TestJobLogOutcomeClause.test_in_progress_covers_pending_and_running` · L32
- `tests.test_job_log_outcome_filter.TestJobLogOutcomeClause.test_known_values` · L41
- `tests.test_job_log_outcome_filter.TestJobLogOutcomeClause.test_exception_returns_clause` · L45
- `tests.test_job_log_outcome_filter.TestJobLogOutcomeClause.test_exception_covers_error_and_timeout` · L49
- `tests.test_job_log_outcome_filter.TestJobLogOutcomeClause.test_known_outcomes_include_in_progress` · L55
- `tests.test_job_log_outcome_filter.TestJobLogOutcomeClause.test_timeout_raw_is_unknown` · L60
tests/test\_job\_log\_retention.py · 1方法 · 日志展示与页面行为

无模块首段说明；详下列方法

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_job_log_retention.TestJobLogRetention.test_legacy_delete_entry_points_are_non_destructive` · L8
tests/test\_lifecycle\_logging.py · 21方法 · 其他业务与配置

任务链路日志完整性 — 新增字段与日志覆盖验证。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_lifecycle_logging.TestJobLogModelNewFields.test_trigger_source_persisted` · L45
- `tests.test_lifecycle_logging.TestJobLogModelNewFields.test_actual_url_persisted` · L55
- `tests.test_lifecycle_logging.TestJobLogModelNewFields.test_resolved_ip_persisted` · L66
- `tests.test_lifecycle_logging.TestJobLogModelNewFields.test_trigger_delay_ms_persisted` · L76
- `tests.test_lifecycle_logging.TestJobLogModelNewFields.test_all_new_fields_nullable` · L86
- `tests.test_lifecycle_logging.TestCronDoStartLog.test_cron_do_emits_start_log` · L118
- `tests.test_lifecycle_logging.TestTriggerSourcePassthrough.test_cron_do_accepts_trigger_source_param` · L140
- `tests.test_lifecycle_logging.TestTriggerSourcePassthrough.test_run_now_view_passes_manual` · L152
- `tests.test_lifecycle_logging.TestRegisterCronJobLog.test_register_logs_info` · L163
- `tests.test_lifecycle_logging.TestDetailPageTriggerType.test_trigger_type_mapping` · L182
- `tests.test_lifecycle_logging.TestActualUrlSignMasking.test_sign_is_masked_in_get_url` · L207
- `tests.test_lifecycle_logging.TestActualUrlSignMasking.test_sign_masked_when_not_last_param` · L214
- `tests.test_lifecycle_logging.TestActualUrlSignMasking.test_sign_masking_preserves_fragment` · L221
- `tests.test_lifecycle_logging.TestActualUrlSignMasking.test_none_url_passes_through` · L225
- `tests.test_lifecycle_logging.TestActualUrlSignMasking.test_post_url_unchanged` · L228
- `tests.test_lifecycle_logging.TestActualUrlSignMasking.test_crons_uses_shared_masking_helper` · L233
- `tests.test_lifecycle_logging.TestTriggerRequestUrlConstruction.test_fragment_is_excluded_from_signature_and_kept_after_query` · L244
- `tests.test_lifecycle_logging.TestTriggerRequestUrlConstruction.test_empty_and_duplicate_query_values_keep_legacy_dict_semantics` · L258
- `tests.test_lifecycle_logging.TestTriggerRequestUrlConstruction.test_post_url_remains_unmodified_by_get_url_builder` · L264
- `tests.test_lifecycle_logging.TestActualUrlNameErrorGuard.test_actual_url_initialized_before_try` · L278
- `tests.test_lifecycle_logging.TestToJsonNoAttributeError.test_to_json_does_not_raise` · L316
tests/test\_logging\_format.py · 3方法 · 其他业务与配置

日志格式契约测试：验证 JSON 字段与 timestamp ISO-8601 合规性。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_logging_format.TestJsonTimestamp.test_timestamp_no_literal_percent_f` · L31
- `tests.test_logging_format.TestJsonTimestamp.test_timestamp_parseable_as_iso8601` · L51
- `tests.test_logging_format.TestJsonTimestamp.test_required_fields_present` · L73
tests/test\_login\_limiter.py · 9方法 · 身份权限与作用域

OPT-P0-13: 登录防暴破限流器单元测试。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_login_limiter.TestLoginLimiter.test_allows_normal_login` · L33
- `tests.test_login_limiter.TestLoginLimiter.test_locks_after_max_failures_per_ip` · L40
- `tests.test_login_limiter.TestLoginLimiter.test_locks_after_max_failures_per_user` · L51
- `tests.test_login_limiter.TestLoginLimiter.test_unlocks_after_lockout_expires` · L61
- `tests.test_login_limiter.TestLoginLimiter.test_success_clears_failures` · L73
- `tests.test_login_limiter.TestLoginLimiter.test_ip_and_user_dimensions_independent` · L89
- `tests.test_login_limiter.TestLoginLimiter.test_sliding_window_evicts_old_failures` · L105
- `tests.test_login_limiter.TestLoginLimiter.test_reset_clears_all` · L122
- `tests.test_login_limiter.TestGlobalInterface.test_check_and_record_cycle` · L142
tests/test\_logout\_csrf.py · 2方法 · 身份权限与作用域

Tests for logout CSRF protection (S1 + S2 security fix).

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_logout_csrf.TestLogoutCSRF.test_get_logout_returns_405` · L64
- `tests.test_logout_csrf.TestLogoutCSRF.test_post_logout_redirects` · L69
tests/test\_logrotate\_handlers.py · 6方法 · 请求追踪与日志轮转

External rename/create, lifecycle ownership and failure isolation contracts.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_logrotate_handlers.TestExternalRotation.test_rename_create_reopens_and_retains_both_records` · L15
- `tests.test_logrotate_handlers.TestExternalRotation.test_runtime_reopen_fault_is_bounded_and_nonrecursive` · L30
- `tests.test_logrotate_handlers.TestExternalRotation.test_setup_closes_only_owned_handlers_and_preserves_levels` · L41
- `tests.test_logrotate_handlers.TestExternalRotation.test_invalid_startup_path_raises` · L68
- `tests.test_logrotate_handlers.TestExternalRotation.test_access_construction_error_is_isolated` · L73
- `tests.test_logrotate_handlers.TestExternalRotation.test_real_access_handler_reopens_and_fault_stays_isolated` · L80
tests/test\_logrotate\_linux\_oracle.py · 4方法 · 请求追踪与日志轮转

Calibrate the Linux log record oracle independently of the file handlers.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_logrotate_linux_oracle.TestLogrotateOracle.test_valid_current_and_archived_rows` · L31
- `tests.test_logrotate_linux_oracle.TestLogrotateOracle.test_loss_and_duplicate_are_both_rejected` · L36
- `tests.test_logrotate_linux_oracle.TestLogrotateOracle.test_context_corruption_and_invalid_json_are_not_accepted` · L43
- `tests.test_logrotate_linux_oracle.TestLogrotateOracle.test_disabling_target_guard_admits_duplicate_but_not_other_fault` · L53
tests/test\_mapped\_model\_guard.py · 1方法 · 其他业务与配置

Phase D2：datas/model 须使用 Mapped / mapped\_column（SA 2.0 声明式）。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_mapped_model_guard.TestMappedModelGuard.test_all_model_modules_use_mapped_column` · L14
tests/test\_metrics.py · 13方法 · 日志展示与页面行为

Tests for app/metrics.py — Prometheus metric declarations.

A07合并部分独立解释器场景，缺依赖/链式/负控保留。

- `tests.test_metrics.TestMetricsImport.test_all_exports_present` · L24
- `tests.test_metrics.TestMetricsImport.test_job_total_labels_inc` · L29
- `tests.test_metrics.TestMetricsImport.test_job_duration_labels_observe` · L32
- `tests.test_metrics.TestMetricsImport.test_trigger_delay_labels_observe` · L35
- `tests.test_metrics.TestMetricsImport.test_job_log_write_bytes_observe` · L38
- `tests.test_metrics.TestMetricsImport.test_jobs_active_set` · L41
- `tests.test_metrics.TestMetricsImport.test_ctx_enqueue_time_read_write` · L45
- `tests.test_metrics.TestMetricsNoOp.test_noop_inc` · L81
- `tests.test_metrics.TestMetricsNoOp.test_noop_observe` · L84
- `tests.test_metrics.TestMetricsNoOp.test_noop_set` · L87
- `tests.test_metrics.TestMetricsNoOp.test_noop_chained_labels` · L90
- `tests.test_metrics.TestMetricsNoOp.test_all_production_fallback_exports_are_usable` · L93
- `tests.test_metrics.TestMetricsNoOp.test_broken_production_export_or_method_is_detected` · L106
tests/test\_operation\_log.py · 15方法 · 其他业务与配置

无模块首段说明；详下列方法

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_operation_log.TestOperationLogHelpers.test_action_label` · L26
- `tests.test_operation_log.TestOperationLogHelpers.test_build_cron_diff` · L35
- `tests.test_operation_log.TestOperationLogHelpers.test_format_detail_summary_update` · L39
- `tests.test_operation_log.TestOperationLogHelpers.test_format_detail_summary_toggle` · L44
- `tests.test_operation_log.TestResolveOperator.test_no_request_is_system` · L58
- `tests.test_operation_log.TestResolveOperator.test_web_session_user` · L64
- `tests.test_operation_log.TestResolveOperator.test_api_path_is_api_client` · L77
- `tests.test_operation_log.TestOperationLogListAndWrite.test_operator_forbidden_on_list` · L134
- `tests.test_operation_log.TestOperationLogListAndWrite.test_operator_can_list_rows` · L143
- `tests.test_operation_log.TestOperationLogListAndWrite.test_admin_lists_rows` · L194
- `tests.test_operation_log.TestOperationLogListAndWrite.test_web_create_writes_operation_log` · L230
- `tests.test_operation_log.TestOperationLogListAndWrite.test_duplicate_task_name_returns_field` · L266
- `tests.test_operation_log.TestOperationLogListAndWrite.test_retire_writes_operation_log` · L290
- `tests.test_operation_log.TestOperationLogListAndWrite.test_trim_keeps_newest` · L332
- `tests.test_operation_log.TestRecordOperationIsolated.test_system_operator_explicit` · L364
tests/test\_oplog\_audit\_partial.py · 10方法 · 日志展示与页面行为

OPT-P1-19: Test AJAX partial refresh for Redesign operation log and audit logs.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_oplog_audit_partial.TestOpLogPartial.test_partial_returns_json` · L79
- `tests.test_oplog_audit_partial.TestOpLogPartial.test_partial_with_action_filter` · L90
- `tests.test_oplog_audit_partial.TestOpLogPartial.test_full_page_returns_html` · L99
- `tests.test_oplog_audit_partial.TestAuditLogPartial.test_partial_returns_json` · L139
- `tests.test_oplog_audit_partial.TestAuditLogPartial.test_partial_with_chip_filter` · L150
- `tests.test_oplog_audit_partial.TestAuditLogPartial.test_partial_with_username_filter` · L159
- `tests.test_oplog_audit_partial.TestAuditLogPartial.test_full_page_returns_html` · L167
- `tests.test_oplog_audit_partial.TestUsersPartial.test_partial_returns_json` · L206
- `tests.test_oplog_audit_partial.TestUsersPartial.test_partial_with_chip_filter` · L220
- `tests.test_oplog_audit_partial.TestUsersPartial.test_partial_with_username_filter` · L228
tests/test\_orm\_legacy\_guard.py · 8方法 · 文档发布部署与静态规则

静态门禁：禁止 app/ 回潮 ORM Legacy API（Phase C）。

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_orm_legacy_guard.TestOrmLegacyGuard.test_no_legacy_orm_in_app` · L188
- `tests.test_orm_legacy_guard.TestOrmLegacyGuard.test_detector_catches_l2_fixture` · L197
- `tests.test_orm_legacy_guard.TestOrmLegacyGuard.test_detector_catches_l1_model_query` · L203
- `tests.test_orm_legacy_guard.TestOrmLegacyGuard.test_detector_catches_l3_paginate` · L209
- `tests.test_orm_legacy_guard.TestOrmLegacyGuard.test_detector_allows_repo_paginate` · L216
- `tests.test_orm_legacy_guard.TestOrmLegacyGuard.test_detector_allows_paginate_select` · L221
- `tests.test_orm_legacy_guard.TestOrmLegacyGuard.test_detector_ignores_string_literal` · L229
- `tests.test_orm_legacy_guard.TestOrmLegacyGuard.test_detector_ignores_urlsplit_alias_query` · L234
tests/test\_overdue\_detection.py · 12方法 · 执行调度与安全

Unit tests for \_compute\_overdue\_map() overdue detection logic.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_overdue_detection.TestComputeOverdueMap.test_overdue_when_interval_exceeded` · L29
- `tests.test_overdue_detection.TestComputeOverdueMap.test_not_overdue_within_interval` · L38
- `tests.test_overdue_detection.TestComputeOverdueMap.test_paused_task_not_overdue` · L46
- `tests.test_overdue_detection.TestComputeOverdueMap.test_retired_task_not_overdue` · L54
- `tests.test_overdue_detection.TestComputeOverdueMap.test_one_shot_task_not_overdue` · L62
- `tests.test_overdue_detection.TestComputeOverdueMap.test_no_exec_history_not_overdue` · L70
- `tests.test_overdue_detection.TestComputeOverdueMap.test_overdue_duration_format_hours` · L76
- `tests.test_overdue_detection.TestComputeOverdueMap.test_overdue_duration_format_days` · L85
- `tests.test_overdue_detection.TestComputeOverdueMap.test_minimum_threshold_10min` · L94
- `tests.test_overdue_detection.TestComputeOverdueMap.test_minimum_threshold_triggers_at_11min` · L102
- `tests.test_overdue_detection.TestComputeOverdueMap.test_wildcard_only_cron_skipped` · L110
- `tests.test_overdue_detection.TestComputeOverdueMap.test_multiple_tasks_mixed` · L118
tests/test\_p0\_phase\_a.py · 41方法 · 执行调度与安全

Phase A (P0) 回归测试：不依赖真实 MySQL，使用内存/SQLite。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_p0_phase_a.TestUrlSecurity.test_reject_loopback_ip` · L32
- `tests.test_p0_phase_a.TestUrlSecurity.test_reject_metadata_range` · L37
- `tests.test_p0_phase_a.TestUrlSecurity.test_allow_public_ip_literal` · L41
- `tests.test_p0_phase_a.TestUrlSecurity.test_whitelist_host` · L45
- `tests.test_p0_phase_a.TestUrlSecurity.test_internal_private_ip_is_allowed` · L53
- `tests.test_p0_phase_a.TestUrlSecurity.test_dns_fail_closed_layer1` · L59
- `tests.test_p0_phase_a.TestUrlSecurity.test_dns_failure_remains_closed_for_legacy_config_value` · L66
- `tests.test_p0_phase_a.TestValidateAndResolve.test_ip_literal_returns_ip_directly` · L79
- `tests.test_p0_phase_a.TestValidateAndResolve.test_private_ip_literal_is_allowed` · L84
- `tests.test_p0_phase_a.TestValidateAndResolve.test_domain_returns_resolved_ip` · L90
- `tests.test_p0_phase_a.TestValidateAndResolve.test_domain_resolving_to_private_is_allowed` · L96
- `tests.test_p0_phase_a.TestValidateAndResolve.test_internal_domain_is_allowed_by_internal_dns` · L102
- `tests.test_p0_phase_a.TestValidateAndResolve.test_execution_resolves_domain_once_and_pins_checked_answer` · L110
- `tests.test_p0_phase_a.TestValidateAndResolve.test_mixed_dns_answers_fail_closed` · L122
- `tests.test_p0_phase_a.TestValidateAndResolve.test_dns_unspecified_address_is_hard_blocked` · L129
- `tests.test_p0_phase_a.TestValidateAndResolve.test_ip_literal_unspecified_and_mapped_loopback_are_hard_blocked` · L134
- `tests.test_p0_phase_a.TestValidateAndResolve.test_execution_hard_block_ignores_observe_and_compatibility_switches` · L145
- `tests.test_p0_phase_a.TestValidateAndResolve.test_dns_unavailable_fail_closed` · L156
- `tests.test_p0_phase_a.TestValidateAndResolve.test_dns_unavailable_remains_closed_for_legacy_config_value` · L164
- `tests.test_p0_phase_a.TestDnsRetry.test_retry_succeeds_on_second_attempt` · L176
- `tests.test_p0_phase_a.TestDnsRetry.test_all_retries_exhausted_returns_none` · L188
- `tests.test_p0_phase_a.TestDnsRetry.test_no_retry_when_retries_zero` · L196
- `tests.test_p0_phase_a.TestPinnedSession.test_session_created_with_adapter` · L207
- `tests.test_p0_phase_a.TestPinnedSession.test_http_poolmanager_does_not_receive_tls_arguments` · L216
- `tests.test_p0_phase_a.TestPinnedSession.test_https_poolmanager_receives_tls_arguments` · L222
- `tests.test_p0_phase_a.TestPinnedSession.test_adapter_rewrites_url_and_host_header` · L228
- `tests.test_p0_phase_a.TestPinnedSession.test_adapter_preserves_port` · L238
- `tests.test_p0_phase_a.TestPinnedSession.test_adapter_brackets_ipv6_with_and_without_port` · L247
- `tests.test_p0_phase_a.TestPassword.test_plaintext_legacy` · L264
- `tests.test_p0_phase_a.TestPassword.test_hashed_password` · L268
- `tests.test_p0_phase_a.TestCronValidator.test_valid_cron_fields` · L284
- `tests.test_p0_phase_a.TestCronValidator.test_reject_empty_schedule_fields` · L302
- `tests.test_p0_phase_a.TestCronValidator.test_reject_empty_task_keyword` · L319
- `tests.test_p0_phase_a.TestCronValidator.test_validate_retire_reason` · L335
- `tests.test_p0_phase_a.TestCronValidator.test_api_weekday_names` · L344
- `tests.test_p0_phase_a.TestCronValidator.test_reject_ssrf_url` · L362
- `tests.test_p0_phase_a.TestCronValidator.test_valid_with_public_ip_url` · L377
- `tests.test_p0_phase_a.TestCronValidator.test_reject_invalid_req_method` · L393
- `tests.test_p0_phase_a.TestCronValidator.test_reject_non_object_req_body` · L411
- `tests.test_p0_phase_a.TestCronValidator.test_accept_post_with_object_req_body` · L430
- `tests.test_p0_phase_a.TestJsonContract.test_json_response_errcode_int` · L451
tests/test\_pagination.py · 13方法 · 日志展示与页面行为

Phase A0：Query Contract（PageQuery / PaginationResult / paginate\_select）。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_pagination.TestPageQuery.test_from_args_defaults` · L31
- `tests.test_pagination.TestPageQuery.test_from_args_clamps_page` · L36
- `tests.test_pagination.TestPageQuery.test_from_args_bad_page` · L41
- `tests.test_pagination.TestPaginationResult.test_empty_total` · L46
- `tests.test_pagination.TestPaginationResult.test_single_page` · L55
- `tests.test_pagination.TestPaginationResult.test_multi_page_middle` · L61
- `tests.test_pagination.TestPaginationResult.test_iter_pages_first` · L69
- `tests.test_pagination.TestPaginationResult.test_iter_pages_gap_none` · L76
- `tests.test_pagination.TestPaginateSelect.test_first_page` · L102
- `tests.test_pagination.TestPaginateSelect.test_last_page` · L116
- `tests.test_pagination.TestPaginateSelect.test_page_clamp_via_from_args` · L128
- `tests.test_pagination.TestPaginateSelect.test_empty_table` · L138
- `tests.test_pagination.TestPaginateSelect.test_scalars_false_rows` · L150
tests/test\_qa\_image\_migration.py · 5方法 · 文档发布部署与静态规则

无模块首段说明；详下列方法

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_qa_image_migration.QaImageMigrationTest.test_preserved_mapping_passes` · L31
- `tests.test_qa_image_migration.QaImageMigrationTest.test_missing_mapping_fails` · L34
- `tests.test_qa_image_migration.QaImageMigrationTest.test_wrong_hash_and_missing_or_modified_asset_fail` · L39
- `tests.test_qa_image_migration.QaImageMigrationTest.test_legacy_file_fails` · L51
- `tests.test_qa_image_migration.QaImageMigrationTest.test_old_image_link_fails_even_if_mapping_exists` · L57
tests/test\_rbac\_global\_scope\_assignment.py · 81方法 · 身份权限与作用域

RBAC 全局 Scope、批量反馈与审批列表读取边界测试（S0 / B0 / R2-0）。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentBaseline.test_seed_admin_can_add_global_admin` · L167
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentBaseline.test_non_seed_global_admin_can_edit_to_global_admin` · L174
- `tests.test_rbac_global_scope_assignment.TestUserManagementCurrentActorRedLines.test_stale_global_session_lists_only_database_current_group` · L225
- `tests.test_rbac_global_scope_assignment.TestUserManagementCurrentActorRedLines.test_stale_global_session_cannot_view_or_reset_outside_target` · L245
- `tests.test_rbac_global_scope_assignment.TestUserManagementCurrentActorRedLines.test_database_role_downgrade_blocks_all_user_management_entries` · L268
- `tests.test_rbac_global_scope_assignment.TestUserManagementCurrentActorRedLines.test_atomic_user_update_bumps_auth_version_once_only_for_authorization_change` · L292
- `tests.test_rbac_global_scope_assignment.TestUserManagementCurrentActorRedLines.test_scoped_admin_can_add_admin_in_own_group_subset` · L357
- `tests.test_rbac_global_scope_assignment.TestUserManagementCurrentActorRedLines.test_all_marker_mixed_with_specific_group_is_rejected` · L366
- `tests.test_rbac_global_scope_assignment.TestUserManagementCurrentActorRedLines.test_operator_and_viewer_cannot_write_users` · L377
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentPolicy.test_pure_policy_matrix` · L401
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentPolicy.test_service_allows_seed_global_and_scoped_subset` · L453
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentPolicy.test_service_rejects_scoped_global_and_outside_group` · L462
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentPolicy.test_service_rejects_invalid_scope_parameters` · L475
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentPolicy.test_service_rejects_global_scope_for_non_admin_target` · L489
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentPolicy.test_service_rejects_missing_and_inactive_actor` · L494
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentPolicy.test_service_uses_current_database_role_not_stale_session` · L509
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentPolicy.test_service_uses_current_database_groups_not_stale_session` · L524
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentPolicy.test_service_fails_closed_when_actor_read_raises` · L542
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentPolicy.test_service_validation_has_no_business_write_side_effect` · L552
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentRedline.test_single_group_admin_direct_all_add_is_rejected_without_side_effect` · L631
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentRedline.test_multi_group_admin_direct_all_add_is_rejected_without_side_effect` · L636
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentRedline.test_single_group_admin_direct_all_edit_is_rejected_without_side_effect` · L641
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentRedline.test_multi_group_admin_direct_all_edit_is_rejected_without_side_effect` · L644
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentRedline.test_multi_group_admin_out_of_scope_group_is_rejected_without_side_effect` · L647
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentRedline.test_multi_group_admin_out_of_scope_edit_is_rejected_without_side_effect` · L652
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentRouteGuard.test_native_add_global_scope_denial_has_no_business_side_effect` · L681
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentRouteGuard.test_native_edit_global_scope_denial_has_no_business_side_effect` · L706
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentRouteGuard.test_edit_uses_database_target_scope_not_stale_session_groups` · L732
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentRouteGuard.test_confirm_reactivation_cannot_bypass_scope_guard` · L756
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentRouteGuard.test_denial_audit_contains_only_stable_security_metadata` · L796
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentRouteGuard.test_denial_audit_failure_does_not_fail_open` · L818
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentPageExposure.test_global_admin_edit_replays_all_marker_without_group_rows` · L873
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentPageExposure.test_seed_and_global_admin_pages_expose_global_option` · L887
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentPageExposure.test_multi_group_admin_add_and_edit_hide_global_option` · L894
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentPageExposure.test_single_group_admin_keeps_locked_group_without_global_option` · L902
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentPageExposure.test_database_scope_downgrade_hides_option_despite_global_session` · L908
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentPageExposure.test_native_validation_rerender_preserves_global_admin_option` · L922
- `tests.test_rbac_global_scope_assignment.TestGlobalScopeAssignmentPageExposure.test_native_validation_rerender_keeps_scoped_option_hidden` · L939
- `tests.test_rbac_global_scope_assignment.TestRegistrationReviewScopeRedLines.test_association_boundaries_share_list_and_count` · L1007
- `tests.test_rbac_global_scope_assignment.TestRegistrationReviewScopeRedLines.test_visibility_sql_compiles_for_both_backends` · L1038
- `tests.test_rbac_global_scope_assignment.TestRegistrationReviewScopeRedLines.test_group_1_does_not_match_group_10_in_rows_total_or_badge` · L1063
- `tests.test_rbac_global_scope_assignment.TestRegistrationReviewScopeRedLines.test_group_10_does_not_match_group_1_reverse_baseline` · L1078
- `tests.test_rbac_global_scope_assignment.TestRegistrationReviewScopeRedLines.test_viewer_request_with_exact_intersection_remains_visible` · L1104
- `tests.test_rbac_global_scope_assignment.TestRegistrationReviewScopeRedLines.test_admin_partial_subset_excluded_from_rows_total_and_badge` · L1117
- `tests.test_rbac_global_scope_assignment.TestRegistrationReviewScopeRedLines.test_database_global_to_scoped_overrides_stale_global_session` · L1139
- `tests.test_rbac_global_scope_assignment.TestRegistrationReviewScopeRedLines.test_actor_scope_is_resolved_once_per_request` · L1163
- `tests.test_rbac_global_scope_assignment.TestRegistrationReviewScopeRedLines.test_database_group_shrink_overrides_stale_multi_group_session` · L1177
- `tests.test_rbac_global_scope_assignment.TestRegistrationReviewScopeRedLines.test_disabled_actor_session_is_revoked_existing_green_baseline` · L1201
- `tests.test_rbac_global_scope_assignment.TestRegistrationReviewScopeRedLines.test_database_role_downgrade_overrides_stale_admin_permission` · L1221
- `tests.test_rbac_global_scope_assignment.TestRegistrationReviewScopeRedLines.test_scope_query_failure_returns_generic_500_without_raw_error` · L1238
- `tests.test_rbac_global_scope_assignment.TestRegistrationReviewScopeRedLines.test_mixed_scope_pagination_uses_authorized_total_and_items` · L1259
- `tests.test_rbac_global_scope_assignment.TestRegistrationReviewScopeRedLines.test_status_and_username_filters_never_expand_scope` · L1330
- `tests.test_rbac_global_scope_assignment.TestRegistrationReviewScopeRedLines.test_current_global_admin_retains_full_visibility` · L1346
- `tests.test_rbac_global_scope_assignment.TestRegistrationReviewScopeRedLines.test_http_filters_pagination_and_badges_share_scoped_set` · L1361
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_batch_internal_error_exposes_trace_id_not_raw_exception` · L1536
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_single_scoped_admin_cannot_approve_global_request` · L1556
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_single_global_admin_can_approve_global_request` · L1566
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_scoped_admin_cannot_approve_non_admin_outside_scope` · L1576
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_database_downgrade_overrides_stale_global_session` · L1590
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_batch_approve_partial_failure_has_truthful_contract` · L1608
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_batch_approve_all_success_has_truthful_contract` · L1638
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_batch_approve_all_failure_has_truthful_contract` · L1668
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_batch_approve_duplicate_ids_are_rejected_before_any_write` · L1688
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_batch_approve_invalid_token_is_rejected_before_any_write` · L1704
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_batch_reject_partial_failure_has_truthful_contract` · L1725
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_batch_reject_all_failure_has_truthful_contract` · L1756
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_batch_reject_all_success_has_truthful_contract` · L1788
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_batch_reject_duplicate_ids_are_rejected_before_any_write` · L1818
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_single_scoped_admin_cannot_reject_outside_scope` · L1835
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_single_scoped_admin_cannot_reject_global_request` · L1850
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_scoped_admin_can_reject_intersecting_viewer_request` · L1863
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_scoped_admin_cannot_reject_admin_partial_subset` · L1880
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_scoped_admin_cannot_reject_storage_mismatch_request` · L1897
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_global_admin_can_reject_storage_mismatch_request` · L1915
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_reject_database_downgrade_overrides_stale_global_session` · L1933
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_batch_scoped_admin_rejects_only_authorized_items` · L1954
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_single_approve_refuses_missing_relation_without_side_effect` · L1987
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_single_approve_refuses_extra_relation_on_global_request` · L2012
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_single_approve_refuses_invalid_csv_and_deleted_group` · L2035
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_batch_storage_mismatch_is_truthful_partial_failure` · L2067
- `tests.test_rbac_global_scope_assignment.TestRegistrationApprovalScopeClosure.test_batch_consistency_query_error_returns_trace_id` · L2109
tests/test\_rbac\_phase.py · 64方法 · 身份权限与作用域

无模块首段说明；详下列方法

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_rbac_phase.TestRbacLogin.test_login_get_renders` · L44
- `tests.test_rbac_phase.TestRbacLogin.test_seed_admin_login_redirects_to_next` · L49
- `tests.test_rbac_phase.TestRbacLogin.test_empty_username_rejected` · L65
- `tests.test_rbac_phase.TestChangeOwnPassword.test_unauthenticated_redirects_to_login` · L120
- `tests.test_rbac_phase.TestChangeOwnPassword.test_get_renders_form` · L125
- `tests.test_rbac_phase.TestChangeOwnPassword.test_wrong_old_password_rejected` · L134
- `tests.test_rbac_phase.TestChangeOwnPassword.test_operator_can_change_own_password` · L149
- `tests.test_rbac_phase.TestR3Permissions.test_viewer_cron_write_routes_return_403` · L212
- `tests.test_rbac_phase.TestR3Permissions.test_viewer_log_delete_returns_410` · L220
- `tests.test_rbac_phase.TestR3Permissions.test_viewer_cron_retire_returns_403` · L227
- `tests.test_rbac_phase.TestR3Permissions.test_unauthenticated_redirects_to_rbac_login_with_next` · L232
- `tests.test_rbac_phase.TestLifecycleNoDelete.test_operator_cron_del_returns_410` · L270
- `tests.test_rbac_phase.TestLifecycleNoDelete.test_operator_cannot_retire` · L282
- `tests.test_rbac_phase.TestLifecycleNoDelete.test_admin_retire_requires_reason_and_writes_fields` · L292
- `tests.test_rbac_phase.TestCronListRetireButtonVisibility.test_operator_sees_retire_denied_tip_not_form_link` · L406
- `tests.test_rbac_phase.TestCronListRetireButtonVisibility.test_viewer_sees_retire_denied_tip` · L414
- `tests.test_rbac_phase.TestCronListRetireButtonVisibility.test_admin_sees_retire_form_link` · L421
- `tests.test_rbac_phase.TestCronListRetireButtonVisibility.test_seed_admin_sees_retire_denied_tip` · L429
- `tests.test_rbac_phase.TestNotFound.test_guest_404_renders_minimal_page` · L469
- `tests.test_rbac_phase.TestNotFound.test_logged_in_404_renders_nav_and_home_link` · L477
- `tests.test_rbac_phase.TestApiDocReadonly.test_api_doc_page_shows_query_semantic_docs_only` · L523
- `tests.test_rbac_phase.TestRbacUsersManage.test_operator_users_list_403` · L625
- `tests.test_rbac_phase.TestRbacUsersManage.test_admin_create_and_list_users` · L630
- `tests.test_rbac_phase.TestRbacUsersManage.test_add_form_has_ajax_submit_button` · L663
- `tests.test_rbac_phase.TestRbacUsersManage.test_native_post_add_redirects_to_list` · L672
- `tests.test_rbac_phase.TestRbacUsersManage.test_edit_role_keeps_existing_group_without_unique_conflict` · L687
- `tests.test_rbac_phase.TestRbacUsersManage.test_cannot_disable_last_admin` · L727
- `tests.test_rbac_phase.TestRbacUsersManage.test_cannot_disable_self` · L756
- `tests.test_rbac_phase.TestRbacUsersManage.test_cannot_disable_seed_admin_via_set_active_or_edit` · L784
- `tests.test_rbac_phase.TestForcedPasswordReset.test_existing_user_not_migrated_to_force_reset` · L924
- `tests.test_rbac_phase.TestForcedPasswordReset.test_new_user_login_forces_password_change` · L936
- `tests.test_rbac_phase.TestForcedPasswordReset.test_failed_reset_keeps_force_and_success_clears` · L973
- `tests.test_rbac_phase.TestForcedPasswordReset.test_admin_trigger_reset_restricts_active_session` · L1028
- `tests.test_rbac_phase.TestForcedPasswordReset.test_admin_cannot_reset_self` · L1078
- `tests.test_rbac_phase.TestForcedPasswordReset.test_user_can_reset_own_token_on_api_token_page` · L1087
- `tests.test_rbac_phase.TestForcedPasswordReset.test_edit_ignores_password_field` · L1114
- `tests.test_rbac_phase.TestForcedPasswordReset.test_users_list_shows_reset_and_reactivate_actions` · L1140
- `tests.test_rbac_phase.TestForcedPasswordReset.test_cannot_edit_self_via_users_edit` · L1172
- `tests.test_rbac_phase.TestForcedPasswordReset.test_set_active_requires_reason_and_can_reactivate` · L1197
- `tests.test_rbac_phase.TestForcedPasswordReset.test_cannot_disable_self_via_set_active` · L1256
- `tests.test_rbac_phase.TestRbacAuditLogs.test_operator_audit_logs_403` · L1316
- `tests.test_rbac_phase.TestRbacAuditLogs.test_admin_lists_audit_rows` · L1321
- `tests.test_rbac_phase.TestRbacAuditLogs.test_audit_labels_unit` · L1349
- `tests.test_rbac_phase.TestRbacTriangularAcceptance.test_viewer_operator_admin_route_matrix` · L1416
- `tests.test_rbac_phase.TestRbacPolicy.test_viewer_cannot_write` · L1453
- `tests.test_rbac_phase.TestRbacPolicy.test_operator_cannot_retire_cron` · L1456
- `tests.test_rbac_phase.TestRbacPolicy.test_admin_has_retire` · L1459
- `tests.test_rbac_phase.TestRbacPolicy.test_admin_has_user_manage` · L1462
- `tests.test_rbac_phase.TestRbacPolicy.test_admin_has_audit_read` · L1465
- `tests.test_rbac_phase.TestRbacPolicy.test_operator_has_operation_read_not_audit` · L1468
- `tests.test_rbac_phase.TestRbacPolicy.test_viewer_no_operation_or_audit` · L1473
- `tests.test_rbac_phase.TestRbacPolicy.test_no_delete_permissions` · L1478
- `tests.test_rbac_phase.TestMakeHasPerm.test_has_perm_respects_role` · L1484
- `tests.test_rbac_phase.TestMakeHasPerm.test_rbac_enabled_uses_preloaded_set` · L1495
- `tests.test_rbac_phase.TestMakeHasPerm.test_admin_permission_set` · L1509
- `tests.test_rbac_phase.TestSeedAdminPermissions.test_seed_username_strips_write_and_retire` · L1520
- `tests.test_rbac_phase.TestSeedAdminPermissions.test_created_admin_keeps_full_matrix` · L1529
- `tests.test_rbac_phase.TestUserTopbar.test_admin_shows_no_scope_labels` · L1595
- `tests.test_rbac_phase.TestUserTopbar.test_seed_admin_shows_system_admin_label` · L1613
- `tests.test_rbac_phase.TestUserTopbar.test_operator_with_groups_shows_names` · L1621
- `tests.test_rbac_phase.TestUserTopbar.test_operator_without_groups_warns` · L1634
- `tests.test_rbac_phase.TestUserTopbar.test_guest_404_has_no_topbar` · L1645
- `tests.test_rbac_phase.TestUserTopbar.test_get_current_user_groups_uses_session_ids` · L1652
- `tests.test_rbac_phase.TestContextProcessorResilience.test_get_current_user_groups_survives_missing_table` · L1684
tests/test\_rbac\_postcommit\_boundary.py · 5方法 · 身份权限与作用域

Real commit, default expiration, and real scope cache fault regressions.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_rbac_postcommit_boundary.TestRbacPostcommitBoundary.test_all_entrypoints_survive_expired_column_failure` · L94
- `tests.test_rbac_postcommit_boundary.TestRbacPostcommitBoundary.test_token_response_survives_separate_audit_failure` · L99
- `tests.test_rbac_postcommit_boundary.TestRbacPostcommitBoundary.test_new_requests_observe_downgrade_after_cached_token_is_revoked` · L102
- `tests.test_rbac_postcommit_boundary.TestRbacPostcommitBoundary.test_commit_failures_never_return_generated_token` · L142
- `tests.test_rbac_postcommit_boundary.TestRbacPostcommitBoundary.test_creation_and_approval_keep_identity_without_postcommit_reads` · L175
tests/test\_rbac\_scope.py · 31方法 · 身份权限与作用域

OPT-P2-12 Resource Scope 单测。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_rbac_scope.TestScopePure.test_admin_bypasses_scope` · L24
- `tests.test_rbac_scope.TestScopePure.test_normalize_global_clears_group` · L29
- `tests.test_rbac_scope.TestScopePure.test_normalize_group_requires_id` · L35
- `tests.test_rbac_scope.TestScopePure.test_has_scope_global_no_db` · L43
- `tests.test_rbac_scope.TestScopePure.test_has_scope_admin_bypass` · L49
- `tests.test_rbac_scope.TestScopePure.test_user_can_assign_group` · L55
- `tests.test_rbac_scope.TestScopePure.test_build_scope_filter_admin_none` · L63
- `tests.test_rbac_scope.TestScopePure.test_user_bypasses_scope` · L68
- `tests.test_rbac_scope.TestScopePure.test_authorize_permission_denied` · L77
- `tests.test_rbac_scope.TestScopePure.test_authorize_admin_bypass` · L84
- `tests.test_rbac_scope.TestScopePure.test_authorize_global_resource` · L89
- `tests.test_rbac_scope.TestGroupCodeAndMembership.test_non_admin_requires_groups` · L96
- `tests.test_rbac_scope.TestGroupCodeAndMembership.test_validate_all_marker_mutual_exclusion` · L106
- `tests.test_rbac_scope.TestScopeIntegration.test_list_hides_other_group` · L226
- `tests.test_rbac_scope.TestScopeIntegration.test_edit_other_group_forbidden` · L235
- `tests.test_rbac_scope.TestScopeIntegration.test_viewer_sees_global_and_own_group` · L240
- `tests.test_rbac_scope.TestScopeIntegration.test_admin_sees_all` · L248
- `tests.test_rbac_scope.TestScopeIntegration.test_login_sets_group_ids` · L254
- `tests.test_rbac_scope.TestScopeIntegration.test_default_scope_columns` · L259
- `tests.test_rbac_scope.TestScopeIntegration.test_has_scope_group_via_task_groups` · L268
- `tests.test_rbac_scope.TestScopeIntegration.test_authorize_operator_scope_denied` · L290
- `tests.test_rbac_scope.TestScopeIntegration.test_multi_group_operator_sees_both` · L301
- `tests.test_rbac_scope.TestScopeIntegration.test_biz_admin_with_group_is_scoped` · L325
- `tests.test_rbac_scope.TestAuditLogActorGroups.test_write_audit_log_records_actor_groups` · L397
- `tests.test_rbac_scope.TestAuditLogActorGroups.test_write_audit_log_empty_groups` · L417
- `tests.test_rbac_scope.TestAuditLogActorGroups.test_actor_group_ids_csv_format` · L436
- `tests.test_rbac_scope.TestAuditLogActorGroups.test_paginate_all_returns_everything` · L455
- `tests.test_rbac_scope.TestAuditLogActorGroups.test_paginate_by_scope_filters_by_group` · L466
- `tests.test_rbac_scope.TestAuditLogActorGroups.test_paginate_by_scope_no_false_match` · L484
- `tests.test_rbac_scope.TestAuditLogActorGroups.test_paginate_by_scope_empty_groups_returns_nothing` · L511
- `tests.test_rbac_scope.TestAuditLogActorGroups.test_historical_empty_actor_groups_invisible_to_scoped_admin` · L522
tests/test\_redesign\_sidebar.py · 12方法 · 日志展示与页面行为

OPT-P1-16 Redesign Sidebar — 角色权限导航回归测试。

保留权限矩阵；A01修强允许路径。

- `tests.test_redesign_sidebar.TestRedesignSidebarPermissions.test_seed_admin_sees_all_nav` · L155
- `tests.test_redesign_sidebar.TestRedesignSidebarPermissions.test_biz_admin_sees_all_nav` · L161
- `tests.test_redesign_sidebar.TestRedesignSidebarPermissions.test_operator_sees_limited_nav` · L167
- `tests.test_redesign_sidebar.TestRedesignSidebarPermissions.test_viewer_sees_minimal_nav` · L173
- `tests.test_redesign_sidebar.TestRedesignSidebarPermissions.test_operator_no_admin_items` · L179
- `tests.test_redesign_sidebar.TestRedesignSidebarPermissions.test_viewer_no_operation_log` · L186
- `tests.test_redesign_sidebar.TestRedesignSidebarHTTPAccess.test_viewer_denied_cron_add` · L287
- `tests.test_redesign_sidebar.TestRedesignSidebarHTTPAccess.test_viewer_denied_users_list` · L293
- `tests.test_redesign_sidebar.TestRedesignSidebarHTTPAccess.test_viewer_denied_operation_log` · L299
- `tests.test_redesign_sidebar.TestRedesignSidebarHTTPAccess.test_operator_denied_users_list` · L305
- `tests.test_redesign_sidebar.TestRedesignSidebarHTTPAccess.test_operator_allowed_cron_add` · L311
- `tests.test_redesign_sidebar.TestRedesignSidebarHTTPAccess.test_admin_allowed_users_list` · L317
tests/test\_registration.py · 80方法 · 身份权限与作用域

OPT-P1-07 用户注册审批单元测试。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_registration.TestRegistrationModel.test_create_registration_request` · L62
- `tests.test_registration.TestRegistrationModel.test_pending_username_unique_constraint` · L86
- `tests.test_registration.TestRegistrationModel.test_non_pending_no_conflict` · L112
- `tests.test_registration.TestRegistrationModel.test_rbac_user_email_column` · L137
- `tests.test_registration.TestRegistrationModel.test_rbac_user_job_title_and_nickname` · L152
- `tests.test_registration.TestRegistrationModel.test_rbac_user_job_title_nullable` · L170
- `tests.test_registration.TestRegistrationModel.test_rbac_user_email_nullable` · L186
- `tests.test_registration.TestEmailExtraction.test_extract_normal` · L204
- `tests.test_registration.TestEmailExtraction.test_extract_empty` · L208
- `tests.test_registration.TestEmailExtraction.test_extract_no_at` · L213
- `tests.test_registration.TestEmailExtraction.test_extract_multiple_at` · L217
- `tests.test_registration.TestSubmitRegistration.test_submit_success` · L253
- `tests.test_registration.TestSubmitRegistration.test_submit_invalid_email` · L280
- `tests.test_registration.TestSubmitRegistration.test_submit_admin_role_allowed` · L294
- `tests.test_registration.TestSubmitRegistration.test_submit_password_mismatch` · L310
- `tests.test_registration.TestSubmitRegistration.test_submit_short_password` · L324
- `tests.test_registration.TestSubmitRegistration.test_submit_no_reason` · L338
- `tests.test_registration.TestSubmitRegistration.test_submit_no_groups` · L354
- `tests.test_registration.TestSubmitRegistration.test_submit_missing_job_title` · L370
- `tests.test_registration.TestSubmitRegistration.test_submit_invalid_job_title` · L386
- `tests.test_registration.TestSubmitRegistration.test_submit_other_job_title` · L402
- `tests.test_registration.TestSubmitRegistration.test_submit_other_job_title_empty` · L418
- `tests.test_registration.TestSubmitRegistration.test_submit_other_job_title_too_long` · L435
- `tests.test_registration.TestSubmitRegistration.test_submit_proj_mgr_job_title` · L452
- `tests.test_registration.TestSubmitRegistration.test_submit_missing_nickname` · L468
- `tests.test_registration.TestSubmitRegistration.test_submit_duplicate_username` · L484
- `tests.test_registration.TestSubmitRegistration.test_submit_duplicate_pending` · L513
- `tests.test_registration.TestApproveRejectRegistration.test_approve_creates_user` · L611
- `tests.test_registration.TestApproveRejectRegistration.test_approve_creates_user_groups` · L636
- `tests.test_registration.TestApproveRejectRegistration.test_approve_already_processed` · L659
- `tests.test_registration.TestApproveRejectRegistration.test_reject_registration` · L671
- `tests.test_registration.TestApproveRejectRegistration.test_reject_nonexistent` · L691
- `tests.test_registration.TestApproveRejectRegistration.test_reject_internal_error_logs_trace_id_and_returns_safe_message` · L701
- `tests.test_registration.TestApproveRejectRegistration.test_user_can_login_after_approval` · L727
- `tests.test_registration.TestApproveRejectRegistration.test_seed_admin_can_approve_admin_request` · L777
- `tests.test_registration.TestApproveRejectRegistration.test_manager_admin_superset_can_approve_admin_request` · L790
- `tests.test_registration.TestApproveRejectRegistration.test_manager_admin_no_superset_cannot_approve_admin` · L803
- `tests.test_registration.TestApproveRejectRegistration.test_operator_cannot_approve_admin_request` · L820
- `tests.test_registration.TestDisableNoReenable.test_reenable_rejected` · L860
- `tests.test_registration.TestDisableNoReenable.test_reregister_after_disable_allowed` · L871
- `tests.test_registration.TestDisabledUserFrozen.test_disable_clears_token` · L920
- `tests.test_registration.TestDisabledUserFrozen.test_password_reset_rejected_for_disabled` · L934
- `tests.test_registration.TestUpdateUserNoReenable.test_update_user_cannot_reenable` · L974
- `tests.test_registration.TestCreateUserReplacesDisabled.test_create_user_replaces_disabled` · L1010
- `tests.test_registration.TestNonAdminCannotSelectGlobal.test_viewer_with_all_rejected_on_add` · L1063
- `tests.test_registration.TestNonAdminCannotSelectGlobal.test_operator_with_all_rejected_on_add` · L1076
- `tests.test_registration.TestNonAdminCannotSelectGlobal.test_admin_with_all_accepted_on_add` · L1089
- `tests.test_registration.TestAdminRegistrationWithAllGroups.test_admin_submit_with_all_success` · L1124
- `tests.test_registration.TestAdminRegistrationWithAllGroups.test_admin_submit_all_stored_correctly` · L1140
- `tests.test_registration.TestAdminRegistrationWithAllGroups.test_operator_submit_with_all_rejected` · L1158
- `tests.test_registration.TestAdminRegistrationWithAllGroups.test_admin_submit_all_with_specific_rejected` · L1175
- `tests.test_registration.TestCheckRegistrationStatus.test_no_registration` · L1223
- `tests.test_registration.TestCheckRegistrationStatus.test_pending_status` · L1228
- `tests.test_registration.TestCheckRegistrationStatus.test_rejected_status` · L1247
- `tests.test_registration.TestExpireStaleRegistrations.test_expire_old_pending` · L1305
- `tests.test_registration.TestExpireStaleRegistrations.test_recent_pending_not_expired` · L1331
- `tests.test_registration.TestJobTitleChoices.test_choices_available` · L1361
- `tests.test_registration.TestJobTitleChoices.test_labels` · L1373
- `tests.test_registration.TestAuditLabels.test_registration_labels_exist` · L1385
- `tests.test_registration.TestAuditLabels.test_registration_labels_chinese` · L1392
- `tests.test_registration.TestRegistrationHTTPIntegration.test_register_page_renders` · L1441
- `tests.test_registration.TestRegistrationHTTPIntegration.test_forgot_password_page_renders` · L1452
- `tests.test_registration.TestRegistrationHTTPIntegration.test_registration_review_renders_empty` · L1462
- `tests.test_registration.TestRegistrationHTTPIntegration.test_registration_review_batch_feedback_contract_markup` · L1472
- `tests.test_registration.TestRegistrationHTTPIntegration.test_registration_review_renders_with_data` · L1493
- `tests.test_registration.TestRegistrationHTTPIntegration.test_registration_review_status_filter` · L1522
- `tests.test_registration.TestRegistrationHTTPIntegration.test_registration_review_pagination_macro` · L1531
- `tests.test_registration.TestRegistrationHTTPIntegration.test_registration_review_requires_login` · L1539
- `tests.test_registration.TestRegistrationHTTPIntegration.test_approve_creates_user` · L1547
- `tests.test_registration.TestRegistrationHTTPIntegration.test_reject_updates_status` · L1589
- `tests.test_registration.TestRegistrationHTTPIntegration.test_register_post_success` · L1621
- `tests.test_registration.TestRegistrationHTTPIntegration.test_register_post_admin_allowed` · L1636
- `tests.test_registration.TestRegistrationHTTPIntegration.test_login_page_shows_pending_status` · L1654
- `tests.test_registration.TestProfileCompletionGate.test_user_needs_profile_completion_true` · L1706
- `tests.test_registration.TestProfileCompletionGate.test_user_needs_profile_completion_false` · L1712
- `tests.test_registration.TestProfileCompletionGate.test_save_profile_completion_validates` · L1718
- `tests.test_registration.TestProfileCompletionGate.test_save_profile_completion_success` · L1726
- `tests.test_registration.TestProfileCompletionGate.test_complete_profile_page_renders` · L1739
- `tests.test_registration.TestProfileCompletionGate.test_interceptor_redirects_to_complete_profile` · L1760
- `tests.test_registration.TestProfileCompletionGate.test_complete_user_not_intercepted` · L1778
tests/test\_registration\_dual\_write.py · 4方法 · 身份权限与作用域

无模块首段说明；详下列方法

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_registration_dual_write.TestRegistrationDualWrite.test_concrete_groups_write_normalized_csv_and_relations` · L64
- `tests.test_registration_dual_write.TestRegistrationDualWrite.test_global_request_has_marker_and_zero_relations` · L85
- `tests.test_registration_dual_write.TestRegistrationDualWrite.test_missing_group_is_rejected_without_parent_or_relation` · L99
- `tests.test_registration_dual_write.TestRegistrationDualWrite.test_relation_insert_failure_rolls_back_parent` · L111
tests/test\_registration\_request\_groups.py · 14方法 · 身份权限与作用域

无模块首段说明；详下列方法

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_registration_request_groups.TestRequestedScopeNormalizer.test_concrete_groups_are_trimmed_sorted_and_deduplicated` · L38
- `tests.test_registration_request_groups.TestRequestedScopeNormalizer.test_global_requires_admin_and_cannot_mix_specific_groups` · L47
- `tests.test_registration_request_groups.TestRequestedScopeNormalizer.test_invalid_and_missing_groups_fail_closed` · L63
- `tests.test_registration_request_groups.TestRegistrationRequestGroupMigration.test_model_constraint_and_indexes` · L128
- `tests.test_registration_request_groups.TestRegistrationRequestGroupMigration.test_schema_compiles_for_mysql` · L152
- `tests.test_registration_request_groups.TestRegistrationRequestGroupMigration.test_first_backfill_and_repeat_are_idempotent` · L170
- `tests.test_registration_request_groups.TestRegistrationRequestGroupMigration.test_existing_base_flag_gets_one_final_sync_before_cutover` · L204
- `tests.test_registration_request_groups.TestRegistrationRequestGroupMigration.test_verify_only_repeat_emits_no_relation_dml` · L237
- `tests.test_registration_request_groups.TestRegistrationRequestGroupMigration.test_invalid_rows_receive_no_partial_backfill` · L264
- `tests.test_registration_request_groups.TestRegistrationRequestGroupMigration.test_cutover_refuses_missing_relation_without_repair` · L285
- `tests.test_registration_request_groups.TestRegistrationRequestGroupMigration.test_dual_written_request_after_cutover_verifies_without_repair` · L303
- `tests.test_registration_request_groups.TestRegistrationRequestGroupMigration.test_cutover_refuses_parent_only_request` · L328
- `tests.test_registration_request_groups.TestRegistrationRequestGroupMigration.test_cutover_refuses_extra_and_orphan_relations_without_repair` · L344
- `tests.test_registration_request_groups.TestRegistrationRequestGroupMigration.test_insert_failure_rolls_back_and_does_not_write_flag` · L377
tests/test\_registration\_scope\_benchmark.py · 4方法 · 身份权限与作用域

R2-2E2 隔离性能验收脚本的防护性自测。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_registration_scope_benchmark.TestRegistrationScopeBenchmark.test_rejects_non_dedicated_database_urls` · L32
- `tests.test_registration_scope_benchmark.TestRegistrationScopeBenchmark.test_mysql_plan_parser_does_not_confuse_parent_scan_with_relation_scan` · L38
- `tests.test_registration_scope_benchmark.TestRegistrationScopeBenchmark.test_small_sqlite_run_validates_truth_matrix_and_index_plan` · L55
- `tests.test_registration_scope_benchmark.TestRegistrationScopeBenchmark.test_stress_mode_reports_but_does_not_apply_absolute_slo` · L74
tests/test\_release\_asset.py · 11方法 · 文档发布部署与静态规则

无模块首段说明；详下列方法

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_release_asset.ReleaseAssetTest.test_build_is_deterministic_rewrites_links_and_validates` · L84
- `tests.test_release_asset.ReleaseAssetTest.test_runtime_files_preserve_git_bytes_and_pagination_renders` · L128
- `tests.test_release_asset.ReleaseAssetTest.test_runtime_html_is_preserved_before_utf8_decoding` · L171
- `tests.test_release_asset.ReleaseAssetTest.test_document_queries_survive_build_and_independent_validation` · L177
- `tests.test_release_asset.ReleaseAssetTest.test_independent_validator_still_rejects_missing_document` · L205
- `tests.test_release_asset.ReleaseWorkflowTest.test_release_notes_are_versioned_and_require_professional_sections` · L213
- `tests.test_release_asset.ReleaseWorkflowTest.test_release_notes_reject_missing_required_section` · L240
- `tests.test_release_asset.ReleaseWorkflowTest.test_release_notes_tag_mode_rejects_unreleased_fallback` · L247
- `tests.test_release_asset.ReleaseWorkflowTest.test_release_notes_reject_missing_deployment_boundary` · L264
- `tests.test_release_asset.ReleaseWorkflowTest.test_current_release_notes_satisfy_deployment_boundary` · L286
- `tests.test_release_asset.ReleaseWorkflowTest.test_workflow_creates_draft_before_publishing` · L292
tests/test\_release\_publish\_workflow.py · 16方法 · 文档发布部署与静态规则

Execute the actual privileged publish shell against a stateful fake GitHub CLI.

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_release_publish_workflow.ReleasePublishContractTest.test_repository_context_is_in_actual_publish_step` · L23
- `tests.test_release_publish_workflow.ReleasePublishContractTest.test_trust_boundary_and_tag_source` · L36
- `tests.test_release_publish_workflow.ReleasePublishContractTest.test_target_validation_precedes_checkout_and_rejects_shell_input` · L52
- `tests.test_release_publish_workflow.ReleasePublishExecutionTest.test_new_release_draft_then_publish` · L115
- `tests.test_release_publish_workflow.ReleasePublishExecutionTest.test_published_requires_dispatch_and_explicit_repair` · L121
- `tests.test_release_publish_workflow.ReleasePublishExecutionTest.test_repair_only_missing_and_repeat_is_noop` · L126
- `tests.test_release_publish_workflow.ReleasePublishExecutionTest.test_one_matching_asset_is_preserved` · L135
- `tests.test_release_publish_workflow.ReleasePublishExecutionTest.test_conflict_rejects_before_any_upload` · L141
- `tests.test_release_publish_workflow.ReleasePublishExecutionTest.test_fail_closed_preflight` · L146
- `tests.test_release_publish_workflow.ReleasePublishExecutionTest.test_missing_repository_context_fails_before_writes` · L156
- `tests.test_release_publish_workflow.ReleasePublishExecutionTest.test_immutable_rejects` · L159
- `tests.test_release_publish_workflow.ReleasePublishExecutionTest.test_wrong_report_rejects` · L164
- `tests.test_release_publish_workflow.ReleasePublishExecutionTest.test_annotated_tag_is_resolved_to_commit` · L171
- `tests.test_release_publish_workflow.ReleasePublishExecutionTest.test_remote_corruption_does_not_publish` · L175
- `tests.test_release_publish_workflow.ReleasePublishExecutionTest.test_tag_drift_at_write_boundary_rejects` · L180
- `tests.test_release_publish_workflow.ReleasePublishExecutionTest.test_existing_draft_refreshes_and_publishes` · L185
tests/test\_repositories\_phase\_b.py · 1方法 · 文档发布部署与静态规则

Phase B：views 列表路径不得直接调用 paginate\_select（须经 Repository）。

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_repositories_phase_b.TestViewsUseRepositories.test_views_do_not_call_paginate_select` · L20
tests/test\_request\_id\_acceptance.py · 15方法 · 验收工具与判定器

B8 reconciler calibration and actual final-response cache/legacy-sender controls.

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_request_id_acceptance.TestLogrotateEvidenceOracle.test_reviewed_archive_and_scoped_status` · L52
- `tests.test_request_id_acceptance.TestLogrotateEvidenceOracle.test_old_call_without_archive_never_closes_logrotate` · L64
- `tests.test_request_id_acceptance.TestLogrotateEvidenceOracle.test_archive_missing_and_summary_only_rejected` · L70
- `tests.test_request_id_acceptance.TestLogrotateEvidenceOracle.test_member_integrity_and_missing_proof` · L79
- `tests.test_request_id_acceptance.TestLogrotateEvidenceOracle.test_semantic_target_negatives` · L93
- `tests.test_request_id_acceptance.TestLogrotateEvidenceOracle.test_disabled_source_guard_admits_only_target_mutant` · L114
- `tests.test_request_id_acceptance.TestCoverageOracle.test_reviewed_positive_and_targeted_negatives` · L142
- `tests.test_request_id_acceptance.TestCoverageOracle.test_disabled_caller_guard_admits_its_mutant_but_not_unrelated_failure` · L160
- `tests.test_request_id_acceptance.TestCoverageOracle.test_source_change_cannot_be_accepted_as_reviewed` · L168
- `tests.test_request_id_acceptance.TestCoverageOracle.test_inventory_is_not_reported_as_runtime_coverage` · L175
- `tests.test_request_id_acceptance.TestCoverageOracle.test_review_digest_rejects_metadata_rewrite_and_disabled_guard_calibrates` · L181
- `tests.test_request_id_acceptance.TestCacheAndProtocolRollback.test_paired_cache_status_body_location_and_repeated_cookies` · L219
- `tests.test_request_id_acceptance.TestCacheAndProtocolRollback.test_old_sender_after_opt_in_sender_has_no_business_dependency_on_id` · L237
- `tests.test_request_id_acceptance.TestCacheAndProtocolRollback.test_stream_iterable_preserved_with_and_without_tracking` · L247
- `tests.test_request_id_acceptance.TestRuntimeEvidenceOracle.test_valid_matrix_and_specific_evidence_rejections` · L253
tests/test\_request\_id\_evidence\_guards.py · 18方法 · 请求追踪与日志轮转

Real guard causality and CLI semantics; no app, database or scheduler imports.

A09历史判定器有独立价值，明确档案阶段。

- `tests.test_request_id_evidence_guards.TestEvidenceGuards.test_valid_control_and_actual_three_negative_cases` · L26
- `tests.test_request_id_evidence_guards.TestEvidenceGuards.test_missing_caller_reason_and_subject` · L33
- `tests.test_request_id_evidence_guards.TestEvidenceGuards.test_missing_batch_reason_and_subject` · L40
- `tests.test_request_id_evidence_guards.TestEvidenceGuards.test_wrong_source_hash_reason_and_subject` · L47
- `tests.test_request_id_evidence_guards.TestEvidenceGuards.test_noop_cannot_be_rejected_negative` · L54
- `tests.test_request_id_evidence_guards.TestEvidenceGuards.test_wrong_reason_does_not_pass` · L60
- `tests.test_request_id_evidence_guards.TestEvidenceGuards.test_right_reason_wrong_target_does_not_pass` · L66
- `tests.test_request_id_evidence_guards.TestEvidenceGuards.test_unrelated_assertion_or_runtime_error_not_counted` · L71
- `tests.test_request_id_evidence_guards.TestEvidenceGuards.test_invalid_positive_control_stops_before_negatives` · L81
- `tests.test_request_id_evidence_guards.TestEvidenceGuards.test_disabling_real_caller_guard_is_detected` · L90
- `tests.test_request_id_evidence_guards.TestEvidenceGuards.test_disabling_real_hash_guard_is_detected` · L96
- `tests.test_request_id_evidence_guards.TestEvidenceGuards.test_duplicate_and_metadata_rejections` · L102
- `tests.test_request_id_evidence_guards.TestEvidenceCli.test_real_cli_positive_under_normal_and_optimized_python` · L145
- `tests.test_request_id_evidence_guards.TestEvidenceCli.test_real_cli_bad_input_rejected_in_both_modes` · L152
- `tests.test_request_id_evidence_guards.TestEvidenceCli.test_environment_mismatch_is_nonzero_not_run_in_both_modes` · L162
- `tests.test_request_id_evidence_guards.TestEvidenceCli.test_missing_or_broken_input_is_error` · L170
- `tests.test_request_id_evidence_guards.TestEvidenceCli.test_matching_strict_source_then_missing_config_is_not_run` · L176
- `tests.test_request_id_evidence_guards.TestEvidenceCli.test_patch_integrity_failure_is_not_negative_success` · L196
tests/test\_request\_trace\_auth.py · 9方法 · 请求追踪与日志轮转

B4b real-factory authentication chains; memory-only DB and no outbound I/O.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_request_trace_auth.TestAuthTrace.test_protected_get_failed_login_correction_success_and_file_events` · L67
- `tests.test_request_trace_auth.TestAuthTrace.test_logout_is_independent_and_login_result_starts_new_form` · L111
- `tests.test_request_trace_auth.TestAuthTrace.test_completion_marker_is_exact_and_never_grants_authentication` · L129
- `tests.test_request_trace_auth.TestAuthTrace.test_password_error_and_real_success_native_and_ajax` · L139
- `tests.test_request_trace_auth.TestAuthTrace.test_profile_success_reloads_same_chain_and_prepares_next_form` · L165
- `tests.test_request_trace_auth.TestAuthTrace.test_registration_real_error_and_pending_success` · L177
- `tests.test_request_trace_auth.TestAuthTrace.test_non_testing_profile_gate_and_success_and_independent_logout` · L195
- `tests.test_request_trace_auth.TestAuthTrace.test_csrf_session_versions_and_force_reset_remain_fail_closed` · L221
- `tests.test_request_trace_auth.TestAuthTrace.test_context_seed_cache_and_top_level_diagnostic_isolation` · L249
tests/test\_request\_trace\_b4a.py · 9方法 · 请求追踪与日志轮转

B4a real route/service tests with the existing memory-only fixture guard.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_request_trace_b4a.TestTraceB4a.test_six_entry_forms_have_consistent_action_and_seed` · L70
- `tests.test_request_trace_b4a.TestTraceB4a.test_native_group_failure_and_success_keep_id` · L87
- `tests.test_request_trace_b4a.TestTraceB4a.test_user_error_echoes_same_signed_baseline_and_trace` · L98
- `tests.test_request_trace_b4a.TestTraceB4a.test_user_noop_native_result_prepares_independent_future_form` · L111
- `tests.test_request_trace_b4a.TestTraceB4a.test_task_noop_and_updated_metadata_use_original_semantics` · L126
- `tests.test_request_trace_b4a.TestTraceB4a.test_retire_reason_failure_and_success` · L144
- `tests.test_request_trace_b4a.TestTraceB4a.test_contextprocessor_terminal_seed_is_stable_within_request` · L162
- `tests.test_request_trace_b4a.TestTraceB4a.test_shared_helpers_do_not_activate_other_batches` · L172
- `tests.test_request_trace_b4a.TestTraceB4a.test_viewer_and_scope_reverse_paths_still_reject` · L185
tests/test\_request\_trace\_forms.py · 6方法 · 请求追踪与日志轮转

B3 real routes and service writes, isolated memory DB and inert scheduler seam.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_request_trace_forms.TestRequestTraceForms.test_get_seed_adopts_http_root_without_second_generation` · L72
- `tests.test_request_trace_forms.TestRequestTraceForms.test_full_server_chain_logs_one_root_and_zero_downstream_generations` · L87
- `tests.test_request_trace_forms.TestRequestTraceForms.test_native_post_no_js_preserves_json_and_navigation_id` · L127
- `tests.test_request_trace_forms.TestRequestTraceForms.test_authentication_forms_now_have_independent_logout_context` · L140
- `tests.test_request_trace_forms.TestRequestTraceForms.test_existing_id_invalid_carrier_and_independent_loads` · L152
- `tests.test_request_trace_forms.TestRequestTraceForms.test_csrf_scope_and_viewer_denials_preserved` · L164
tests/test\_request\_trace\_management.py · 7方法 · 请求追踪与日志轮转

B6 real factory, signatures/permissions and memory-only service writes; no outbound.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_request_trace_management.TestManagementTrace.test_a_dynamic_native_actions_keep_post_redirect_and_actual_result_id` · L51
- `tests.test_request_trace_management.TestManagementTrace.test_a_standalone_disable_seed_validation_and_final_result` · L72
- `tests.test_request_trace_management.TestManagementTrace.test_a_permissions_scope_csrf_and_existing_group_form_contract` · L95
- `tests.test_request_trace_management.TestManagementTrace.test_b_single_and_batch_review_use_real_services_and_one_http_context` · L109
- `tests.test_request_trace_management.TestManagementTrace.test_c_tags_real_create_update_view_and_linked_delete_two_posts` · L179
- `tests.test_request_trace_management.TestManagementTrace.test_c_partial_query_routes_and_old_410_stay_independent_and_denied` · L224
- `tests.test_request_trace_management.TestManagementTrace.test_d_missing_optional_template_context_preserves_native_disable_page` · L253
tests/test\_request\_trace\_run\_now.py · 5方法 · 请求追踪与日志轮转

B5a real HTTP factory/auth/scope with a labeled, non-network execution boundary.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_request_trace_run_now.TestRunNowTrace.test_both_input_transports_keep_response_contract_and_result_scope` · L69
- `tests.test_request_trace_run_now.TestRunNowTrace.test_file_completion_events_match_post_and_actual_result_get` · L96
- `tests.test_request_trace_run_now.TestRunNowTrace.test_denials_csrf_and_business_failures_never_call_execution` · L116
- `tests.test_request_trace_run_now.TestRunNowTrace.test_legacy_client_and_busy_contract_remain_unchanged` · L143
- `tests.test_request_trace_run_now.TestRunNowTrace.test_log_details_deny_other_groups_even_with_valid_diagnostic_id` · L154
tests/test\_request\_trace\_status.py · 5方法 · 请求追踪与日志轮转

B5b real factory/DB/signatures; only scheduler application boundary is synthetic.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_request_trace_status.TestStatusTrace.test_status_save_failure_manual_apply_and_actual_detail_get_keep_id` · L71
- `tests.test_request_trace_status.TestStatusTrace.test_real_check_signature_is_accepted_only_for_same_actor_target_and_revision` · L89
- `tests.test_request_trace_status.TestStatusTrace.test_retire_real_service_writes_with_opt_in_url_and_reschedule_calls_only_scheduler_seam` · L114
- `tests.test_request_trace_status.TestStatusTrace.test_current_permissions_scope_and_csrf_reject_before_side_effects` · L130
- `tests.test_request_trace_status.TestStatusTrace.test_unchanged_target_and_legacy_without_header_keep_original_contract` · L150
tests/test\_request\_tracking.py · 16方法 · 请求追踪与日志轮转

B1 protocol/lifetime/fault contract. No development database or scheduler.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_request_tracking.TestResolution.test_adoption_does_not_generate` · L24
- `tests.test_request_tracking.TestResolution.test_invalid_priority_and_generation` · L34
- `tests.test_request_tracking.TestResolution.test_generates_distinct_v4_roots` · L53
- `tests.test_request_tracking.TestHttpScope.test_response_and_summary_keep_business_id_separate` · L113
- `tests.test_request_tracking.TestHttpScope.test_error_paths_keep_status_and_one_summary` · L127
- `tests.test_request_tracking.TestHttpScope.test_cache_exemption_and_unmatched_resource_prefix` · L140
- `tests.test_request_tracking.TestHttpScope.test_nested_shared_app_context_and_double_teardown` · L153
- `tests.test_request_tracking.TestHttpScope.test_preserved_client_teardown_and_thread_reuse` · L182
- `tests.test_request_tracking.TestHttpScope.test_nested_request_reusing_same_wsgi_environ` · L195
- `tests.test_request_tracking.TestHttpScope.test_greenlet_isolation` · L206
- `tests.test_request_tracking.TestHttpScope.test_summary_masks_execution_residue` · L218
- `tests.test_request_tracking.TestHttpScope.test_disabled_info_and_unsafe_input_not_logged` · L227
- `tests.test_request_tracking.TestHttpScope.test_failing_external_handler_preserves_response` · L239
- `tests.test_request_tracking.TestLoggingHandlers.test_real_setup_json_plain_and_faults` · L252
- `tests.test_request_tracking.TestLoggingHandlers.test_fallback_is_bounded_and_contains_no_exception` · L301
- `tests.test_request_tracking.TestLoggingHandlers.test_canonical_execution_field_can_coexist_with_http` · L308
tests/test\_request\_tracking\_execution.py · 14方法 · 请求追踪与日志轮转

B7 real scopes/decorated execution; memory DB, scheduler and outbound forbidden.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_request_tracking_execution.TestExecutionScope.test_scope_covers_configuration_and_preserves_planned_time` · L58
- `tests.test_request_tracking_execution.TestExecutionScope.test_manual_does_not_allocate_another_root_and_unvalidated_alias_is_rejected` · L80
- `tests.test_request_tracking_execution.TestExecutionScope.test_config_exception_and_body_exception_restore` · L101
- `tests.test_request_tracking_execution.TestExecutionScope.test_scope_error_logged_before_restore_and_logging_failure_does_not_mask_it` · L115
- `tests.test_request_tracking_execution.TestExecutionScope.test_suppression_and_release_failure_restore` · L135
- `tests.test_request_tracking_execution.TestExecutionScope.test_manual_http_adoption_positional_keyword_and_other_roots` · L166
- `tests.test_request_tracking_execution.TestExecutionScope.test_real_worker_reuse_and_concurrent_workers` · L189
- `tests.test_request_tracking_execution.TestExecutionScope.test_other_production_decorators_own_scopes` · L214
- `tests.test_request_tracking_execution.TestDecoratedExecution.test_get_post_real_wrapper_and_log_separation` · L281
- `tests.test_request_tracking_execution.TestDecoratedExecution.test_security_rejection_has_no_transport_and_http_parent_restored` · L323
- `tests.test_request_tracking_execution.TestDecoratedExecution.test_real_url_security_rejects_loopback_even_with_escape_options` · L333
- `tests.test_request_tracking_execution.TestDecoratedExecution.test_unique_collision_final_execution_id_and_early_log` · L341
- `tests.test_request_tracking_execution.TestDecoratedExecution.test_network_timeout_is_one_attempt_and_context_restores` · L362
- `tests.test_request_tracking_execution.TestDecoratedExecution.test_actual_decorated_missing_url_early_return_restores_parent` · L376
tests/test\_request\_tracking\_final\_response.py · 15方法 · 请求追踪与日志轮转

Final-header regression tests; isolated Flask, no DB/network/scheduler.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_request_tracking_final_response.TestFinalResponse.test_session_failure_once` · L71
- `tests.test_request_tracking_final_response.TestFinalResponse.test_session_failure_persistent` · L74
- `tests.test_request_tracking_final_response.TestFinalResponse.test_signal_modifies_status_and_headers` · L81
- `tests.test_request_tracking_final_response.TestFinalResponse.test_signal_failure_once` · L99
- `tests.test_request_tracking_final_response.TestFinalResponse.test_signal_failure_persistent` · L102
- `tests.test_request_tracking_final_response.TestFinalResponse.test_after_request_failure` · L105
- `tests.test_request_tracking_final_response.TestFinalResponse.test_duration_includes_session_save` · L111
- `tests.test_request_tracking_final_response.TestFinalResponse.test_cookies_and_multiple_cache_control_fields` · L122
- `tests.test_request_tracking_final_response.TestFinalResponse.test_head_options_empty_statuses_and_redirect` · L141
- `tests.test_request_tracking_final_response.TestFinalResponse.test_wsgi_handoff_rejection_is_not_completed` · L155
- `tests.test_request_tracking_final_response.TestFinalResponse.test_no_formed_response_does_not_log_success` · L165
- `tests.test_request_tracking_final_response.TestFinalResponse.test_summary_restores_outer_context_after_teardown` · L173
- `tests.test_request_tracking_final_response.TestFinalResponse.test_stream_is_not_consumed_and_closes_normally` · L188
- `tests.test_request_tracking_final_response.TestFinalResponse.test_stream_body_failure_does_not_rewrite_header_summary` · L217
- `tests.test_request_tracking_final_response.TestFinalResponse.test_wsgi_retry_headers_write_and_iterable_identity` · L236
tests/test\_request\_tracking\_integration.py · 4方法 · 请求追踪与日志轮转

Real factory/auth/CSRF/schema/spec checks with a memory-only connection guard.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_request_tracking_integration.TestRequestTrackingIntegration.test_factory_early_rejections_and_business_envelopes` · L75
- `tests.test_request_tracking_integration.TestRequestTrackingIntegration.test_existing_openapi_operations_and_resource_exemptions` · L103
- `tests.test_request_tracking_integration.TestRequestTrackingIntegration.test_factory_session_save_failure` · L179
- `tests.test_request_tracking_integration.TestRequestTrackingIntegration.test_factory_finished_signal_failure` · L182
tests/test\_request\_tracking\_urls.py · 14方法 · 请求追踪与日志轮转

B2 transport helpers; Flask contexts only, no database or scheduler.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_request_tracking_urls.TestTrackingUrls.test_multivalue_fragment_and_idempotence` · L26
- `tests.test_request_tracking_urls.TestTrackingUrls.test_origins_and_relative_resolution` · L36
- `tests.test_request_tracking_urls.TestTrackingUrls.test_ambiguous_external_and_invalid_targets_unchanged` · L46
- `tests.test_request_tracking_urls.TestTrackingUrls.test_signed_url_exact_and_explicit_method` · L58
- `tests.test_request_tracking_urls.TestTrackingUrls.test_mount_prefix` · L65
- `tests.test_request_tracking_urls.TestTrackingUrls.test_invalid_ids_never_generate_or_attach` · L70
- `tests.test_request_tracking_urls.TestTrackingUrls.test_diagnostic_failure_preserves_original_url` · L76
- `tests.test_request_tracking_urls.TestTrackingUrls.test_strip_top_level_only_and_preserve_unmodified_bytes` · L83
- `tests.test_request_tracking_urls.TestTrackingUrls.test_business_args_preserves_request_and_business_request_id` · L94
- `tests.test_request_tracking_urls.TestTrackingUrls.test_business_values_preserves_precedence_and_method` · L104
- `tests.test_request_tracking_urls.TestTrackingUrls.test_login_next_whole_value_and_no_recursive_rewrite` · L117
- `tests.test_request_tracking_urls.TestTrackingUrls.test_safe_next_ambiguous_cases` · L128
- `tests.test_request_tracking_urls.TestTrackingUrls.test_three_real_auth_decorators_encode_next` · L137
- `tests.test_request_tracking_urls.TestTrackingUrls.test_auth_redirect_preserves_literal_trailing_question_mark` · L152
tests/test\_request\_tracking\_urls\_integration.py · 4方法 · 请求追踪与日志轮转

B2 actual factory routes, memory-only database and forbidden scheduler/network.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_request_tracking_urls_integration.TestB2Integration.test_actual_login_success_and_three_error_branches` · L69
- `tests.test_request_tracking_urls_integration.TestB2Integration.test_actual_login_csrf_and_unsafe_next` · L101
- `tests.test_request_tracking_urls_integration.TestB2Integration.test_seven_q1_runtime_call_sites` · L112
- `tests.test_request_tracking_urls_integration.TestB2Integration.test_viewer_reverse_permission_preserved` · L151
tests/test\_requirements\_timezone\_contract.py · 1方法 · 文档发布部署与静态规则

无模块首段说明；详下列方法

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_requirements_timezone_contract.RequirementsTimezoneContractTest.test_pytz_pin_matches_and_satisfies_croniter_6_floor` · L19
tests/test\_run\_inspector\_presenter.py · 13方法 · 其他业务与配置

无模块首段说明；详下列方法

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_run_inspector_presenter.TestRunInspectorPresenter.test_url_display_redacts_every_query_value_and_userinfo` · L13
- `tests.test_run_inspector_presenter.TestRunInspectorPresenter.test_viewer_url_strips_query_entirely` · L23
- `tests.test_run_inspector_presenter.TestRunInspectorPresenter.test_invalid_url_fails_closed` · L30
- `tests.test_run_inspector_presenter.TestRunInspectorPresenter.test_no_role_receives_raw_event_detail_json` · L36
- `tests.test_run_inspector_presenter.TestRunInspectorPresenter.test_admin_timeline_summary_uses_whitelist_only` · L57
- `tests.test_run_inspector_presenter.TestRunInspectorPresenter.test_http_start_and_complete_summaries` · L70
- `tests.test_run_inspector_presenter.TestRunInspectorPresenter.test_http_error_summary_uses_failure_reason` · L85
- `tests.test_run_inspector_presenter.TestRunInspectorPresenter.test_redirect_blocked_failure_reason_has_stable_label` · L94
- `tests.test_run_inspector_presenter.TestRunInspectorPresenter.test_role_matrix_for_response_and_business_logs` · L106
- `tests.test_run_inspector_presenter.TestRunInspectorPresenter.test_no_http_response_has_explicit_label` · L155
- `tests.test_run_inspector_presenter.TestRunInspectorPresenter.test_transport_state_labels_distinguish_connect_and_read_timeout` · L169
- `tests.test_run_inspector_presenter.TestRunInspectorPresenter.test_sent_state_is_treated_as_request_started` · L189
- `tests.test_run_inspector_presenter.TestRunInspectorPresenter.test_incomplete_flags_for_pending` · L201
tests/test\_run\_test\_gates.py · 20方法 · 验收工具与判定器

Gate decision calibration, not browser E2E or reviewed-baseline acceptance.

保留空矩阵/缺场景/失败语义；A12补关键skip策略。

- `tests.test_run_test_gates.TestRequiredGateResults.test_only_complete_unique_pass_is_accepted` · L24
- `tests.test_run_test_gates.TestRequiredGateResults.test_current_catalog_discovers_every_js_file_and_all_http_methods_without_import` · L35
- `tests.test_run_test_gates.TestRequiredGateResults.test_missing_tool_is_not_pass` · L41
- `tests.test_run_test_gates.TestRequiredGateResults.test_empty_js_set_is_error` · L46
- `tests.test_run_test_gates.TestRequiredGateResults.test_real_production_js_mutation_makes_command_fail` · L52
- `tests.test_run_test_gates.TestRequiredGateResults.test_source_change_blocks_otherwise_passing_gates` · L68
- `tests.test_run_test_gates.TestRequiredGateResults.test_missing_child_scene_blocks_zero_exit` · L77
- `tests.test_run_test_gates.TestRequiredGateResults.test_missing_baseline_remains_not_run_and_nonzero` · L89
- `tests.test_run_test_gates.TestRequiredGateResults.test_candidate_evidence_does_not_turn_clean_source_dirty` · L95
- `tests.test_run_test_gates.TestRequiredGateResults.test_existing_visual_evidence_cannot_be_overwritten` · L116
- `tests.test_run_test_gates.TestRequiredGateResults.test_raw_test_outputs_cannot_pollute_documentation_tree` · L127
- `tests.test_run_test_gates.TestApprovedBaseline.test_dirty_source_or_changed_snapshot_cannot_be_approved` · L156
- `tests.test_run_test_gates.TestApprovedBaseline.test_mutable_or_missing_ref_cannot_select_baseline` · L167
- `tests.test_run_test_gates.TestApprovedBaseline.test_reviewed_positive_control` · L173
- `tests.test_run_test_gates.TestApprovedBaseline.test_missing_review_or_candidate_never_approved` · L176
- `tests.test_run_test_gates.TestApprovedBaseline.test_missing_or_changed_image_is_failure` · L185
- `tests.test_run_test_gates.TestApprovedBaseline.test_environment_browser_and_partial_matrix_fail_independently` · L194
- `tests.test_run_test_gates.TestApprovedBaseline.test_403_or_duplicate_baseline_is_not_valid` · L207
- `tests.test_run_test_gates.TestVisualGateComparison.test_positive_then_pixel_regression_fails_without_mutating_baseline` · L224
- `tests.test_run_test_gates.TestCsrfDenialCalibration.test_wrong_denial_and_403_cannot_satisfy_csrf` · L246
tests/test\_safe\_redirect.py · 11方法 · 身份权限与作用域

Tests for app.rbac.safe\_redirect — open redirect prevention (P0-2).

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_safe_redirect.TestSafeNextUrl.test_relative_path` · L31
- `tests.test_safe_redirect.TestSafeNextUrl.test_relative_path_with_query` · L34
- `tests.test_safe_redirect.TestSafeNextUrl.test_relative_subpath` · L37
- `tests.test_safe_redirect.TestSafeNextUrl.test_reject_absolute_http` · L42
- `tests.test_safe_redirect.TestSafeNextUrl.test_reject_absolute_https` · L45
- `tests.test_safe_redirect.TestSafeNextUrl.test_reject_protocol_relative` · L48
- `tests.test_safe_redirect.TestSafeNextUrl.test_reject_javascript_scheme` · L51
- `tests.test_safe_redirect.TestSafeNextUrl.test_reject_data_scheme` · L54
- `tests.test_safe_redirect.TestSafeNextUrl.test_empty_string_returns_default` · L59
- `tests.test_safe_redirect.TestSafeNextUrl.test_none_returns_default` · L62
- `tests.test_safe_redirect.TestSafeNextUrl.test_custom_default` · L65
tests/test\_scheduler\_db.py · 3方法 · 执行调度与安全

Tier 3 前置：scheduler\_db / 去 records。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_scheduler_db.TestSchedulerDb.test_fetch_empty_url` · L16
- `tests.test_scheduler_db.TestSchedulerDb.test_fetch_job_ids_from_sqlite` · L22
- `tests.test_scheduler_db.TestSchedulerDb.test_no_records_import_in_scheduler_paths` · L50
tests/test\_secret\_key.py · 5方法 · 其他业务与配置

OPT-P0-10: production SECRET\_KEY fail-fast.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_secret_key.TestIsWeakSecretKey.test_default_and_empty` · L20
- `tests.test_secret_key.TestIsWeakSecretKey.test_short_rejected` · L26
- `tests.test_secret_key.TestIsWeakSecretKey.test_strong_accepted` · L29
- `tests.test_secret_key.TestProductionInitApp.test_rejects_default_secret` · L35
- `tests.test_secret_key.TestProductionInitApp.test_accepts_strong_secret` · L45
tests/test\_single\_task\_lock.py · 5方法 · 执行调度与安全

OPT-P0-09: Redis task lock acquire/release (atomic SET NX EX + token Lua).

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_single_task_lock.TestAcquireReleaseLock.test_second_acquire_fails` · L40
- `tests.test_single_task_lock.TestAcquireReleaseLock.test_wrong_token_does_not_release` · L47
- `tests.test_single_task_lock.TestAcquireReleaseLock.test_after_release_another_can_acquire` · L55
- `tests.test_single_task_lock.TestSingleTaskDecorator.test_is_single_skips_redis` · L65
- `tests.test_single_task_lock.TestSingleTaskDecorator.test_cluster_skips_when_lock_held` · L79
tests/test\_status\_postcommit\_snapshot.py · 11方法 · 其他业务与配置

Status retry snapshots must not read expired ORM state after commit.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_status_postcommit_snapshot.TestStatusPostcommitSnapshot.test_legacy_digest_with_unicode_and_empty_values` · L24
- `tests.test_status_postcommit_snapshot.TestStatusPostcommitSnapshot.test_expired_object_is_not_read_after_commit` · L31
- `tests.test_status_postcommit_snapshot.TestStatusPostcommitSnapshot.test_digest_failure_rolls_back_before_commit` · L60
- `tests.test_status_postcommit_snapshot.TestStatusPostcommitSnapshot.test_real_jobstore_start_and_pause_without_expired_reads` · L71
- `tests.test_status_postcommit_snapshot.TestStatusPostcommitSnapshot.test_commit_failure_never_returns_retry_context` · L101
- `tests.test_status_postcommit_snapshot.TestStatusPostcommitSnapshot.test_retry_digest_failure_is_safe_and_does_not_write` · L111
- `tests.test_status_postcommit_snapshot.TestStatusPostcommitSnapshot.test_commit_acknowledgement_lost_does_not_issue_retry` · L123
- `tests.test_status_postcommit_snapshot.TestStatusPostcommitSnapshot.test_stale_error_during_commit_is_unknown` · L141
- `tests.test_status_postcommit_snapshot.TestStatusPostcommitSnapshot.test_version_read_failure_keeps_committed_target_and_context` · L151
- `tests.test_status_postcommit_snapshot.TestStatusPostcommitSnapshot.test_web_response_has_retry_token_without_postcommit_orm_read` · L160
- `tests.test_status_postcommit_snapshot.TestStatusPostcommitSnapshot.test_api_response_has_retry_header_without_postcommit_orm_read` · L203
tests/test\_tag\_scope.py · 9方法 · 身份权限与作用域

Tests for tag CRUD scope enforcement (S3 security fix).

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_tag_scope.TestTagScope.test_create_own_group_allowed` · L102
- `tests.test_tag_scope.TestTagScope.test_create_other_group_blocked` · L114
- `tests.test_tag_scope.TestTagScope.test_create_global_blocked` · L125
- `tests.test_tag_scope.TestTagScope.test_update_own_group_tag_allowed` · L136
- `tests.test_tag_scope.TestTagScope.test_update_other_group_tag_blocked` · L147
- `tests.test_tag_scope.TestTagScope.test_update_global_tag_blocked` · L158
- `tests.test_tag_scope.TestTagScope.test_delete_own_group_tag_allowed` · L171
- `tests.test_tag_scope.TestTagScope.test_delete_other_group_tag_blocked` · L182
- `tests.test_tag_scope.TestTagScope.test_tasks_other_group_tag_blocked` · L195
tests/test\_task\_groups.py · 12方法 · 其他业务与配置

OPT-P1-11：task\_groups / tags / task\_tags 数据模型与迁移测试。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_task_groups.TestTaskGroupModel.test_create_task_group` · L48
- `tests.test_task_groups.TestTaskGroupModel.test_unique_constraint` · L57
- `tests.test_task_groups.TestTaskGroupModel.test_multi_group_per_task` · L69
- `tests.test_task_groups.TestTagModel.test_create_tag` · L96
- `tests.test_task_groups.TestTagModel.test_unique_name_same_group` · L104
- `tests.test_task_groups.TestTagModel.test_same_name_different_group_allowed` · L116
- `tests.test_task_groups.TestTaskTagModel.test_create_task_tag` · L141
- `tests.test_task_groups.TestTaskTagModel.test_unique_constraint` · L149
- `tests.test_task_groups.TestTaskTagModel.test_multi_tags_per_task` · L161
- `tests.test_task_groups.TestMigrateGroupIdToTaskGroups.test_migration_with_legacy_group_id` · L190
- `tests.test_task_groups.TestMigrateGroupIdToTaskGroups.test_model_has_no_group_id` · L229
- `tests.test_task_groups.TestMigrateGroupIdToTaskGroups.test_new_tasks_use_task_groups` · L234
tests/test\_test\_governance\_validators.py · 12方法 · 验收工具与判定器

Calibrate the actual smoke and visual validators with specific bad inputs.

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_test_governance_validators.TestSmokeResultContract.test_required_marker_rejects_empty_or_wrong_body` · L20
- `tests.test_test_governance_validators.TestSmokeResultContract.test_valid_content_and_status_are_both_required` · L27
- `tests.test_test_governance_validators.TestVisualCaptureContract.test_partial_capture_fails_without_overwriting_reviewed_baseline` · L100
- `tests.test_test_governance_validators.TestVisualCaptureContract.test_wrong_response_url_or_page_marker_is_not_a_screenshot_success` · L105
- `tests.test_test_governance_validators.TestVisualCaptureContract.test_complete_valid_capture_publishes_all_images` · L113
- `tests.test_test_governance_validators.TestVisualCaptureContract.test_empty_matrix_is_not_a_success` · L119
- `tests.test_test_governance_validators.TestVisualComparisonContract.test_invalid_threshold_and_empty_matrix_fail_before_browser_launch` · L126
- `tests.test_test_governance_validators.TestVisualComparisonContract.test_missing_baseline_does_not_refresh_it_even_when_update_requested` · L133
- `tests.test_test_governance_validators.TestHttpAssertions.test_positive_cases_reject_403_and_business_errors` · L155
- `tests.test_test_governance_validators.TestHttpAssertions.test_valid_success_is_accepted_and_wrong_denial_reason_is_rejected` · L170
- `tests.test_test_governance_validators.TestVisualImageContract.test_added_bottom_area_must_not_be_cropped_away` · L180
- `tests.test_test_governance_validators.TestVisualImageContract.test_equal_and_different_pixels_remain_observable` · L191
tests/test\_test\_preflight.py · 9方法 · 验收工具与判定器

Cause-specific preflight checks: metadata only, no application fixture or network.

保留判定器；A13补输入集合校准。

- `tests.test_test_preflight.TestTestPreflight.test_positive_metadata_does_not_import_application_or_claim_tests_ran` · L35
- `tests.test_test_preflight.TestTestPreflight.test_missing_dependency_is_nonzero_not_run_with_matching_reason` · L44
- `tests.test_test_preflight.TestTestPreflight.test_missing_git_object_never_becomes_pass` · L51
- `tests.test_test_preflight.TestTestPreflight.test_unrelated_exception_is_error_and_does_not_disclose_secret` · L57
- `tests.test_test_preflight.TestTestPreflight.test_nonempty_evidence_directory_is_never_overwritten` · L63
- `tests.test_test_preflight.TestTestPreflight.test_changed_source_changes_fingerprint_without_loading_it` · L72
- `tests.test_test_preflight.TestTestPreflight.test_shell_bytes_and_execution_modes_are_recorded` · L79
- `tests.test_test_preflight.TestTestPreflight.test_css_and_svg_inputs_are_fingerprinted` · L93
- `tests.test_test_preflight.TestTestPreflight.test_git_reads_preserve_index_and_cannot_open_transport_even_if_config_allows_it` · L106
tests/test\_testing\_documentation.py · 2方法 · 验收工具与判定器

Current testing instructions must reference existing scripts and AST test symbols.

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_testing_documentation.TestCurrentTestingDocumentation.test_current_code_blocks_have_reachable_commands` · L41
- `tests.test_testing_documentation.TestCurrentTestingDocumentation.test_checker_distinguishes_exact_missing_symbols_and_accepts_valid_control` · L51
tests/test\_timestamp\_utils.py · 46方法 · 其他业务与配置

tests/test\_timestamp\_utils.py — datas/utils/times.py 百毫秒 BIGINT 工具函数测试。

A06表驱动合并，输入类型/迁移边界保留。

- `tests.test_timestamp_utils.TestUtcNowHms.test_returns_int` · L39
- `tests.test_timestamp_utils.TestUtcNowHms.test_precision_is_hectomillisecond` · L43
- `tests.test_timestamp_utils.TestUtcNowHms.test_monotonically_increasing` · L48
- `tests.test_timestamp_utils.TestUtcNowHms.test_value_range` · L54
- `tests.test_timestamp_utils.TestStrToHms.test_valid_datetime_string` · L61
- `tests.test_timestamp_utils.TestStrToHms.test_roundtrip_str_to_hms_to_str` · L66
- `tests.test_timestamp_utils.TestStrToHms.test_empty_string_returns_none` · L72
- `tests.test_timestamp_utils.TestStrToHms.test_none_returns_none` · L75
- `tests.test_timestamp_utils.TestStrToHms.test_whitespace_returns_none` · L78
- `tests.test_timestamp_utils.TestStrToHms.test_invalid_format_returns_none` · L81
- `tests.test_timestamp_utils.TestStrToHms.test_truncates_to_19_chars` · L84
- `tests.test_timestamp_utils.TestStrToHms.test_epoch_zero` · L89
- `tests.test_timestamp_utils.TestHmsToDisplay.test_basic_display` · L95
- `tests.test_timestamp_utils.TestHmsToDisplay.test_custom_format` · L100
- `tests.test_timestamp_utils.TestHmsToDisplay.test_zero_returns_empty` · L105
- `tests.test_timestamp_utils.TestHmsToDisplay.test_string_zero_returns_empty` · L108
- `tests.test_timestamp_utils.TestHmsToDisplay.test_none_returns_empty` · L111
- `tests.test_timestamp_utils.TestHmsToDisplay.test_negative_returns_empty` · L114
- `tests.test_timestamp_utils.TestHmsToDisplay.test_string_negative_returns_empty` · L117
- `tests.test_timestamp_utils.TestHmsToDisplay.test_explicit_utc_timezone` · L120
- `tests.test_timestamp_utils.TestHmsToDatetime.test_returns_utc_aware` · L127
- `tests.test_timestamp_utils.TestHmsToDatetime.test_none_returns_none` · L133
- `tests.test_timestamp_utils.TestHmsToDatetime.test_zero_returns_none` · L136
- `tests.test_timestamp_utils.TestDatetimeToHms.test_aware_datetime` · L141
- `tests.test_timestamp_utils.TestDatetimeToHms.test_naive_datetime_treated_as_utc` · L152
- `tests.test_timestamp_utils.TestDatetimeToHms.test_none_returns_none` · L158
- `tests.test_timestamp_utils.TestDateBoundaries.test_cross_day` · L165
- `tests.test_timestamp_utils.TestDateBoundaries.test_cross_month` · L172
- `tests.test_timestamp_utils.TestDateBoundaries.test_cross_year` · L177
- `tests.test_timestamp_utils.TestDateBoundaries.test_leap_year_feb29` · L182
- `tests.test_timestamp_utils.TestDateBoundaries.test_non_leap_year_feb29_returns_none` · L188
- `tests.test_timestamp_utils.TestTodayRange.test_local_today_before_tomorrow` · L194
- `tests.test_timestamp_utils.TestTodayRange.test_utc_today_before_tomorrow` · L201
- `tests.test_timestamp_utils.TestTodayRange.test_now_within_today_range` · L208
- `tests.test_timestamp_utils.TestDateStrToHmsRange.test_valid_date` · L217
- `tests.test_timestamp_utils.TestDateStrToHmsRange.test_roundtrip_start` · L225
- `tests.test_timestamp_utils.TestDateStrToHmsRange.test_none_returns_none_pair` · L230
- `tests.test_timestamp_utils.TestDateStrToHmsRange.test_empty_returns_none_pair` · L235
- `tests.test_timestamp_utils.TestDateStrToHmsRange.test_invalid_returns_none_pair` · L240
- `tests.test_timestamp_utils.TestHmsToDateStr.test_basic` · L247
- `tests.test_timestamp_utils.TestHmsToDateStr.test_none` · L251
- `tests.test_timestamp_utils.TestDeprecatedCompat.test_get_now_time_format` · L258
- `tests.test_timestamp_utils.TestDeprecatedCompat.test_get_today_format` · L263
- `tests.test_timestamp_utils.TestMigrationCleanupPreservesNumericText.test_numeric_text_not_zeroed_by_cleanup_condition` · L277
- `tests.test_timestamp_utils.TestMigrationCleanupPreservesNumericText.test_needs_migration_ignores_numeric_text` · L310
- `tests.test_timestamp_utils.TestMigrationCleanupPreservesNumericText.test_needs_migration_detects_date_text` · L328
tests/test\_ui\_mode.py · 11方法 · 日志展示与页面行为

Tests for the production ui\_mode context processor return contract.

A03旧字段随消费者决策退出；主题/侧栏保留。

- `tests.test_ui_mode.TestUiModeContextProcessor.test_default_values_no_cookies` · L65
- `tests.test_ui_mode.TestUiModeContextProcessor.test_classic_mode_cookie` · L71
- `tests.test_ui_mode.TestUiModeContextProcessor.test_console_mode_cookie` · L77
- `tests.test_ui_mode.TestUiModeContextProcessor.test_dark_theme_cookie` · L83
- `tests.test_ui_mode.TestUiModeContextProcessor.test_console_dark_combo` · L89
- `tests.test_ui_mode.TestUiModeContextProcessor.test_invalid_ui_mode_falls_back` · L96
- `tests.test_ui_mode.TestUiModeContextProcessor.test_invalid_theme_falls_back` · L102
- `tests.test_ui_mode.TestUiModeContextProcessor.test_empty_string_cookie_falls_back` · L108
- `tests.test_ui_mode.TestUiModeContextProcessor.test_sidebar_collapsed_default` · L115
- `tests.test_ui_mode.TestUiModeContextProcessor.test_sidebar_collapsed_true` · L120
- `tests.test_ui_mode.TestUiModeContextProcessor.test_sidebar_collapsed_zero` · L126
tests/test\_ui\_test\_contract.py · 8方法 · 验收工具与判定器

Prevent obsolete UI selectors in tests without banning protocol version strings.

保留旧模式残留负控；不与旧ui\_mode业务契约混删。

- `tests.test_ui_test_contract.TestUiResidueGuard.test_current_test_and_verification_sources_have_no_obsolete_writes` · L107
- `tests.test_ui_test_contract.TestUiResidueGuard.test_each_obsolete_input_has_a_cause_specific_negative_control` · L116
- `tests.test_ui_test_contract.TestUiResidueGuard.test_protocol_versions_theme_sidebar_and_unrelated_fields_are_allowed` · L135
- `tests.test_ui_test_contract.TestUiResidueGuard.test_mode_cookie_exception_is_bound_to_module_class_and_existing_method` · L148
- `tests.test_ui_test_contract.TestUiResidueGuard.test_syntax_error_is_not_misreported_as_no_residue` · L162
- `tests.test_ui_test_contract.TestSingleUiSmokeContract.test_removed_cli_options_fail_before_app_or_live_service_initialization` · L168
- `tests.test_ui_test_contract.TestSingleUiSmokeContract.test_help_describes_current_interface_without_version_option` · L184
- `tests.test_ui_test_contract.TestSingleUiSmokeContract.test_real_smoke_observes_every_declared_scenario_once` · L195
tests/test\_user\_edit\_browser\_harness\_guard.py · 11方法 · 验收工具与判定器

Negative guards for the isolated browser verifier (all DBs in memory).

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_user_edit_browser_harness_guard.TestIsolation.test_non_memory_database_rejected_before_engine_initialization` · L17
- `tests.test_user_edit_browser_harness_guard.TestIsolation.test_only_exact_memory_uri_allowed` · L24
- `tests.test_user_edit_browser_harness_guard.TestIsolation.test_missing_duplicate_and_unpassed_results_fail` · L27
- `tests.test_user_edit_browser_harness_guard.TestIsolation.test_complete_result_set_passes` · L36
- `tests.test_user_edit_browser_harness_guard.TestIsolation.test_stale_success_report_cannot_survive_another_run` · L39
- `tests.test_user_edit_browser_harness_guard.TestIsolation.test_skipped_required_case_cannot_pass` · L47
- `tests.test_user_edit_browser_harness_guard.TestIsolation.test_factory_real_login_and_csrf_without_network` · L51
- `tests.test_user_edit_browser_harness_guard.TestInjection.test_unhit_fault_fails` · L85
- `tests.test_user_edit_browser_harness_guard.TestInjection.test_duplicate_fault_hits_fail_and_original_method_restored` · L92
- `tests.test_user_edit_browser_harness_guard.TestInjection.test_exception_restores_patch` · L104
- `tests.test_user_edit_browser_harness_guard.TestInjection.test_commit_after_performs_real_commit_then_raises` · L112
tests/test\_user\_edit\_change\_set.py · 39方法 · 用户编辑

RBAC 用户编辑 U1：签名快照、规范化与写前意图契约。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_snapshot_roundtrip_exact_schema_and_tamper_rejection` · L116
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_normalization_and_intent_are_pure_and_order_insensitive` · L150
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_clear_email_confirmation_contract` · L185
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_route_no_change_does_not_enter_write_service` · L201
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_route_rejects_missing_snapshot_before_write` · L217
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_route_requires_confirmation_before_clear_email` · L229
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_native_clear_email_fallback_preserves_form_and_unique_names` · L245
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_u3_template_has_noop_preflight_and_input_modal_contract` · L274
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_native_outcome_prg_renders_stable_notice` · L290
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_u3_audit_detail_parser_handles_v1_and_safe_fallbacks` · L306
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_u3_audit_page_escapes_reason_and_renders_changes` · L342
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_route_conflict_preserves_database_current_value` · L379
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_route_ignores_status_field_and_passes_u2_transaction_contract` · L405
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_disabled_target_get_and_post_go_to_read_only_detail` · L424
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_valid_clear_email_enters_current_write_boundary_explicitly` · L444
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_u2_profile_update_and_audit_share_one_commit` · L465
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_u2_clear_email_persists_null_and_trimmed_reason_in_audit` · L501
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_u2_write_boundary_rejects_clear_email_without_reason` · L528
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_u2_authorization_change_bumps_once_and_invalidates_after_commit` · L551
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_u2_three_way_conflict_never_overwrites_concurrent_value` · L573
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_u2_already_applied_has_no_success_audit_or_auth_side_effect` · L600
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_u2_write_boundary_rejects_database_current_actor_downgrade` · L623
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_u2_audit_flush_failure_rolls_back_business_change` · L645
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_u2_commit_exception_is_unknown_and_invalidates_attempted_auth_change` · L669
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_native_confirmation_preserves_t0_and_rejects_concurrent_email` · L699
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_native_confirmation_allows_success_without_concurrent_change` · L732
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_recoverable_input_errors_preserve_original_and_requested` · L748
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_failed_write_echoes_original_token_and_requested_values` · L766
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_invalid_snapshot_has_no_actionable_form_or_replacement_token` · L779
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_invalid_scope_does_not_offer_silently_reduced_edit_form` · L804
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_email_already_cleared_is_noop_after_confirmation` · L813
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_originally_empty_email_does_not_clear_concurrently_added_email` · L826
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_authorization_unit_conflict_rejects_unchanged_requested_group` · L845
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_actor_downgrade_after_native_confirmation_still_denies` · L865
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_audit_v1_rejects_version_and_top_level_shape_errors` · L884
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_audit_v1_rejects_any_bad_field_without_partial_output` · L910
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_audit_v1_reason_must_match_email_clear_event` · L941
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_real_writer_audits_are_readable_without_business_revalidation` · L961
- `tests.test_user_edit_change_set.TestUserEditChangeSet.test_bad_audit_is_atomic_in_full_and_partial_pages_and_db_unchanged` · L997
tests/test\_user\_edit\_lock\_release\_guard.py · 16方法 · 文档发布部署与静态规则

Lock-release observations must precede framework cleanup; SQLite is not a lock oracle.

保留现有风险契约；本轮未证明整文件可退役。政策/工具自测可按A10/A12调整阶段。

- `tests.test_user_edit_lock_release_guard.TestLockReleaseLifecycle.test_route_enters_top_level_service_without_pending_business_writes` · L19
- `tests.test_user_edit_lock_release_guard.TestLockReleaseLifecycle.test_conflict_is_clean_before_teardown` · L81
- `tests.test_user_edit_lock_release_guard.TestLockReleaseLifecycle.test_already_applied_is_clean_before_teardown` · L84
- `tests.test_user_edit_lock_release_guard.TestLockReleaseLifecycle.test_locked_failure_is_clean_before_teardown` · L87
- `tests.test_user_edit_lock_release_guard.TestLockReleaseLifecycle.test_missing_conflict_rollback_is_visible_before_teardown` · L90
- `tests.test_user_edit_lock_release_guard.TestLockReleaseLifecycle.test_missing_already_applied_rollback_is_visible_before_teardown` · L93
- `tests.test_user_edit_lock_release_guard.TestLockReleaseLifecycle.test_missing_failed_rollback_is_visible_before_teardown` · L96
- `tests.test_user_edit_lock_release_guard.TestLockReleaseLifecycle.test_observation_rejects_ended_request` · L99
- `tests.test_user_edit_lock_release_guard.TestLockReleaseLifecycle.test_observation_rejects_replaced_session` · L106
- `tests.test_user_edit_lock_release_guard.TestLockReleaseLifecycle.test_observation_rejects_another_request` · L114
- `tests.test_user_edit_lock_release_guard.TestLockProbeFailureSemantics.test_probe_matches_actual_row_and_always_rolls_back` · L127
- `tests.test_user_edit_lock_release_guard.TestLockProbeFailureSemantics.test_missing_or_wrong_row_never_counts_as_release` · L133
- `tests.test_user_edit_lock_release_guard.TestLockProbeFailureSemantics.test_only_1205_is_a_blocked_probe_not_network_or_deadlock` · L140
- `tests.test_user_edit_lock_release_guard.TestLockProbeFailureSemantics.test_probe_resource_identifiers_cannot_be_injected` · L152
- `tests.test_user_edit_lock_release_guard.TestLockProbeFailureSemantics.test_original_session_timeout_is_restored` · L159
- `tests.test_user_edit_lock_release_guard.TestLockProbeFailureSemantics.test_failed_cleanup_discards_connection` · L164
tests/test\_user\_edit\_mysql\_guard.py · 9方法 · 用户编辑

P1-B: reject unsafe resources before any DDL or fixture writes.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_user_edit_mysql_guard.TestUserEditMysqlGuard.test_invalid_urls_never_initialize_app_or_connect` · L21
- `tests.test_user_edit_mysql_guard.TestUserEditMysqlGuard.test_accepts_only_exact_dedicated_mysql_url` · L37
- `tests.test_user_edit_mysql_guard.TestUserEditMysqlGuard.test_nonempty_table_or_view_never_reaches_ddl` · L42
- `tests.test_user_edit_mysql_guard.TestUserEditMysqlGuard.test_default_schema_mismatch_never_inspects_or_writes` · L55
- `tests.test_user_edit_mysql_guard.TestUserEditMysqlGuard.test_inspection_error_does_not_fall_back_to_empty` · L66
- `tests.test_user_edit_mysql_guard.TestUserEditMysqlGuard.test_only_four_tables_and_non_idempotent_create` · L76
- `tests.test_user_edit_mysql_guard.TestUserEditMysqlGuard.test_preparation_failure_prevents_any_fixture_dml` · L91
- `tests.test_user_edit_mysql_guard.TestUserEditMysqlGuard.test_cli_failure_is_nonzero_and_redacts_connection_exception` · L100
- `tests.test_user_edit_mysql_guard.TestUserEditMysqlGuard.test_no_destructive_sql_or_global_create_calls_in_script` · L112
tests/test\_user\_edit\_scope\_projection.py · 10方法 · 用户编辑

R5: partial form values must never replace full user authorization.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_user_edit_scope_projection.TestUserEditScopeProjection.test_profile_only_no_relationship_dml_or_auth_side_effects` · L59
- `tests.test_user_edit_scope_projection.TestUserEditScopeProjection.test_actual_group_change_retains_outside_and_replay_is_idempotent` · L88
- `tests.test_user_edit_scope_projection.TestUserEditScopeProjection.test_profile_only_preserves_concurrent_outside_groups_and_role` · L103
- `tests.test_user_edit_scope_projection.TestUserEditScopeProjection.test_actual_auth_change_conflicts_with_concurrent_outside_change` · L115
- `tests.test_user_edit_scope_projection.TestUserEditScopeProjection.test_locked_boundary_rejects_actor_scope_change_and_illegal_grant` · L125
- `tests.test_user_edit_scope_projection.TestUserEditScopeProjection.test_route_noop_and_profile_only_with_hidden_group` · L136
- `tests.test_user_edit_scope_projection.TestUserEditScopeProjection.test_route_scope_change_rejects_even_noop` · L152
- `tests.test_user_edit_scope_projection.TestUserEditScopeProjection.test_native_confirmation_echoes_t0_and_same_editable_projection` · L164
- `tests.test_user_edit_scope_projection.TestUserEditScopeProjection.test_profile_field_conflict_rejects_without_group_or_audit_writes` · L183
- `tests.test_user_edit_scope_projection.TestUserEditScopeProjection.test_snapshot_rejects_old_missing_malformed_editor_boundary` · L194
tests/test\_user\_edit\_sqlite\_boundary.py · 14方法 · 用户编辑

Memory-only guards for SQLite request-owned write admission and failure phases.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_user_edit_sqlite_boundary.TestSQLiteBoundary.test_acquisition_uses_session_connection_and_restores_timeout` · L32
- `tests.test_user_edit_sqlite_boundary.TestSQLiteBoundary.test_service_protects_before_first_authorization_read` · L46
- `tests.test_user_edit_sqlite_boundary.TestSQLiteBoundary.test_pending_orm_work_refused_without_rollback_or_flush` · L65
- `tests.test_user_edit_sqlite_boundary.TestSQLiteBoundary.test_real_transaction_before_admission_is_rejected` · L78
- `tests.test_user_edit_sqlite_boundary.TestSQLiteBoundary.test_begin_failure_restores_timeout_and_is_failed_not_unknown` · L86
- `tests.test_user_edit_sqlite_boundary.TestSQLiteBoundary.test_entry_rollback_failure_is_contained_and_invalidates` · L97
- `tests.test_user_edit_sqlite_boundary.TestSQLiteBoundary.test_restore_failure_discards_connection` · L107
- `tests.test_user_edit_sqlite_boundary.TestSQLiteBoundary.test_begin_sql_error_restores_original_timeout` · L122
- `tests.test_user_edit_sqlite_boundary.TestSQLiteBoundary.test_no_commit_owned_by_helper` · L138
- `tests.test_user_edit_sqlite_boundary.TestSQLiteBoundary.test_cleanup_failure_is_not_raised_over_original_failure` · L146
- `tests.test_user_edit_sqlite_boundary.TestSQLiteBoundary.test_cleanup_and_invalidation_failures_are_contained` · L152
- `tests.test_user_edit_sqlite_boundary.TestSQLiteBoundary.test_mysql_never_receives_sqlite_sql` · L158
- `tests.test_user_edit_sqlite_boundary.TestSQLiteBoundary.test_multiple_binds_rejected` · L164
- `tests.test_user_edit_sqlite_boundary.TestSQLiteBoundary.test_sqlite_write_transaction_released_after_rollback` · L171
tests/test\_user\_reactivation.py · 19方法 · 身份权限与作用域

OPT-P0-22：停用用户同名覆盖启用 — B1 回归测试（内存库）。

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_user_reactivation.TestDisabledUserOverwriteIdentity.test_approval_keeps_user_id_and_replaces_groups` · L101
- `tests.test_user_reactivation.TestDisabledUserOverwriteIdentity.test_admin_add_requires_confirmation_then_overwrites` · L142
- `tests.test_user_reactivation.TestDisabledUserOverwriteIdentity.test_submit_registration_allows_disabled_username_without_hint` · L188
- `tests.test_user_reactivation.TestDisabledUserOverwriteIdentity.test_direct_enable_still_forbidden` · L225
- `tests.test_user_reactivation.TestDisabledUserOverwriteIdentity.test_service_never_deletes_disabled_user_row` · L237
- `tests.test_user_reactivation.TestDisabledSessionRevocation.test_disable_revokes_existing_web_session` · L281
- `tests.test_user_reactivation.TestDisabledSessionRevocation.test_missing_auth_version_key_fails_closed` · L305
- `tests.test_user_reactivation.TestDisabledSessionRevocation.test_auth_version_mismatch_revokes_session` · L322
- `tests.test_user_reactivation.TestAuthVersionOneTimeBump.test_bump_once_increments_and_is_idempotent` · L373
- `tests.test_user_reactivation.TestAtomicOverwriteServiceB3.test_audit_detail_has_before_after_without_secrets` · L474
- `tests.test_user_reactivation.TestAtomicOverwriteServiceB3.test_stale_target_already_active_rejects` · L509
- `tests.test_user_reactivation.TestAtomicOverwriteServiceB3.test_overwrite_failure_rolls_back_profile_and_groups` · L543
- `tests.test_user_reactivation.TestAtomicOverwriteServiceB3.test_admin_and_registration_share_overwrite_helper` · L578
- `tests.test_user_reactivation.TestApplicantSurfaceNoReactivationHints.test_register_and_login_templates_have_no_same_name_hints` · L598
- `tests.test_user_reactivation.TestApproverAdminCopyB4.test_users_deactivate_copy` · L617
- `tests.test_user_reactivation.TestApproverAdminCopyB4.test_users_set_active_copy` · L626
- `tests.test_user_reactivation.TestApproverAdminCopyB4.test_user_form_status_copy` · L633
- `tests.test_user_reactivation.TestApproverAdminCopyB4.test_registration_review_copy` · L645
- `tests.test_user_reactivation.TestApproverAdminCopyB4.test_ajax_form_hooks_confirm_reactivation` · L656
tests/test\_version\_consistency.py · 9方法 · 其他业务与配置

Regression tests for version and published-release-note consistency.

保留现有风险契约；本轮未证明整文件可退役。相近用例须按输入、层级与副作用证明后合并。

- `tests.test_version_consistency.TestPublishedReleaseNoteSemantics.test_rejects_blocker_for_already_published_version` · L22
- `tests.test_version_consistency.TestPublishedReleaseNoteSemantics.test_allows_completed_fact` · L31
- `tests.test_version_consistency.TestPublishedReleaseNoteSemantics.test_release_tag_requires_numeric_semver` · L39
- `tests.test_version_consistency.TestPublishedReleaseNoteSemantics.test_release_manifest_requires_ready_empty_blockers_and_matching_version` · L44
- `tests.test_version_consistency.TestPublishedReleaseNoteSemantics.test_release_manifest_rejects_legacy_self_referential_source_commit` · L60
- `tests.test_version_consistency.TestPublishedReleaseNoteSemantics.test_release_manifest_rejects_non_object_json` · L72
- `tests.test_version_consistency.TestPublishedReleaseNoteSemantics.test_checked_in_manifest_is_tag_preparable_without_source_commit` · L81
- `tests.test_version_consistency.TestPublishedReleaseNoteSemantics.test_allows_historical_explanation_without_blocker_phrase` · L87
- `tests.test_version_consistency.TestPublishedReleaseNoteSemantics.test_allows_blocker_for_future_version` · L95

## 附录C · 全部75个检查/验收入口及执行关系

CI直接列为空只表示未搜到工作流内字面引用；可能经控制器间接执行或由文档手工调用。代码/测试引用也可能仅测试该工具，并不表示产品验收会运行。该表完整保留边界，禁止把无引用列表直接当删除列表。

| 入口 | 建议 | CI直接引用 | 代码/测试引用数 |
| --- | --- | --- | --- |
| `scripts/assert_framework_pins.py` | 保留独立规则；可归并政策job/结果，移除前须验证替代规则。 | 未见字面引用 | 1 |
| `scripts/assert_framework_pins.sh` | 保留独立规则；可归并政策job/结果，移除前须验证替代规则。 | 未见字面引用 | 1 |
| `scripts/audit_button_classes.py` | A11：旧按钮规则并入UI后再退出CLI，不能直接删规则。 | 未见字面引用 | 0 |
| `scripts/audit_hardcoded_colors.py` | 保留独立规则；可归并政策job/结果，移除前须验证替代规则。 | .github/workflows/color-audit.yml | 2 |
| `scripts/check_brand_svg_consistency.py` | 有独立政策；当前未见代码消费者，需明确接入/阶段，非已证实无效。 | 未见字面引用 | 0 |
| `scripts/check_conf_production.py` | 保留独立规则；可归并政策job/结果，移除前须验证替代规则。 | 未见字面引用 | 3 |
| `scripts/check_css_token_reachability.py` | 有独立政策；当前未见代码消费者，需明确接入/阶段，非已证实无效。 | 未见字面引用 | 0 |
| `scripts/check_dead_css.py` | 有独立政策；当前未见代码消费者，需明确接入/阶段，非已证实无效。 | 未见字面引用 | 0 |
| `scripts/check_doc_completeness.py` | 保留独立规则；可归并政策job/结果，移除前须验证替代规则。 | .github/workflows/doc-completeness.yml | 2 |
| `scripts/check_doc_debt_reconciliation.py` | 保留独立规则；可归并政策job/结果，移除前须验证替代规则。 | .github/workflows/doc-completeness.yml | 3 |
| `scripts/check_doc_image_assets.py` | 保留独立规则；可归并政策job/结果，移除前须验证替代规则。 | .github/workflows/doc-completeness.yml .github/workflows/release-asset.yml | 5 |
| `scripts/check_doc_links.py` | 保留独立规则；可归并政策job/结果，移除前须验证替代规则。 | .github/workflows/doc-completeness.yml | 1 |
| `scripts/check_opt_consistency.py` | 保留独立规则；可归并政策job/结果，移除前须验证替代规则。 | .github/workflows/doc-completeness.yml | 1 |
| `scripts/check_pending_sync.py` | 保留独立规则；可归并政策job/结果，移除前须验证替代规则。 | .github/workflows/docs-sync.yml | 3 |
| `scripts/check_pending_sync.sh` | 保留独立规则；可归并政策job/结果，移除前须验证替代规则。 | .github/workflows/docs-sync.yml | 2 |
| `scripts/check_postmortem_completeness.py` | 保留独立规则；可归并政策job/结果，移除前须验证替代规则。 | 未见字面引用 | 2 |
| `scripts/check_python.sh` | 诊断入口相近，可共享探测展示；SCL/OS差异须保留，不是同一矩阵。 | 未见字面引用 | 10 |
| `scripts/check_python_all.sh` | 诊断入口相近，可共享探测展示；SCL/OS差异须保留，不是同一矩阵。 | 未见字面引用 | 6 |
| `scripts/check_qa_image_migration.py` | 保留独立规则；可归并政策job/结果，移除前须验证替代规则。 | .github/workflows/doc-completeness.yml .github/workflows/release-asset.yml | 5 |
| `scripts/check_release_asset.py` | 保留独立规则；可归并政策job/结果，移除前须验证替代规则。 | .github/workflows/release-asset.yml | 2 |
| `scripts/check_route_completeness.py` | 有独立政策；当前未见代码消费者，需明确接入/阶段，非已证实无效。 | 未见字面引用 | 0 |
| `scripts/check_terminology.py` | 保留独立规则；可归并政策job/结果，移除前须验证替代规则。 | .github/workflows/unit-tests.yml .github/workflows/docs-sync.yml | 3 |
| `scripts/check_ui_contract.py` | 保留独立规则；可归并政策job/结果，移除前须验证替代规则。 | .github/workflows/ui-contract.yml | 2 |
| `scripts/check_version_consistency.py` | 保留独立规则；可归并政策job/结果，移除前须验证替代规则。 | .github/workflows/release-asset.yml .github/workflows/version-consistency.yml | 3 |
| `scripts/docker/verify_all.sh` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | .github/workflows/docker-install-verify.yml | 4 |
| `scripts/run_test_gates.py` | 保留统一调度；补专项/阶段登记，不再造平行runner。 | .github/workflows/visual-baseline-candidate.yml .github/workflows/unit-tests.yml .github/workflows/visual-regression.yml | 9 |
| `scripts/run_unittest_gate.py` | A12：discovery包装器，保留记录与真实skip边界。 | 未见字面引用 | 1 |
| `scripts/smoke_http.sh` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 0 |
| `scripts/smoke_routes.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | .github/workflows/smoke-routes.yml | 4 |
| `scripts/test_preflight.py` | A13：保留前置只读检查，完善输入集合；不是验收结果。 | 未见字面引用 | 7 |
| `scripts/verify_acceptance.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | .github/workflows/unit-tests.yml | 11 |
| `scripts/verify_all.sh` | 当前薄包装兼容入口；复用控制器，保留原验收义务。 | .github/workflows/docker-install-verify.yml | 5 |
| `scripts/verify_backend_contracts.py` | 保留真实边界或其矩阵判定，按风险专项/发布执行；本轮未重跑。 | 未见字面引用 | 5 |
| `scripts/verify_cron_edit_baseline.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 1 |
| `scripts/verify_cron_edit_d1.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 0 |
| `scripts/verify_cron_edit_noop_browser.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 1 |
| `scripts/verify_cron_edit_noop_mysql.py` | 保留真实边界或其矩阵判定，按风险专项/发布执行；本轮未重跑。 | 未见字面引用 | 2 |
| `scripts/verify_cron_retire_baseline.py` | A08：已知缺陷复现；保留诊断，排除正确性PASS。 | 未见字面引用 | 0 |
| `scripts/verify_cron_status_d2.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 1 |
| `scripts/verify_cron_timeout.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 1 |
| `scripts/verify_cronpilot_docker_mac.sh` | 当前薄包装兼容入口；复用控制器，保留原验收义务。 | 未见字面引用 | 1 |
| `scripts/verify_dashboard_status_browser.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 0 |
| `scripts/verify_docker_compose.sh` | 当前薄包装兼容入口；复用控制器，保留原验收义务。 | 未见字面引用 | 4 |
| `scripts/verify_golden_path.sh` | 当前薄包装兼容入口；复用控制器，保留原验收义务。 | .github/workflows/release-asset.yml | 4 |
| `scripts/verify_install_flow.sh` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 1 |
| `scripts/verify_lifecycle_container_contracts.py` | 保留真实边界或其矩阵判定，按风险专项/发布执行；本轮未重跑。 | 未见字面引用 | 1 |
| `scripts/verify_lifecycle_contracts.py` | 保留真实边界或其矩阵判定，按风险专项/发布执行；本轮未重跑。 | 未见字面引用 | 4 |
| `scripts/verify_linux_install.sh` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 0 |
| `scripts/verify_logrotate_linux.py` | 保留真实边界或其矩阵判定，按风险专项/发布执行；本轮未重跑。 | 未见字面引用 | 4 |
| `scripts/verify_logrotate_policy.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 1 |
| `scripts/verify_paused_jobstore_w0.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 4 |
| `scripts/verify_redis_backend.py` | 保留真实边界或其矩阵判定，按风险专项/发布执行；本轮未重跑。 | 未见字面引用 | 2 |
| `scripts/verify_registration_scope_browser.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 0 |
| `scripts/verify_request_id_acceptance.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 1 |
| `scripts/verify_request_id_auth_browser.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 0 |
| `scripts/verify_request_id_b4a_evidence.py` | A09：历史/证据校准，归档阶段；不能算当前产品执行。 | 未见字面引用 | 1 |
| `scripts/verify_request_id_browser.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 0 |
| `scripts/verify_request_id_controlled.py` | A09：历史/证据校准，归档阶段；不能算当前产品执行。 | 未见字面引用 | 0 |
| `scripts/verify_request_id_evidence.py` | A09：历史/证据校准，归档阶段；不能算当前产品执行。 | 未见字面引用 | 1 |
| `scripts/verify_request_id_execution_http.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 1 |
| `scripts/verify_request_id_management_browser.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 0 |
| `scripts/verify_request_id_run_now_browser.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 0 |
| `scripts/verify_request_id_status_browser.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 0 |
| `scripts/verify_task_tag_delete_mysql.py` | 保留真实边界或其矩阵判定，按风险专项/发布执行；本轮未重跑。 | 未见字面引用 | 2 |
| `scripts/verify_test_governance_b2.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 4 |
| `scripts/verify_test_governance_browser.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 5 |
| `scripts/verify_user_edit_group_preflight.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 0 |
| `scripts/verify_user_edit_outcomes_browser.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 1 |
| `scripts/verify_user_edit_sqlite_boundary.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 2 |
| `scripts/verify_user_edit_transaction_mysql.py` | 保留真实边界或其矩阵判定，按风险专项/发布执行；本轮未重跑。 | 未见字面引用 | 5 |
| `scripts/verify_user_management_stale_session_browser.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 0 |
| `scripts/verify_visual_gate.py` | 保留采集/比较/审批分层；可共用采集但禁止候选自批。 | 未见字面引用 | 2 |
| `scripts/verify_w2_fresh_read.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 3 |
| `scripts/verify_w2_lock_calibration.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 2 |
| `scripts/verify_w2_single_owner.py` | 专项/手工入口；明确拥有契约与触发阶段，不能仅凭文件名或无直接CI引用判废。 | 未见字面引用 | 0 |

## 附录D · 六个JS文件

均被统一runner按文件自动发现；它们保护请求追踪、管理、模态、资料、立即执行与状态交互。可共享DOM/XHR夹具；不能因为都测trace header就删去各动作的请求次数、失败恢复和点击边界。文件级自动发现不表示内部每个场景自动登记。

- `tests/js/test_request_trace.cjs`
- `tests/js/test_request_trace_management.cjs`
- `tests/js/test_request_trace_modal.cjs`
- `tests/js/test_request_trace_profile.cjs`
- `tests/js/test_request_trace_run_now.cjs`
- `tests/js/test_request_trace_status.cjs`

[Markdown版](test-rationalization-audit-2026-11-16.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
