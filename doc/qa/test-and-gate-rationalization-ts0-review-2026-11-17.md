# 测试与门禁精简 TS0 冻结结果与准入评审（2026-11-17）

> HTML 版：[test-and-gate-rationalization-ts0-review-2026-11-17.html](test-and-gate-rationalization-ts0-review-2026-11-17.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 测试与门禁精简 TS0 冻结结果与准入评审

rev.1 · 2026-11-17（Asia/Shanghai）· 对象：[TS0基线报告与证据](test-and-gate-rationalization-ts0-2026-11-17.html)，依据[已确认正式设计rev.4](../design/test-and-gate-rationalization-design-2026-11-16.html)；被审字节以本报告输入SHA锁定。

**结论：59项映射、451个归档原件与13项skip均核对成立，冻结成果可以继续使用；资源保全不能随总PASS一并签收。默认测试曾存在持久化访问路径，开发库字节变化的具体影响仍不可确定。TS1具备条件准入基础，但不能据TS0的PASS无条件进入共享开发库/现有5001服务的写入式验收。**

本轮不开始TS1，不重跑原不安全smoke，不修改原TS0报告/证据、正式设计、产品、测试或CI。不修复默认隔离缺陷，不还原数据库、不停止服务、不执行调度任务或解码job\_state。只读审查、当前DB结构观察及评审文档落库。

## 版本记录

rev.1：从三份归档独立重算成员/字节/AST/运行集合；核对13项skip的类方法集合；读取工厂、配置、smoke、cron\_check及已安装APScheduler实现；只读观察当前DB结构，给出TS1分层准入结论。

## 1. 冻结与运行证据独立核验

| 核对对象 | 独立核验 | 结论与边界 |
| --- | --- | --- |
| 59项映射 | 59个old\_id唯一；逐项在归档AST定位到原class/method，当前行、方法正文、method SHA、全文件SHA和77个断言/subTest定位全部匹配；59项均在最终普通成功集合。 | 成立。它是旧契约冻结，不是未来替换已经等价的证明；planned\_target尚未实现不能要求现在都存在。helper/fixture与模块常量依赖以完整文件归档保留，77不是全部有效断言总数。 |
| 451个原件 | 主归档450个文件，定向Vue补充1个，路径并集451且无交叉重复；成员名无绝对路径/上级越界，均为普通文件，无软/硬链接；每项SHA与清单匹配。 | 成立。是本批源码/规范/设计与输入集合，不是完整工作区、运行环境或数据库备份。原始运行产物另有75成员，不能混算进451。 |
| 补充Vue输入 | 现有preflight未覆盖frontend；额外冻结CronFormValidator.vue并重跑实际消费者18项组，最终摘要与原始JSON一致。 | 处理合理，未改全局指纹算法。不是从第一次运行起就全部输入已冻结；消费者补跑消除了该输入的当次证据缺口，不外推其他全仓输入都已覆盖。 |
| 运行集合 | 逐组从归档observation.json重算：244个唯一预期/实际方法一致；231普通成功、13 skip，最终记录无failure/error/expectedFailure/unexpectedSuccess；摘要与raw归档内摘要一致。 | 成立。是多个明确范围、TS3b带专属准备环境的最终采样合计，不是一条同环境全量discovery。初探、默认隔离拒绝等仍为独立记录。 |
| 当前源码 | 444个preflight源码/规则文件与冻结SHA仍一致，TS1两个目标测试文件与归档匹配。 | 当前未发现并行源码漂移。设计文档后续只更新确认/实施状态，历史审批原件已归档，不把它误报成实现漂移。 |
| 可复验性 | 字节/方法/计数证据足以第三方重算；原始执行来源元数据仍有限，见F02。 | 可以信赖本次静态冻结和已留存事件数据；不能据此保证所有历史运行可逐字节原样重放。 |

## 2. 13项跳过是否准确、是否阻断TS1

从归档ReleasePublishExecutionTest类重新枚举其13个test\_方法，与最终13个skip ID精确相等；所有原因为缺jq，资源记录也显示jq不可用。不存在把别的失败归入这13条的证据；Pillow/Node/Vue等5个行为方法实际普通成功。原生unittest在skip存在时成功，不代表严格18项通过；TS0摘要已明确标为未满足，这一分类正确。

**它们不阻断TS1。**TS1只修强两条路由允许路径，与发布模拟的jq工具不同批。批准设计已将两者解耦，不应为了消除13个skip提前安装工具或扩修CI。到TS4必须准备既有工具并通过实际严格入口获得18/18普通成功；不得删skip、改为成功计数或借文档20项通过抵消。

## 3. F01 · P1 · 资源只读边界已失守，影响尚未确定

### 已证实、强支持和不能判定的事实

| 证据层级 | 事实 | 可得结论 |
| --- | --- | --- |
| 直接证据 | 前置开发库SHA与后置SHA不同，表清单相同。后续受保护运行在SQLite连接前拒绝了datas/job\_log.sqlite；关闭scheduler后另一运行又拒绝data-test.sqlite。 | 开发库文件确有字节变化，默认测试链路存在两类非拥有持久化目标；不能把默认原生PASS当隔离成立。 |
| 代码因果路径 | smoke调用create\_app(testing)，其内在业务URI后置调整前启动scheduler；Config默认开启scheduler，jobstore URL独立于testing业务URI。TestingConfig的URI也在类定义/模块导入时读取环境。 | TS0自身运行是优先调查的潜在污染来源。只读preflight、业务内存URI和SKIP\_INTEGRATION均不足以约束调度器存储。 |
| 能力与实际影响区分 | 读取已安装SQLAlchemyJobStore.start可见建表访问；update\_job可写next\_run\_time/job\_state；scheduler非paused启动会唤醒调度处理。应用cron\_check还存在有条件remove\_job路径。 | 不能按只读查询解释该入口；存在jobstore写入、调度推进等能力。但没有历史SQL/事务/任务事件证据，不能宣称这些具体操作已逐项发生。 |
| 外部服务线索 | 报告记录5001有服务进程，但未留完整时间窗口内的DB写者、事务、WAL/日志和任务关联证据。 | 服务监听不等于该进程写了这些字节，也不能据此排除测试自身。外部写入只是未排除假设，不能作为免责归因。 |
| 影响范围 | 没有事前数据库内容副本、页摘要、行级/逻辑摘要、作业集合或一致事务快照；同一开发库包含业务表和apscheduler\_jobs。 | 无法确认改动哪些行、业务数据是否变化、调度是否推进或任务是否执行；也不能只限定为apscheduler\_jobs。没有证据支持“数据已损坏”，同样没有证据支持“数据未受影响”。 |

该问题的P1级别针对已确认的资源隔离失守及其未界定影响，不是宣称已发生业务数据破坏。TS0报告已经坦诚披露漂移和最初漏查jobstore，但其总status=PASS只能按“冻结/分类记录完成”解读，不能延伸为“只读目标满足、开发数据保全通过”。本轮保留原件，另在本评审分开判定，不回写历史证据。

当前只读连接使用SQLite URI mode=ro并开启query\_only，在一致读事务中执行quick\_check和少量计数，没有导入应用工厂、启动scheduler或读取/反序列化job\_state。结果quick\_check为ok；这是当前结构健康的有限信号。没有事前计数，当前行数也不能证明历史数据未删改。[SQLite官方quick\_check说明](https://www.sqlite.org/pragma.html#pragma_quick_check)、[Python只读URI契约](https://docs.python.org/3.11/library/sqlite3.html#how-to-work-with-sqlite-uris)。

后续归因可只读检查已有的当时备份、作业/执行/应用日志和进程时间记录；如无历史材料，应明确保持“影响未知”，不能反复运行不安全入口制造复现，也不能自行回滚、清空或重建作业。[APScheduler官方持久化jobstore契约](https://apscheduler.readthedocs.io/en/3.x/modules/jobstores/sqlalchemy.html)与本地已安装实现共同支持能力判断，不以最新版在线实现替代当时运行版本。

本轮还只读搜索了仓库datas与.artifacts下57个数据库候选文件，仅1个与当前库大小一致，其SHA不匹配TS0事前SHA；未找到可直接用于逐页对比的完整原像。见[候选库存与比对边界](evidence/test-and-gate-rationalization-ts0-review-2026-11-17/backup-candidate-inventory.json)。这不是全机器或外部备份搜索，也未对不同大小文件作逻辑内容比较，不能据此宣称不存在任何可用备份。

## 4. F02 · P2 · 运行来源元数据仍不足以完整回放

raw归档保留了各轮JSON、测试日志和最终捕获脚本，这是有效证据；但只归档最新观察器版本，未给各轮固定script SHA、UTC起止时间和完整的允许环境白名单。最初未加守卫与后续加守卫的程序不能仅凭同一命令路径认为是同一执行版本；仓库外临时观察器也不受源码preflight指纹覆盖。

另外TS4\_behavior补跑后，observer\_wall\_seconds已更新为0.298055，command-executions中的process\_wall\_seconds仍为旧记录0.748884且没有独立run身份说明；TS3b最终复测的process\_wall\_seconds为空，仅保留观察器wall。这不推翻计数和skip结论，但不能把两个时间字段都当成本次完整进程耗时，也不能据其外推性能收益。TS0本来不承诺性能改善，因此影响限于溯源和成本精度。

建议后续当批证据记录本次实际使用的观察器/临时bootstrap SHA、显式环境、run\_id、起止时间和对应原始输出；重跑产生新记录，不覆盖旧次耗时或补造历史代码。现有缺失保留为限制，不要求重建全局指纹、增加永久平台或重跑不安全入口。旧证据可用于冻结与计数复核，不用于精确事故归因或严格性能对比。

## 5. TS1准入：应分开实施入口与交付出口

| 检查点 | 本轮状态 | 准入判断 |
| --- | --- | --- |
| 授权与范围 | rev.4已获明确确认；本轮用户要求只评审，暂不开始TS1。 | 授权记录存在，但本轮不执行。未来仍只改两个原测试模块与计划中的原因校准模块。 |
| 当前输入 | 59项原保护可回溯，TS1两目标文件及相关冻结源码无漂移；TS1原23项均普通成功，SQLite记录为内存。 | 具备代码基线基础。原两个方法仍放行200/302，基线绿不等于精确页面/合法trace身份已经验证。 |
| 测试进程资源 | 最终TS1父进程无持久化目标；既有全工厂smoke有默认隔离风险。 | 启动TS1前显式准备内存URI和关闭scheduler，先于任何配置导入；连接前拒绝非拥有目标，不能仅依赖环境变量存在。 |
| 浏览器验收资源 | TS1要求非seed Operator、Viewer和范围外主体真实POST登录与目标路由证据，尚未在TS0准备或运行。 | 它属于TS1实施过程/交付出口，不要求在改测试前先完成；但执行浏览器写入前必须有本次独立拥有的服务/数据/用户/端口及清理身份，不能默认复用现有开发库或5001。 |
| 历史库漂移 | 表清单正常、当前quick\_check通过；历史数据/调度影响不可确定。 | 保留事故限制并隔离资源。它阻止把共享开发环境当可信零副作用验收基线，但不应变成独立内存测试改动的永久总阻塞。 |
| 无关依赖 | 13项jq skip、TS4严格CLI、TS5b真实CI证据仍未满足。 | 不作为TS1前置，不提前跨批修复。 |

**准入结论：条件准入基础成立，当前不做“全部前置无条件满足”的签收。**在下一次TS1实际启动时，完成同轮自身输入重核及资源隔离准入后，可以开展已批准的测试改动；无需先解决无法追溯的全部历史数据归因或永久修复全仓testing默认值。真实角色浏览器结果是TS1退出条件，不能提前当作必须已经完成的开工前置，也不能反过来因可开工就宣称它已通过。

本轮不搭建服务、不创建用户、不修改断言或新建测试模块。后续执行仍须精确200与新建页身份、合法trace 302至本记录并检查最终身份，配套登录/错误正文/错记录/站外负控和角色/scope拒绝；这都是原设计范围，不新增治理任务。

## 6. 评审证据与验收边界

[独立重算与发现](evidence/test-and-gate-rationalization-ts0-review-2026-11-17/review-observations.json)、[被审源码/TS0证据SHA](evidence/test-and-gate-rationalization-ts0-review-2026-11-17/review-inputs.json)、[当前DB只读结构快照](evidence/test-and-gate-rationalization-ts0-review-2026-11-17/current-db-readonly-observation.json)、[审查脚本和原始观测](evidence/test-and-gate-rationalization-ts0-review-2026-11-17/raw-review.tar.gz)、[归档成员SHA](evidence/test-and-gate-rationalization-ts0-review-2026-11-17/raw-review-manifest.json)。审查不读取业务行内容/凭据或反序列化作业，原库仅只读观察；当前计数不是恢复用备份。

本轮没有重跑TS0产品测试或启动TS1。报告HTML/MD、双索引、链接/术语/pending和索引检查器自测，以及被审证据/产品源码无变化核验的实际命令结果见[review-checks.json](evidence/test-and-gate-rationalization-ts0-review-2026-11-17/review-checks.json)。这些文档检查不消除F01的不确定性。

## 7. 最终意见

接受TS0的冻结与方法/skip分类成果，保留原件供后续各批使用；对资源零副作用/历史数据保全不予通过证明。TS1应按上述局部资源条件继续准入审查，保持与jq、远端CI及广域治理解耦。本次仅评审，未开始TS1，也未修改TS0事实或扩大正式设计范围。

[Markdown版](test-and-gate-rationalization-ts0-review-2026-11-17.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
