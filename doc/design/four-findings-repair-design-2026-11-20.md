# 四项审查问题正式修复设计（2026-11-20）

> HTML 版：[four-findings-repair-design-2026-11-20.html](four-findings-repair-design-2026-11-20.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 四项审查问题正式修复设计

rev.1 · 2026-11-20（Asia/Shanghai）· 状态：**用户已明确确认rev.1并授权分批实施。**依据：[当前未提交代码与文档审查](../qa/uncommitted-full-review-2026-11-20.html) F1—F4。R0—R5仅为本修复的本地批次号，不是OPT、依赖Tier或框架Phase；实际状态见[分批验证与复盘](../qa/four-findings-repair-delivery-2026-11-20.html)。

**授权记录：**用户确认：“确认，按 rev.1 设计分批实施这4项修复，先解决 smoke 隔离；每批完成后验证并补齐复盘，全部验收通过后再汇总交付。”下文保留已确认方案与计划，新增实际证据单列；不恢复或修改开发数据库，不扩大到产品/CI新行为。设计编写轮仅文档、确认后才开始实现。

[交付契约](#contract)[根因与影响](#causes)[修复方案](#solution)[分批](#batches)[验收矩阵](#acceptance)[风险](#risks)[本轮实际检查](#actual)

## 版本变更记录

| 版本 | 日期/状态 | 变更与原因 |
| --- | --- | --- |
| rev.1 | 2026-11-20；方案已确认，实施验收见分批记录 | 对四项确认问题给出根因、范围、最小修复边界、分批出口、目标正负控与失败语义；将测试隔离和历史证据保全设为实施前置。方案原文保留，授权与实际结果单列。 |

## 1. 前置交付契约矩阵

| 对象/调用方与传输 | 认证/所有权及唯一性 | 缺失、非法、不确定结果 | 响应/日志/证据 | 验收与交付 |
| --- | --- | --- | --- | --- |
| F1：内部smoke CLI、默认unittest发现；进程内真实Flask工厂与test client | 只拥有当前smoke内存业务库及未启动的内存调度器；不获得现有开发/生产资源所有权；不修改业务鉴权 | 非内存连接在真实连接前拒绝；scheduler.start与外发请求拒绝；初始化/断言/清理失败均不能PASS | 记录全部声明场景、实际连接目标类别、start/外发次数及清理；不输出配置凭据 | 先导入config、污染默认值、合法内存正控、目标否定与清理校准；浏览器用拥有内存fixture复核页面身份 |
| F2：MySQL/Redis后端验证脚本；Docker CLI/daemon | 本次进程能力、run\_id、精确name、固定daemon、immutable image、预期mount/port；仅本run创建意图内资源 | 超时后查不到≠创建失败已确定；歧义/身份变化/查询失败/仍在创建均ERROR，保留私有目录；禁止按名字或旧receipt跨run认领 | 主错误与cleanup错误并列，收据仅保存非秘密身份与状态；cleanup仅在确认资源已回收或确定未创建时PASS | 生产类控制替身校准+显式拥有Docker实测；不接用户数据库，不pull，不prune |
| F3：Request ID源码/调用点受审契约；JSON fixture与SHA pin | 用户确认设计授权后审查当前差量；源码/fixture在验收期间冻结；Request ID继续仅作相关性ID | 未审源码、错误pin、旧运行证据、缺证据依旧拒绝；更新pin不能给旧运行补签 | 只更新已审模板的source SHA与必要定位信息及契约pin；记录旧/新值、差量、受影响测试；历史B8产物保持原字节 | 契约正控及篡改负控、调用集合/route集合不缩减、四主体权限浏览器；只签本修复契约，不重签整体B8运行 |
| F4：文档截图保全检查；HTML/Markdown引用及manifest | 内容/来源/复核属性与冻结原件等价；referenced\_by是派生索引；同一asset唯一，不允许重复SHA遮蔽 | 引用可合法追加；删除旧引用、虚假/越界/符号链接引用、内容/来源篡改失败；缺依赖NOT\_RUN/非零，不能静默skip | 保留所有冻结文件及其pins；精确区分不可变元数据错误和引用索引错误 | 新增引用正控、元数据/历史引用负控、目标守卫失活校准；两个实际CLI同时PASS |
| 本文与后续修复交付；/docs/ HTML、Markdown、证据 | 现有5001仅只读文档访问；不需要登录；实现证据绑定当批源码 | 没有实际PASS不标完成；必需Docker未运行阻断F2完整签收；不以其它批次通过抵扣 | HTML→生成Markdown、双索引；实施每批七要素复盘，最终结果/清理/历史边界独立记录 | 完整URL、HTTP200及落盘字节一致；仅文档/测试工具变化保留原服务 |

## 2. 问题、根因、测试漏洞与影响

| 问题 | 根因与行为层原因 | 现有测试漏洞 | 直接影响与边界 |
| --- | --- | --- | --- |
| F1 · P1 默认发现执行未隔离smoke | config类在导入时固化URI/开关；smoke在config已导入后才写环境，在工厂和db绑定后才改app.config。工厂默认启动scheduler，读取持久化jobstore。新增测试按“页面场景全部成功”推定工厂安全，没有核对创建前资源目标及生命周期。 | tests/test\_ui\_test\_contract.py的真实smoke用例只观察场景计数与响应；没有config预导入、恶意磁盘URI、start/外发拒绝、失败清理断言。仅在shell预设环境的TS0采样没有修复默认行为。 | 本地默认unit可改变持久化调度器、读开发业务库并drop/create磁盘测试库。CLI独立执行也有scheduler风险。此前执行对开发库影响无法追溯证明，本修复不声明恢复既往数据。 |
| F2 · P2 创建回执丢失却cleanup PASS | container\_id只在create正常返回后赋值；close用是否有ID推定是否存在资源，并在finally无条件移除私有目录。没有把“调用已发出、结果未知”作为独立状态。 | test\_create\_failure\_does\_not\_remove\_any\_existing\_container只模拟无daemon副作用的异常；未模拟daemon已经创建、客户端异常。另一OwnedContainer类的B4.4成功不能覆盖本类。 | OwnedDockerService的MySQL/Redis全部调用方；可能留容器/匿名卷并删除Redis挂载配置，同时误导验收结果。不修改产品Redis锁/TLS/业务事务策略。 |
| F3 · P2 下线权限修正与源码契约不同步 | \_dashboard\_rows模板的两处权限裁剪是当前有意差量，但受审source SHA仍指向之前字节；跨批模板变更没有携带“重新审查并更新受审契约”的出口。 | 现有源码守卫实际上正确发现漂移；缺口在修改批次未将此守卫列入签收。不能以重新计算哈希代替审查，不能删除守卫或降低覆盖。 | 两个TestCoverageOracle用例出错，统一unit及依赖的B8契约入口受阻。当前没有证据表明该模板修正本身造成权限回退。 |
| F4 · P2 不可变资产与可增长引用被整体冻结 | 保全检查对asset整条字典做相等比较，把referenced\_by派生索引也当不可变。文档作者正确补真实引用后触发冲突，删除引用又会被图片资产门禁拒绝。 | 迁移测试覆盖旧资产复用不改来源、字节/像素保全，但没有“迁移完成以后新增真实引用”的使用阶段正控；两个独立门禁缺组合验证。 | 下线按钮评估复用历史截图使check\_doc\_debt\_reconciliation非零，文档CI阻断。像素/原件没变化，不应描述为图片篡改；其它冻结资产后续合法复用也会触发同类问题。 |

## 3. 范围、明确排除与API核对依据

**本修复无前端可见变更：**不改app模板/JS/CSS、权限策略、API字段、DB schema或产品配置默认值；F3仅把已经存在且将重新验证的模板字节登记为受审版本。因此无需新增产品Before/After页面Demo。实施若需要改产品可见结构或扩大上述边界，必须先修订设计并再次确认。

| 批次/预计文件 | 允许的改动 | 边界 |
| --- | --- | --- |
| R1：scripts/smoke\_routes.py、tests/test\_ui\_test\_contract.py；新增tests/test\_smoke\_resource\_isolation.py | 将\_make\_test\_app改为拥有资源的上下文边界；调用者保持整个smoke生命周期在边界内；新隔离/故障/变异测试 | 不修改config.py或app工厂默认值；不对所有unit全局禁用临时文件/MySQL合法例外；不以run\_unittest\_gate临时设环境替代smoke自身防护 |
| R2：scripts/backend\_test\_resources.py、tests/test\_backend\_test\_resources.py、必要的tests/test\_backend\_mysql\_contracts.py与tests/test\_backend\_redis\_contracts.py；新增scripts/verify\_backend\_create\_recovery.py | 生产拥有类创建意图/协调/精确清理、非秘密收据与主/清理错误并列；独立窄Docker验证入口 | 不重构acceptance\_resources或更改整套lifecycle矩阵；不添加跨run恢复CLI，不扫删历史孤儿；不新增安装依赖 |
| R3：tests/fixtures/request\_id\_coverage\_contract.json、scripts/verify\_request\_id\_acceptance.py、tests/test\_request\_id\_acceptance.py | 受审SHA/pin同步；针对模板字节、调用集合、route集合与fixture元数据的可重复目标校准 | 不自动批准源变更、不改变业务/旧证据、不刷新Linux视觉基线；不把inventory-only当验收 |
| R4：scripts/check\_doc\_debt\_reconciliation.py、tests/test\_doc\_debt\_reconciliation.py；现有check\_doc\_image\_assets.py只读复用 | 分离冻结字段与referenced\_by的验证；显式调用现有实际图片/引用检查并保留其强度 | 不改历史existing-assets/mapping/protected-evidence/originals、历史pins、原图/manifest合法引用；不重写图片收集算法 |
| R0/R5与每批闭环：本文、同名MD、doc/index.html/md、同批QA证据；tests/README.md与既有测试规则/AGENTS.md仅登记实际新增预防入口 | 本轮仅创建本文及索引/证据；实施后逐批写完整复盘、实际验收和当前/历史边界。新增命令在tests/README和AGENTS快速入口登记 | 不重写历史审查结论；无用户可感知产品变更不新增发行功能声明；如实施发现用户可感知变更须重新定范围及对应Release记录 |

写入具体设计前已读取以下实现；只读源码摘要与第三方文件指纹见[设计输入快照](../qa/evidence/four-findings-repair-design-2026-11-20/source-baseline.json)。实施开始须按最新字节复核，不用HEAD代替脏工作区。

- `config.py:TestingConfig/Config`、`app/__init__.py:create_app`：确认配置加载、日志初始化、db绑定及scheduler启动顺序；不是工厂创建后改URI就能隔离。
- `scripts/smoke_routes.py:_make_test_app/_run_internal_smoke`及所有调用方：前者当前返回(app,db)，只有后者真正调用；测试CLI拒绝分支仅patch该名称。上下文改造需同步调用语义。
- 当前安装的`flask_apscheduler/scheduler.py:APScheduler.__init__/init_app/_load_config/_load_jobs`与add/get/remove：实际方法转发到`_scheduler`，init\_app会加载配置/作业并改wrapper属性；禁止只patch start而把原调度器留下。
- `scripts/backend_test_resources.py:OwnedDockerService`、MySQL/Redis调用者、`scripts/verify_backend_contracts.py`：确认异常流、精确rm参数和结果收据消费。`scripts/acceptance_resources.py:OwnedContainer.reconcile`仅作为已核对模式参考，不直接假定两类具备同等身份字段。
- `scripts/verify_request_id_acceptance.py:load_contract/validate_contract/validate_runtime/main`与TestCoverageOracle：静态source契约和runtime manifest指纹是不同检查；现有inventory-only不验证受审契约，旧manifest不得改source\_sha冒充新执行。
- `scripts/check_doc_debt_reconciliation.py:check/check_images/safe_path`与`scripts/check_doc_image_assets.py:check/collect_references`：后者已校验实际PNG、唯一性和实际referenced\_by集合；设计复用这个生产检查，不复制HTML/Markdown解析。

## 4. 推荐修复方案

### 4.1 F1：工厂创建前固化资源，生命周期内拒绝越界

1. 在smoke局部上下文内、调用真实工厂前，以可恢复patch固定TestingConfig为内存SQLite、适用内存池选项、关闭scheduler、清空预加载作业并指定全新内存jobstore。不得只改环境或工厂返回后的app.config。
2. 整个smoke执行期间保留Engine.connect连接前守卫，仅允许该场景的SQLite `:memory:`；scheduler.start和外发HTTP用拒绝守卫。连接被拒绝须保持可识别原因，不能被页面任意错误或“测试预期失败”吞成PASS。
3. 保留所有模块已经导入的同一个APScheduler wrapper对象，在上下文中临时把其`_scheduler`切到本次新建、未启动的内存scheduler；这样旧引用的get/add/remove也委托本次资源。保存并还原init\_app改写的app、auth、api\_enabled、api\_prefix、endpoint\_prefix、allowed\_hosts及原底层对象；测试这一步，禁止关闭/清空原scheduler。此为测试工具局部替身边界，非真实JobStore或定时执行验收。
4. 本次smoke不写开发日志：局部替换setup\_logging避免关掉既有root handlers；配置/实例patch均在完成或失败后恢复。不改真实鉴权、生产路由、模板或CSRF既有测试语义。
5. \_make\_test\_app作为上下文管理器拥有配置/守卫/资源，\_run\_internal\_smoke在上下文内完成建表、seed、全部GET/POST和检查。先登记清理再工厂初始化；清理当前app会话、内存engine和本次未启动scheduler的pending作业，之后恢复所有共享状态及patch。初始化中途抛错也走已登记清理；不调用原scheduler的shutdown/remove\_all\_jobs。

**验收不以注释为准：**在config早已导入且故意指向一次性哨兵库、开关为true的情况下，smoke仍只能连接内存、start/外发为0、哨兵字节不变。额外注入一个非内存目标，证明底层连接方法尚未被调用即拒绝；单独移除目标守卫的变异必须可识别，且不真正打开开发库。默认入口不能依赖用户记得加环境变量。

### 4.2 F2：把未知创建结果纳入资源状态机

推荐状态：`准备 → 意图已持久记录 → 结果已确认/结果未知 → 精确协调 → 已删除/确定未创建/清理不确定`。cleanup不是业务成功标记；清理成功也不能覆盖create原错误。

1. create前确认daemon稳定、image固定、精确name不存在，保存本进程能力与私有目录inode/run\_id、预期端口和mount；先写非秘密意图，再发create。意图写失败则不允许发Docker命令。不得以输出目录里残留的收据创建新能力。
2. 正常ID返回也要核对container ID、daemon、run label、精确name、image、端口绑定与mount。Redis只接受本run配置的预期只读bind；MySQL只接受镜像声明的预期数据卷，不得把外来挂载带入rm -v。
3. create异常时协调只在同daemon、当前未关闭的本进程意图内进行。按本run标签查候选，再逐个inspect精确匹配name/image/挂载/端口；已知ID不得被另一ID替换。匹配唯一后登记ID并精确清理。多个候选、daemon变化、inspect失败或任一身份不符均ERROR，禁止扩大删除。
4. **超时/中断后候选为0不能直接cleanup PASS。**daemon可能仍处理create。进行有界观察用于发现本run资源；没有明确终态即记录creation\_unknown/cleanup ERROR并保留私有配置与收据。只有命令已明确拒绝且核对不存在、或协调到本次唯一容器并确认删除终态，才能签清理成功。不可通过无限重试/按名称rm消除不确定性。
5. rm超时也不等于删除成功，须检查同ID状态，仍未知则ERROR并保留依赖目录；容器确认不存在后才清理私有目录。\_\_enter\_\_失败、正常\_\_exit\_\_、KeyboardInterrupt/可捕获取消均走同一规则；主错误及清理错误分别存储，外层退出保持非零。SIGKILL与跨run接管不在本修复承诺内。
6. 收据更新不得被finally删除或被后续裸cleanup覆盖。私有目录清理失败也不得PASS；重复close在已确认关闭状态幂等，清理未知时保留当前能力供同进程再次核对，不能提前closed=true。

新增窄验证脚本只验证本生产类的创建/清理边界，使用已存在的MySQL/Redis镜像，不启动数据库服务来替代连接测试。通过测试钩子在真实create完成后丢弃回执并抛超时；验证本run容器/卷被精确移除、一个同脚本独立创建并拥有的哨兵保持不变。脚本最后只回收自己创建的哨兵。缺Docker/镜像：NOT\_RUN、退出2；这使F2真实验收保持未签收，不能用mock替代。

### 4.3 F3：受审契约有意刷新，旧运行保持历史身份

1. 冻结本轮最终实现字节后，对照模板两处权限条件、完整/partial行、四角色与正常/孤儿/已下线状态。调用inventory与route只读reader比对ID集合、表达式、分类、证据分组和路由方法，列出差异，禁止批量自动重建后直接批准。
2. 差量确认为当前有意修正后，仅更新reviewed\_source\_sha256中目标模板值与受行位移影响的定位元数据；调用ID/表达式/覆盖义务不因权限修正减少。同步CONTRACT\_SHA256 pin，并保存旧/新契约及source差量台账。其它source如又漂移则先归因，不一起无条件刷新。
3. 补专门的“目标模板改一个字节→reviewed\_source\_changed”测试，使用一次性副本或patch读边界，不改真实模板；pin改错/fixture元数据未审修改必须被load\_contract拒绝。检查器失活校准只豁免目标检查，无关route/caller错误仍应拒绝。
4. 以现有内存工厂和四主体浏览器验证下线可见性及直接POST拒绝、scope外拒绝、业务admin scope内成功；同时确认Request ID相关头/片段沿用现有契约。页面数据和登录均为fixture；不重启5001验产品。
5. 此批完成声明限定为“当前源码/调用契约已重审、相关权限回归通过”。B8旧gate/execution/browser/controlled证据继续保留原source\_sha；既有validate\_runtime必须仍拒绝过期证据。完整B8 runtime重签与Linux视觉审批不是修复这两个契约错误的必要新增工作，也不得被冒称已经完成。

### 4.4 F4：冻结不可变投影，验证可增长引用

1. 对冻结existing-assets的每条资产，要求当前条目存在且唯一。除referenced\_by之外的**全部字段/值**与冻结记录精确一致，包含未知新增字段也不能悄悄豁免；保留原件/像素/mapping/protected-evidence/历史复盘全部现有pins和校验。
2. referenced\_by须为无重复的合法仓库相对路径列表；冻结旧引用集合必须是当前集合的子集。允许新HTML/MD引用，顺序不承担语义。新增路径需存在、位于doc内、无..越界/绝对路径/符号链接，并且有真实受认可的图片引用；“字符串出现”不能冒充引用。
3. 在本检查器中显式复用现有check\_doc\_image\_assets.check对完整当前manifest做内容/唯一性/实际引用集合核验，错误透传为可辨识失败；它验证当前referenced\_by精确等于实际HTML/Markdown图片引用。保全检查额外保证不能删除冻结旧引用。CLI单独执行也具备该保证，不依赖某个CI步骤顺序。
4. 类型缺失/格式错误、重复asset SHA/路径、移除旧引用、伪造新引用和修改不可变元数据均精确失败；合法追加且实际存在的HTML/MD引用须同时通过两个CLI。不改当前manifest合法新增记录，也不调整冻结文件或pins。
5. 测试一次性仓库使用生产检查函数：合法新文档引用正控；独立篡改provenance/content\_review/字节/原件负控；移除旧文档及引用即使当前索引自洽仍须失败。测试禁用目标保全/引用检查时只放过对应mutant，无关原件损坏仍失败。

## 5. 分批实施与独立出口

| 批次 | 实施内容与依赖 | 完成出口/失败处理 |
| --- | --- | --- |
| R0 · 准入 | 用户明确确认本文；核对当前源码与设计输入差量、全部调用方及300+行文件实际作用域；登记本轮资源、输出新/空目录及清理；保留旧失败。 | 确认与范围完整才进入R1。当前仅设计交付，不把R0标完成。发现并行变更先归因；范围变化修订后再确认。 |
| R1 · F1优先 | 上下文工厂、资源守卫、状态恢复、隔离否定校准；同步smoke调用测试。 | 仅定向隔离/原声明场景验证全通过后准许全量unit。F3仍导致旧两个错误是明确已知，不为R1提前刷新pin。不安全smoke不得回退后重跑。 |
| R2a · F2逻辑 | 意图/协调/终态与保留配置；控制替身矩阵及异常双轨收据。 | 完整正负控/幂等/同类调用回归通过，才能做真实Docker；仅R2a通过不关闭F2。 |
| R2b · F2真实资源 | 显式拥有镜像/动态name的MySQL和Redis创建、回执丢失、精确清理与哨兵。 | 两后端必需真实场景和最终cleanup全部PASS才关闭F2。缺前置保持NOT\_RUN，不拉镜像、不改全局context；可继续独立R3/R4但最终保留阻断。 |
| R3 · F3 | 审查模板现有差量、刷新契约/pin、目标负控与四主体浏览器；待其它实现源变动稳定后记录最终source。 | 源码契约/集合/pin正负控及相关回归PASS；旧runtime证据仍拒绝。只签修复范围。 |
| R4 · F4 | 不可变投影和引用增长规则、复用现有图片检查、组合正负控。 | 真实仓库两个CLI均PASS，冻结原件字节/pins不变。禁止先删引用凑绿。 |
| R5 · 整合交付 | 一次统一unit/js/http/browser与文档门禁；核对源码前后、每批结果与清理；更新实际复盘/文档；保留原服务。 | 四项必需验收各自满足才标四项关闭；任一FAIL/ERROR/必需NOT\_RUN不得整体完成。远端Actions、全B8重签/生产部署仍按原范围独立。仅用户另要求才commit。 |

## 6. 验收标准、目标校准与执行命令

**以下均为确认后计划，当前未执行修复验收。**新增测试/脚本用“拟新增”标注；数量取最终声明集合及运行结果，不锁死旧1505/86数量。全部必需目标正控与负控必须实际运行、无skip，断言原因/阶段及无越界副作用。全量发现中既有可选skip逐ID解释，禁止计为普通成功；F1—F4的新增用例不得混入可选skip。

| ID | 场景 | 精确通过条件 | 落点/层级 |
| --- | --- | --- | --- |
| I1 | config预导入；默认/故意磁盘URI；scheduler true | 真实工厂engine仍内存；全部smoke声明场景精确成功；外层哨兵原字节不变，实际start/外发0 | 拟新增tests.test\_smoke\_resource\_isolation；工厂/资源边界 |
| I2 | 非内存连接、尝试start/外发；分别关闭目标检查 | 守卫在底层访问前按原因拒绝；目标mutant只有关闭相应检查才暴露；无关异常不能通过；探针不接开发库 | 同上；守卫校准 |
| I3 | 工厂、seed、响应检查、cleanup故障及同进程连续运行 | 每步失败也清会话/本次内存资源、恢复config及wrapper属性/原对象；原scheduler作业/状态和root handlers不变；cleanup错非PASS | 同上及tests.test\_ui\_test\_contract |
| D1 | MySQL/Redis正常创建、明确拒绝且不存在、回执丢失但可查唯一实例 | 能力/daemon/标签/name/image/mount/ports逐项匹配；精确ID清理并确认终态；主create错误保留，cleanup状态如实 | tests.test\_backend\_test\_resources及后端契约测试；控制替身 |
| D2 | create超时先0后出现、始终0、多个候选、daemon变更、已知ID替换、外来挂载/同名冲突、查询失败 | 唯一合法资源才可删；未知/歧义ERROR保留私有目录，foreign/sentinel零rm；不因扫描结果0虚报PASS；失活目标身份检查只放过对应mutant | 同上；分阶段故障/身份校准 |
| D3 | rm超时、目录清理/意图收据写失败、create主失败叠加cleanup失败、取消、重复close | 意图未落盘不create；主错/清理错均可定位；仍需资源的配置不删除；已闭合清理幂等，不放宽跨run能力 | 同上；真实类逻辑 |
| D4 | 真实Docker两后端：正常create和完成后丢弃响应；独立拥有哨兵 | 逐场景当前生产类及最终容器/卷清理PASS；哨兵身份/配置不变；私有目录仅在回收后清理；所有日志脱敏、无pull或用户资源动作 | 拟新增verify\_backend\_create\_recovery.py；真实daemon，不是DB功能验收 |
| C1 | 当前受审模板与JSON pin、caller/route集合 | load\_contract及validate\_contract正控通过；差量台账只列有意变动；旧失败2例转普通成功，原负控不减少 | tests.test\_request\_id\_acceptance；生产判定器 |
| C2 | 目标模板字节、fixture元数据/pin、route/caller各一类篡改；旧runtime证据 | 按reviewed\_source\_changed/review\_contract\_hash\_mismatch/原有集合原因拒绝；无关错误不冒充目标拒绝；旧source manifest仍以stale原因拒绝 | 同上；副本/读边界变异，不改真实源或历史证据 |
| C3 | 四主体、状态/孤儿、完整/partial、直接POST与Scope | Seed/Operator/Viewer无下线入口且直接POST403无保护字段/审计/调度副作用；业务Admin仅合法scope操作成功；旧48个渲染组合保全。浏览器实际POST登录，正常/孤儿/下线行身份明确，partial后重验，截图和网络/DB观测留证 | tests.test\_retire\_button\_permissions + serve\_retire\_permission\_browser；不冒称test-client Session为浏览器登录 |
| A1 | 原件不变、真实HTML与生成MD追加新引用 | 冻结字段精确一致、旧集合子集、当前索引等于实际引用；两个实际CLI都PASS | tests.test\_doc\_debt\_reconciliation与生产检查器 |
| A2 | 旧引用删除、重复SHA/路径/引用、虚假引用、越界/符号链接、不可变字段新增/改变、内容/原件损坏 | 各原因独立拒绝；目录外哨兵不读写；关闭目标检查仅放过对应mutant，无关原件损坏仍失败 | 同上；一次性仓库完整组合，不只helper自证 |
| G1 | 最终统一门禁与实际交付 | unit零failure/error；6个现有JS文件及今后发现集合、声明HTTP/browser全量完整；相关新增方法无skip；文档/pins/原件及源码前后校验通过；F2真实必需矩阵不缺失 | 统一入口+R2b真实入口；各层独立计数，不相加成覆盖率 |

### 6.1 计划命令

目录全部为本次新/空目录；以下路径为计划名，实际执行时登记真实命令、退出码及source。R1完成之前不运行不安全默认smoke或全量unit。全量的进程前置环境是额外防护，不能替代I1验证默认smoke不依赖该环境。

```
# R1（拟新增隔离测试须先完成；所有否定输入为一次性哨兵）
.venv-py311/bin/python -m unittest tests.test_smoke_resource_isolation tests.test_ui_test_contract -v
# R1通过后，默认smoke本身必须安全，不依赖调用者设置URI
.venv-py311/bin/python scripts/smoke_routes.py --check
# R2a
.venv-py311/bin/python -m unittest tests.test_backend_test_resources tests.test_backend_mysql_contracts tests.test_backend_redis_contracts -v
# R2b：拟新增，已有镜像且不pull；缺前置NOT_RUN退出2
.venv-py311/bin/python scripts/verify_backend_create_recovery.py --backends mysql redis --output-dir /private/tmp/cp-four-repair-r2b-new
# R3
.venv-py311/bin/python -m unittest tests.test_request_id_acceptance tests.test_retire_button_permissions -v
# 拟沿用拥有fixture做CUA真实登录，进程句柄仅本轮拥有；端口以本轮分配为准
.venv-py311/bin/python scripts/serve_retire_permission_browser.py --port 51017 --output-dir /private/tmp/cp-four-repair-r3-browser-new
# R4
.venv-py311/bin/python -m unittest tests.test_doc_debt_reconciliation -v
.venv-py311/bin/python scripts/check_doc_debt_reconciliation.py --check
.venv-py311/bin/python scripts/check_doc_image_assets.py --check
# R5：全部实现字节冻结后执行一次；不在运行中补文档/改source
TEST_DATABASE_URL=sqlite:///:memory: CRONPILOT_SCHEDULER_ENABLED=false .venv-py311/bin/python scripts/run_test_gates.py --gates unit js http browser --executable-path '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' --output-dir /private/tmp/cp-four-repair-final-new
.venv-py311/bin/ruff check app/
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
.venv-py311/bin/python scripts/check_postmortem_completeness.py --check
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
bash scripts/check_pending_sync.sh
git diff --check
sqlite3 datas/job_log.sqlite '.tables'
```

浏览器fixture端口占用时选择新的本轮端口，不kill占用者。Chrome命令是本地方案；Linux/CI使用已有批准工具环境，不在本修复新增平台全组合。R3浏览器需要真实四主体的权限/Scope/partial断言，不能仅用通用14场景通过抵扣。

## 7. 每批复盘与可验证预防方案

实施后每个修复批次在本文附独立验收/复盘段或另建对应postmortem并双索引；此处是计划，尚未有修复完成记录。各批均记录**定位 → 根因 → 测试漏洞 → 实际修复 → 防护测试 → 同类排查 → 新增预防措施**，绑定实际路径、命令和结果，禁止只复述既有规范。

| 问题 | 新增可验证预防措施及落点 | 同类排查范围/完成证据 |
| --- | --- | --- |
| F1 | 新增config预导入/持久化目标拒绝/原scheduler保留的生产工厂测试，固定进入默认发现；tests/README、测试规则及AGENTS登记对应命令 | rg所有\_make\_test\_app/\_run\_internal\_smoke调用；检查同模块后置URI与scheduler启动模式；不借此重写全仓fixture |
| F2 | 新增daemon完成/客户端失败的生产类负控及真实窄验证入口，输出清理未知状态；在后端验收说明登记不可用时不得签收 | 所有OwnedDockerService调用、create/close异常路径、私有配置删除点及收据消费者；不同资源类不互相代签 |
| F3 | 新增专门目标模板字节变异与pin校准；tests/README记录任何受审source改动都须跑契约测试并保存审查差量 | 对整个reviewed\_source\_sha256逐项核对，且caller/route/分组集合不被缩减；不自动重签旧runtime |
| F4 | 新增迁移后追加真实引用的两个CLI组合正控，与删除旧引用/篡改内容分开校准；文档规范/AGENTS同步引用增长语义 | 全部冻结existing-assets而非仅当前一张；检查同类整字典比较，明确不可变与派生索引；保留历史原件/历史结论 |

## 8. 风险、降级与回滚

- **F1共享状态与私有API：**局部patch依赖已读取的APScheduler wrapper实现；必须覆盖所有初始化改写字段、别名引用及失败恢复。实现前再读实际安装版本；若接口不符或有并发运行smoke需求，停止该批并修订设计，不能扩大修改产品工厂。上下文不能用于并发共享同一wrapper。
- **F2不确定性：**daemon不可达或create仍在处理时，留下本run私有配置和ERROR是可接受安全降级，不保证任意故障下零残留；不能承诺SIGKILL自动回收。保留目录含秘密且权限保持私有，不复制配置原文到证据。
- **F3误批准：**重算pin可能掩盖无意变动，必须有差量和集合/负控证据。回滚时source契约与其pin成对处理，不把历史代码整块覆盖当前脏工作区；不能删除已有下线权限修正凑旧SHA。
- **F4放宽过度：**只允许referenced\_by这一个字段集合增长，其它字段均精确冻结；实际引用由现有生产检查器验证。原始档案与历史pins回滚前后均不可改。
- **历史数据影响：**修复只保证今后受控路径，不证明此前开发库未变化；不尝试从测试结果重建或恢复开发数据。本地常驻服务可能自然写jobstore，不能以单次库SHA漂移直接归因，事后表清单也不代表字节完整。
- **回滚执行：**每批保存实际差量及新证据，只撤销本批有归属的改动；不使用git reset/checkout覆盖其他未提交工作。隔离修复若回滚，该入口恢复禁跑状态。清理不确定时不删除现场，不用旧代码接管未知资源。

## 9. 设计编写轮的交付与检查（历史记录）

**当前仅设计。**源码核对与509项非doc文件SHA基线已生成；未运行smoke、unit发现、Docker或任何修复验收。仅执行文档注册/链接/同步及索引测试、只读URL与开发库表清单检查；实际命令和结果登记[validation.json](../qa/evidence/four-findings-repair-design-2026-11-20/validation.json)。本轮成功只表示设计文档可Review，不代表F1—F4已修复。既有F4门禁失败保留原审查证据，不在本轮改成PASS。

文档复验无需登录：打开HTML及Markdown，核对“待确认”、四项根因、R0—R5和I/D/C/A/G验收矩阵；确认前实现文件应与source-baseline.json一致。5001保持原服务；没有产品Python/模板字节变更，不重启。用户确认后按R0准入继续，而不是直接重跑全量。

```
http://127.0.0.1:5001/docs/design/four-findings-repair-design-2026-11-20.html
http://127.0.0.1:5001/docs/design/four-findings-repair-design-2026-11-20.md
```

[Markdown 版](four-findings-repair-design-2026-11-20.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
