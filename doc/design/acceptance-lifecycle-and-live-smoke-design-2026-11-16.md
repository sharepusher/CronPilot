# 旧全量验收资源生命周期与live冒烟判定加固设计

> HTML 版：[acceptance-lifecycle-and-live-smoke-design-2026-11-16.html](acceptance-lifecycle-and-live-smoke-design-2026-11-16.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 旧全量验收资源生命周期与 live 冒烟判定加固设计

rev.1 · 2026-11-16（Asia/Shanghai）· **rev.1 已获用户明确确认，分批实施中；整体未签收。**用户另明确要求按现行策略区分种子 admin 与业务管理员并修正错误预期。以下保留原设计边界，实施结果、未完成矩阵及七要素复盘见末节。

## 版本记录

**rev.1 实施勘误（2026-11-16，已获用户明确授权）：**原“admin/viewer禁止新增任务”误将种子用户名裁剪套到全部管理员。已 Read `app/rbac/policy.py` 的 ROLE\_PERMISSIONS、SEED\_ADMIN\_PERMISSIONS、effective\_permissions 和 `main/views.py` 的 cron\_add 装饰器，修正为种子 admin 403、业务管理员与 Operator 200、Viewer 403；不改变产品权限。登录允许同源明确路径上的合法 \_cp\_trace UUID 诊断参数，不因此放宽业务重定向。原 rev.1 的“待确认/尚不存在”描述均指设计阶段历史，不代表当前实施状态。

rev.1：承接测试评估F01/F02，展开原测试治理B4.4的生命周期设计；补齐间接子调用、独立Docker脚本、影子工作区、阶段化清理、live身份/角色/传输契约、CLI兼容与四批验收。与已完成的单界面测试清理分开，不重开v1/v2，也不将MySQL/Redis的实现或签收计为本批交付。

## 交付契约矩阵

| 对象/调用方 | 认证与所有权边界 | 缺失/非法行为 | 必须观察的结果 |
| --- | --- | --- | --- |
| 全量/黄金路径/容器工具；开发者或CI | 控制器本次分配的私有工作区、进程句柄、Docker daemon及精确资源ID；每个run独立登记 | 缺能力、身份变化、端口被占用、输出非空在写配置/信号/DDL前拒绝；不退回旧危险流程 | 只管理自建对象；外部哨兵存活、配置/数据/权限不变；主失败与清理失败独立记录 |
| live Web读取；显式指定账号 | 真实登录+轮换后Cookie、CSRF；同源跳转；页面用户名和资料页DB角色对齐 | 登录页200、错误身份、被强制改密/补全、过期会话、非预期403均不算正向通过 | 精确状态/最终路径/main作用域/标题/主体；预期拒绝独立场景；实际浏览器验登录和正反权限路径 |
| live API；显式提供的API凭据 | 独立无Web Cookie的会话；显式Bearer凭据；不经登录推断API授权 | 缺必需凭据NOT\_RUN；不自动调用/api/auth/token发放或重置已有Token；错误媒体/JSON/业务码失败 | HTTP、JSON整数业务码、数据形状分别核对；只声明实际已测API契约，不推断主体/Scope已完整验证 |
| 证据/结果消费者 | run\_id+父/子来源、实际输入SHA/执行位、资源拥有记录；凭据与原始敏感正文不归档 | 源码漂移、缺场景、进程/资源身份不符、清理失败不允许总PASS | PASS/FAIL/SKIP/NOT\_RUN/ERROR独立；必需项实际PASS且清理符合本次策略；HTML/MD与逐轮原件链接 |

**无前端可见产品变更**，不修改app/、生产页面、鉴权政策、数据库字段、运行时依赖或常规人工start/stop/restart行为；产品页面Before/After不适用。本设计只授权未来确认后的测试/验收工具加固。下面所有新增路径和新参数均为planned，不表示当前可执行。

## 1. 问题与根因

**资源风险发生在进入流程、重启、子调用和退出多个阶段。**仅给父EXIT trap增加created标志，仍挡不住子脚本先停止用户进程、改根配置、挂载开发数据、递归改权限或删除固定名容器。原流程用“位于localhost/临时库名/退出时恢复”代替完整的本run资源所有权；启动时抢占与退出时尽力恢复都可能触及用户资源。

**live误判不是单一状态码遗漏。**当前脚本登录跟随跳转后只认200/302；页面GET继续跟随，且传expect=None。多数路由没有正文标记，403/401/404、登录页200和HTTP200业务错误都可能混进通过数。Web Cookie与API认证边界没有分开，ROUTES中的角色宽状态集合也不能作为精确live契约。原测试只校准\_check\_result在“提供精确expect”时能否拒绝，没有覆盖live调用方把expect丢掉、未核身份的组合路径。

测试结果风险还包括：黄金路径bind失败/SKIP被父脚本ok计入成功；清理错误以|| true吞掉；固定/tmp日志会覆盖其他run；“14 cases”等文案已不能代表实际discovery。修复目标是验收真实性与隔离，不借本设计重构业务服务。

## 2. 影响范围与调用链

| 入口/位置 | 当前事实 | 拟处理与边界 |
| --- | --- | --- |
| scripts/verify\_all.sh:44–59、91、129–134、183 | 退出无条件stop\_local/compose down；--local-only仍会触发Docker清理；根conf备份回写；fresh备份/恢复根datas；bind SKIP转成功；flask CLI导入development启动模块。 | 改成拥有控制器的薄入口；所有子阶段显式来源/拥有交接；根配置/数据不再用备份恢复做隔离；未选Docker阶段不调用其清理；必需未运行非零。 |
| scripts/verify\_golden\_path.sh:35–47、72、84 | 临时DB但根conf.ini被写；调用restart\_local两次；cleanup先stop\_local；--keep-conf可能保留指向随后删除目录的配置。 | 私有配置/文件SQLite；控制器启动并两次重启自建子进程；keep仅作用私有资源，禁止改变用户根conf；与原配置存在/缺失分别校准。 |
| restart\_local/start\_local\_full/stop\_local/process.sh | restart先stop并默认--force；stop通过监听端口取PID，发信号并可能kill -9；启动也可能自动建环境、建表。 | **读取但不改常规工具。**验收链不再调用按端口清理或抢占路径；用专用拥有子进程控制实现生命周期验证。常规人工重启脚本本身不因此获得验证签收。 |
| scripts/verify\_docker\_compose.sh:68、99–151 | 写根conf；挂根datas；chmod -R a+rwX datas；固定默认项目/端口；异常中段缺统一清理；SECRET\_KEY可能写入原datas。 | 生成私有Compose模型/数据与密钥，使用唯一项目与回环动态端口；权限只处理本run目录；按精确ID/归属清理。保留--rebuild/--keep-running语义但限定本run。 |
| scripts/verify\_cronpilot\_docker\_mac.sh:16、59–64、87–118 | aggregate的间接Docker分支；先rm -f固定名容器；固定5860；挂根datas；VERIFY\_CONF可外部指定但退出无条件删；若创建后异常可能残留。 | **必须同批纳入。**不因文件名含mac就忽略；唯一容器名/镜像标记、拥有的挂载/配置、创建前登记与失败清理；外部输入路径不能被当临时资源删除。 |
| verify\_install\_flow.sh、bootstrap\_venv.sh、lib/python.sh、venv\_helpers.sh；cronpilot\_codex.sh | 原aggregate直接调用安装检查；runtime探测可自动建venv并pip安装；安装检查再跑一次单测且写固定/tmp；Codex start/stop管理同仓库PID，不证明属于当前aggregate。 | 安装检查仅进入独立安装工作区/自建venv；无离线依赖则NOT\_RUN，不软链用户venv供bootstrap修改。Codex profile由本run控制器持有新对象，不接管其他调用已启动的服务；普通Codex命令不改。 |
| scripts/smoke\_routes.py:372–434、smoke\_http.sh | live丢expect/跟随重定向；shell helper只看状态/少量字符串，login\_post的302也可能是错误登录回跳；四个入口均调用smoke\_http\_suite。 | 新增统一HTTP判定库供Python live和shell包装层调用；页面/拒绝/API分层，保留内部43场景的既有契约；shell与Python不得各维护一份宽松登录判定。 |
| CI与文档消费者 | release-asset.yml:100在已解压发行包中调用golden，无.git；smoke-routes.yml只调用内存--check；docker-install-verify.yml调用的是scripts/docker/verify\_all.sh，不能与根aggregate混同。 | 保留内存smoke的job/名称；补受影响脚本/测试路径触发。发行包无.git时仍可验收，来源记archive/文件SHA，不能因依赖Git而破坏发布验收。本轮不改远端配置、不发布；独立Docker安装矩阵不重做。 |

旧全量链：verify\_all → cronpilot.sh test、verify\_install\_flow、flask CLI、verify\_golden\_path、verify\_cronpilot\_docker\_mac、内嵌Compose；退出再stop\_local/compose down。独立入口golden/compose/docker-mac也必须安全，不能只修aggregate而留下绕过路径。smoke\_http\_suite的当前实际调用方就是上述工具，修改它时同步验证四个消费者。

### 2.1 与既有治理的关系

[B4设计§3.4/§5 B4.4](test-governance-b4-backend-isolation-design-2026-11-13.html)已经要求影子工作区与精确清理；本设计展开其未实施部分，并根据用户当前优先级将生命周期与live判定先行排期，不等待或冒称MySQL/Redis签收。[当前B4报告](../qa/test-governance-b4-delivery-2026-11-13.html)仍保留原批次状态。新的共享组件只服务验收，不再创建第二套通用测试runner。核查期间verify\_backend\_contracts.py新增MySQL矩阵调用；已读回新版本，lifecycle仍为batch\_not\_implemented。本设计只规划生命周期委托，不改其MySQL分支，也不根据旧报告判断今天MySQL是否已签收。

## 3. 推荐方案：先有拥有证明，再创建或清理

### 3.1 单一控制器与状态机

四个shell验收入口只解析参数并委托计划新增的verify\_acceptance.py。它建立run\_id、父子阶段、来源指纹、空输出目录与拥有记录，之后才允许改私有文件或启动子进程/容器。状态为planned → allocated → created → ready → validated → cleaned（或显式retained）；created必须来自创建成功句柄，不能因“同名对象存在/marker文件存在”倒认所有权。

创建前先登记失败清理处理；清理只对创建成功的本run对象执行，并再次核路径设备/inode、父目录、PID创建身份/当前句柄、daemon/container ID/标签/挂载。并发run不能共用配置、端口、PID文件或日志。未知资源/身份变化宁可ERROR保留可恢复记录，也不猜测可删对象；“本地、随机名字、标签相同”都不单独构成授权。

父控制器退出不对所有子工具统一stop/down；只要求其登记的拥有对象结束。SIGINT/SIGTERM协调取消、等待和清理，主失败、取消、清理结果分别保存。SIGKILL不能依赖finally/trap，须事先写持久拥有台账；恢复只允许显式指定那个run并重新核身份，禁止扫描并清理所有cronpilot进程/容器。PID复用或平台无法安全复核时拒绝升级信号，不能仅凭命令行字符串宣称原子安全。

### 3.2 源码、配置、运行时和数据隔离

使用本次新建私有目录及版本化允许清单复制第一方源码/模板/测试输入，保留执行位并逐文件SHA核对；包含所选单测实际依赖的doc资产/历史证据，缺输入就拒绝，不通过裁掉用例伪装完整。禁止整个仓库cp -a；排除原.git、conf.ini、运行数据库、PID/密钥/运行日志、.artifacts、用户venv及node\_modules。不允许将产品源码/数据通过软链或硬链接回原仓库。Git源记录原HEAD/dirty与完整输入SHA；解压包记录已验证发行manifest和实际输入SHA，不强制原包有.git。确需标准runner Git元数据时，只在影子目录建立合成快照并区分其提交与原HEAD，不改原Git索引。

私有conf来自示例文件，SQLite、日志、JobStore、SECRET\_KEY等路径全部落在拥有目录，账号由夹具创建，调度器关闭、is\_single启用，任务不外联。golden验证真实工厂/业务文件SQLite、初始启动+两次拥有重启、同库状态与重新登录；不再声称调用了人工restart\_local实现。文件路径/当前配置目标须在建表前验证，不能先连库再判断是否安全。

运行时分开处理：应用/HTTP验证可以只读复用已安装解释器及依赖，关闭写字节码并限定私有cwd/import来源，禁止在该环境执行pip/bootstrap；安装链路必须有独立自建venv，不能把用户venv软链后交给venv\_helpers修复。默认不安装宿主依赖/拉取镜像，不在异常恢复中自动联网；离线前置不足为NOT\_RUN/非零。需要安装或构建的步骤显式选中、仅写私有对象，网络需求另按授权执行。不能用主环境import通过代替新安装环境验收。

### 3.3 进程与端口

子进程保持前台，由父控制器保留创建句柄与启动身份；禁止nohup后仅存裸PID、禁止按端口找人杀。服务在回环分配动态端口，通过拥有目录中的ready记录/父子交接证明实际监听者，不用“先探空闲端口→假定仍空闲”作为身份。冲突返回ERROR或重新分配新端口，绝不--force抢占。重启只结束本次子进程，确认退出后再创建下一实例；超时也不能扩大到同端口其他进程。子进程/进程组策略须按Linux与macOS分别验证，无法证明归属时保留ERROR。

本次清理不修改人工start/stop/restart与process.sh政策。验收工具绕开它们的破坏性行为，只验证本run生命周期；如实现发现必须改产品启动路径，先补设计，不能在本批越界。

### 3.4 Docker/Compose

根docker-compose.yml保留供人工部署；验收生成独立模型，显式项目名/项目目录/配置路径，所有bind均为本run私有路径，端口仅绑定回环并从实际inspect读取映射。具体动态映射格式以实施时已安装Compose能力与渲染config核对，能力不足NOT\_RUN，不回退固定5860。Docker daemon/context、创建前对象不存在、唯一项目/名称与不可混用nonce、实际创建ID、镜像ID、标签/挂载共同构成拥有证据。

先create并登记ID，再start；创建响应丢失/超时须按本次创建意图、预先不存在的唯一对象和nonce在同daemon精确核对后接回，不能对默认项目down来“清现场”。所有exec/log/stop/remove也使用已验证ID。Compose down只能在显式私有项目及资源集合已核对时使用，不带全局清理；禁止prune、按固定名字rm -f、删除共享镜像层、对外部卷或未知容器执行操作。遇外部对象附着本run网络，不断开外部对象以求清理成功。镜像标记唯一；清理仅移除本次标记且仍指向记录ID的引用，构建缓存不做全局回收。

regular Compose检查本run哨兵数据跨重启保留；--docker-fresh先证明新库空，再准备账号/夹具，不能为“空库”备份或清空用户datas。两者均不得复用开发数据库。keep-running只保留该独立服务并输出精确URL/拥有台账；keep-conf只保留私有配置和所依赖目录，不能回写根conf或留下悬空配置。聚合默认自动清理，不能把显式保留的资源算成清理成功；结果分列RETAINED策略字段与五态业务结果。

### 3.5 总结果与退出码

执行前固定所选profile的required集合。PASS仅表示所选必需项全部实际PASS且清理满足声明策略；任何必需SKIP/NOT\_RUN、初始化ERROR、场景FAIL、来源漂移或清理ERROR均非零。成功0、断言FAIL为1、参数/前置/资源/工具/清理错误为2；取消保留130/143并完成可执行清理。主FAIL与cleanup ERROR并存时进程退出2，但两者原始原因均保留。不用stdout grep的SKIP行、最后一条命令或“至少一项成功”决定整轮通过。

沿用统一runner的unit/JS/HTTP结果边界，不能将unit已有skip改写成实际通过；必需后端/生命周期不得用缺环境抵扣。原“全量”聚合只声明所选profile，不自动声称含视觉、MySQL、Redis、所有业务浏览器专项。移除过时固定计数；重复执行同一测试不能累计独立覆盖，复用结果须同来源/解释器/有效配置并有替代ID。

## 4. 推荐方案：live按主体与响应契约验收

### 4.1 Web登录与身份

仅接受显式账号/期望角色及安全凭据来源，不默认读取开发conf或假设changeme。先GET登录页验证200、同源最终路径和login-form/CSRF，再提交真实登录。禁用自动跟随；每一步在发出下一请求前核对scheme/host/port和允许路径，限制跳数和超时。跳向登录、外部站点、改密/补全页，或直接收到登录页200不能当成功。跨源跳转立即停止，不将Cookie/密码/Authorization送到新源。隔离会话不继承环境代理/隐式凭据，目标仅显式回环地址。

成功必须在受保护页面验证main/标题及cp-topbar-username为指定用户，再GET现行个人资料页从“账号/角色”的dt/dd读取DB资料，与指定主体/期望角色核对，不把客户端传入角色当授权证明。种子admin与业务admin按用户名及现行策略区分。已有账号需改密/补全时前置NOT\_RUN，不自动修改用户资料或凭据；本run明明准备了完整账号却出现该门禁，则报告夹具/契约失败。登录失败不遍历受保护矩阵，避免用一堆登录页200补齐通过数。

live Web仅POST登录，其余GET；这仍可能写last\_login\_at、登录审计和限流状态，必须披露，不称全程零写入。常规live不创建任务、重置Token或改变账号权限。正式负控与状态变异只针对本次拥有的测试服务，不能反复撞用户真实登录或拿生产服务做破坏性校准。

### 4.2 HTML、拒绝与API矩阵

| 场景族 | 正向判定 | 必须独立检出的反例 |
| --- | --- | --- |
| 公开登录/文档/404 | 各自精确状态/路径和页面身份；404是明确负向场景，不是“没有500就行” | 登录页返回业务页、404被登录页200替代、空正文、404变200、错误源/路径 |
| 认证页面 | 任务中心/执行记录/个人资料等按已读模板的main作用域+h1；每页最终路径与主体一致 | 401、非预期403/404、登录重定向、正文碰巧含标题但无main、错误用户/角色、遍历中会话失效 |
| 角色边界 | operator访问cron\_add为200；种子admin/viewer禁止该写入口，业务管理员允许；admin用户管理200，operator/viewer对应403；按角色生成精确场景，不用(200,403)任选 | 预期403但实为401/CSRF/登录跳转、错误拒绝原因、403计入正向成功、角色错配。Scope全矩阵仍属原专项，不凭这些用例外推。 |
| API正向 | 独立会话、明确API凭据、精确HTTP、JSON媒体类型、可解析对象、整数errcode=0；cron/query的items/count/total/limit/offset/has\_more按现行结构核对 | HTTP200+errcode=1、HTML登录页/媒体错误、缺业务码、布尔/字符串伪0、错误数据结构、401被当正向 |
| API拒绝 | 仅在已知启用鉴权的拥有夹具上，以无/错误/已停用凭据核精确状态、业务原因与阶段 | 产品默认允许空全局Token的配置被误判“鉴权失效”；网络错误/500冒充401；Web登录替代API Token。无关接口策略不改。 |

API Token与Web Session是不同边界；不自动调用会发放/轮换Token的/api/auth/token。拥有夹具可在初始化时分配专用凭据与已知Scope数据；外部API探针只声明显式凭据下的接口契约，不能自动证明Token属于某Web用户或Scope隔离全部正确。profile=all缺API前置则必需项NOT\_RUN/非零；显式profile=web可以完成Web范围，但清单标明API未选、required=false/NOT\_RUN，不能称全量API通过。

### 4.3 统一判定与证据

计划acceptance\_http.py集中维护HTTP状态、同源跳转、HTML结构/身份、JSON业务结果和场景集合契约。Python live入口调用该库；smoke\_http.sh仅保留必要包装，不再独立维护“302就是登录成功”。现有visual\_verification的页面身份映射可引用其已读定义，但不能用读取开发conf的read\_password回落；角色/资料解析以现行源模板为准。使用标准库HTML解析能力或已确认的核心依赖，不新增浏览器库到产品requirements。

每场景输出ID、required、调用主体类别、认证类型、期望/实际状态、脱敏路径、最终同源判定、身份/业务契约布尔结果及失败原因；不保存密码、Cookie、CSRF、Bearer、原始登录响应或含凭据的完整API/HTML正文。API结果中的req\_url等可能含业务密钥，只记录必要结构/计数和安全哨兵ID。HTTP成功与清理成功分别记账，fixture启动失败为ERROR/NOT\_RUN，不能包装成业务断言FAIL。

## 5. 范围、复用与API假设验证

| 拟改/拟增（planned） | 职责与限制 |
| --- | --- |
| verify\_all.sh、verify\_golden\_path.sh、verify\_docker\_compose.sh、verify\_cronpilot\_docker\_mac.sh | 四个薄包装入口，统一拥有交接/输出；无危险回落；保留有价值安装、重启、CLI、空库和HTTP断言。 |
| 新增scripts/verify\_acceptance.py、scripts/acceptance\_resources.py | 专用于验收profile的调度与工作区/进程/Compose拥有管理，不做通用任务框架；复用既有后端资源契约/字段思想，不在backend\_test\_resources中重做数据库实例管理。 |
| 新增scripts/acceptance\_http.py；smoke\_routes.py live/CLI；smoke\_http.sh | 统一精确判定与凭据输入；内存smoke的43声明和已完成单界面去重不回退；内部/live两种保证分开。 |
| verify\_backend\_contracts.py生命周期selector；新增tests/test\_acceptance\_resources.py、test\_acceptance\_live\_contract.py、test\_acceptance\_lifecycle.py | 生命周期selector委托同一实现，完整场景未满足前继续NOT\_RUN；资源/HTTP/真实生命周期分别测试，不凭mock通过宣称已跑Docker。 |
| tests/test\_test\_governance\_validators.py、test\_ui\_test\_contract.py、tests/README.md、AGENTS.md、项目/测试规则、相关CI路径（unit-tests.yml、smoke-routes.yml、release-asset.yml） | 保留原测试并补调用方/反例；文档说明新参数/范围与拒绝；现有smoke CI继续内存运行，发布golden适配无.git包；不创建平行全量CI。unit-tests的既有behavior job补拥有服务live契约入口，smoke-routes补共享HTTP库的触发路径，release-asset仅适配golden输出/证据；docker-install-verify及其安装矩阵保持。 |
| 只读依赖 | 人工启动/停止、安装/venv helpers、根Dockerfile/Compose、app/鉴权和模板。需要修改其产品行为时先补设计，不在本批越界。 |

**实现依据已读：**restart\_local默认force及process.sh按端口发信号；runtime探测/venv\_helpers可创建或重建环境，故仅换cwd/链接venv不充分；OwnedSQLiteDirectory有本进程分配能力、inode/nonce和身份拒绝，OwnedDockerService有daemon、ID/标签/镜像/端口校验，可复用契约但不是现成的HTTP/Compose生命周期实现；owned\_service展示随机端口与创建句柄清理，但数据库/调度器是替身，不能直接称golden部署验证。

已读rbac.login：登录失败也可能302回登录，成功会记录认证副作用；资料GET来自当前DB user，模板有账号/role；\_topbar有用户名/角色标记。已读API before\_request：Token独立于Web Cookie，空全局Token配置可允许无Token，配置异常拒绝；/api/test也经过该guard；api\_return提供整数errcode，cron\_query数据形状已核。已读安装requests/sessions.py确认请求默认跟随重定向，故新判定必须明确关闭并自行校验跳转。方案不提供未读实现的scheduler/DB调用伪代码。

备选：仅created布尔与finally改动小，但挡不住子调用抢占，拒绝；只给live补expect挡不住登录页200/API业务错误，拒绝；完全替换成内存HTTP会丢失真实启动/安装/持久化验证，拒绝。推荐保留原验收目标，替换资源管理与判定边界。

## 6. CLI与兼容性（计划）

保留四个旧路径与--local-only/--docker-only/--codex、--with-compose/--docker-fresh、--rebuild等主要选择，新增--output-dir（省略时只在控制器新建目录输出绝对路径）。互斥或矛盾组合在任何创建前退出2，尤其local-only不能再暗中执行Compose。默认仍表达local+镜像检查，Compose显式选择；--codex的生命周期不能因bind限制被替换成“offline成功”。

保留--live/--port及内存--check；live新增--username、--expected-role、--profile web|api|all（默认all）、--password-env和--api-token-env。web/all要求显式Web主体/角色，api/all要求显式API凭据；api-only不假设Web身份。移除live隐式changeme和开发conf回落；旧明文--password参数删除，在网络/资源动作前以固定脱敏提示退出2，说明改用--password-env；不得让默认argparse错误回显密码参数值到日志。现行“--live --check”说明须随实施更新为显式主体/凭据。keep选项只操作本run，原用户服务保持。工具CLI/退出码行为变化需写Unreleased说明，但不是产品API字段Breaking Change。

```
# 以下均为planned示例，确认且实现后才可执行；输出目录须新/空
bash scripts/verify_all.sh --local-only --output-dir /private/tmp/acceptance-local-new
bash scripts/verify_golden_path.sh --output-dir /private/tmp/acceptance-golden-new
bash scripts/verify_docker_compose.sh --output-dir /private/tmp/acceptance-compose-new
python scripts/smoke_routes.py --live --port 5001 --username my-test-user --expected-role operator --profile web --password-env CP_ACCEPTANCE_PASSWORD --output-dir /private/tmp/live-web-new
python scripts/verify_backend_contracts.py --backend lifecycle --output-dir /private/tmp/lifecycle-new
```

示例未设置任何真实密码、不代表目标已获验证；正式测试须以控制器回报的拥有服务端口替换，不能拿默认5001作破坏性负控。本设计本轮未执行这些planned命令。

## 7. 分批、验收与暂停条件

| 批次 | 交付 | 必需验收与负控 |
| --- | --- | --- |
| S1 创建前准入与危险路径封堵 | 拥有记录、影子目录、四入口委托；未迁移分支明确NOT\_RUN，禁止旧回落。 | 合法新分配正控；缺/伪造marker、软/硬链接、原目录/数据目标、输出非空、重复run、未知参数、分配中途失败均在改配置/信号/Docker/engine前拒绝；--local-only零Docker调用。关闭目标检查的变异必须被负控检出。 |
| S2 live Web/API与shell判定统一 | HTTP库、角色/认证矩阵、精确拒绝与结构化错误；原内存smoke/去重保护保留。 | 合法完整场景PASS；错误登录200/302、外部跳转零后续请求、错身份/角色、缺main/标题、过期Cookie、预期403错成401、API业务错码/形状/媒体错全部失败；bind/依赖/超时分类独立。至少在自建真实socket工厂跑Web和API正反控，另真实浏览器登录与目标角色正/反路径截图，不能只用传输替身。 |
| S3 本地golden与聚合 | 真实私有配置/文件SQLite、初始启动+两轮拥有重启、安装/CLI隔离及结果集合。 | 外部哨兵占用原端口仍存活；原配置存在/缺失/并发修改、DB内容/权限、PID文件不变；初始化/就绪超时、部分创建、重启失败、INT/TERM、子进程异常和清理异常逐项实测。原失败不被cleanup覆盖，必需SKIP不能总PASS；新安装环境缺前置明确NOT\_RUN。 |
| S4 独立Docker/Compose与闭环 | 两个容器入口、aggregate的Docker分支、lifecycle selector及CI/文档收口。 | 真实daemon上对原固定名/默认项目/原端口的外部哨兵验证不碰；独立并发run；daemon/context变化、创建响应丢失、挂载错、标签/ID不符、SIGINT/TERM、keeper显式保留和清理失败矩阵；容器镜像、fresh与持久哨兵断言实际PASS。缺环境只能NOT\_RUN，mock与shell语法不算真容器通过。 |

S1和S2可分别评审，但S3/S4不得在资源护栏负控通过前接触真实资源。S4环境缺失不阻止报告S1–S3各自已验收的事实，也不允许把整项标已完成。若暴露产品Bug，仅保存失败与隔离证据，另出产品修复设计；不修改权限、关闭CSRF或放宽数据库目标来追求绿色。每批修复按七要素复盘并落库，实际PASS后再更新交付状态。

拟测试名称位于三个新模块，**尚不存在**：TestAcceptanceOwnership、TestLiveWebContract、TestLiveApiContract、TestOwnedLocalLifecycle、TestOwnedComposeLifecycle（planned）。快速单元/判定器进入既有discovery；真实进程/容器场景由显式拥有资源入口执行，不能让默认discovery连接用户Docker或5001。计划由verify\_acceptance.py --profile live-contract启动拥有服务验证S2，由现有--backend lifecycle委托同一资源实现验证S3/S4；前者加入现行behavior job，后者按显式本地/容器环境执行并上传分项结果，不能以默认unit跳过替代。被删/替代的旧断言须登记替代ID；原单界面8条守卫、原required-content与视觉校准、原安装与空库/重启断言保留其独立价值。

## 8. 风险、证据与回滚

- 资源身份核对与信号存在平台差异和竞态；采用本次创建句柄/身份复核，不宣称纯PID字符串绝对安全。无法证明时停止清理并记录ERROR，显式恢复本run。
- 源码影子包容易漏掉doc/fixture/执行位或误带凭据；使用白名单+SHA/模式清单，发行包与Git工作区分开记录；不因少输入删测试。
- 运行时只读复用与安装验证有不同承诺；不通过共享venv链接或宿主pip安装制造“安装成功”。默认不自动修Docker、拉镜像或重启用户服务。
- 身份与HTML结构检查可能随模板变更漂移；源模板是依据，跨层测试和负控一起更新，不降级回正文包含关键字或宽状态集合。
- 关闭自动跳转后可能暴露既有强制改密/资料门禁；按前置记录，不自动改已有账号。API默认空Token政策不在本设计修改。
- 已解压发行包无.git、CI的python版本与Docker环境差异要实测；工作流源码可验证不等于远端Actions/分支保护已生效。
- 回滚仅撤回本批精确工具补丁；安全入口出现未完成不能回滚成默认项目清理/固定名删除。保留原错误、源码快照和清理失败，不通过恢复旧宽松判定“消红”。

证据统一包含命令、source\_kind/HEAD/dirty/输入SHA与执行位、解释器/依赖/平台/镜像身份、所选required场景集合、实际结果、主错/清理错、资源创建和清理事件。子进程原始日志须在写出时脱敏，不能只在展示层遮盖。只归档本次生成的非敏感证据；历史视觉基线、截图、复盘原件和单界面清理记录保持字节，不通过重建旧证据改变结论。

## 9. 本轮实际核查与设计验证

实际复核旧路径源码40文件；对11个shell分别执行bash -n，仅证明语法可解析，没有执行入口。本轮运行既有tests.test\_ui\_test\_contract及TestSmokeResultContract，共**10条通过、0失败、0跳过**。这不能证明待改生命周期/live能力已经实现。

使用当前实际\_run\_live\_smoke函数加纯传输替身复现：合法对照与三类变异（登录页200、受保护users403、API HTTP200+errcode=1）均被旧逻辑判为26项通过/0失败。该复现只证明判定器组合误判，**无真实socket、数据库、应用启动或用户登录**；绝不把它称为HTTP/E2E。资源风险根据源码和调用链定位，没有执行危险cleanup、旧golden或Docker命令。

```
# 本轮已经实际执行
.venv-py311/bin/python -m unittest tests.test_ui_test_contract tests.test_test_governance_validators.TestSmokeResultContract -v
# 各脚本分别运行bash -n，完整argv见shell-syntax.json归档
```

[源码、基线日志及可重放判定复现归档](../qa/evidence/acceptance-lifecycle-live-design-2026-11-16/originals.tar.gz) · [逐成员路径与SHA](../qa/evidence/acceptance-lifecycle-live-design-2026-11-16/ledger.json) · [最新设计检查命令与结果](../qa/evidence/acceptance-lifecycle-live-design-2026-11-16/design-checks.json)。本轮对产品源文件、既有基线及此前审查/清理证据做SHA核对；未主动修改这些对象。首轮文档检查全部通过，但源码保护发现verify\_backend\_contracts.py漂移，因此原检查整体保留FAIL，不掩盖成来源稳定。已复读新版本，确认生命周期设计边界不变；[复核源码与差异结论](../qa/evidence/acceptance-lifecycle-live-design-2026-11-16/source-recheck.tar.gz)及[复核SHA](../qa/evidence/acceptance-lifecycle-live-design-2026-11-16/source-recheck-ledger.json)独立保留；最终检查明确区分该已复读漂移与其余未变源码。未探测今日Docker可用性，不把11月13日的环境失败当成今日已验证事实。

依据：[测试评估F01/F02](../qa/test-suite-and-gates-assessment-2026-11-13.html)、[已完成的单界面清理](single-ui-test-residue-cleanup-design-2026-11-13.html#delivery)、[测试权威规范](../qa/测试质量与验收规范.html)、B4已确认资源契约。本轮无修复动作，不将设计建议写成已落地防护或修复复盘。

**历史Review确认范围（已确认）：**上述四入口及间接Docker/安装边界、统一live判定、CLI迁移、S1–S4的分批验收与未完成时拒绝策略。确认已收到；未完成必需矩阵仍保持NOT\_RUN/ERROR，不请求发布或连接GitHub。

[Markdown版](acceptance-lifecycle-and-live-smoke-design-2026-11-16.md) · [文档索引](../index.html)

## 10. 分批实施、验收与复盘

**整体未签收。**实施记录、最新命令/结果、断言替代清单和剩余矩阵统一见[实施验证与七要素复盘](../qa/acceptance-lifecycle-live-delivery-2026-11-16.html)（[Markdown](../qa/acceptance-lifecycle-live-delivery-2026-11-16.md)）。S1危险回落已封堵；S2以真实拥有服务、四主体浏览器和逐因负控为签收依据；S3与S4不能由单测或旧运行时镜像抵扣。

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
