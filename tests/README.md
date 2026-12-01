# CronPilot 测试入口

权威规范：[测试质量与验收规范](../doc/qa/测试质量与验收规范.html)。测试层级取决于实际调用边界；历史验收数据不代表当前代码通过。Python和依赖基线从 requirements-core.txt 与项目规则读取。

## 前置与默认Python验证

默认unit包含API门禁、工厂指标端点、调度greenlet、访问日志处理器及HTML解析回归，须在干净环境仅按`requirements-core.txt`与`requirements-api-gates.txt`安装后执行`python -m pip check`和完整unit；后者复用既有生产pin的`prometheus_client==0.20.0`、`gevent==23.9.1`、`gunicorn==22.0.0`，并声明HTML测试必需的`beautifulsoup4==4.15.0`，不改变产品依赖策略。准备时须核对默认发现的完整测试消费者，不能由API定向或文档工具间接装包推定闭包完整；依赖增改后仍以干净环境完整unit实测为准。仅此依赖文件变化也须触发原push/PR unit workflow。v4.3.0已确认支持集合为Python3.10–3.11；unit及生产安装按两格完整验收，3.8/3.9/3.12为必须拒绝的负控，不再作为受支持正控。当前执行状态、原失败与待验格归[发布收口设计](../doc/design/v4.3.0-release-blocker-closure-design-2026-12-01.html#state)，不能因矩阵调整就宣称通过。局部运行时回归：`python -m unittest tests.test_python_runtime_policy -v`；N3入口/合并候选回归：`python -m unittest tests.test_trigger_reserved_params -v`。

在计划运行的仓库副本根执行。输出目录须新建或为空；前置脚本不安装依赖、不导入应用、不连接数据库或服务，前置PASS不表示测试通过。

```bash
.venv-py311/bin/python scripts/test_preflight.py --output-dir /private/tmp/gov-preflight-new-empty
SKIP_INTEGRATION=1 .venv-py311/bin/python -m unittest discover -s tests -p 'test_*.py' -v
```

默认显式跳过实时HTTP探测，所有skip需独立报告。禁止把默认运行称为HTTP、浏览器或MySQL/Redis验证。

## 治理判定器与隔离HTTP

```bash
.venv-py311/bin/python -m unittest tests.test_test_preflight tests.test_test_governance_validators tests.test_metrics tests.test_cron_persistence tests.test_testing_documentation -v
.venv-py311/bin/python scripts/verify_test_governance_b2.py --output-dir /private/tmp/gov-http-new-empty
.venv-py311/bin/python scripts/smoke_routes.py --check
```

HTTP脚本只管理本次创建的随机端口内存服务，经真实工厂、登录、CSRF和权限验证；调度器/外部触发为显式替身，不能证明真实JobStore或外联。截图判定器的确定性替身测试也不是浏览器E2E；真实页面须用隔离账号另验。图像像素校准需要Pillow，缺失产生skip，不能满足视觉验收。无需为一般Python测试引入新依赖。

## 单一界面的路由冒烟

`python scripts/smoke_routes.py --check` 对当前 Redesign 的每个声明请求场景执行一次，涵盖 GET、POST、API 和错误路径；以场景集合与实际输出核对覆盖，不把重复运行计为双版本覆盖。旧 `--ui` 参数已移除，传入将明确报错。`--live` 是有限的运行中服务探针，不等同于完整业务成功验收。

## 本地与CI统一门禁（B3）

```bash
.venv-py311/bin/python scripts/run_test_gates.py --list --gates unit js http browser visual
.venv-py311/bin/python scripts/run_test_gates.py --gates js http browser --output-dir /private/tmp/gov-behavior-new-empty
.venv-py311/bin/python scripts/run_test_gates.py --gates unit --output-dir /private/tmp/gov-unit-new-empty
.venv-py311/bin/python scripts/run_test_gates.py --gates visual --baseline-dir tests/visual_regression/baseline --output-dir /private/tmp/gov-visual-new-empty
.venv-py311/bin/python scripts/run_test_gates.py --candidate --output-dir /private/tmp/gov-candidate-new-empty
.venv-py311/bin/python -m unittest tests.test_run_test_gates -v
```

JS自动发现全部`tests/js/*.cjs`，加载生产JS并使用组件替身，不能冒称真实浏览器交互。HTTP运行原有两个模块的全部用例；真实浏览器执行页面身份与viewer反向权限矩阵，不能替代业务表单动作专项验收。两者只使用本次拥有的内存服务，调度器和外部触发是替身。`unit`仍使用标准unittest discovery，方法skip的ID和原因单列在结果中；不能把discovery门禁PASS解释成所有方法实际通过。浏览器工具依赖见`requirements-test-browser.txt`，只用于Python3.11专项job；安装后执行`playwright install chromium`。本机可用`--executable-path`显式选择Chrome，版本记入证据，不能代替Linux固定环境结果。

视觉比较阈值由源脚本固定，不提供放宽参数。原有基线保留，缺少可信`review.json`时非零；候选工作流只产生CANDIDATE，不能补成APPROVED骗过门禁。Reviewer须在独立PR审查完整截图、源码与环境、每图SHA，填写`reviewer`、`review_reference`及APPROVED状态，通过独立的`visual-baselines`数据分支PR审批后合入（产品视觉workflow的PR目标仅main/master，审批PR不触发产品比较）。管理员将仓库变量`CP_VISUAL_BASELINE_REF`固定为该审批提交的完整40位SHA，缺少或非法值时CI非零；比较只读此提交，不能用待测PR指定ref或新候选自比。管理员须为基线分支与workflow配置独立Review/分支保护并限制仓库变量写权限；本地脚本不能证明这些远端设置已生效。首次建立与有意更新基线均走独立审批/提升，不能借旧基线失败放宽阈值。旧capture/compare CLI也已切到拥有服务及独立候选/只读比较，不允许原地更新。

输出目录须新建或为空。run-manifest包含源码前后核对、逐门禁结果、命令、日志和证据；运行中源码变化整轮ERROR，保留原结果后在新目录重跑。不同层的计数不能相加。远端Actions、独立基线审批与真后端验收须另附实际证据。

## B4本地后端专项（分批实施）

B4.1已提供真实文件SQLite、暂停JobStore和文件锁校准。输出目录须新/空且不能位于doc或开发datas；缺拥有资源在驱动初始化前拒绝。

```bash
.venv-py311/bin/python scripts/verify_backend_contracts.py --backend sqlite --output-dir .artifacts/b4-sqlite-new-empty
.venv-py311/bin/python -m unittest tests.test_backend_test_resources tests.test_cron_persistence tests.test_api_scope_e2e -v
```

MySQL六工具及完整矩阵已接入，使用 `python scripts/verify_backend_contracts.py --backend mysql --output-dir .artifacts/b4-mysql-new-empty`（新/空目录、本地已有mysql:8.0、禁止拉取）。工具仅接受执行器分配的拥有实例/库，子进程显式委托；直接固定端口默认写入路径已移除。2026-11-16最终真实MySQL六业务场景及TLS正反控均PASS，源码前后稳定、拥有实例清理PASS；早期Docker ERROR和就绪SQL格式超时证据保留，不等于全仓或远端通过。实例CA验证保持CERT_REQUIRED，未安装依赖或降低认证插件。Redis专项已接入 `python scripts/verify_backend_contracts.py --backend redis --output-dir .artifacts/b4-redis-new-empty`，仅使用已有redis:6-alpine，不拉取镜像；随机凭据、回环动态端口和本次实例身份先于连接。真实生产锁/Lua、TTL、装饰器三路径与临时副本变异组成七项必需矩阵，缺项/来源变化/清理错误不能签收；已有Fake Redis单测保留。单节点旁路由原单测覆盖；不验证续租、高可用或容灾。本批不推进B4.4；其他生命周期工作以其独立报告为准，不由本Redis结果代签。当前授权禁止连接GitHub。分批事实、复盘与原始输出见[本地验收报告](../doc/qa/test-governance-b4-delivery-2026-11-13.html)。

## 隔离和验收声明

- 默认内存SQLite；确有持久化/重开/锁需求时按权威规范使用本次拥有的临时文件或专用服务，连接前拒绝开发/生产目标。
- 身份/CSRF测试使用真实工厂且关闭测试旁路；刻意缺键旧Cookie不得被helper默认值消灭。
- 正向必须满足精确契约，负向须原因匹配且无受保护副作用；缺环境、缺基线和缺场景不计为通过。
- 通过、失败、跳过、未运行和工具错误分别记录；方法数、JS组数、浏览器场景与HTTP观察数不混加。
- 任务使用受支持的下线生命周期，不能以原始模型删除代替产品入口。
- 变更后按风险做全量、HTTP/浏览器、真实后端与部署验证；总验收脚本含服务生命周期操作，须先检查资源所有权，不在用户现有环境盲目执行。

历史P0手册：[HTML](../doc/qa/P0测试用例与验收手册.html)，保留历史语义，当前操作以本入口和权威规范为准。

原始运行产物请输出到文档树外的新目录；统一runner拒绝doc下原始输出。需要落库时完整归档原始目录，核对逐文件SHA和可还原member路径，再在doc中登记摘要与归档索引；不把机器原始测试ID或未登记PNG当作文档源，也不修改门禁豁免。

## 旧验收入口资源隔离与精确 live（2026-11-16）

四个旧 shell 路径只委托拥有资源控制器；不再按端口停进程、覆盖根配置、挂载开发数据、删除固定容器或清理默认 Compose 项目。部分能力尚未签收，NOT_RUN/ERROR 均返回非零。历史安装、空库、CLI、重启、pins 等断言未被取消；未迁移项必须在结果中显式列出，不能将其算为通过。

```bash
python -m unittest tests.test_acceptance_resources tests.test_acceptance_live_contract tests.test_acceptance_lifecycle -v
python scripts/verify_acceptance.py --profile live-contract --output-dir /private/tmp/acceptance-live-new-empty
bash scripts/verify_golden_path.sh --output-dir /private/tmp/acceptance-golden-new-empty
bash scripts/verify_all.sh --local-only --output-dir /private/tmp/acceptance-local-new-empty
# 已有回环服务：凭据由环境注入，不在命令中写密码；账号必须存在且资料完整
python scripts/smoke_routes.py --live --port 5001 --username test-operator --expected-role operator --profile web --password-env CP_ACCEPTANCE_PASSWORD --output-dir /private/tmp/live-web-new-empty
```

live 默认 profile=all，要求显式 Web 主体/角色和 API Token 环境变量名；api-only 不使用 Web Cookie。旧明文 --password 已拒绝，不能读取开发 conf 或隐式 changeme。Web 登录可能写审计、最近登录和限流；其余探针 GET，已有账号强制改密/补全只报前置，不自动修改。种子 admin 的 cron_add 为403，业务管理员/Operator 为200，Viewer 为403；用户管理仅 admin 为200。403拒绝断言与正向业务断言分开。

local-only 严禁任何 Docker 调用；新安装验证需要显式 --wheelhouse 的离线包目录，未提供时必需项 NOT_RUN。--keep-conf 仅保留黄金路径本run私有配置及依赖目录。显式 --runtime-image 仅验证容器生命周期，不证明当前根 Dockerfile 安装完成；image/Compose 整体仍有必需未完成项。完整边界、证据与复盘见[交付记录](../doc/qa/acceptance-lifecycle-live-delivery-2026-11-16.html)。

### B4.4 生命周期专项（已确认范围）

相关资源类创建回执与smoke隔离的新增回归、真实入口见下节“四项审查修复回归”；这些验证不代签B4.4以外的安装或生产交付。

`python scripts/verify_backend_contracts.py --backend lifecycle --output-dir .artifacts/b4-lifecycle-new-empty` 复用原控制器，输出须新/空。真实容器校准须显式提供 `--runtime-image` 的已有镜像ID；不自动选择、构建或拉取，未提供时容器必需项NOT_RUN、退出非零。此运行时仅承载当前源码，不证明根Dockerfile、新安装或生产命令已通过；这些原验收义务继续单列并阻断对应完整入口。新增直接子进程在exec前恢复INT/TERM掩码，父进程仍保护创建登记；stdout/stderr在写入前替换已登记的配置/环境凭据，清理前导出。真实故障/并发/容器取消与精确清理由显式专项执行，默认unittest discovery不得启动Docker；`tests.test_b44_lifecycle_contracts` 固定完整矩阵、不可替换的已知容器ID与失败清理。详分批报告B4.4记录。

### 四项审查修复回归（2026-11-20）

依据[已确认设计](../doc/design/four-findings-repair-design-2026-11-20.html)，实际分批结果及七要素复盘见[交付记录](../doc/qa/four-findings-repair-delivery-2026-11-20.html)。

```bash
python -m unittest tests.test_smoke_resource_isolation tests.test_ui_test_contract -v
python -m unittest tests.test_backend_test_resources tests.test_backend_mysql_contracts tests.test_backend_redis_contracts -v
python -m unittest tests.test_request_id_acceptance tests.test_retire_button_permissions -v
python -m unittest tests.test_doc_debt_reconciliation -v
python scripts/verify_backend_create_recovery.py --backends mysql redis --output-dir /private/tmp/backend-recovery-new-empty
```

smoke在工厂创建前固定内存、局部隔离共享scheduler并阻断非内存/start/外发，config已导入与失败清理均有校准，不能仅靠调用者环境变量。后端真实入口只create/inspect/rm、不启动服务或拉镜像；可用`--mysql-image`/`--redis-image`显式传入已存在的不可变image ID。未知创建/清理保留私有配置并非零；缺Docker/镜像NOT_RUN，不能用mock或其他资源类代签。仅清理本进程能力范围，既有receipt不授权跨run接管。

受审源码变更先列差量、确认caller/route/证据分组不被缩减，再刷新fixture及pin；新增目标模板字节反例必须继续拒绝，旧runtime证据不重签。冻结截图只允许referenced_by有据增长；其它字段/原件不变，旧引用保留、当前引用与实际文档一致，两个CLI组合正控与独立篡改负控均进入回归。

完整原生测试结果、方法ID和失败诊断按原字节保存为`.log`或`.tar.gz`证据；面向文档扫描的JSON摘要只登记状态/命令/证据链接，不复制原生诊断正文。封装迁移先登记原路径/理由/原SHA，验证新载体字节一致并同步引用；不得为了机器输出扩大业务术语豁免或改历史测试内容。`python scripts/check_terminology.py --check`复核当前仓库，具体历史迁移见交付记录R5。

## Agent规则五项修复历史（已退役）

旧固定摘要CLI及历史测试模块已退役，不再作为当前规则修改准入或默认unit内容，不提供替代CLI。当前规则继续按明确用户授权、可审查差量和现行必要验收执行；其它业务、安全、资源和发布义务不变。

[原五项修复设计](../doc/design/agent-rule-five-findings-repair-design-2026-11-20.html)与[RV1/RV2历史方案](../doc/design/agent-rule-revision-rv1-rv2-integration-design-2026-11-23.html)仅供溯源；原plan、台账、overlay、pin与历史证据只读保留，旧reproduce-audit.log禁止在真实仓库执行。退役范围、源码归档与当前结果见[原简明清单](../doc/design/test-and-gate-rationalization-design-2026-11-16.html#minimal-retirement-checklist)。历史PASS不代签当前工作区。

## 接口门禁第一批（独立组件）

设计与执行状态：[接口门禁自动化落地设计](../doc/design/api-gates-automation-design-2026-11-23.html)。
安装开发依赖：`python -m pip install -r requirements-core.txt -r requirements-api-gates.txt`（专项验证环境 Python 3.11）。

```bash
python -m unittest tests.test_api_gates_documentation tests.test_api_gates_diff tests.test_api_gates_runner tests.test_smoke_resource_isolation -v
python scripts/export_api_contract.py --output-dir /private/tmp/api-export-new-empty
python scripts/check_api_manifest.py --kind change --input tests/fixtures/api_gates/change.json --output-dir /private/tmp/api-manifest-new-empty
python scripts/check_api_documentation.py --contract tests/fixtures/api_gates/contract.json --metadata tests/fixtures/api_gates/metadata.json --output-dir /private/tmp/api-doc-new-empty
python scripts/check_api_contract_diff.py --base tests/fixtures/api_gates/contract.json --head tests/fixtures/api_gates/contract.json --release-notes tests/fixtures/api_gates/release-notes.txt --output-dir /private/tmp/api-diff-new-empty
```

输出必须新建或为空且无符号链接。组件退出码 0=自动检查通过，1=不满足，2=工具错误；report.json 与 COMPLETE 哈希及源码身份共同核验。报告始终 `stage_authorized=false`，不代表人工批准、PR/发布放行、HTTP或浏览器验收。样本仅校准检查器；真实导出会保留缺文档接口，禁止将FAIL豁免为通过。
OpenAPI支持3.0.0–3.0.3，本次真实工厂导出为3.0.3；远程/文件引用拒绝，递归schema显式ERROR待审。差异采用保守阻断，新增操作/字段也进入人工评审；批准采集和统一阶段编排尚未接入。

## 三项P2资源防护（2026-11-23）

`python -m unittest tests.test_smoke_resource_isolation tests.test_backend_test_resources tests.test_backend_verifier_cancellation -v`验证smoke上下文日志隔离、删除后缺席查询重试与真实子进程信号。日志测试使用自有哨兵并保留无关线程正控；Docker替身删除后必须拒绝inspect。取消不能只模拟Python异常，必须核对143/130、结果文件、cleanup及资源终态。

真实Docker补证：`python scripts/verify_backend_cancellation.py --mysql-image <已有不可变ID> --redis-image <已有不可变ID> --output-dir /private/tmp/cancel-new-empty`，两后端create-response/cleanup四场景；只拥有子进程可接收信号，不pull、不启动DB、不接管其它run。外层PASS要求内部ERROR/cancelled且cleanup PASS，不能把被取消验证改写成正常成功。

## 接口门禁第二批（HTTP与退役扫描）

服务线程日志隔离回归：`python -m unittest tests.test_api_gates_http.ServiceLoggingIsolationTests -v`使用自有回环/内存服务及临时日志哨兵，核对真实查询、内部零泄漏、无关线程可写和调用者异常后的线程/socket/dispatcher恢复。异常用例不代签`serve_forever`异常或Token恢复实测；同线程finally reset另按源码核对。失活负控只在拥有副本撤去线程标记后运行相同断言，不修改真实工作区或吞掉无关异常。

```bash
python -m unittest tests.test_api_gates_http tests.test_api_gates_retirement tests.test_api_gates_documentation tests.test_api_gates_diff tests.test_api_gates_runner tests.test_smoke_resource_isolation -v
python scripts/verify_api_contract_http.py --output-dir /private/tmp/api-http-new-empty
python scripts/check_api_retirement.py --plan /absolute/path/retirement.json --output-dir /private/tmp/api-retire-new-empty
```

HTTP运行真实工厂及随机回环端口，不接收外部服务地址。临时CI配置强制Token认证，内存SQLite；仅DNS与调度副作用为替身。`contracts/api/http-scenarios.json`固定逐接口正反场景，包含Session接口、兼容路径、框架路由与HEAD/OPTIONS；新增运行时路由缺场景必失败。拒绝路径比较除访问审计外的全部映射表哈希，成功写入须有预期表变化。响应精确断言与OpenAPI文档覆盖是两项不同结论，第一批文档缺口不被HTTP结果豁免。

退役清单遵循contracts/api/schemas/retirement.schema.json；`scan.files`必须覆盖扫描器发现的全部源文件（app/scripts/tests/doc/contracts/.github/.cursor与根层文档、Python、示例配置；排除运行时、秘密配置、证据和二进制）。`scan.terms`至少包括每条下线路径，并补业务名/函数名；历史残留以路径、行、行哈希、理由及Reviewer申请逐项登记。扫描器自行导出运行时路由，不接受调用方伪造的空路由列表。共享删除、缺数据处置依据、遗漏文件、陈旧残留分类均失败。审批真实性、外部消费者和真实监控/库表清理仍须后续人工与运维证据，组件PASS不授权删除。

## 发现模式校准防护（2026-11-24）

测试当前模块的导入绑定时，patch目标应绑定`__name__`，避免包导入与标准discover加载为不同模块时校准失效。`tests.integration_base`等明确共享依赖不套用该规则。API retirement专项同时执行两条命令，原正控/负控与目标失活断言均须通过：

```bash
python -m unittest tests.test_api_gates_retirement -v
python -m unittest discover -s tests -p test_api_gates_retirement.py -v
```

完整签收仍需统一unit/js/http/browser门禁和源码前后一致，双入口不能代替全量发现。

本次模块绑定修复的补充设计与唯一执行状态见[正式修复设计](../doc/design/unittest-discovery-module-binding-repair-design-2026-11-24.html)。补丁须命中当前模块实际消费的函数，验证一次调用及原参数、特定守卫断言、无关异常拒绝与退出恢复；原共享删除断言保留。持久回归同时运行两个真实unittest入口，并在拥有副本中校准固定包名补丁、断言缺失及生产RET-04失活；导入错误、错误失败方法、skip或外部来源不能代签目标反例。

```bash
python -m unittest tests.test_unittest_discovery_binding -v
```

该文件仅对子进程发现`test_api_gates_retirement.py`，不递归发现自身或全仓；最终仍执行现有统一unit门禁，子进程方法数不叠加为全仓方法数。其它并行任务的JS/HTTP/浏览器及真实后端义务保持原范围，不由本项测试修复代签。


### 发现模式修订：原因与实际消费绑定（2026-11-25）

[RDR1/RDR2 修订设计与唯一状态](../doc/design/unittest-discovery-rdr1-rdr2-revision-design-2026-11-24.html)限定本轮只修测试工具。`tests/discovery_binding_support.py`以不可变捕获bytes同时计算父SHA及写入副本；派生变异逐代核对before/after与唯一配方。子进程记录实际`source_to_code`编译bytes和真实schema完整读取buffer，缺事件、缓存绕过、来源/包标记变化和消费摘要不同均拒绝。

失败记录来自真实异常三元组，核对精确类型/消息、消费SHA、父持有的固定批准目标源码（原AST位置要求由下述收敛设计替代）及标准unittest调用链；同方法无关断言、伪造标记、错误raise位置、异常链或RuntimeError不能代签。元测试独立关闭实际原因、采集漂移、复制和消费守卫，要求对应否定断言真正失败，保留整个结果判定器的旧关闭校准。复现仍用上述双入口及`python -m unittest tests.test_unittest_discovery_binding -v`，原12个目标方法、原6个元方法保留，新增8个元方法；子方法数不叠加。

规则修复fixture还依赖前轮193项忽略日志。全量隔离复现必须核对原`required-ignored-inputs.tar.gz`总SHA及manifest逐成员SHA，仅在拥有的新候选安全还原，拒绝缺/额外/篡改/链接/越界成员；不能把裸HEAD缺这些输入时的失败算作本修订结果。新候选用conf.ci.ini内存配置、已安装运行时及PIP_NO_INDEX=1；不自动安装，不执行旧reproduce-audit.log。并行API改动及其功能验收保持源任务范围。


### RRA1/RRA2：位置与完整异常链（2026-11-25，历史实现）

[RRA1/RRA2修订设计与唯一状态](../doc/design/unittest-discovery-rra1-rra2-revision-design-2026-11-25.html)限定目标AST表达式；同一行额外语句、动态断言或紧凑if/with明确拒绝，原self.codes()参数和多行校准仍有效。cause/context按None存在性完整采集为有界双边图，保留抑制标记及旧chain兼容投影；共享节点不是环。位置守卫、父链守卫、实际共享采集器分别校准关闭，不以其它检查代签。

复现仍执行双入口及python -m unittest tests.test_unittest_discovery_binding -v；目标12、元14和全量1676方法ID不增减，新增向量不另计方法。本修订预先固定40子运行角色及采集器纯向量；统一unit与补充绑定审计均须通过。保持旧1676档案、193日志和历史原件；新输出目录，既有运行时、CI内存配置、PIP_NO_INDEX=1。并行API功能验收继续归源任务，不commit/push。

### discovery最小化收敛（2026-11-25，当前执行入口）

[已确认收敛设计rev.1](../doc/design/unittest-discovery-minimal-convergence-design-2026-11-25.html)覆盖前述通用AST位置解释条款。目标12方法文件与原断言不变；元14方法/原6方法AST保持。当前固定目标pin与父端静态case/vector/mode/fault/ordinal绑定，只允许对应基准或精确T1/T2/C1–C3配方；期望从已pin捕获bytes独立重放，不能从子报告或view历史反推批准。未知注释/排版/同一行组合明确拒绝，不宣称任意源码归因；需要更新基准须先Review。

继续使用上述真实包名、discovery及元测试命令，最终执行统一unit门禁。源码准入、父链、实际采集器分别独立失活；原40角色一一保留，位置角色迁移为源码角色，增加6个RRS1边界角色（总46），运行前固定计划/审计执行器，补充审计只读完整unit原生输出，不重复启动同样子运行。父捕获/复制/派生、实际编译及schema消费、完整异常图和原输入守卫校准均保留。旧1676档案/193日志/批准稿与历史脚本只读保全，不执行旧reproduce-audit.log；隔离候选不代签并行API方法或混合工作区。
