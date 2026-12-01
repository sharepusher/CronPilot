# 测试治理B4分批实施与验证

> HTML 版：[test-governance-b4-delivery-2026-11-13.html](test-governance-b4-delivery-2026-11-13.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 测试治理B4分批实施与验证

rev.9 · 2026-11-17 · **用户已确认B4 rev.1，按B4.1–B4.4实施。B4.1通过；B4.2六工具迁移、真实MySQL六场景及TLS正反控通过，资源清理通过；B4.3真实Redis七场景及清理通过；B4.4本地生命周期44场景通过；安装与根Dockerfile等仍单列未验，不宣称完整入口/全仓验收完成。不连接GitHub，未发布。**

## 版本记录

rev.9：基于现有控制器、Dockerfile及已确认设计，评估剩余步骤的必要性与启动条件；仅评估，不实施安装/构建或补签未验项目。原收尾归档不覆盖。

rev.8：本地收尾核对，补最终归档、文档门禁及可访问环境的独立复核；同步独立报告和交付状态。生命周期PASS范围不变，安装/根Dockerfile仍NOT\_RUN，Unreleased版本门禁仍FAIL。原记录与原归档不覆盖。

rev.7：B4.4当前范围44项真实生命周期及136条定向回归通过；补齐脱敏日志、信号/取消、不可替换ID、创建前收据与真实故障/并发/容器清理。安装与根Dockerfile仍NOT\_RUN，完整Compose入口仍退出2；失败原件保留。§4/§6保留各自历史批次语境，当前B4.4见§7。

rev.6：按已确认B4.3补真实Redis层，保留原Fake单测；84条定向回归通过、真实七场景与变异校准通过，来源前后稳定、清理PASS。首轮镜像检查ERROR原样保留。§4是B4.2当次记录；当前Redis结论见§6，不将后续结果倒写历史。

rev.5：Docker只读观察恢复后，新建拥有实例完成真实MySQL六场景与TLS正反控，退出0、清理PASS；就绪阶段另发现插件查询百分号格式化缺陷并修复为绑定参数，新增真实驱动回归。最终74条定向测试及SQLite三场景通过。此前rev.4阻断结论保留为当时观察，不覆盖失败原件。

rev.4：完成B4.2六工具的拥有资源迁移、六场景精确判定及跨进程委托；定位就绪超时的认证依赖错误及Docker代理到引擎的网络故障。72条定向回归通过、SQLite三场景通过；真实MySQL准备阶段ERROR，六场景与TLS实测均未执行。旧版正文/原始失败另存归档，未覆盖。

rev.3：最终定向回归58条通过，SQLite再验证PASS；增加拥有容器端口映射变化的拒绝用例。[最终分项与来源](evidence/test-governance-b4-2026-11-13/final/summary.json)、[原始输出/实现源码](evidence/test-governance-b4-2026-11-13/final/originals.tar)、[逐成员SHA](evidence/test-governance-b4-2026-11-13/final/ledger.json)及[文档/代码检查](evidence/test-governance-b4-2026-11-13/checks/results.json)保留。B4.2–B4.4均未完成，没有全部签收。

rev.2：补充当前57条定向回归、SQLite重跑通过及MySQL两轮真实失败。Docker API 1.51与1.41只读核查均返回500；未重启Docker或既有服务，未尝试其他网络源。B4.2仍未签收，其他批次未实施。当前[逐项结果](evidence/test-governance-b4-2026-11-13/current/summary.json)、[原始输出和源码](evidence/test-governance-b4-2026-11-13/current/originals.tar)、[SHA台账](evidence/test-governance-b4-2026-11-13/current/ledger.json)均保留；本报告rev.1原文另存归档。

rev.1：登记B4.1实现、54条回归、三个SQLite必需场景和七要素复盘。证据按阶段冻结；后续源码改变不反向覆盖本批源码和原始结果。授权与范围见[已确认设计](../design/test-governance-b4-backend-isolation-design-2026-11-13.html)。

## 交付契约矩阵

| 对象 | 资源与边界 | 结果要求 |
| --- | --- | --- |
| SQLite／JobStore | 本次私有目录和分配能力；连接前校验；全局暂停、无外联测试任务 | 跨连接/重开/物理锁及清理分别实测；不等于真实任务执行 |
| MySQL／Redis | 仅本批自建实例；本地镜像，不拉取；实例身份先于驱动连接 | 专项实际PASS后才签收；缺环境非PASS |
| 生命周期 | 本次拥有进程/项目/工作区 | 非本run哨兵保持；原始失败与清理错误独立保存 |

## 1. 当前批次状态

| 批次 | 状态 | 证据边界 |
| --- | --- | --- |
| B4.1 | PASS | 54条定向回归通过；SQLite独立读取、暂停JobStore、文件锁三场景通过，清理PASS。不是全仓全量。 |
| B4.2 | PASS（本批本地专项） | Docker恢复后真实完整六场景与TLS正反控通过、退出0；源码前后稳定、清理PASS。旧ERROR/超时不覆盖，非全仓/远端验收。 |
| B4.3 | PASS（本地专项） | 生产函数/Lua、真实TTL、装饰器三路径及双变异校准；源码稳定、清理PASS，见§6。 |
| B4.4 | 生命周期专项PASS；完整安装/根镜像未验 | 44个真实宏场景、136条定向回归、清理PASS；不由此抵扣完整入口未验项，见§7。 |
| GitHub／远端CI | NOT\_RUN | 按用户要求不连接GitHub。 |
| 版本／发布 | 未发布 | 既有Unreleased失败不挪入正式版本消警；以本轮文档检查记录为准。 |

## 2. B4.1实现与验证

新增backend\_test\_resources的OwnedSQLiteDirectory：本次分配注册、目录inode/标记、路径/符号链接/硬链接校验；假标记不能代替本次分配能力。旧文件SQLite基类改为先登记class cleanup，初始化失败也移除Session、dispose引擎并清理自建目录；只影响测试资源。

暂停JobStore和新鲜读取工具现在要求明确SQLite后端及拥有资源，取消顺带连接固定MySQL端口的默认路径。JobStore保留既有暂停/重开/丢失确认/并发恢复反例，目标换为无外联可序列化测试函数，额外验证执行计数为零。新的本地backend入口检查完整场景与源字节/执行位，SQLite复用既有DELETE/WAL物理锁校准；原B3门禁未改。

[本批摘要及源码](evidence/test-governance-b4-2026-11-13/b4.1/summary.json) · [原始输出与实现/修改前源码](evidence/test-governance-b4-2026-11-13/b4.1/originals.tar) · [逐成员SHA台账](evidence/test-governance-b4-2026-11-13/b4.1/ledger.json)。共54条实际回归、0失败/0跳过；既有组切换用例产生SQLAlchemy身份映射SAWarning，原日志保留，未压制、未当作失败消失，也未借测试治理修改产品。

```
.venv-py311/bin/python -m unittest tests.test_backend_test_resources tests.test_cron_persistence tests.test_api_scope_e2e tests.test_user_edit_mysql_guard tests.test_user_edit_lock_release_guard tests.test_single_task_lock tests.test_scheduler_db -v
.venv-py311/bin/python scripts/verify_backend_contracts.py --backend sqlite --output-dir .artifacts/b4-review-new-empty
```

输出目录须新/空。前者为定向回归；后者在实际文件SQLite与暂停JobStore上执行，不连接外部MySQL/Redis，不修改运行中的开发服务。精确当次目录、argv和源清单在归档，不能用本文命令存在代替再次执行。

## 3. B4.1七要素复盘

| 要素 | 落地与可复验依据 |
| --- | --- |
| 定位 | integration\_base只在tearDownClass清理；旧JobStore/新鲜读取入口默认附带固定MySQL连接，且以产品任务作为实验目标。 |
| 行为根因 | 将正常结束钩子当初始化失败清理；把随机文件/本地端口当完整拥有证明；验证入口未按后端分开。 |
| 测试漏洞 | 原持久化测试未让seed/初始化失败后检查残留，也没有在连接前校准缺所有权、伪标记、路径别名；手建JobStore表不能验证序列化重开。 |
| 修复 | 分配能力与文件身份验证；提前addClassCleanup；显式SQLite独立入口；真实暂停JobStore使用无外联目标并检查零执行。 |
| 防护测试 | test\_backend\_test\_resources实际调用验证入口，断言错误资源零engine/JobStore初始化；真实unittest生命周期注入init/seed失败；覆盖标记写入失败、硬/软链接、越界路径及不完整矩阵；真实JobStore重开。 |
| 同类排查 | 基类两个既有消费者cron\_persistence与api\_scope\_e2e均回归；两个旧SQLite/JobStore入口统一护栏；所有旧保护和场景保留。 |
| 预防方案 | 新增tests.test\_backend\_test\_resources进入标准discovery；可用上方定向命令复验初始化失败清理和连接前拒绝。本地入口记录source\_before/after及ownership事件，缺必需场景非PASS；不是仅要求人工注意。 |

## 4. B4.2实现、诊断与验收（2026-11-16）

**结论：B4.2本地专项完成，六工具迁移、真实MySQL完整六场景、TLS正反控、资源清理均通过。整个B4尚未完成，既有版本门禁仍失败。**用户已确认rev.1，本轮沿用该范围；不连接GitHub，不重启Docker/已有服务，不安装依赖、不更换认证插件、不改CI或产品行为。

证据：[分项结果与保全检查](evidence/test-governance-b4.2-2026-11-16/final-identity/summary.json) · [原始失败、通过输出、修改前文档和当前源码](evidence/test-governance-b4.2-2026-11-16/final-identity/originals.tar) · [归档逐成员SHA](evidence/test-governance-b4.2-2026-11-16/final-identity/ledger.json) · [最终文档与本地可达性检查](evidence/test-governance-b4.2-2026-11-16/final-identity/checks.json)。历史B4.1与B4.2早期归档仍保留原字节。归档仅保存选定Docker诊断行与源SHA，不包含完整inspect环境、生成密码或私有委托凭据。

### 4.1 两类阻断的因果与证据边界

- **就绪超时：**再次使用本次拥有实例复现：启动早期为2013连接断开，随后稳定出现RuntimeError，指出sha256\_password/caching\_sha2\_password需要cryptography。旧循环重试所有异常，把确定的认证依赖问题掩盖为90秒超时。readiness-diagnostic原始诊断和清理PASS均在归档。不是产品事务/锁用例失败。
- **Docker 500：**11月13日宿主日志记录空闲收缩、VM停止，随后代理拨号192.168.65.7:2376报no route to host，/\_ping返回500；11月16日日志仍有同类网络错误。API 1.51与1.41均失败，不能归因版本不兼容；Desktop应用running也不能证明引擎可用。已确定直接故障链为代理无法连接VM引擎，尚无证据确定更深层VM网络故障原因，资源节能事件只作为先发生的事件记录。
- **恢复前尝试：**mysql-full-attempt在准备阶段报docker\_command\_failed，原始stderr为Cannot connect to the Docker daemon，container\_id为null、清理PASS；此前tls-diagnostic也在创建前失败。没有SQL业务场景运行，不得算MySQL FAIL断言或PASS。没有操作其他容器。

**恢复后两轮：**mysql-recovered-attempt先成功建立TLS，却因读取插件的原生SQL包含host='%'，被PyMySQL当格式占位符，反复ValueError后超时；这是本轮新工具缺陷，已保留原始失败和清理PASS。改为SQLAlchemy绑定host参数后，mysql-final-attempt完整六场景、TLS正反控、源码前后稳定和拥有实例清理全部PASS。新增驱动mogrify正反回归首次夹具未按方言positiontup转为位置参数而失败，校正后通过；该夹具失败日志也保留，没有放宽产品或工具断言。

**最终来源校验：**为使清理后仍能追溯镜像摘要、MySQL实例UUID、动态端口和Docker daemon身份，补全记录的非秘密字段，并新增密码不落盘的回归。复验期间两次准备阶段ERROR（一次镜像inspect称不存在、随后只读清单仍有mysql:8.0；另一次daemon不可连接），均保留原件，不推断镜像被谁删除。mysql-owned-final及mysql-stable-final六场景均通过，但其他工作在运行中修改scripts/verify\_acceptance.py、scripts/acceptance\_resources.py或scripts/verify\_logrotate\_policy.py，总门禁正确返回source\_changed\_during\_verification，未忽略。最终改用本地冻结副本：逐文件SHA/执行位与复制当时工作区一致，原HEAD加未提交代码覆盖，不新增commit、不连接远端、仍标dirty。首次副本遗漏忽略文件conf.ini，导入时ERROR；随后仅在私有副本用公开conf.ci.ini生成内存SQLite配置，不复制开发配置。mysql-frozen-configured完整六场景、TLS正反控、源字节/执行位稳定、实例清理均PASS，退出0；该副本的74条定向回归、SQLite三场景也PASS。B4工具源码与当前工作区逐字节相同，其他并发工作不作全仓验收保证；只该最终冻结轮用于本批签收。源码、配置、原始输出与映射均归档，旧ERROR没有被改写为PASS。

### 4.2 实现与安全边界

六个入口分别为verify\_user\_edit\_transaction\_mysql、verify\_task\_tag\_delete\_mysql、verify\_cron\_edit\_noop\_mysql、verify\_w2\_fresh\_read、verify\_paused\_jobstore\_w0、verify\_w2\_lock\_calibration；均先验证本次分配能力、Docker实例/镜像/运行标签/loopback动态端口和分配库，再初始化驱动、应用或JobStore。固定端口与外部库默认写入路径已移除。失联反例仍使用真实spawn子进程、GET\_LOCK/KILL CONNECTION及独立JobStore写入；私有委托绑定run/container/database并由子进程重新核实实例，不能从CLI伪造目标。父进程只清理本次拥有进程和实例。

MySQL就绪改为使用本实例自动生成CA建立TLS，工作账号REQUIRE SSL；未安装cryptography或降级认证插件。证书链保持CERT\_REQUIRED；自动证书不含loopback主机名，hostname检查显式false，由Docker拥有身份、动态端口及实例CA联合固定目标，不接受任意外部CA。新增加同实例CA正控与非信任CA负控：只有实际证书校验错误才算负控通过，超时等无关异常不放行。已核读本机SQLAlchemy/PyMySQL参数消费实现并做配置校准；**最终真实TLS连接、非信任CA负控及新就绪路径均通过：TLS\_AES\_256\_GCM\_SHA384，实际认证插件caching\_sha2\_password，无需安装cryptography。**

批量标签、编辑与锁实验的原40条assert经修改前快照AST逐项对照全部保留，新增暂停目标零执行检查。六场景独立判定：用户编辑13个case与清理/变异、标签1000任务及锁超时回滚、任务编辑7条结果/零副作用、新鲜读取三不变量、暂停JobStore十观察项、失联锁三不变量。缺场景或重复/错误场景不能签收；一个工具PASS不等于整个后端PASS。

### 4.3 分项结果与复验入口

| 项目 | 结果 | 解释 |
| --- | --- | --- |
| 定向单元/资源生命周期/判定器校准 | PASS：74条，0失败/0跳过 | 包含六工具无拥有目标零初始化、关闭守卫校准、矩阵完整性、子进程清理、CA参数和证书原因负控。替身校准不是真实MySQL。 |
| 文件SQLite三场景 | PASS | 独立新鲜读取、真实暂停JobStore、DELETE/WAL物理锁；运行前后源码字节/执行位稳定，拥有目录清理PASS。另一次W2跨进程SQLite锁实验PASS，属于独立运行。 |
| MySQL准备阶段 | PASS（最终轮） | 实例CA的TLS连接就绪；早期引擎ERROR和后续SQL格式超时均原样保留。 |
| MySQL六业务场景及TLS正/反控 | PASS | 六场景各自精确判定通过，TLS合法CA通过/非信任CA拒绝；源码字节与执行位前后相同，实例清理PASS。失联覆盖反例是风险证据，非产品已修复。 |
| 版本门禁 | FAIL（既有） | Unreleased残留仍阻断，未改门禁或挪入发布版本；最终检查记录具体输出。 |
| B4.3/B4.4、GitHub/远端Actions | NOT\_RUN | 本批未推进其他批次；远端按用户限制不连接。 |

```
.venv-py311/bin/python -m unittest tests.test_backend_mysql_contracts tests.test_backend_test_resources tests.test_cron_persistence tests.test_api_scope_e2e tests.test_user_edit_mysql_guard tests.test_user_edit_lock_release_guard tests.test_single_task_lock tests.test_scheduler_db -v
.venv-py311/bin/python scripts/verify_backend_contracts.py --backend sqlite --output-dir .artifacts/b42-sqlite-new-empty
.venv-py311/bin/python scripts/verify_backend_contracts.py --backend mysql --output-dir .artifacts/b42-mysql-new-empty
```

目录须新/空。MySQL命令只使用本地已有mysql:8.0镜像、禁止拉取，创建独立拥有实例并逐场景新库；引擎故障会非零退出，不复用现有服务。最后只读检查观察到Docker引擎恢复，随后新目录完整重跑通过；本轮没有重启Docker、全局清理或网络重置，不能把环境自行恢复归功于本轮修复。旧失败永远保留，不覆盖原件。

起始1212文件SHA对照：既有证据、截图与测试基线无字节变化；工作区另有.github/workflows/smoke-routes.yml漂移，本B4.2没有编辑该文件，不回滚其他工作，也不宣称所有workflow未变。归档summary.json单列该差异。归档读回47个成员SHA通过；后续恢复尝试另存新归档，不覆盖这一冻结包。

最终收尾检查：13组中12组PASS，仅既有Unreleased版本门禁FAIL；包含文档完整性/链接/图片/证据保全/复盘/术语/编号/双格式、pending-sync、diff及Ruff。文档引用与索引定向回归6条PASS。首次文档扫描遇其他工作尚未落盘的链接与同步失败，原日志保留，后续[最新完整复核](evidence/test-governance-b4.2-2026-11-16/final-identity/recheck/checks.json)已通过这些项。登录页/报告HTML/Markdown均HTTP 200且文档字节匹配，开发库只读检查18表保留；未重启本地服务。最终冻结归档139成员SHA读回PASS。

### 4.4 B4.2七要素复盘

1. **定位：**backend\_test\_resources.start/\_ready就绪异常处理、六个旧工具资源入口、verify\_backend\_contracts矩阵判定。Docker证据位于只读宿主代理日志，非产品代码错误。
2. **行为根因：**旧工具将固定本地端口/随机库名等同本次拥有资源；就绪逻辑把确定的认证依赖缺失当瞬态重试；外层只保留阶段错误码，丢失诊断细节。完整工具矩阵此前没有执行接线。
3. **测试漏洞：**原保护主要检查库名，不检验“合法名但外部实例”；现有单元未证明六工具连接前拒绝、spawn委托和TLS失败原因；只在依赖齐全环境运行会漏认证依赖问题。新增TLS校准夹具首次使用无spec的MagicMock还触发assert\_identity属性保护，已改成OwnedDockerService规格；首次两条ERROR是夹具错误，最终74条重跑通过，未降低实际检查。另发现清理记录会覆盖启动时附加的实例元数据，旧测试只断言清理状态而漏了来源留存，现已覆盖清理后非秘密身份字段。
4. **修复：**六工具统一拥有资源准入、逐场景库与私有子进程委托；记录脱敏底层诊断、认证依赖错误立即分类；使用实例CA验证TLS；完整矩阵与原因精确断言。另将插件查询的host百分号改为绑定参数，消除PyMySQL格式化ValueError。Docker全局环境未修改，运行后观察到恢复，不声称完成全局故障修复。
5. **防护测试：**tests/test\_backend\_mysql\_contracts.py覆盖六入口零初始化、合法正控/目标负控/关闭检查/无关异常、worker初始化失败dispose、CA校验仍CERT\_REQUIRED、非信任证书仅接受特定校验异常；tests/test\_backend\_test\_resources.py覆盖分配身份及失败清理。上方命令可独立复验。
6. **同类排查：**六工具均检查，原40条assert不删；新鲜读取与JobStore的SQLite路径回归通过，跨进程失联机制保留。B4.3/B4.4及产品调度修复未越界实施，没有用消除风险反例代替修复。
7. **预防方案：**新增test\_readiness\_plugin\_query\_binds\_percent\_host\_before\_driver\_formatting用真实PyMySQL mogrify校准绑定参数正控与原生百分号负控，防止新就绪代码再次在驱动层失败。test\_final\_cleanup\_record\_retains\_nonsecret\_instance\_identity检查清理状态记录仍含镜像/端口/实例/daemon且不含密码，防止清理成功掩盖来源证据丢失；其余落在新增TestMigratedMysqlTools、TestMysqlOracle、TestMysqlTransportAndDiagnostics与执行器MYSQL\_SCENES/validate\_complete；进入既有unittest discovery，连接前负控与完整矩阵防止误接外部服务/半套绿灯，诊断原件防止再次把认证错误泛化为超时。命令与路径已给出；真实后端须另有实际PASS，单元不代签收。

## 5. 后续批次

B4.2–B4.4的每批结果将在本报告独立补充；B4.2/B4.3本地专项PASS；B4.4本Redis批次未执行，其他生命周期工作按独立报告记录；所有原始输出保存新目录并冻结归档。禁止把本批PASS扩大为其他后端/生命周期或整个B4通过；不请求新的范围，不修改产品业务、依赖、CI或B3画面确认状态。

## 6. B4.3 Redis专项（2026-11-16）

**结论：本地专项PASS；不是全仓、远端、集群或产品发布验收。**沿用已确认rev.1 §3.3与B4.3，不改生产锁函数、默认TTL、Lua、依赖、CI或已有服务，不推进其他治理范围。

[完整分项/来源/保全摘要](evidence/test-governance-b4.3-2026-11-16/summary.json) · [修改前源码与文档、原始失败和通过输出、当前实现及变异副本](evidence/test-governance-b4.3-2026-11-16/originals.tar) · [逐成员SHA台账](evidence/test-governance-b4.3-2026-11-16/ledger.json) · [文档/本地可达性复核](evidence/test-governance-b4.3-2026-11-16/checks.json)。已有证据不覆盖；生成凭据与私有redis.conf不入归档。

### 6.1 先核清工具与缺口

tests/test\_single\_task\_lock.py原5条Fake Redis用例保持原字节，承担快速函数/单节点旁路回归；Fake.set不实现EX时间推进，eval按预设比较删除，故无法证明真实TTL或生产Lua可执行。backend\_test\_resources已有Redis独立实例分配和认证客户端，未有完整业务专项；verify\_backend\_contracts的redis selector原为NOT\_RUN。现有生产acquire\_task\_lock/release\_task\_lock/single\_task已具备SET NX EX、token比较Lua及finally释放，不据此认定产品算法有新Bug。

最小实施为scripts/verify\_redis\_backend.py及tests/test\_backend\_redis\_contracts.py，并接入已有runner的redis分支。未新建通用框架，不重写Fake单测、不改其他后端判定或生命周期入口。已读取生产函数、当前redis-py的CLIENT ID和ConnectionPool.disconnect实现，连接/关闭均按实际API使用。

### 6.2 资源与真实性

仅本次分配的redis:6-alpine实例；本地镜像预检、禁止pull、随机凭据、127.0.0.1动态端口。驱动创建前核分配能力/daemon/容器ID/镜像/标签/映射，连接后用Redis run\_id和本次哨兵确认。两个独立连接池/实际CLIENT ID区分竞争者。生产single\_task只将配置接到本次实例，池工厂仍创建真实Redis连接并在退出时disconnect；不以Fake Redis代替生产Lua。没有FLUSHALL/FLUSHDB、共享实例扫描或外部服务停止操作。

真实环境Redis 6.2.19、redis-py 3.5.3；镜像摘要、实际端口、服务run\_id与精确容器ID均在原件。默认生产TTL不改；函数专项用已有参数设置短TTL，并用单调时钟、有界轮询观察实际过期。单节点旁路继续由原单测覆盖；装饰器异常路径抛出同一受控异常，确认finally删除锁且异常未被吞掉。stderr中的execution scope failed/ProbeFailure为这条必需异常场景的预期原始输出，不消音、不算遗漏失败。

### 6.3 通过、失败和未验证

| 项目 | 状态 | 具体断言与边界 |
| --- | --- | --- |
| 定向回归 | PASS：84条、0失败/0跳过 | 新增10条Redis校准，加既有B4资源、MySQL护栏、SQLite消费者与锁相关测试；不是全仓。unit日志末尾的runner FAIL是缺场景负控的预期子调用，unittest整体OK。 |
| contention | PASS | 单进程内两个独立真实连接同时抢同一键，只有一个成功，持有者值未变，实际PTTL正且有界。 |
| ttl\_successor | PASS | 先观察原键实际消失，再获取不同新token；旧token Lua返回0且后继锁保留。 |
| token\_release | PASS | 错token返回0、原锁保留；正确token返回1、锁消失；可再次获取不同token并正确释放。 |
| decorator\_suppression / success / exception | 各PASS | 锁占用时函数零进入且原锁保留；正常返回及抛同一异常后锁均释放，函数体内确认锁已存在。 |
| mutation\_controls | PASS | 临时生产源码副本去NX后两者均成功，被redis\_nx\_exclusivity拒绝；去token比较后旧token删除新锁，被redis\_successor\_token\_preserved拒绝。同一观察在关闭对应检查时放行。原工作区产品字节未改。 |
| 连接错误/判定器校准 | PASS（单元注入） | 无关ConnectionError和错误失败原因不能计为变异检出；不是主动断网/容灾实测。 |
| 来源与清理 | PASS | 最终真实轮exit 0；全部源码SHA/执行位前后相同；所有真实连接池关闭、本次精确容器删除、拥有目录清理成功。 |
| 首次环境准备 | ERROR（保留） | redis-first在创建前image inspect报告No such image，container\_id为null，cleanup PASS；随后只读同名镜像查询返回已有摘要。具体环境波动原因未证明，未以重试成功覆盖错误，未下载镜像或重启Docker。 |
| 全仓版本门禁 | FAIL（既有，未豁免） | Unreleased残留仍按原规则阻断，不搬入正式版本、不改阈值。其余文档结果以checks.json实测为准。 |
| B4.4 / 远端Actions | 本批NOT\_RUN | 本批不操作其他生命周期；远端按用户要求不连接GitHub。 |
| 续租/长任务超TTL/HA/容灾 | NOT\_RUN（范围外） | 本批证明单实例锁契约，不把结论扩大为分布式容灾或长任务互斥保证。 |

```
.venv-py311/bin/python -m unittest tests.test_backend_redis_contracts tests.test_single_task_lock tests.test_backend_test_resources tests.test_backend_mysql_contracts -v
.venv-py311/bin/python scripts/verify_backend_contracts.py --backend redis --output-dir .artifacts/b4-redis-review-new-empty
```

新/空目录，实际本轮完整argv/cwd/退出码与stdout/stderr另有原件。文档无需登录；纯测试工具改动保持本地既有服务，登录页和文档HTTP及开发库表只读复核见checks.json。不要求重拍B3截图。

### 6.4 七要素复盘

1. **定位：**test\_single\_task\_lock的Fake边界与runner原redis未实施分支；生产三锁入口已读取，原Lua不改。
2. **行为根因：**快速单测以预设set/eval行为隔离外部依赖，本身合理；交付保证此前缺独立真实后端层，不能用Fake全绿代替TTL、原子命令和脚本的真实执行。
3. **测试漏洞：**没有实际时间推进、两个物理连接竞争与生产Lua；既有覆盖不检查真实装饰器成功/异常后的锁状态，也未校准去NX/去token检查能否被专项判定。
4. **修复：**复用已有拥有实例控制器，新增七场景真实专项和选择分支；连接前拒绝无拥有实例；生产源码副本单点变异，正式源码和原单测保留。没有借验证修改产品策略。
5. **防护测试：**TestRedisOwnership覆盖缺/错后端/未分配目标零初始化及关闭准入后能到下一阶段；TestRedisOracle覆盖正控、目标负控、关闭检查、无关网络错误、错误原因及缺/重复/未运行场景；CLI部分矩阵必需返回非零。真实执行另有独立原件。
6. **同类排查：**锁的两函数与装饰器三路径均核查，Fake原5条不删；本批只新增Redis分支，既有B4相关消费者定向回归，不扩大到集群、B4.4或产品锁续租。
7. **预防方案：**新增tests/test\_backend\_redis\_contracts.py进入既有unittest discovery；实际调用判定器及runner，保证无关异常不冒充负控、单一场景不冒充完整后端通过。上述命令可复验；REDIS\_SCENES完整性继续使用已有validate\_complete，源码变化和资源清理错误仍阻断，运行结果分层登记。

## 7. B4.4 本地生命周期专项（2026-11-16）

**本次授权范围PASS：44个生命周期场景、136条定向回归、资源清理通过；不代表三个完整验收入口全量通过。**用户明确要求安装与根Dockerfile未验项单列。本批不连接GitHub、不构建/拉取镜像、不重启已有服务、不改产品Python/模板、依赖或CI，不扩大治理范围。

[逐项结果/来源/保全摘要](evidence/test-governance-b4.4-2026-11-16/summary.json) · 内部保全原件 originals.tar.gz（SHA-256 ac72f6a4e99be53653fc374d1f08d4a6931f07b497ed802114da806cd00a5274，可从原本地提交 37bd737 同路径恢复） · [归档逐成员SHA](evidence/test-governance-b4.4-2026-11-16/ledger.json) · [文档与本地复核](evidence/test-governance-b4.4-2026-11-16/checks.json)。既有证据不覆盖；生成配置、测试密码/Token不归档，源码输入不复制开发配置/数据库。

### 7.1 三入口与独立报告的事实对齐

verify\_all.sh、verify\_golden\_path.sh、verify\_docker\_compose.sh在独立工作中已改成只读选择解释器并exec同一控制器；本批保持三包装原字节，不重做旧迁移。已复用私有白名单源码、nonce/inode、直接Popen句柄、SQLite迁移/真实工厂、初始启动和双次重启、精确HTTP判定以及daemon/镜像/容器/挂载复核。独立报告的旧37项定向回归与源码变化时74个HTTP场景并不构成最终整项验收，本批不倒写成已完成。

实际剩余缺口是日志丢弃、取消可被信号掩码/I/O错误处理吞掉、已知容器ID被标签查询覆盖，以及真实故障/并发/容器取消矩阵未齐。本批新增两个显式生命周期校准模块，复用既有九个进程场景，不新建通用框架；默认unittest不启动Docker。既有安装、Framework pins、根镜像/生产启动、独立live浏览器义务继续由原报告分别记录。

### 7.2 修复和证据边界

- **脱敏留存：**stdout/stderr经pipe在内存中替换已登记的配置/环境凭据后才写入0600私有日志；清理前导出。读写/排空失败不能PASS。Docker诊断与日志同样脱敏，日志失败仍尝试精确清理。原始错误不被cleanup覆盖。
- **信号：**父进程在登记创建时仍屏蔽INT/TERM；子进程启动器在exec目标前解除继承的屏蔽，exec保持原PID/创建句柄。控制器改用AcceptanceCancelled(BaseException)，防止HTTP库把InterruptedError包装成连接错误；实际INT/TERM必须退出130/143，不能拿退出0/2抵扣。
- **身份：**已知容器ID不允许被后续标签查询替换；仅创建回执未知时按本run/daemon/镜像/名称/挂载核实。直接Docker与Compose均禁止拉取；不执行默认项目down或按端口kill。
- **持久记录：**创建前写并fsync非敏感身份收据，记录计划、真实PID/ID、清理意图与结果；输出先保存原分配目录位置。收据不是自动认领旧目录/容器的能力。即使日志/收据写入失败，仍尝试停止原句柄子进程，并记录非PASS。
- **来源：**第二轮38项虽通过，外部文档并发修改仍触发source\_changed、整体ERROR。最终使用本地冻结白名单副本，保留原HEAD/dirty及每个输入字节/执行位；实际运行source\_kind为extracted\_source，原Git工作区映射单独存档，不新建commit、不伪装clean或已发布。完整源码检查未关闭。单测导入用公开CI内存配置，未复制开发conf。

### 7.3 通过、失败与未验证

| 项 | 结果 | 实际覆盖和限制 |
| --- | --- | --- |
| 定向单元/判定回归 | PASS：136，0失败/0跳过 | 资源/日志/信号/矩阵、已有B4后端保护、live判定及单界面契约；不是全仓discovery。 |
| 真实进程与入口 | PASS：17场景 | 原九场景；实际三入口创建前拒绝；黄金路径与all显式golden profile并发且目录/PID隔离；自建占用端口产生真实EADDRINUSE而哨兵存活；异常子进程17；INT/TERM在初始化、就绪、重启阶段；原配置/SQLite字节与权限/PID哨兵保留。 |
| 真实Docker/Compose | PASS：27场景 | 两传输创建/重启、空任务表/业务哨兵持久、原能力keeper保留后清理；已有名称拒绝、创建回执丢失恢复、错误ID/预期daemon拒绝、进程内context环境变化仍固定原daemon；实际退出17、真实不就绪超时；创建效果已发生但回执未返回、就绪、重启三个阶段的INT/TERM；外部默认项目标签哨兵及文件保留；外部容器附着时不删网络，明确解除本测试附着后只清本run网络。 |
| 原因特异与清理 | PASS | 正常、受控失败、取消与清理失败分别断言退出码/原因/阶段/外部副作用；错误ID、rm失败和daemon不匹配含明确注入，运行对象/daemon真实。实际daemon全局切换没有执行。负控宏场景PASS只表示按预期捕获失败，不把子控制器的ERROR/cleanup ERROR改写为业务成功。 |
| 来源/资源 | PASS | 最终冻结来源检查通过，退出0、主失败为空、cleanup PASS；44场景唯一完整。所有本run工作区和容器回收，外部哨兵由其自己的原始创建能力最后清理。SIGKILL不承诺靠trap清理。 |
| 实际Compose完整入口 | NOT\_RUN，退出2（原样保留） | 真实创建/重启/HTTP与清理通过，但compose.root\_dockerfile\_installation仍required且NOT\_RUN，原因runtime\_image\_is\_not\_current\_root\_build。生命周期宏场景验证它保持阻断，不将其算安装或根镜像通过。 |
| 新安装/根Dockerfile/生产矩阵 | NOT\_RUN | 未运行离线新venv/wheelhouse、当前根镜像新构建、生产命令及pins/扩展依赖完整矩阵；默认全量入口不由显式golden或生命周期profile代签。 |
| 历史失败 | 保留FAIL/ERROR | 首轮信号被继承屏蔽而退出0；第二轮外部文档漂移；后续HTTP将取消转成ConnectionError、退出2；各轮已有原始输出和输入证据保留；首轮未留完整冻结输入包，仅有源码清单、修改前基线和输出，不补造完整快照。单测夹具缺元数据/路径别名及依赖可变全仓的失败也保留，修正夹具而非放宽资源守卫。 |
| 全仓版本门禁 | FAIL（既有） | Unreleased残留仍按原规则阻断，未挪入正式版本、未豁免；其他检查以checks.json为准。 |
| 远端/其他未验 | NOT\_RUN | 按用户要求不连接GitHub；未执行SIGKILL后恢复CLI、真实跨daemon迁移或任意故障组合，不用收据自动接管旧对象。独立S2浏览器状态不由B4.4代签。 |

44是生命周期宏场景计数（17进程/入口＋27容器），136是定向单测计数，两者不相加。创建取消的注入点明确为daemon已创建对象、创建回执返回前；故障超时仅对刻意不就绪的私有夹具缩短，正常容器就绪门限仍为90秒，未提供放宽参数。当前产品源码、历史证据、workflow保全结果详摘要，非声称整个工作区无其他改动。

```
.venv-py311/bin/python -m unittest tests.test_b44_lifecycle_contracts tests.test_acceptance_resources tests.test_acceptance_lifecycle -v
# 输出须新/空；显式指定已有运行时ID，不构建/拉取
.venv-py311/bin/python scripts/verify_backend_contracts.py --backend lifecycle --runtime-image sha256:ddca358a4ae4b8cb954dd1cec25002dc460363bc31fbe244024c0c246a744f34 --output-dir .artifacts/b44-review-new-empty
```

该镜像只是当前源码的运行载体，不表示根Dockerfile验证，也不修改B3截图。缺运行时、缺场景、源变化、清理错误仍非零；实际最终argv/cwd/解释器与冻结来源见归档。第三轮命令记录曾误将原工作区写为cwd，已以独立勘误记录实际冻结cwd，原记录不覆盖。

### 7.4 七要素复盘

1. **定位：**OwnedWorkspace.spawn/stop/close、OwnedContainer.reconcile/\_call/create及控制器取消/finally；三个shell入口本身已安全委托，保持原字节。
2. **行为根因：**保护父登记的pthread信号掩码被子进程继承；以InterruptedError作取消控制流又被网络库当普通I/O故障；DEVNULL牺牲诊断；标签恢复没有区别“回执未知”与“已有不可替换ID”；直接创建缺显式pull限制；拥有登记仅在内存，缺创建前持久收据。
3. **测试漏洞：**旧模拟直接raise InterruptedError可测到控制器分支，却看不到真实OS信号继承和HTTP库包装；未校准日志写入前脱敏、分段输出、排空失败、取消PID保持和已知ID不可替换。旧单元读取整个可变工作区也会被其他文档改动干扰，已改专用最小源码夹具，来源变化门禁不改。
4. **修复：**原PID exec前恢复子掩码、专用BaseException取消、脱敏管道和清理前导出、不可替换已知ID、显式禁止拉取、先fsync收据后动作。日志异常仍尝试精确清理；主错、取消码、日志错和cleanup错分列。未改产品或人工启动/停止策略。
5. **防护测试：**TestOwnedChildLogs实跑两信号与PID、分段秘密输出、创建前收据和日志/收据失败；TestLifecycleMatrix校准HTTP不能吞取消、缺/重复/NOT\_RUN矩阵拒绝、已知ID不替换、日志失败不跳过清理和create显式pull=never。真实进程/容器只由显式入口运行，不进默认Docker discovery。
6. **同类排查：**三入口及已有第四DockerMac包装只读委托保护保留；进程与容器取消、回执丢失、并发、故障、清理和外部哨兵均检查；原测试断言保留，source检查未关闭。安装/根镜像/SIGKILL恢复等限制单列，不恢复旧默认目标或全局清理路径。
7. **预防方案：**新增tests/test\_b44\_lifecycle\_contracts.py与TestOwnedChildLogs进入既有discovery；完整44项由LOCAL\_REQUIRED/CONTAINER\_REQUIRED精确校验；上方命令可重现。创建收据、脱敏日志和源码输入成为每轮可回读证据，取消必须130/143，未知原因不能用任意非零或缺前置抵扣。

### 7.5 本地收尾复核（2026-11-17）

本次复核归档、文档与本地环境，不重复真实生命周期矩阵、不安装依赖、不构建根镜像、不连接GitHub、不重启已有服务。初次浏览器访问被拒绝，经status与端口监听核查，5001和5860均未运行；随后仅启动本地5001，显式关闭调度器，未停止或重启既有服务。44/136仍对应2026-11-16的最终冻结运行，不能写成本日重新执行。原始归档及逐成员SHA以§7链接为准；本次复核、修改前文档与最终文档快照另存[收尾结果](evidence/test-governance-b4.4-2026-11-16/closeout-20261117/results.json)和[补充归档台账](evidence/test-governance-b4.4-2026-11-16/closeout-20261117/validation-ledger.json)，不覆盖原件。

前轮13组检查中12组PASS，版本检查FAIL（Unreleased尚有未发布内容），原始checks.json保留；本日实际复核结果及命令见收尾结果。版本门禁失败不通过删除发布记录或假称已发布消除。实际Compose完整入口仍NOT\_RUN/退出2，安装/离线新venv/wheelhouse、当前根Dockerfile新构建及生产依赖/pins矩阵继续独立待验；独立S1–S4整体未签收。

复验无需登录：打开本页HTML和Markdown，定位§7.3的PASS/FAIL/NOT\_RUN，再读取收尾结果与台账；期望文档200且服务字节与落盘一致，原始归档Range读取206，开发库只读表结构完整。本次新启动的5001保持运行供复验；此前未运行不改写为一直可用。启动脚本报告业务表已就绪、无需迁移；不以此代替安装或根镜像验证。

### 7.6 剩余步骤与必要性评估（2026-11-17）

**建议：本次B4.4生命周期专项停止重复验证；保留未验清单，把后续工作限定为已有独立验收承诺的补证与必要实现。**未验不是已知产品Bug，也不等于可以取消门禁。当前专项PASS与完整安装/部署验收未完成可以同时成立。本节是评估建议，不改变已确认设计、必需场景或验收状态。

1. **优先核清独立S2证据，必要时补一轮真实验证：**独立报告仍写“正式验证结果待最终填入”，B4.4的136条回归不能证明四主体真实浏览器及Web/API负控在同一最终来源上通过。先核原始结果、源码SHA、角色断言、截图和cleanup；证据完整且来源匹配则引用签收，缺口才补跑专用拥有服务的live-contract。这是测试工具真实性验收，不是重做B3的12页视觉确认，不新增产品截图基线。必要性高，但不阻断已完成的生命周期专项；不在本次评估中签收S2。
2. **发布或宣称“新安装可用”前必须做一次私有新环境安装：**当前installation在缺wheelhouse时明确NOT\_RUN；有包时会新建venv，离线安装requirements-core并验证bootstrap、解释器选择和Flask CLI。现有共享venv运行成功不能证明依赖齐全或安装流程有效。先核当前平台/解释器的离线包是否完整，再执行已有local入口；缺包如实阻断，不反复跑相同缺前置命令，不改共享venv。一次平台验收不能冒称所有支持解释器都通过；其他平台/解释器仍分别记录，按原部署契约验收，不扩大本次专项。
3. **容器发布前必须补根Dockerfile生产矩阵，但先补齐验证实现：**verify\_acceptance当前image/compose分支即使OwnedImage.build成功，也无条件追加required的root\_dockerfile\_installation=NOT\_RUN；不用runtime-image时原因为production\_command\_and\_pins\_matrix\_pending。故“只重新构建”无法闭环，需按既有承诺明确生产命令、Framework pins、扩展依赖和根镜像来源的断言及证据，再在拥有资源上构建/运行。Dockerfile自身会apt/PPA及调用生产安装，已有B3运行时不等价，源码mount下生命周期PASS也不抵扣。先评审具体差量验收方案，再实施；如涉及安装脚本或Dockerfile产品行为变化，须另行设计确认。禁止直接把NOT\_RUN改成PASS。是否立即做取决于近期是否需要容器交付；不做时完整入口继续非零。
4. **版本门禁在发布前处理，现阶段保留FAIL：**已发布与未发布内容必须按真实发布状态归位；本地治理收尾不构成发布。不要清空Unreleased、搬入正式版本或改阈值来换绿。当前失败不证明生命周期逻辑错误，但阻止把整个发布验收宣称为通过。
5. **SIGKILL后的显式恢复能力可后置，但不能视为已完成：**原B4设计§3.4要求持久拥有记录并显式核对恢复。当前收据已落盘，恢复CLI尚未实现；INT/TERM通过不能证明不可捕获终止后的自动回收。风险是留下本run资源，应保留现场并人工逐项核实，禁止按名称/旧marker自动认领。若要承诺强杀后可恢复，必须补单run身份核验、外部哨兵保护及真实强杀回归；暂不承诺时记为剩余能力，不因本节建议删除既有义务。
6. **无需本轮推进：**GitHub/远端Actions继续按用户禁令NOT\_RUN；真实跨daemon迁移、任意故障组合与全平台全组合不是本次专项签收的新增前提。保留边界，不新建通用恢复框架、平行CI或治理批次。不重复B3画面确认，不重复没有源码变化的44项生命周期全矩阵。

**建议执行顺序：**先用现有证据核清S2并列出精确缺口 → 若需新安装交付，准备离线前置并单独验收 → 若需容器交付，先补根镜像生产矩阵的具体差量设计，再实施和真实构建 → 发布前处理真实版本归属。SIGKILL恢复单独排期。每项只有实际证据满足才更新状态；本建议不授权网络下载、GitHub连接或扩大产品改动。

**代码依据：**scripts/verify\_acceptance.py的installation、browser\_contract、main的image/compose分支；根Dockerfile；已确认B4设计§3.4/§5及独立验收设计§7。已逐段读取实现，未凭旧报告推断API。最新文档检查命令/退出码另存[本节检查记录](evidence/test-governance-b4.4-2026-11-16/remaining-assessment-20261117/checks.json)。本轮仅文档评估，未新增业务或容器验证结论。

[Markdown版](test-governance-b4-delivery-2026-11-13.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
