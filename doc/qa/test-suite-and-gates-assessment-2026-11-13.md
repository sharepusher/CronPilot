# CronPilot当前测试用例与门禁全面专业评估（2026-11-13）

> HTML 版：[test-suite-and-gates-assessment-2026-11-13.html](test-suite-and-gates-assessment-2026-11-13.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 当前测试用例与门禁全面梳理及专业评估

rev.2 · 2026-11-13（Asia/Shanghai）· 审查对象：当前脏工作区，而非仅 HEAD。HEAD：`764a3ad117eb0cff4335eb4bb843144d949937f7`；状态：审查报告；建议未实施，不代表修复或发布签收。

## 版本记录

rev.2：追查确认当前40个模板全部位于redesign/，页面路由无旧版模板分流；cp\_ui\_version未被产品读取，ui\_mode虽被注入但无当前模板/前端消费者。更正F04和建议，不再把Classic/Console视为现行支持模式。[rev.1原文归档](evidence/test-suite-audit-2026-11-13/report-rev1.tar.gz)及[SHA](evidence/test-suite-audit-2026-11-13/report-rev1-sha256.json)保留。仅文档澄清，未改产品或测试。

rev.1：全量目录/AST盘点、14个工作流及关键执行器审查，按风险抽查断言、夹具与副作用；执行 Python discovery、JS、隔离HTTP、真实浏览器、SQLite专项和静态门禁；保留环境失败与源码漂移的首轮记录。最新命令与结果见第7节及证据摘要。

## 1. 结论与适用边界

**测试体系有较强的业务保护价值，新增治理机制方向专业，但目前不能把“门禁绿”直接等同于生产能力完整可信。**主要问题不是测试数量过多，而是新旧入口的验收语义、资源隔离与证据边界没有完全统一。应先纠正假阳性与清理风险，再补真实后端和关键浏览器动作，最后依据覆盖替代关系优化重复与耗时。

| 评估维度 | 判断 | 理由与限制 |
| --- | --- | --- |
| 合理性 | 总体合理，执行分层仍有混杂 | RBAC、Scope、部分更新、状态机、迁移、SSRF和发布资产均对应真实风险；统一unit实际上同时收集静态/纯函数/内存应用/文件持久化/发布脚本模拟，并非纯单元层。 |
| 必要性 | 高风险回归必须保留，未证明可大规模删减 | 缺键Cookie、范围外组保留、零DML、错误阶段、锁释放、历史文案和副作用均有独立价值。常量/列存在性与源文本检查可合并组织，但不能用“断言少”直接判无效。 |
| 准确性 | 新治理器较强，旧冒烟与若干允许路径偏弱 | 已有真实生产JS负控、截图尺寸/身份检查、完整场景集合和源码变化拒绝；旧live冒烟仍可接受401/403/404，部分正向用例容忍任意302，双版本标签也没有对应独立模板。 |
| 专业性 | 具备规范与审计基础，尚缺完整运行闭环 | 已有源码指纹、独立视觉基线审批设计、隔离服务、资源拥有证明及失败原件保留；MySQL完整矩阵/Redis/生命周期尚未完成，远端保护设置和Actions状态本轮未验证，运行成本与关键变异检出率缺持续指标。 |

本报告不使用主观百分制。审查范围包含 tests 下全部匹配文件的AST与目录盘点、scripts 下验收/检查入口和全部workflow；语义深读按风险抽样，**不是逐条人工证明1,410个方法全部充分，也没有测得全仓行/分支覆盖率**。附录给出115文件清单、直接声明方法数及模块说明；机器清单保留每个方法ID、起始行、skip装饰器与断言调用数。断言计数只作导航，不作质量评分。

重点深读：run\_test\_gates、run\_unittest\_gate、test\_preflight、verify\_all、smoke\_routes、verify\_test\_governance\_b2/browser、visual\_verification、verify\_visual\_gate、visual\_baseline\_contract、backend\_test\_resources与verify\_backend\_contracts；样本包括test\_user\_reactivation、test\_user\_edit\_scope\_projection、test\_user\_edit\_sqlite\_boundary、test\_redesign\_sidebar、test\_job\_log\_detail\_integration、test\_job\_log\_outcome\_filter、test\_single\_task\_lock、test\_metrics、test\_ensure\_business\_tables、test\_config\_keys、test\_orm\_legacy\_guard、test\_run\_test\_gates、test\_test\_governance\_validators、test\_test\_preflight、test\_request\_tracking\_urls\_integration及生产JS加载测试。

## 2. 当前测试版图

盘点口径：tests/test\_\*.py 顶层类直接声明的 test\_\* 方法；不把subTest、JS组、HTTP观察、浏览器场景相加。发现115个Python文件、1,410个方法、27,347行；本口径未发现同一类内重复方法名覆盖。另有6个CJS文件、14个workflow。数量是本次盘点的观察，不是覆盖率承诺。

| 风险族与代表文件 | 真实保护与必要性 | 不足/专业边界 |
| --- | --- | --- |
| 认证/Session/Token：test\_user\_reactivation、logout\_csrf、login\_limiter、api\_scope\_s6 | 缺版本键fail-closed、版本不匹配、停用与重启用、Token作用域/过期、CSRF；必须保留 | 合成session便利夹具不能代替旧Cookie否定用例；现有缺键专用用例有独立价值。 |
| RBAC/Scope：rbac\_global\_scope\_assignment、rbac\_scope、redesign\_sidebar、tag\_scope、registration\* | 角色×全局/业务组×目标边界；权限读取与禁止入口都必要 | 部分蓝图夹具没有完整工厂hook；允许路径需精确页面/角色，单个403无法说明拒绝原因。 |
| 用户编辑：user\_edit\_change\_set、scope\_projection、sqlite\_boundary、postcommit\_boundary | 字段意图、当前授权、并发、范围外保留、无变化零副作用、提交后未知结果；保护强 | 内存SQLite与mock锁不能证明InnoDB真实等待/释放；对应MySQL专项仍需完成。 |
| 任务编辑/状态/退役：cron\_edit\_\*、cron\_status\_\*、cron\_retire\*、cron\_persistence | 并发revision、noop、允许字段、调度副作用与持久化；有独立契约 | Mock调度器隔离有必要，但不证明真实调度生命周期和执行器互斥。 |
| 执行/HTTP安全：p0\_phase\_a、cron\_execution\_transport、cron\_timeout\_types、cronpilot\_sign | SSRF、签名、超时、重定向与响应状态分类，直接关联安全与可用性 | DNS/网络替身验证逻辑，环境集成另验；不应为追求真实网络而让PR依赖公网。 |
| 调度/锁：scheduler\_db、single\_task\_lock、dashboard\_next\_run、overdue\_detection | 调度同源时间计算、锁token正确性、持久化读取 | FakeRedis不解析Lua且不实现TTL；不能声称已验证Redis过期和跨客户端原子性。 |
| 日志/可观测性：job\_log\_\*、execution\_\*、request\_track\*、request\_trace\*、logrotate\_handlers、metrics | 失败阶段、脱敏、关联ID、最终响应、日志轮转与可选依赖兜底；不是单纯展示测试 | 纯文本/字段存在性只证明结构；指标调用不抛异常属于兼容性测试，数值累计语义需单独目标。 |
| 迁移/配置/框架：ensure\_business\_tables、config\_keys、requirements\_timezone\_contract、repositories\_phase\_b、orm\_legacy\_guard | 历史表迁移、幂等/歧义拒绝、示例配置可达与ORM约束 | MySQL SQL文本/替身验证不是执行结果；豁免配置只登记消费位置不自动证明消费行为。 |
| 界面结构/静态：ajax\_form\_guard、form\_name\_guard、request\_trace\_forms、check\_ui\_contract | 阻止已发生的标签/重复字段/按钮契约错误；低成本，值得保留 | 静态存在标记不能证明点击、表单序列化、modal可见与响应跳转。 |
| 发布/部署/文档资产：release\_asset、release\_publish\_workflow、qa\_image\_migration、doc\_debt\_reconciliation | 资产一致性、发布前拒绝、原件保全、链接与索引治理 | 本地shell替身不是GitHub真实发布；历史证据回放不等于当前产品执行。 |
| 判定器自身：run\_test\_gates、test\_preflight、test\_governance\_validators、backend\_test\_resources | 防空集合/缺场景假绿、生产JS变异、基线不可自批、连接前拒绝与初始化失败清理；专业且必要 | 这些通过只说明守卫能检出已校准的故障集合，不能外推所有业务正确。 |

## 3. 门禁执行关系与CI清单

现行主入口 run\_test\_gates.py：unit→标准discovery；js→自动发现6文件并由node执行；http→4个固定类中的11方法；browser→12页身份+2条viewer拒绝；visual→12页与独立审批基线比较。默认只跑js/http/browser，**不包含unit、visual、真实后端或所有静态脚本**。--list为目录，不执行验收。http类名单为人工维护，不能自动发现新类。backend入口独立于该runner。

| 工作流 | 实际边界 | 专业评价/执行范围 |
| --- | --- | --- |
| unit-tests.yml | Python 3.8–3.11 discovery；独立3.11+Node22行为job跑JS/HTTP/browser | 支持版本矩阵合理，行为job承担真实socket与Chrome；未提供MySQL/Redis服务或业务表单完整矩阵。paths未含frontend/\*\*、pyproject.toml。 |
| smoke-routes.yml | 3.11内存工厂、关闭CSRF、86次请求 | 适合渲染故障，不应称86条独立路由或双模板功能签收；config.py/configs.py改变不会触发该workflow。 |
| visual-regression.yml | Ubuntu24.04、固定40位独立基线ref、只读比较、缺审批阻断 | 方向正确；本轮本地缺review，远端变量/分支保护不明。paths没有frontend/\*\*或conf.ini.example。 |
| visual-baseline-candidate.yml | 手动生成CANDIDATE与截图，不回写、不审批 | 与比较分开合理；手动候选成功不是产品视觉门禁通过。 |
| ruff-lint.yml | ruff check app/ | 有必要；未覆盖datas、configs与scripts/tests，工具版本未固定；F401全局忽略意味着不能声称所有未用导入均受保护。 |
| ui-contract.yml | Redesign模板/样式静态扫描+判定器测试 | 有效执行团队维护契约，非可用性或交互证明；扫描入口与触发目录须一同维护。 |
| color-audit.yml | 模板/Vue颜色硬编码 | 维护语义令牌纪律合理，不能证明色差、对比度或可访问性。 |
| frontend-build.yml | Node20、npm ci/build、比较已跟踪dist差异 | 必要；构建一致性不等于组件行为。当前git diff不会观察新增未跟踪产物，是需校准的边界。 |
| docs-sync.yml | pending、HTML↔MD及术语 | 防双源漂移，合理；不是文档语义准确性验证。术语与unit job存在重复，可评估归属。 |
| doc-completeness.yml | 登记、链接、图片、OPT、原件回放 | 对大量治理资产有价值；保护历史证据不能替代新产品测试。大型归档回放可按资产变更分流但不得删保护。 |
| version-consistency.yml | 完整tags与README/路线图/Release对齐，检查Unreleased残留 | 发布阶段有价值；普通开发PR也禁止实质Unreleased，触发阶段与约定需明确，见R4。 |
| install-full.yml | 3.8–3.11完整依赖安装、gevent/gunicorn/APS import | 合理，不能当成Gunicorn真实HTTP运行。 |
| docker-install-verify.yml | Ubuntu/Rocky/CentOS安装构建；Dockerfile内执行启动HTTP探针 | 覆盖目标部署路径有价值；本轮未执行，不能以workflow存在声称通过；不验证真实生产业务角色操作。 |
| release-asset.yml | tag/manual；版本、图片、归档两次重建、校验、黄金路径和发布步骤 | 资产重建与显式发布边界有价值；本轮未连接GitHub/未发布，脚本测试不代表远端凭据和权限已验证。 |

本地存在但未在workflow/统一runner直接调用的检查：check\_dead\_css、check\_css\_token\_reachability、check\_brand\_svg\_consistency、check\_postmortem\_completeness、check\_route\_completeness、assert\_framework\_pins、audit\_button\_classes。部分内容在discovery或其他工具被间接保护，故应称“无直接统一执行入口”，不能一概称完全没有CI保护。建议建立显式登记的执行/触发/替代ID映射。

## 4. 代码可定位的主要问题

### F01 · P1：旧全量脚本会清理非本次拥有的服务

`scripts/verify_all.sh:verify_all_cleanup`不论本次是否启动本地服务，均执行stop\_local；并无条件docker compose down，--local-only也会经过该清理。compose使用仓库默认项目，没有独立run所有权。即使备份conf.ini，也不解决“停止用户既有服务”的权限边界。与当前资源规范冲突，属于测试工具安全风险；本轮只读确认，没有运行该脚本或实际停止任何服务。另有结果语义问题：黄金路径遇沙盒bind限制时输出SKIP后调用ok计入PASS，--codex也有类似分支；“全部验收通过”不等于所有必需动作完成。定位：verify\_all.sh:44、57、133。

建议优先迁移到本run目录、随机端口和唯一compose项目，只清理实际创建的PID/容器；在私有夹具中放置外部哨兵，覆盖参数错误、初始化失败、信号退出与正常退出。验收必须证明所有路径都不碰外部哨兵，不能只测正常路径。

### F02 · P1：live冒烟可把拒绝和错误页面判为成功

`scripts/smoke_routes.py:_run_live_smoke`检查时将expect传None，对多数无content\_assert路由只排除500/system err；login跟随跳转后只看状态，没有确认最终身份。直接调用生产判定器，本轮观察401、403、404、302配无关正文均返回True。内存冒烟的cron\_add允许(200,403)，POST只核HTTP状态而不核JSON业务成功/数据写入。

因此它仍可保留为“有限无500渲染探针”，但不能证明登录成功、允许动作可达或写入完成。建议按role+route固定预期状态、最终路径、页面身份与业务结果；增加“登录页200、错误身份、403、HTTP200业务失败、空内容”负控。新HTTP/browser门禁已有较强断言，不能倒推旧入口同样可靠。

### F03 · P2：正向权限测试容忍任意重定向

`tests/test_redesign_sidebar.py:TestRedesignSidebarHTTPAccess.test_operator_allowed_cron_add`（实际类名以方法清单为准）注释要求200，断言接受[200,302]；`test_job_log_detail_integration.py:test_job_log_item_list_by_trace_id`同样接受302且仅200检查正文。若因鉴权失效跳回登录，两者仍可能通过。本轮在不执行数据库setUp的情况下，直接调用实际Operator测试方法并注入302 /rbac/login响应，方法仍通过；校准结果已归档。定位：test\_redesign\_sidebar.py:311、test\_job\_log\_detail\_integration.py:318。反向viewer403样本较精确，不应连同这些正向样本一起删除。

建议允许路径断言精确200、目标main作用域和主体；确需302时验证Location目的路径及最终身份。负向原因与无受保护副作用要同时验证。验收通过私有夹具注入“302到登录”验证用例确实失败。

### F04 · P2：v1/v2标签与真实渲染面不对应

smoke\_routes用cp\_ui\_version=v1/v2重跑同一清单；当前生产app未消费该Cookie，ui\_mode.py读取的是cp\_ui\_mode。main/views.py当前相关路由固定render\_template('redesign/...')。故86是43种定义×两轮UI标签的请求观察，而非86条独立路由或两套不同模板覆盖。进一步追查确认：当前40个模板全部位于app/templates/redesign/，没有旧版v1模板。ui\_mode虽然仍由工厂context\_processor注入，但当前模板/前端没有消费ui\_mode、data-ui-mode或cp\_ui\_mode；\_base.html仅输出data-theme。详情测试中的classic/console Cookie也没有形成独立UI模式覆盖。因此当前不存在可访问的旧版v1页面，v1/v2双模板测试属于迁移后的历史残留。

建议将测试与现行单一Redesign界面对齐：移除无效双版本参数和命名，按业务场景保留有效断言及替代ID；ui\_mode中的theme/sidebar\_collapsed仍有消费者，清理时只处理已证实无消费者的模式字段，不能整文件删除。task\_detail\_v2是现行端点名称的历史后缀，不表示仍有v1端点。清理测试/产品残留仍须按仓库设计确认流程执行。

### F05 · P2：源码指纹遗漏部分实际输入

`scripts/test_preflight.py:SOURCE_ROOTS/SOURCE_FILES/SOURCE_SUFFIXES`没有manage.py、gun.py、pyproject.toml、conf.ini.example、frontend/package.json/package-lock.json；PNG/JSON也不在通用后缀集合。实际inspect\_environment输出确认这些路径没有进入source\_sha256。前后SHA相等只证明已纳入的输入稳定，不能称整个执行输入无漂移。本轮在TestTestPreflight拥有的私有Git夹具中修改manage.py字节，观察head/source\_sha256/source\_modes均相等，确认该输入变化不会被当前比较发现；没有修改真实项目manage.py。定位：test\_preflight.py:15–18。视觉review另有逐PNG哈希保护，不能误说视觉图片完全无保护。

建议按门禁声明输入集合，包含运行入口、测试配置及依赖/构建清单，配置只记录非敏感示例/有效值摘要，禁止归档真实conf.ini凭据；基线引用/图片通过专门契约独立记录。用私有仓库逐一改变这些文件及执行位校准，而非只测app/\_\_init\_\_.py变化。

### F06 · P2：CI路径过滤和执行登记存在边界遗漏

frontend源码/构建配置单独变更会触发dist构建，但unit/behavior和visual的paths没有frontend/\*\*，因而不直接触发其浏览器功能与截图检查；smoke不订阅config.py/configs.py。已有单元可能对相关改动提供部分保护，不能称所有变更完全不测，但“改动→应运行门禁”没有统一依赖登记。若分支保护把路径跳过的workflow列为必需，还可能等待缺失check；远端是否如此本轮未核实。

建议建立输入→门禁映射与工作流paths的契约测试；优先按实际产物消费关系补齐，避免全仓无差别重跑。真实后端与静态脚本也进入登记，但保留明确的本地/PR/夜间/发布阶段差异。

### F07 · P2：初始化故障被汇总为业务FAIL

本轮沙盒内HTTP/browser均在服务就绪前失败，server.log为Operation not permitted；owned\_service抛owned\_http\_fixture\_not\_ready而没有结构化result.json，统一runner因此记录FAIL/command\_nonzero。沙盒外同命令在新目录通过。真实原因是资源初始化环境错误，按权威规范应与断言FAIL区分。

建议子入口在创建资源前登记结果，初始化/依赖/工具异常返回ERROR或NOT\_RUN，并保留首因和清理结果；runner不能凭退出非零猜业务失败。验收分别注入bind拒绝、缺Chrome、超时、业务断言失败、清理异常，确保原因互不冒充。本报告保留两轮输出，没有把首轮抹成通过。

### F08 · P2：新版unit允许跳过，但未声明关键方法的必需策略

run\_unittest\_gate把方法skip列在methods\_skipped，顶层skipped固定0，整体只要求至少一个非跳过且wasSuccessful；这是已文档化的discovery成功语义，不是“伪造所有方法通过”。但当前没有必需方法/允许skip原因清单，新增关键用例意外因缺环境跳过仍可能使unit门禁PASS。实际本轮跳过11条HTTP（已另验）和13条需jq的发布shell用例（本机未执行）。

建议在不破坏跨Python可选依赖策略的前提下，声明安全/发布关键测试在哪个job必须非skip，未满足则阻断相应交付。保留统一discovery并报告方法总数、通过、跳过与原因；不能简单把所有合理可选skip变成失败，也不能让补测HTTP抹去其他13条未验。

## 5. 覆盖缺口与设计取舍：不等于已经发现产品Bug

### R1 · 真实后端签收缺口（高优先级）

verify\_backend\_contracts的SQLite三场景可实际PASS；mysql selector明确mysql\_full\_matrix\_not\_implemented；redis/lifecycle明确batch\_not\_implemented，均非零NOT\_RUN。test\_single\_task\_lock的FakeRedis.set忽略ex语义，eval忽略script文本直接实现预期行为；这可验证生产调用分支与token传递，不能识别Lua脚本语法错误、Redis TTL或多客户端原子性。MySQL DDL文本校验同理不能验证引擎执行。已有B4设计/报告诚实披露未签收，这不是重新发现或声称修复；应继续按已确认范围完成，不重复建平行框架。

### R2 · 浏览器身份矩阵不等于业务动作矩阵

本轮14场景经过真实登录/HTTP/DOM，但12页只goto/检查main及heading/截图，另2页验证viewer拒绝。没有在该统一矩阵中完成填写→模态→确认→请求→结果→DB副作用；其他verify\_user\_edit\_outcomes\_browser等专项确实存在，但未被统一runner默认调度。建议按任务编辑、停启、退役、用户编辑/审批、Token重置选择高风险动作做必需场景，验证失败恢复、重复点击、取消与范围外不变。专项不必全部塞进每次PR；必须有风险触发和独立结果登记。

### R3 · 视觉基线与全图像素指标的边界

独立不可变基线、禁止候选自批、逐图SHA、身份/尺寸检查是必要保护；缺review时阻断是正确行为。本轮本地基线目录只有PNG，没有可信review.json，视觉比较NOT\_RUN，不可声称视觉通过。全图差异比例及抗锯齿容差不等于关键控件可用性，小区域按钮缺失可能低于整图阈值，颜色对比度/键盘可访问性也没有由它证明。建议保留全图指标并对高风险控件增加DOM/交互或局部区域契约；先测典型变异检出，再决定阈值，不能因失败任意放宽。

### R4 · 版本门禁的阶段约束需明确

check\_version\_consistency在开发PR与发布路径都执行Unreleased实质内容禁止，本轮因此失败。若项目明确要求每个PR都已定版，这是刻意严格的策略；若允许Unreleased积累，则会把正常开发状态当发布残留。应由维护者明确开发与发版契约后分层，而不是为让本次检查通过擅自把未发布内容写进正式版本。本轮没有更改任何Release条目。

### R5 · 静态门禁不是语义证明

check\_dead\_css按文本出现判引用，注释或无关字符串可造成假可达；token可达性按全局定义集合判断，不证明加载顺序/作用域可用；ORM AST遇SyntaxError返回空列表，需由编译/import/lint互补；check\_postmortem只核文件/引用，不能证明七要素复盘质量或措施因果性。UI契约、色值、文档同步都应作为有边界的维护策略保留，不能用其通过代替专业Review。建议为高后果判定器补误报/漏报负控，而非给每条正则堆测试。

### R6 · 成本、稳定性与缺陷检出率缺可量化反馈

第一轮discovery耗时约8分半，包含大量数据库/哈希/工厂初始化；CI又跨4个Python版本执行，不能据此推算远端时长。最大的三个测试文件均超过千行，维护成本值得跟踪，但文件大不等于用例冗余。目前workflow/入口未配置全仓覆盖率趋势、关键分支覆盖、统一慢用例与flake重试台账；有针对性的变异校准已存在，应肯定而非声称完全没有变异测试。

建议先记录每方法时长、失败与重试原因，锁定安全分支的缺陷种子检出率，再考虑减少重复建库/重复认证夹具、按风险分流跨版本矩阵。不要以固定总覆盖率百分比或测试数量作为KPI；属性测试可优先用于cron输入、URL查询多值及编辑字段投影，而非强制为全部CRUD引入新框架。

### R7 · 治理状态元数据已有漂移

测试质量与验收规范首段仍写“B3–B5未实施”，同页后文已写B3基线机制实施，且当前有B3交付报告及B4.1验收。HTML/Markdown完全同步仍可同时包含过期状态。建议将规范约束与实施状态分开，实施事实链接到有源码/时间/结果的交付记录；对现行入口和阶段状态做针对性检查，不能把双格式同步作为事实准确的证明。

## 6. 保留、合并、补齐的优先顺序

1. **先处理验收真实性与资源边界：**F01/F02；加外部哨兵与错误页面负控，修复前限制旧脚本的验收声明和运行范围。
2. **再对齐关键测试契约：**F03/F04/F07/F08；正向精确成功、错误分类、skip必需策略、真实UI模式身份，先保留覆盖再去重。
3. **闭合已有真实后端设计：**R1；按B4分批推进MySQL/Redis/生命周期，不用SQLite/Fake替代签收。
4. **补来源与CI触发：**F05/F06；输入集合、基线引用、门禁阶段与执行/替代关系可验证登记。
5. **建设高价值浏览器动作与视觉审批：**R2/R3；角色×数据×动作矩阵和可信基线，缺环境保留NOT\_RUN。
6. **最后按证据提效：**合并真正重复的模式重跑；将相近常量检查组织为参数化子例，保留历史否定输入和诊断；优化昂贵夹具，建立慢例/flake台账。没有替代ID与边界证明前，不建议直接删除任何整个测试文件。

以上为评估建议，不是已确认的新实现设计。本轮仅新增审查文档和证据并登记索引，没有修改产品、测试、门禁、依赖或CI行为；因此没有“已修复”事项，也没有将未做的预防措施写成已落地。后续修复须正式设计确认、七要素复盘与验证。

## 7. 本轮执行证据与可复验命令

| 运行 | 外层结果 | 实际边界/说明 |
| --- | --- | --- |
| unit | ERROR | source\_changed\_during\_run；方法通过1386，跳过24，失败0，错误0 |
| unit-rerun | PASS | unit=PASS；方法通过1386，跳过24，失败0，错误0 |
| js | PASS | js=PASS |
| behavior | FAIL | http=FAIL; browser=FAIL |
| behavior-approved | PASS | http=PASS; browser=PASS |
| visual | FAIL | visual=NOT\_RUN |
| sqlite | PASS | complete\_required\_matrix |

独立计数：JS为6文件；HTTP为11场景；浏览器为14场景；SQLite为3场景；冒烟为86次请求、0失败。18项静态检查17通过，版本一致性因Unreleased实质内容退出1；并非全套门禁通过。首轮源码漂移文件为scripts/backend\_test\_resources.py。第二轮结果以该轮manifest为准，不能累计方法数。索引检查器4条通过。当前开发SQLite仍可读到18张表（只读表清单观察，不宣称数据逐字节未变）。归档490个成员，逐成员路径/字节SHA已回读核验。最终文档检查详[final-checks.json](evidence/test-suite-audit-2026-11-13/final-checks.json)。

首轮与重跑分别保存，不能把不同源码版本拼成一轮全量。HTTP/browser中调度器与外联为替身；SQLite只证明对应三场景。未运行旧verify\_all以避免接触既有生命周期；未连接真实MySQL/Redis、未执行Docker安装或GitHub远端Actions/分支保护审查、未发布。缺jq的13项本地发布shell测试未完成。当前5001端口起始无服务（curl退出7/状态000），未为纯文档审查启动产品调度服务；开发SQLite表清单保全单独观察。文档可通过本地HTML打开；最终索引/双格式/链接检查另记。

```
.venv-py311/bin/python scripts/run_test_gates.py --gates unit --output-dir /private/tmp/audit-unit-new-empty
.venv-py311/bin/python scripts/run_test_gates.py --gates js http browser --output-dir /private/tmp/audit-behavior-new-empty
.venv-py311/bin/python scripts/verify_backend_contracts.py --backend sqlite --output-dir /private/tmp/audit-sqlite-new-empty
.venv-py311/bin/python scripts/run_test_gates.py --gates visual --baseline-dir tests/visual_regression/baseline --output-dir /private/tmp/audit-visual-new-empty
.venv-py311/bin/python scripts/smoke_routes.py --check
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
```

上述为复验模板，不表示再次执行已通过；output-dir须新/空。macOS系统Chrome须显式--executable-path，本轮路径和版本记录在原始manifest。源码漂移时应停止把结果当当前快照保证，重跑于新目录。[逐轮摘要](evidence/test-suite-audit-2026-11-13/summary.json)、[原始日志/清单/截图与审查源码归档](evidence/test-suite-audit-2026-11-13/originals.tar.gz)、[归档成员与SHA台账](evidence/test-suite-audit-2026-11-13/ledger.json)；源码覆盖边界同F05；归档的source/为报告冻结时读取的审查源码，逐轮manifest的SHA各自独立，并非声称已完整还原首轮漂移前的整个工作区。内置浏览器尝试打开本地file:协议被URL安全策略拒绝，未绕过；未完成报告的自动视觉预览，保留文件存在、解析结构和链接校验作为可访问性证据。

## 附录A：完整Python测试文件清单

模块说明来自文件docstring，不代表独立语义验收；无说明处明确标记。方法起始行、装饰器及断言统计见归档inventory.json。类内继承/动态生成不适用本AST口径，本轮discovery计数与该口径一致。

| 文件 | 直接声明方法 | 行数 | 模块说明 |
| --- | --- | --- | --- |
| tests/test\_ajax\_form\_guard.py | 4 | 127 | 静态门禁：Redesign js-ajax-form 必须配对 js-ajax-submit。 |
| tests/test\_api\_path\_guard.py | 1 | 78 | 静态门禁：模板中硬编码的 /api/ 路径必须在实际路由中存在。 |
| tests/test\_api\_scope\_e2e.py | 5 | 212 | L2 persistent-DB integration tests for API /api/cron scope persistence. |
| tests/test\_api\_scope\_min.py | 13 | 242 | API 层最小 Scope 止损（见 doc/RBAC与群组权限管理评审报告.html）。 |
| tests/test\_api\_scope\_s6.py | 53 | 792 | S6：用户级 API Token + 自动过期 + Scope 隔离。 |
| tests/test\_b1\_execution\_status.py | 39 | 207 | B1 执行状态机单元测试（OPT-P1-01 Phase B1）。 |
| tests/test\_b2\_timeout\_config.py | 14 | 158 | B2 per-task timeout\_sec 配置单元测试 |
| tests/test\_backend\_test\_resources.py | 15 | 221 | B4.1 allocation capability, before-connect rejection and failed class setup. |
| tests/test\_check\_conf\_production.py | 4 | 62 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_check\_doc\_completeness.py | 4 | 55 | Regression tests for the doc index structure gate. |
| tests/test\_check\_terminology.py | 13 | 140 | Regression tests for the business terminology gate. |
| tests/test\_check\_ui\_contract.py | 33 | 288 | Unit tests for scripts/check\_ui\_contract.py |
| tests/test\_codex\_runtime.py | 3 | 28 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_config\_keys.py | 2 | 67 | Guard tests: conf.ini.example keys must actually reach runtime config. |
| tests/test\_cron\_edit\_apply.py | 15 | 205 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_cron\_edit\_baseline.py | 6 | 91 | Exercise the actual baseline command and detect injected observable regressions. |
| tests/test\_cron\_edit\_concurrency.py | 22 | 328 | 并发编辑契约：有效差异、原始基线与数据库版本条件。 |
| tests/test\_cron\_edit\_noop.py | 18 | 226 | 验证无变更的实际 SQL/事务/外部副作用，以及真实变化不被误吞。 |
| tests/test\_cron\_edit\_status.py | 2 | 109 | 编辑任务不得默认把暂停态改成运行中。 |
| tests/test\_cron\_execution\_transport.py | 3 | 179 | Task trigger transport contract: a first-hop redirect is a failed run. |
| tests/test\_cron\_ops\_integration.py | 7 | 292 | Redesign Dashboard 任务操作全链路集成测试。 |
| tests/test\_cron\_persistence.py | 5 | 249 | L2 persistent-DB integration tests for cron CRUD lifecycle. |
| tests/test\_cron\_run\_now.py | 11 | 262 | 任务列表「立即执行」接口。 |
| tests/test\_cron\_schedule\_display.py | 9 | 76 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_cron\_status\_apply\_d2.py | 6 | 91 | 真实 JobStore 下验证启停结果、同目标重试和版本冲突。 |
| tests/test\_cron\_status\_logging\_d2.py | 1 | 42 | 日志故障不能反向撤销已完成的真实调度操作。 |
| tests/test\_cron\_timeout\_types.py | 5 | 52 | 共享规范化必须接受真实 Schema 的 int 输出，拒绝非法类型而非截断。 |
| tests/test\_cronpilot\_sign.py | 2 | 42 | 签名函数测试：直接加载模块，避免 import app 触发 Flask/APScheduler 初始化。 |
| tests/test\_csrf.py | 8 | 155 | OPT-P0-11 CSRF unit tests (bypass disabled). |
| tests/test\_csrf\_integration.py | 4 | 173 | CSRF 全链路集成测试（requests.Session，不依赖浏览器）。 |
| tests/test\_dashboard\_next\_run.py | 6 | 91 | 下次执行 / 有效 crontab 与 APScheduler CronTrigger 对齐。 |
| tests/test\_dashboard\_partial.py | 4 | 136 | OPT-P1-17: Test AJAX partial refresh for v2 dashboard filters. |
| tests/test\_dashboard\_stats\_stability.py | 5 | 183 | Tests: Dashboard stats should NOT vary with display filters. |
| tests/test\_doc\_debt\_reconciliation.py | 20 | 321 | Preservation, independent negative controls and recovery on disposable repositories. |
| tests/test\_doc\_image\_assets.py | 3 | 88 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_ensure\_business\_tables.py | 13 | 483 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_exec\_logs\_partial.py | 6 | 213 | OPT-P1-18: Test AJAX partial refresh for v2 execution logs filters. |
| tests/test\_execution\_context\_executor.py | 1 | 49 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_execution\_observability\_contract.py | 11 | 185 | B0 / R3 observability contract gate. |
| tests/test\_execution\_tracer.py | 4 | 84 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_form\_name\_guard.py | 2 | 100 | 静态门禁：cron\_add/cron\_edit 表单的 name 属性必须与 CronFormValidator.vue 的选择器一致。 |
| tests/test\_ghost\_job\_cleanup.py | 10 | 261 | Tests for OPT-P0-20: ghost job cleanup and retire flow hardening. |
| tests/test\_id\_autoincrement.py | 3 | 127 | Database-owned ID allocation regression tests (OPT-P0-21). |
| tests/test\_id\_generator.py | 10 | 135 | tests/test\_id\_generator.py — 50-bit ID 生成器测试（OPT-P0-21）。 |
| tests/test\_import\_smoke.py | 9 | 46 | Import 冒烟测试：确保所有 Blueprint 路由模块可成功 import。 |
| tests/test\_job\_health.py | 12 | 337 | OPT-P2-13 job\_health 写路径单测。 |
| tests/test\_job\_log\_detail\_integration.py | 13 | 343 | 执行记录详情页端到端渲染测试。 |
| tests/test\_job\_log\_display.py | 5 | 42 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_job\_log\_id.py | 3 | 81 | 执行记录 trace\_id 必填（与触发请求 / add\_log 可追溯）。 |
| tests/test\_job\_log\_outcome.py | 19 | 132 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_job\_log\_outcome\_filter.py | 9 | 65 | OPT-P1-01c outcome 筛选。 |
| tests/test\_job\_log\_retention.py | 1 | 14 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_lifecycle\_logging.py | 21 | 333 | 任务链路日志完整性 — 新增字段与日志覆盖验证。 |
| tests/test\_logging\_format.py | 3 | 93 | 日志格式契约测试：验证 JSON 字段与 timestamp ISO-8601 合规性。 |
| tests/test\_login\_limiter.py | 9 | 163 | OPT-P0-13: 登录防暴破限流器单元测试。 |
| tests/test\_logout\_csrf.py | 2 | 82 | Tests for logout CSRF protection (S1 + S2 security fix). |
| tests/test\_logrotate\_handlers.py | 6 | 104 | External rename/create, lifecycle ownership and failure isolation contracts. |
| tests/test\_mapped\_model\_guard.py | 1 | 54 | Phase D2：datas/model 须使用 Mapped / mapped\_column（SA 2.0 声明式）。 |
| tests/test\_metrics.py | 13 | 119 | Tests for app/metrics.py — Prometheus metric declarations. |
| tests/test\_operation\_log.py | 15 | 378 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_oplog\_audit\_partial.py | 10 | 243 | OPT-P1-19: Test AJAX partial refresh for v2 operation log and audit logs. |
| tests/test\_orm\_legacy\_guard.py | 8 | 245 | 静态门禁：禁止 app/ 回潮 ORM Legacy API（Phase C）。 |
| tests/test\_overdue\_detection.py | 12 | 133 | Unit tests for \_compute\_overdue\_map() overdue detection logic. |
| tests/test\_p0\_phase\_a.py | 41 | 461 | Phase A (P0) 回归测试：不依赖真实 MySQL，使用内存/SQLite。 |
| tests/test\_pagination.py | 13 | 164 | Phase A0：Query Contract（PageQuery / PaginationResult / paginate\_select）。 |
| tests/test\_qa\_image\_migration.py | 5 | 64 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_rbac\_global\_scope\_assignment.py | 81 | 2130 | RBAC 全局 Scope、批量反馈与审批列表读取边界测试（S0 / B0 / R2-0）。 |
| tests/test\_rbac\_phase.py | 64 | 1698 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_rbac\_postcommit\_boundary.py | 5 | 203 | Real commit, default expiration, and real scope cache fault regressions. |
| tests/test\_rbac\_scope.py | 31 | 537 | OPT-P2-12 Resource Scope 单测。 |
| tests/test\_redesign\_sidebar.py | 12 | 325 | OPT-P1-16 Redesign Sidebar — 角色权限导航回归测试。 |
| tests/test\_registration.py | 80 | 1798 | OPT-P1-07 用户注册审批单元测试。 |
| tests/test\_registration\_dual\_write.py | 4 | 133 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_registration\_request\_groups.py | 14 | 411 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_registration\_scope\_benchmark.py | 4 | 92 | R2-2E2 隔离性能验收脚本的防护性自测。 |
| tests/test\_release\_asset.py | 11 | 316 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_release\_publish\_workflow.py | 16 | 243 | Execute the actual privileged publish shell against a stateful fake GitHub CLI. |
| tests/test\_repositories\_phase\_b.py | 1 | 40 | Phase B：views 列表路径不得直接调用 paginate\_select（须经 Repository）。 |
| tests/test\_request\_id\_acceptance.py | 9 | 201 | B8 reconciler calibration and actual final-response cache/legacy-sender controls. |
| tests/test\_request\_id\_evidence\_guards.py | 18 | 199 | Real guard causality and CLI semantics; no app, database or scheduler imports. |
| tests/test\_request\_trace\_auth.py | 9 | 265 | B4b real-factory authentication chains; memory-only DB and no outbound I/O. |
| tests/test\_request\_trace\_b4a.py | 9 | 191 | B4a real route/service tests with the existing memory-only fixture guard. |
| tests/test\_request\_trace\_forms.py | 6 | 173 | B3 real routes and service writes, isolated memory DB and inert scheduler seam. |
| tests/test\_request\_trace\_management.py | 7 | 263 | B6 real factory, signatures/permissions and memory-only service writes; no outbound. |
| tests/test\_request\_trace\_run\_now.py | 5 | 159 | B5a real HTTP factory/auth/scope with a labeled, non-network execution boundary. |
| tests/test\_request\_trace\_status.py | 5 | 157 | B5b real factory/DB/signatures; only scheduler application boundary is synthetic. |
| tests/test\_request\_tracking.py | 16 | 318 | B1 protocol/lifetime/fault contract. No development database or scheduler. |
| tests/test\_request\_tracking\_execution.py | 14 | 387 | B7 real scopes/decorated execution; memory DB, scheduler and outbound forbidden. |
| tests/test\_request\_tracking\_final\_response.py | 15 | 264 | Final-header regression tests; isolated Flask, no DB/network/scheduler. |
| tests/test\_request\_tracking\_integration.py | 4 | 183 | Real factory/auth/CSRF/schema/spec checks with a memory-only connection guard. |
| tests/test\_request\_tracking\_urls.py | 14 | 155 | B2 transport helpers; Flask contexts only, no database or scheduler. |
| tests/test\_request\_tracking\_urls\_integration.py | 4 | 158 | B2 actual factory routes, memory-only database and forbidden scheduler/network. |
| tests/test\_requirements\_timezone\_contract.py | 1 | 30 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_run\_inspector\_presenter.py | 13 | 215 | 未提供模块docstring；参见源文件与方法ID清单 |
| tests/test\_run\_test\_gates.py | 20 | 256 | Gate decision calibration, not browser E2E or reviewed-baseline acceptance. |
| tests/test\_safe\_redirect.py | 11 | 70 | Tests for app.rbac.safe\_redirect — open redirect prevention (P0-2). |
| tests/test\_scheduler\_db.py | 3 | 65 | Tier 3 前置：scheduler\_db / 去 records。 |
| tests/test\_secret\_key.py | 5 | 56 | OPT-P0-10: production SECRET\_KEY fail-fast. |
| tests/test\_single\_task\_lock.py | 5 | 101 | OPT-P0-09: Redis task lock acquire/release (atomic SET NX EX + token Lua). |
| tests/test\_status\_postcommit\_snapshot.py | 11 | 233 | Status retry snapshots must not read expired ORM state after commit. |
| tests/test\_tag\_scope.py | 9 | 206 | Tests for tag CRUD scope enforcement (S3 security fix). |
| tests/test\_task\_groups.py | 12 | 251 | OPT-P1-11：task\_groups / tags / task\_tags 数据模型与迁移测试。 |
| tests/test\_test\_governance\_validators.py | 12 | 198 | Calibrate the actual smoke and visual validators with specific bad inputs. |
| tests/test\_test\_preflight.py | 9 | 113 | Cause-specific preflight checks: metadata only, no application fixture or network. |
| tests/test\_testing\_documentation.py | 2 | 64 | Current testing instructions must reference existing scripts and AST test symbols. |
| tests/test\_timestamp\_utils.py | 46 | 348 | tests/test\_timestamp\_utils.py — datas/utils/times.py 百毫秒 BIGINT 工具函数测试。 |
| tests/test\_ui\_mode.py | 11 | 131 | Tests for ui\_mode context processor (OPT-P2-14 S0). |
| tests/test\_user\_edit\_browser\_harness\_guard.py | 11 | 122 | Negative guards for the isolated browser verifier (all DBs in memory). |
| tests/test\_user\_edit\_change\_set.py | 39 | 1033 | RBAC 用户编辑 U1：签名快照、规范化与写前意图契约。 |
| tests/test\_user\_edit\_lock\_release\_guard.py | 16 | 172 | Lock-release observations must precede framework cleanup; SQLite is not a lock oracle. |
| tests/test\_user\_edit\_mysql\_guard.py | 9 | 123 | P1-B: reject unsafe resources before any DDL or fixture writes. |
| tests/test\_user\_edit\_scope\_projection.py | 10 | 213 | R5: partial form values must never replace full user authorization. |
| tests/test\_user\_edit\_sqlite\_boundary.py | 14 | 177 | Memory-only guards for SQLite request-owned write admission and failure phases. |
| tests/test\_user\_reactivation.py | 19 | 665 | OPT-P0-22：停用用户同名覆盖启用 — B1 回归测试（内存库）。 |
| tests/test\_version\_consistency.py | 9 | 105 | Regression tests for version and published-release-note consistency. |

## 附录B：完整检查与验收脚本目录

按文件名前缀盘点scripts下check/audit/assert/verify/test/smoke/run\_test/run\_unittest/capture\_visual/compare\_visual入口；包含辅助文件并明确“目录不等于执行记录”。shell用途取文件开头注释；Python用途取docstring首行。完整命令依各入口--help与tests/README，不能盲跑历史固定资源工具。

| 文件 | 源文件用途说明 |
| --- | --- |
| scripts/assert\_framework\_pins.py | Phase D3：断言 Framework Generation 核心 pin 与当前解释器环境一致。 |
| scripts/assert\_framework\_pins.sh | Phase D3：断言当前 CronPilot venv 的 Framework pin 与 requirements.txt 一致 / 用法: bash scripts/assert\_framework\_pins.sh / PY=python3.10 bash scripts/assert\_framework\_pins.sh |
| scripts/audit\_button\_classes.py | CI gate: disallow deprecated Flat UI button classes in templates. |
| scripts/audit\_hardcoded\_colors.py | 扫描模板与 Vue 组件中的硬编码十六进制颜色，输出收编映射表。 |
| scripts/capture\_visual\_baseline.py | Candidate-only capture CLI. No automatic baseline approval or write-back. |
| scripts/check\_brand\_svg\_consistency.py | check\_brand\_svg\_consistency.py — Verify brand SVG include chain is intact. |
| scripts/check\_conf\_production.py | Block production when conf.ini uses SQLite :memory: or SECRET\_KEY is weak. |
| scripts/check\_css\_token\_reachability.py | check\_css\_token\_reachability.py — CronPilot CSS Token & Keyframe Reachability Guard |
| scripts/check\_dead\_css.py | check\_dead\_css.py — Detect unreferenced CSS classes in redesign-components.css. |
| scripts/check\_doc\_completeness.py | 检查 doc/ 目录下 HTML 文件是否在 index.html 中注册。 |
| scripts/check\_doc\_debt\_reconciliation.py | Supplement existing gates with original-byte, pixel and retrospective-link checks. |
| scripts/check\_doc\_image\_assets.py | Validate content-addressed documentation image assets and references. |
| scripts/check\_doc\_links.py | 检查仓库根目录及规则文件中 doc/ 引用的链接可达性。 |
| scripts/check\_opt\_consistency.py | 检查 OPT 编号全局一致性和设计文档状态与路线图对照。 |
| scripts/check\_pending\_sync.py | Guard: doc/\_pending\_sync 目录卫生（防陈旧主文档副本覆盖仓库）。 |
| scripts/check\_pending\_sync.sh | 校验 doc/\_pending\_sync：目录说明与根 README 待合并副本不得混淆，禁止孤立陈旧副本入库。 |
| scripts/check\_postmortem\_completeness.py | CI Gate: Postmortem documentation completeness checker. |
| scripts/check\_python.sh | 检查本机是否具备可运行 CronPilot 的 Python 3.8–3.11 / shellcheck source=lib/python.sh |
| scripts/check\_python\_all.sh | 检查 Python 3.8–3.11（含 CentOS SCL 路径） / shellcheck source=lib/python.sh |
| scripts/check\_qa\_image\_migration.py | Verify the frozen QA image inventory survives content-addressed migration. |
| scripts/check\_release\_asset.py | Independently validate a CronPilot public release archive. |
| scripts/check\_route\_completeness.py | Check that every Flask view function with @require\_permission also has a @blueprint.route decorator. |
| scripts/check\_terminology.py | Fail CI when deprecated trigger terminology appears in first-party files. |
| scripts/check\_ui\_contract.py | check\_ui\_contract.py — CronPilot Redesign UI Contract Guard |
| scripts/check\_version\_consistency.py | 检查 git tag 与文档中版本列表的一致性。 |
| scripts/compare\_visual\_regression.py | Read-only visual comparison CLI; use run\_test\_gates for a source-bound manifest. |
| scripts/docker/verify\_all.sh | 在 Docker 中验证 Ubuntu + CentOS 7/8 完整安装流程（含 venv、SQLite、gunicorn） / 用法: bash scripts/docker/verify\_all.sh [ubuntu|centos8|centos7|all] |
| scripts/run\_test\_gates.py | Shared local/CI test gates. Required results need a complete, actual PASS. |
| scripts/run\_unittest\_gate.py | Unittest discovery with explicit method results; skips never counted as passes. |
| scripts/smoke\_http.sh | CronPilot HTTP 冒烟辅助 / shellcheck shell=bash / macOS 默认/CI 常为 LC\_ALL=C：BSD grep 无法匹配页面中的 UTF-8 中文标记 |
| scripts/smoke\_routes.py | 关键路由冒烟测试 — 验证所有核心页面渲染无 500。 |
| scripts/test\_preflight.py | Read-only repository/runtime preflight; never a test runner or resource allocator. |
| scripts/verify\_all.sh | CronPilot 全量验收：单测 + 黄金路径 + Docker（可选全新空库） / 用法: / bash scripts/verify\_all.sh # 本地 + Docker / bash scripts/verify\_all.sh --local-only / bash scripts/verify\_all.sh --docker-only |
| scripts/verify\_backend\_contracts.py | Local B4 contracts, with independently owned resources and honest results. |
| scripts/verify\_cron\_edit\_baseline.py | Verify six current task-edit contracts using owned in-memory fixtures. |
| scripts/verify\_cron\_edit\_d1.py | D1 隔离端到端验收；D1\_PREVIEW=1 保持 5003 预览，全局暂停禁止触发任务。 |
| scripts/verify\_cron\_edit\_noop\_browser.py | 本地真实页面验收，唯一前缀 fixture，结束后清理；不修改已有账号/任务。 |
| scripts/verify\_cron\_edit\_noop\_mysql.py | 在每次新建的 MySQL 专用库中观测真实 DML；只删除本次成功创建的库。 |
| scripts/verify\_cron\_retire\_baseline.py | 隔离复现当前下线先移除调度、后提交失败的基线缺陷；修复后此复现应不再成立。 |
| scripts/verify\_cron\_status\_d2.py | 隔离 harness 的 D2 真实 JobStore 和浏览器验证。 |
| scripts/verify\_cron\_timeout.py | 由隔离 D1 harness 调用的超时字段真实端点/浏览器验收。 |
| scripts/verify\_cronpilot\_docker\_mac.sh | 在 Docker 中验证根目录 Dockerfile（隔离 conf，不覆盖宿主机 conf.ini）。 / 注意：通过本脚本 ≠ docker compose 可用；compose 黄金路径须 scripts/verify\_docker\_compose.sh |
| scripts/verify\_dashboard\_status\_browser.py | Verify dashboard status controls on an owned SQLite database and paused scheduler. |
| scripts/verify\_docker\_compose.sh | 黄金路径：docker compose + 宿主机 conf.ini volume → 登录 → cron\_list 无 system error / 用法: bash scripts/verify\_docker\_compose.sh [--rebuild] [--keep-running] |
| scripts/verify\_golden\_path.sh | 黄金路径验收：隔离 SQLite 配置 → 双次 restart → 登录 → cron\_list 无 system err / 用法: bash scripts/verify\_golden\_path.sh [--keep-conf] |
| scripts/verify\_install\_flow.sh | 端到端验证安装流程：Python 探测 → venv → 依赖 → 启动脚本（无需 root / yum / apt） |
| scripts/verify\_linux\_install.sh | 本地验证 Ubuntu/CentOS 安装脚本（无需 root、无需真实 yum/apt） |
| scripts/verify\_logrotate\_linux.py | Owned Linux Gunicorn/gevent + real logrotate integration, never a production runner. |
| scripts/verify\_paused\_jobstore\_w0.py | 隔离 JobStore 机制实验：不连接业务库、不触发真实任务。 |
| scripts/verify\_registration\_scope\_browser.py | R2-4 registration-review browser matrix with isolated, self-cleaning fixtures. |
| scripts/verify\_request\_id\_acceptance.py | B8 source contracts + independently executed evidence, never a browser coverage percentage. |
| scripts/verify\_request\_id\_auth\_browser.py | Memory-only B4b HTTP observer. Browser actions are performed separately by CUA. |
| scripts/verify\_request\_id\_b4a\_evidence.py | Verify redacted B4a CUA observations; this module does not control a browser. |
| scripts/verify\_request\_id\_browser.py | B3 isolated browser fixture / evidence verifier. UI is driven through CUA. |
| scripts/verify\_request\_id\_controlled.py | Historical unsafe rollover negative control + WSGI compatibility controls. |
| scripts/verify\_request\_id\_evidence.py | Verify archived B0 caller/batch/source guards, not current application behavior. |
| scripts/verify\_request\_id\_execution\_http.py | Owned B7 HTTP/proxy/async proof; explicit loopback URL-validation seam, no SSRF claim. |
| scripts/verify\_request\_id\_management\_browser.py | B6 owned memory fixture for CUA; sanitized HTTP and completion-event evidence. |
| scripts/verify\_request\_id\_run\_now\_browser.py | B5a memory-only fixture and redacted HTTP evidence verifier; UI uses CUA. |
| scripts/verify\_request\_id\_status\_browser.py | B5b memory-owned CUA fixture and HTTP/file-log evidence verifier. |
| scripts/verify\_task\_tag\_delete\_mysql.py | Isolated MySQL bulk tag deletion and lock-wait verification. |
| scripts/verify\_test\_governance\_b2.py | Owned memory-only HTTP fixture and B2 assertion calibration; no browser driver. |
| scripts/verify\_test\_governance\_browser.py | Real browser identity matrix on an owned memory-only factory, never port 5001. |
| scripts/verify\_user\_edit\_group\_preflight.py | Execute the actual user-edit preflight with jQuery and isolated browser DOMs. |
| scripts/verify\_user\_edit\_outcomes\_browser.py | Real-browser seven-outcome verification, exclusively against owned memory HTTP app. |
| scripts/verify\_user\_edit\_sqlite\_boundary.py | Owned temporary SQLite files only: independent-connection boundary verification. |
| scripts/verify\_user\_edit\_transaction\_mysql.py | U2: 用真实 MySQL 双连接验证用户编辑行锁等待、释放与冲突回滚。 |
| scripts/verify\_user\_management\_stale\_session\_browser.py | Browser evidence for database-current authorization on RBAC user management. |
| scripts/verify\_visual\_gate.py | Compare an owned current capture with independently approved, read-only images. |
| scripts/verify\_w2\_fresh\_read.py | D0：隔离数据库验证独立连接的新鲜读取不提交/刷新调用者事务。 |
| scripts/verify\_w2\_lock\_calibration.py | 隔离 C-0 锁校准：SQLite 写锁与 MySQL advisory lock 失联反例。 |
| scripts/verify\_w2\_single\_owner.py | C-0 单主机进程生命周期锁可行性；仅使用隔离文件和 JobStore。 |

## 依据与治理上下文

权威：[测试质量与验收规范](测试质量与验收规范.html)；操作入口：tests/README.md；已确认后端设计：[B4后端隔离设计](../design/test-governance-b4-backend-isolation-design-2026-11-13.html)；既有分批状态：[B4验收报告](test-governance-b4-delivery-2026-11-13.html)。本报告只评估本轮读取/执行到的版本，不覆盖他人后续变更。

[Markdown版](test-suite-and-gates-assessment-2026-11-13.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
