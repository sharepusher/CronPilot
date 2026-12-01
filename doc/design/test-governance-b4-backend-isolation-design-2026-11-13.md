# 测试治理B4：真实后端与资源清理边界设计

> HTML 版：[test-governance-b4-backend-isolation-design-2026-11-13.html](test-governance-b4-backend-isolation-design-2026-11-13.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 测试治理B4：真实后端与资源清理边界设计

rev.6 · 2026-11-16 · **用户已明确确认rev.1，授权B4.1–B4.4分批实施；B4.1已验证，其余以验收报告实际状态为准，不连接GitHub。**

**建议确认范围：**按下文四个小批补足资源身份、真实后端判定和清理所有权。复用已有有效测试，不另建全量测试框架；不改产品业务、依赖版本、CI、B3截图或B5归档治理。确认前不写实现代码、不启动MySQL/Redis容器、不运行有资源风险的旧验收脚本。

## 版本记录

rev.6：已确认B4.4当前范围完成；44项真实生命周期、136条定向回归、清理通过；安装和根Dockerfile未验义务不变。专用取消异常、子掩码恢复、写入前脱敏及不可替换身份/持久收据的实现和原失败见报告§7。

rev.5：沿用已确认rev.1完成B4.3，真实生产Redis函数/Lua、TTL、装饰器与临时副本双变异校准通过，来源/清理PASS；84条定向回归通过。只新增专项及runner redis接线，不改产品/依赖/CI，不推进B4.4。

rev.4：同一确认范围下，B4.2最终真实MySQL六场景、TLS正反控和清理通过；修复插件查询的百分号参数化问题，74条定向回归通过，最终实例来源记录保留、源码前后稳定。历史rev.3阻断记录保留；无产品/CI/依赖变更，未推进B4.3/B4.4。

rev.3：沿用已确认rev.1范围登记B4.2六工具实现；MySQL使用拥有实例CA的TLS（CERT\_REQUIRED，自动证书无loopback SAN时由实例身份固定目标），工作账号REQUIRE SSL，子进程私有委托及六场景判定均见验收报告§4。已核读backend\_test\_resources、SQLAlchemy MySQL连接参数和PyMySQL证书上下文实现；本地校准通过，真实后端仍被Docker引擎故障阻断，未签收。以下原设计阶段计划不作为完成声明。

rev.2：登记用户对rev.1的明确确认；设计方案与范围不变。B4.1实现、七要素复盘及原始证据见[分批验收报告](../qa/test-governance-b4-delivery-2026-11-13.html)。后续章节的planned与待确认表述保留原设计阶段语境，当前实施状态以报告为准。

rev.1：依据现有代码评估原B4“真后端和清理边界”的准确性、合理性与必要性，明确复用项、实际缺口、分批、资源准入、可执行验收及证据保全。本文为本轮首次设计，不表示新门禁或真实后端验证已完成。

## 交付契约矩阵

| 对象／调用方 | 资源与认证边界 | 身份、缺失与失败 | 验收与交付 |
| --- | --- | --- | --- |
| SQLite持久化／JobStore实验 | 本次新建私有临时目录；独立文件和连接；全局暂停的专用调度器 | 连接前确认规范化路径、目录run标记、非符号链接和非开发库；资源不匹配即拒绝 | 跨连接、重开、锁与原始异常分开；实际JobStore不冒称任务执行或业务端到端 |
| MySQL现有验证器 | 本次拥有的独立本地实例；随机凭据与库名；只接受控制器交接的资源 | 连接前验证创建记录、容器ID/归属、回环端口映射；连接后才核服务身份、库和哨兵；名称前缀不是实例所有权 | 生产服务真实SQL和独立物理连接；正常、失败、探针负控均可追溯 |
| Redis锁专项 | 本次拥有的独立本地Redis；随机凭据和任务键；生产锁函数与Lua真实执行 | 先核实例身份再连接；无Redis为NOT\_RUN，不转Fake PASS | NX互斥、过期后继锁、错误token、装饰器释放；不宣称长任务续租或多节点容灾 |
| 脚本生命周期 | 本次影子工作区、配置/数据目录、子进程和Compose项目 | 创建前登记清理；只清理创建成功且再次核对身份的资源；取消/清理失败独立记账 | 外部哨兵服务/容器和文件不变；不得按端口杀进程或无项目限定执行down |
| 结果与文档 | 本地新/空输出目录；凭据不写文档和命令日志 | 逐项PASS/FAIL/NOT\_RUN/ERROR及清理状态；缺工具/镜像、场景缺失均非通过 | 命令、源SHA/模式、环境、探针和原始输出；HTML+Markdown；不连接GitHub |

## 1. 评估结论：方向正确，按真实缺口收敛

**准确性：**[父设计](test-governance-process-design-2026-11-11.html)要求对迁移、锁、Redis及清理按风险补真实后端，方向正确。现有内存SQLite、Fake Redis、真实文件SQLite、真实MySQL工具承担不同保证；不能因为统一runner通过，就声称外部后端和资源生命周期已验证。

**合理性：**已有SQLite多进程竞争、MySQL用户编辑锁释放矩阵和原因特异校准，不应重写。应保留其断言，增加资源准入、独立运行和证据关联；将缺少的真实Redis执行补齐。共享能力只处理本次资源，不再建立另一套业务测试DSL、规范体系或CI矩阵。

**必要性：**优先修资源入口和退出清理，因为它们可能影响用户服务；其次补真实Redis及真实JobStore。数据库专项限于现有受影响能力，不做所有模型×所有数据库的组合测试，不引入性能基准、故障集群或新产品语义。

## 2. 问题、代码依据与根因

已读取29份相关源文件并保存字节快照、SHA及Python定义行号，见[源码定位清单](../qa/evidence/test-governance-b4-design-2026-11-13/reviewed-sources.json)及[审查源快照](../qa/evidence/test-governance-b4-design-2026-11-13/reviewed-sources.tar)。下列为代码事实和能力边界，不是本轮真实后端执行结果。

| 项／必要性 | 现有代码事实 | 准确判断与最小方案 |
| --- | --- | --- |
| R1 MySQL准入／高 | `verify_task_tag_delete_mysql.py:main`、`verify_cron_edit_noop_mysql.py:verify`、`verify_w2_fresh_read.py:main`、`verify_paused_jobstore_w0.py:main`和`verify_w2_lock_calibration.py:main`默认使用固定本地端口。多处有随机库名及created标志后才删库，已有保护应保留。 | 随机库名保护库冲突，不能证明连接的是自建实例。改成显式拥有资源交接，连接前拒绝未拥有目标；取消默认固定端口写入路径。不将当前脚本描述成“完全无隔离”。 |
| R2 已有MySQL精细探针／复用 | `verify_user_edit_transaction_mysql.py:assert_isolated_database`校验精确库名前缀；`prepare_empty_schema`拒绝非空表/视图及库不匹配；`LockProbe`只把1205识别为阻塞，核对行，恢复会话超时；`measure_service_exit`在请求/Session清理前观察。 | 这些业务和探针断言有价值，保留。缺口是连接前实例所有权，不是重新实现行锁验证。网络错误、死锁、权限错误不能充当锁等待或锁释放成功。 |
| R3 Redis真实性／高 | `test_single_task_lock.py:_FakeRedis`保留键值，但没有真实TTL，eval按预设逻辑模拟，未运行生产Lua。`app/common/functions.py:acquire_task_lock/release_task_lock/single_task`实际使用SET NX EX、token比较Lua和finally释放。 | 已有快速单测保留；其通过不能验证Redis命令、脚本和过期行为。新增最小真实Redis专项，不改生产TTL、Lua或装饰器行为。 |
| R4 SQLite／JobStore／中 | `verify_user_edit_sqlite_boundary.py`已有独立进程、物理写锁与正反控；`test_cron_persistence.py`使用真实文件SQLite但替换scheduler；`test_scheduler_db.py`手建表读取ID，并非序列化JobStore。`verify_paused_jobstore_w0.py:experiment`已有真实暂停/重开/丢失确认机制实验，但main也会连接默认MySQL。 | 保留SQLite业务测试和已有机制实验。提供可单独执行的SQLite/JobStore路径，不因只要SQLite就顺带连接MySQL；真实JobStore只证明持久化机制，不证明真实触发或所有调度行为。 |
| R5 初始化失败清理／中 | `tests/integration_base.py:PersistentDBTestCase`先创建临时文件，再建表/seed，清理只放tearDownClass；未显式dispose引擎。 | setUpClass失败时tearDownClass不会承担清理。保留夹具语义，在分配前后及时登记class cleanup，覆盖建表/seed中途失败，先关闭Session/引擎/句柄再清理自建文件。 |
| R6 脚本生命周期／高 | `verify_all.sh:verify_all_cleanup`无论是否创建都可能stop\_local及compose down；`verify_golden_path.sh`改根conf并restart、退出时stop\_local；`verify_docker_compose.sh`写根conf、挂根datas并使用默认Compose项目。`stop_local.sh`经`process.sh:cronpilot_stop_listen_port`按监听端口发信号。 | 只加finally或换随机端口不足。测试入口须先进入拥有工作区，启动、重启、退出全链路都使用本次进程/容器身份；不得先重启外部服务再声称退出清理安全。 |

**行为层根因：**旧验证器把“本地地址/随机库名”当作完整授权，把“退出时尽量恢复”当作生命周期所有权；同时替身与真实后端的保证缺少明确区分。B4修正的是测试资源契约和判定边界，不能凭这些事实推断产品事务、锁算法或调度器现在存在新的业务Bug。

## 3. 方案与API假设核对

### 3.1 统一资源交接，但不重做B3

拟新增一个轻量本地控制入口和资源上下文（名称见§5，均为planned）。SQLite用新建私有目录；MySQL/Redis仅用控制器本次创建的独立本地容器，不接受任意URL、已有固定端口服务或仅“名称看似测试库”的目标。默认不下载镜像、不自动安装依赖；缺少本地镜像/运行时则明确NOT\_RUN、非零并列出原因。镜像ID、实际服务/客户端版本在实施时记录；本轮未查询Docker、未启动实例，不预填环境可用或后端已通过。

资源分配之前登记run\_id、规范化根目录、拟建对象及清理处理动作；创建成功后记录实际容器ID、运行标记、Docker上下文、回环临时端口及创建句柄。先通过这些外部身份核验，再允许驱动连接；连接后核数据库/服务与本次哨兵。不把“连上数据库后再检查”写成连接前防护。MySQL应用账号限定本次库，管理凭据仅由拥有实例控制器使用；Redis使用本次随机凭据。凭据不进入URL回显、报告或上传产物，证据只保留脱敏身份。

对子进程只传显式资源交接，不从开发conf取默认数据库。旧工具直跑时缺拥有证明应拒绝；原URL格式、非空库、精确库名及探针校准继续保留。MySQL DDL可能隐式提交，不能依赖rollback还原建表；由独立实例控制器负责最终释放。库创建未成功或身份改变时不得DROP；清理连接前同样核对拥有实例。需要断开连接的既有机制实验，只能针对本次独立实例中由自建工作进程明确交接的物理连接ID。

### 3.2 SQLite与真实JobStore的保证

SQLite沿用既有业务矩阵和journal模式校准；新入口只补路径准入与初始化失败清理，不复制用户编辑业务测试。JobStore沿用既有暂停、替换、重开和“已写入但调用抛错”的机制断言；专用调度器始终全局暂停，改用独立可序列化无外联测试任务，验证执行计数为零。重新打开后核作业ID、触发配置与暂停状态；不能用手工SELECT表行替代JobStore反序列化和重开观察。

**API已核对：**已读取当前安装的SQLAlchemyJobStore.start，实际会建表；因此资源身份必须在启动JobStore之前确认。shutdown会dispose其engine，因此观察重开要用新JobStore/连接。已读取unittest.TestCase.addClassCleanup：即使setUpClass失败也执行，故适合补当前持久化基类的失败清理。已读取项目CuBackgroundScheduler、已有experiment及数据库读取函数；不采用未验证的scheduler调用假设，不测试真实HTTP触发，不改产品\_process\_jobs或事务顺序。

### 3.3 Redis只补真实执行差距

直接调用已读取的生产acquire\_task\_lock/release\_task\_lock：独立客户端同时争同一任务键只能有一个持有者；核实际TTL存在且有界；用该函数已提供的ttl\_seconds参数构造短时过期测试，不改生产默认值。采用单调时钟、有上限轮询，并观察原token消失、新token获得；旧token释放必须返回0且新锁仍在。正确token释放和释放后再获取作正控。用真实Redis连接跑single\_task包装的无外联函数，验证锁已占用时不进入函数、成功/抛异常后正确释放；单节点旁路继续由原单测覆盖。

关键负控在临时测试副本故意去掉NX或token比较，要求互斥/后继锁用例对应失败，再关闭该检查确认能放过对应变异；无关网络异常必须ERROR，不能作为变异被检出。负控不修改产品工作区。禁止FLUSHALL/FLUSHDB或扫描删除共享实例；最终只销毁本次实例。长任务超过TTL后的续租、自动重试、Redis高可用不在B4范围。

### 3.4 生命周期必须覆盖启动到取消

三个verify入口在任何改配置、建目录、启动或停止服务之前，必须取得本次拥有影子工作区和资源登记。根工作区的conf、datas、PID文件不作为验证输出；复制必要源码时保留执行位，不复制开发数据库、凭据或历史运行日志。Compose使用本次项目名、配置和数据路径，按精确ID/标签核对后清理，不调用默认项目down。普通子进程以Popen创建句柄、启动身份及拥有目录核对，不把端口PID查询结果当可杀对象；重启仅关闭并重建该子进程。

人工启动/停止命令的既有行为不在本轮改变。若现有子脚本只能依靠全局端口kill完成重启，验收入口应改走拥有进程的路径，而不是复用危险路径再补清理。对无法限定在本轮白名单内的子调用，先拒绝并报告，不为跑通而改更多部署命令。

在失败前先保存结果、stderr和脱敏资源清单，再清理自建对象；初始化失败、就绪超时、子进程异常、SIGINT/SIGTERM都要覆盖。SIGKILL无法依靠trap保证清理，应事先持久保存拥有记录；恢复时仅显式核对该run的资源，不做全局扫描/清理。清理失败独立ERROR，不能覆盖原失败，也不能把场景PASS当整个批次PASS。外部哨兵服务、文件和容器只由测试自建并扮演“非本run资源”，证明不会误清理；不拿用户真实服务做破坏性负控。

## 4. 范围、复用与备选取舍

| 范围 | 路径／决策 |
| --- | --- |
| 拟新增，待确认 | `scripts/backend_test_resources.py`：拥有资源和清理；`scripts/verify_backend_contracts.py`：本地分项入口与结果。测试限定资源守卫、真实后端契约、生命周期三个模块，不创建新的通用框架。 |
| 拟最小修改 | `tests/integration_base.py`失败清理；六个既有MySQL/JobStore工具：user\_edit\_transaction、task\_tag\_delete、cron\_edit\_noop、w2\_fresh\_read、w2\_lock\_calibration、paused\_jobstore\_w0；三个verify shell入口：all、golden\_path、docker\_compose。修改仅限显式目标、后端可单独选、拥有启动/重启/清理和结果输出。 |
| 保持并复用 | 现有用户编辑SQLite业务矩阵、MySQL锁释放/回滚/范围外保留断言及负控；Redis快速单测；B3 runner和CI原门禁。不会删掉旧有效测试、跳过真后端失败或降低锁/像素阈值。 |
| 迁移验证边界 | 只在本次隔离库复用已有edit\_revision补列验证，沿用生产迁移函数，不改生产字段。该字段表达任务编辑并发修订；测试删列仅构造旧schema再补列，没有替代结构，删列瞬间只发生在可丢弃fixture，不对用户数据执行，也不据此提出产品字段删除/合并。 |
| 不纳入 | 产品业务与权限、迁移算法、数据库字段模型、依赖升级、所有脚本普查改写、MySQL/Redis集群与压测、UI和浏览器重拍、截图可信基线、GitHub/CI配置和远端执行、发布、B5历史归档治理。 |

备选一：只增加文档提示。成本低，但不能阻止固定端口/退出清理误操作，不推荐。备选二：允许任意外部专用库再校验名字。接入方便，但无法在连接前证明实例所有权，且断链实验会扩大影响，不选作默认路径。推荐独立拥有实例；SQLite独立通过与MySQL/Redis缺环境可分别记录，但全部B4签收必须所需专项实际PASS，不用NOT\_RUN抵扣。

**无前端可见产品变更，Before/After产品页面对比不适用。**本轮交付只有设计与审查证据；上述实现文件均为待确认计划，不在设计阶段写入。运行时pin不变；需要额外依赖或修改白名单以外的部署/产品路径时，先补设计并等待明确确认。

## 5. 分批与验收（均为planned，确认后才实施）

| 批次 | 最小交付 | 必须满足的断言 |
| --- | --- | --- |
| B4.1 SQLite与资源护栏 | 轻量拥有记录/路径守卫、既有基类失败清理、可单独选SQLite/JobStore | 合法自建目录正控；缺/错run、符号链接、开发路径、伪造所有权在驱动连接前拒绝；seed/建表失败只清理自建文件；重开持久状态、暂停任务零执行。原SQLite测试保留。 |
| B4.2 MySQL真实专项 | 六工具接收拥有资源；复用现有锁、迁移、新鲜读取、暂停JobStore与失联反例 | 未拥有URL即使库名合法也零连接/零DDL；持有、释放、错误原因及禁止复用探针清理；服务返回时观察不被teardown掩盖；MySQL实际PASS不能用SQLite替代。失联反例是机制风险证据，不算产品已经修好。 |
| B4.3 Redis真实专项 | 生产锁函数/Lua和装饰器的独立实例验证；保留Fake快速单测 | 竞争只有一个成功、TTL真实过期、旧token不删新锁、正常和异常释放；变异原因特异、关闭检查校准；无关连接错误不当成功。 |
| B4.4 脚本生命周期收尾 | 三个验收入口在拥有工作区运行；创建、重启、失败、取消和精确清理记录 | 外部哨兵仍存活且文件/容器未变；端口占用拒绝而不kill；创建前失败零清理、部分创建只清自建、清理失败非PASS；原工作区配置与数据不被覆盖。 |

每批实现后立即复盘、运行其负控与正控、核对原件；下一批不得用前批的局部通过冒称全B4完成。B4.1先行；MySQL/Redis可分别执行，但资源护栏未通过不得进入真实实例写入。最后只汇总本地真实结果，远端保持未验证，不新增GitHub操作。

以下命令是**计划入口，当前不存在，不得现在执行或宣称通过**；最终实现如需改名，同批更新源文档与操作入口：

```
python scripts/verify_backend_contracts.py --backend sqlite --output-dir .artifacts/b4-sqlite-new-empty
python scripts/verify_backend_contracts.py --backend mysql --output-dir .artifacts/b4-mysql-new-empty
python scripts/verify_backend_contracts.py --backend redis --output-dir .artifacts/b4-redis-new-empty
python scripts/verify_backend_contracts.py --backend lifecycle --output-dir .artifacts/b4-lifecycle-new-empty
```

出口要求：每项必需场景集合完整且唯一、实际退出码与状态一致；来源前后SHA/执行位相同；输出目录新/空；每个创建/清理对象有拥有证明；原始日志、错误和负控结果保留。缺镜像、缺daemon、端口权限不足为NOT\_RUN／ERROR并非PASS。必需项FAIL、NOT\_RUN、ERROR或清理失败时该专项不得签收。

## 6. 证据、风险与回滚

沿用B3的结果边界，分列业务判定、环境前置及清理状态；记录实际命令/cwd、源SHA和执行位、物理连接区别、镜像ID与实际版本、拥有对象ID、正负控、退出码。日志先保存在本次.artifacts新目录；落库时完整封存原始输出并逐文件SHA回读，不直接把未登记运行图片混进doc。不改此前32图/53复盘、B3失败/跳过、Linux候选原件或用户画面确认记录，不另开B5归档迁移。

风险：真实锁测试有时序噪声，应先探针校准，再用握手/事件观察，不仅凭sleep或耗时判定；期限有上限，超时独立报错。数据库清理可能失败，应保留最小脱敏现场/日志和拥有登记，明确需本地恢复的本run资源，不能借机清理外部目标。回滚仅撤回本轮测试工具改动，不触碰产品数据；新入口未满足前，旧危险入口应明确拒绝，不恢复默认开发目标来追求可用。

若真后端暴露产品事务、迁移或调度Bug，本轮保留失败和证据，另落产品修复设计等待确认；不在本测试治理设计下默改产品。凡本轮修复的测试/资源缺陷，实施报告必须逐项覆盖定位、行为根因、测试漏洞、最小修复、防护测试、同类排查及可复现预防方案；本次仅设计，不把拟修复写成已修复。

## 7. 本轮实际核查与确认点

实际执行既有4个单元模块共**33条通过、0失败、0跳过**，见[命令与边界](../qa/evidence/test-governance-b4-design-2026-11-13/existing-unit-review.json)和[原始输出](../qa/evidence/test-governance-b4-design-2026-11-13/existing-unit-review.log)。它们只验证现有守卫、替身和自建临时SQLite，不证明真实MySQL、Redis、JobStore运行或B4已实施。本轮没有运行固定端口工具或有全局清理的shell验收脚本。

```
.venv-py311/bin/python -m unittest tests.test_user_edit_mysql_guard tests.test_user_edit_lock_release_guard tests.test_single_task_lock tests.test_scheduler_db -v
```

本设计交付的最新文档命令、退出码及原件/源码保全结果见[设计验证清单](../qa/evidence/test-governance-b4-design-2026-11-13/design-checks.json)；业务与后端实施验收均为NOT\_RUN。既有Unreleased版本门禁失败不归档到正式版本，不影响本设计的待确认属性，也不豁免发布门禁。

**用户已明确确认rev.1的四批范围与验收。**当前分批状态以验收报告为准；不连接GitHub，保全原始证据，不放宽门禁，不扩展到产品修复或B5。

## B4.2实施七要素复盘（2026-11-16）

1. 定位：六个MySQL工具的资源入口、backend\_test\_resources.start/\_ready/\_record及完整矩阵执行器；Docker代理日志另记录VM引擎不可达。
2. 根因：固定端口/随机库名被误当拥有证明；确定认证错误被一律重试；插件查询百分号未经参数绑定；清理记录覆盖启动附加元数据。
3. 测试漏洞：旧用例缺合法库名外部实例负控、驱动百分号正反校准与清理后来源断言；运行中并发代码修改必须由原来源门禁拦截。
4. 修复：六入口连接前拥有校验、私有spawn委托、实例CA验证TLS、插件host绑定参数、脱敏诊断及清理后身份保留。冻结副本解决验证输入并发变化，未忽略来源门禁。没有修改Docker全局环境。
5. 防护测试：tests/test\_backend\_mysql\_contracts.py覆盖六入口零初始化、TLS原因特异负控、真实PyMySQL参数格式化、worker初始化失败清理及非秘密身份保留；tests/test\_backend\_test\_resources.py覆盖分配与清理边界。真实完整矩阵另执行，不由替身代替。
6. 同类排查：六个工具全部核查；原业务断言保留、SQLite路径回归，失联覆盖反例仍存在且不冒称产品风险已修复。其他批次未推进。
7. 预防方案：新增TestMigratedMysqlTools/TestMysqlOracle/TestMysqlTransportAndDiagnostics及执行器完整场景校验，进入既有discovery。复验命令：`python -m unittest tests.test_backend_mysql_contracts tests.test_backend_test_resources -v`；真实命令：`python scripts/verify_backend_contracts.py --backend mysql --output-dir .artifacts/b42-review-new-empty`。目录须新/空，缺实例、缺场景或源变化仍非零。具体最新结果、失败原件和冻结映射见[报告§4](../qa/test-governance-b4-delivery-2026-11-13.html#b42)，不把本批通过扩大到全仓或远端。

## B4.3实施七要素复盘

1. **定位：**test\_single\_task\_lock的Fake边界与runner原redis未实施分支；生产三锁入口已读取，原Lua不改。
2. **行为根因：**快速单测以预设set/eval行为隔离外部依赖，本身合理；交付保证此前缺独立真实后端层，不能用Fake全绿代替TTL、原子命令和脚本的真实执行。
3. **测试漏洞：**没有实际时间推进、两个物理连接竞争与生产Lua；既有覆盖不检查真实装饰器成功/异常后的锁状态，也未校准去NX/去token检查能否被专项判定。
4. **修复：**复用已有拥有实例控制器，新增七场景真实专项和选择分支；连接前拒绝无拥有实例；生产源码副本单点变异，正式源码和原单测保留。没有借验证修改产品策略。
5. **防护测试：**TestRedisOwnership覆盖缺/错后端/未分配目标零初始化及关闭准入后能到下一阶段；TestRedisOracle覆盖正控、目标负控、关闭检查、无关网络错误、错误原因及缺/重复/未运行场景；CLI部分矩阵必需返回非零。真实执行另有独立原件。
6. **同类排查：**锁的两函数与装饰器三路径均核查，Fake原5条不删；本批只新增Redis分支，既有B4相关消费者定向回归，不扩大到集群、B4.4或产品锁续租。
7. **预防方案：**新增tests/test\_backend\_redis\_contracts.py进入既有unittest discovery；实际调用判定器及runner，保证无关异常不冒充负控、单一场景不冒充完整后端通过。上述命令可复验；REDIS\_SCENES完整性继续使用已有validate\_complete，源码变化和资源清理错误仍阻断，运行结果分层登记。

真实命令、结果及首次ERROR原件见[分批报告§6](../qa/test-governance-b4-delivery-2026-11-13.html#b43)。以上复盘命令指向该报告§6.3的新/空目录命令。

## B4.4实施七要素复盘

1. **定位：**OwnedWorkspace.spawn/stop/close、OwnedContainer.reconcile/\_call/create及控制器取消/finally；三个shell入口本身已安全委托，保持原字节。
2. **行为根因：**保护父登记的pthread信号掩码被子进程继承；以InterruptedError作取消控制流又被网络库当普通I/O故障；DEVNULL牺牲诊断；标签恢复没有区别“回执未知”与“已有不可替换ID”；直接创建缺显式pull限制；拥有登记仅在内存，缺创建前持久收据。
3. **测试漏洞：**旧模拟直接raise InterruptedError可测到控制器分支，却看不到真实OS信号继承和HTTP库包装；未校准日志写入前脱敏、分段输出、排空失败、取消PID保持和已知ID不可替换。旧单元读取整个可变工作区也会被其他文档改动干扰，已改专用最小源码夹具，来源变化门禁不改。
4. **修复：**原PID exec前恢复子掩码、专用BaseException取消、脱敏管道和清理前导出、不可替换已知ID、显式禁止拉取、先fsync收据后动作。日志异常仍尝试精确清理；主错、取消码、日志错和cleanup错分列。未改产品或人工启动/停止策略。
5. **防护测试：**TestOwnedChildLogs实跑两信号与PID、分段秘密输出、创建前收据和日志/收据失败；TestLifecycleMatrix校准HTTP不能吞取消、缺/重复/NOT\_RUN矩阵拒绝、已知ID不替换、日志失败不跳过清理和create显式pull=never。真实进程/容器只由显式入口运行，不进默认Docker discovery。
6. **同类排查：**三入口及已有第四DockerMac包装只读委托保护保留；进程与容器取消、回执丢失、并发、故障、清理和外部哨兵均检查；原测试断言保留，source检查未关闭。安装/根镜像/SIGKILL恢复等限制单列，不恢复旧默认目标或全局清理路径。
7. **预防方案：**新增tests/test\_b44\_lifecycle\_contracts.py与TestOwnedChildLogs进入既有discovery；完整44项由LOCAL\_REQUIRED/CONTAINER\_REQUIRED精确校验；上方命令可重现。创建收据、脱敏日志和源码输入成为每轮可回读证据，取消必须130/143，未知原因不能用任意非零或缺前置抵扣。

复验命令与原始结果见[B4.4报告§7](../qa/test-governance-b4-delivery-2026-11-13.html#b44)。本批不修改产品/依赖/CI、不连接GitHub。

[Markdown版](test-governance-b4-backend-isolation-design-2026-11-13.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
