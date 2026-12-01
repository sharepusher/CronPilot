# 旧验收资源隔离与live判定：实施、验证与复盘

> HTML 版：[acceptance-lifecycle-live-delivery-2026-11-16.html](acceptance-lifecycle-live-delivery-2026-11-16.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 旧验收资源隔离与live判定：实施、验证与复盘

2026-11-17（Asia/Shanghai）· rev.4 实施记录 · **分批验证中，整体未签收。**依据已明确确认的[正式设计](../design/acceptance-lifecycle-and-live-smoke-design-2026-11-16.html)，并按用户追加确认修正角色错误预期。没有产品Python/模板/API权限变更，没有commit、发布或GitHub远端操作。

## 版本记录

rev.4：独立S2按当前冻结源码补证通过：77项真实Web/API/负控与四主体浏览器集合PASS、清理PASS；9条判定器单测源码一致，直接引用B4.4原记录。历史77/74项PASS因控制器源码变化仅作历史证据；初次沙箱ERROR及全部旧FAIL/ERROR保留。只签收本节S2，不重复B3或生命周期，不代签安装/根镜像/整体。

rev.3：对齐B4.4收尾的通过/失败/未验边界及最终归档复核；修正沿用旧矩阵未完成的现状表述。安装与当前根Dockerfile仍NOT\_RUN，S2及S1–S4整体仍未签收；未发布。

rev.2：B4.4补充完成真实生命周期故障/并发/容器取消/精确清理44项与136条定向回归，补脱敏日志和持久收据。详[B4.4独立执行记录](test-governance-b4-delivery-2026-11-13.html#b44)；安装和当前根Dockerfile/生产矩阵仍未签收，S2独立验收不被B4.4代签。

rev.1：四个旧shell路径改受控委托；统一精确live判定；私有工作区、文件SQLite、动态端口、创建句柄、Docker身份与独立Compose模型；记录未完成必需矩阵，不用已有镜像或mock抵扣完整验收。

## 交付契约矩阵

| 对象/调用方 | 身份与责任 | 非法/缺失 | 证据/验收 |
| --- | --- | --- | --- |
| 四个旧验收入口/开发者及CI | 本次分配目录、nonce/inode、直接子进程句柄；容器daemon/ID/镜像/标签/挂载 | 不执行旧按端口kill、默认项目down、根conf/datas覆盖；身份不符拒绝删除 | 主失败/cleanup分列；必需NOT\_RUN/ERROR非零；已有资源不被采用 |
| live Web/显式账号 | Cookie/CSRF真实POST登录、同源允许路径、topbar用户名及资料DB角色 | 登录200/302、错人/错角色、缺main、Cookie失效不能通过；已有账号需补全只报前置 | 四主体真实浏览器正反路径截图；登录有审计/最近登录/限流写入，其余GET |
| live API/独立Bearer | 与Web Session分开；不调用发放Token接口 | 精确HTTP/JSON媒体/整数业务码/结构；HTTP200业务失败不通过 | API-only独立身份；web-only把未选API列为非必需NOT\_RUN |
| 本文/用户复验 | 源HTML与生成Markdown、索引、源码SHA及命令证据 | 未执行不能标已完成；运行中来源变化整轮ERROR | 现有5001仅文档读取，产品字节未改保留原服务 |

## 1. 实施范围及当前批次

| 批次 | 已实现 | 签收边界 |
| --- | --- | --- |
| S1 | 四入口薄委托；输出目录准入；私有白名单源码副本与SHA/模式/来源；nonce/inode/内存能力；先登记子进程再创建；仅直接创建句柄清理；主错与清理错分列 | B4.4明确范围的真实故障/并发/INT与TERM矩阵已通过；不扩大到SIGKILL恢复、任意组合及S1–S4整体 |
| S2 | 共享HTTP/HTML/JSON判定；显式凭据；同源逐跳；合法诊断UUID兼容；种子与业务admin区分；四角色HTTP、受控响应变异和浏览器 | 本地S2专项PASS：77项集合、四主体浏览器8图，最终冻结源码及清理通过，见§8；不扩大为全部Scope或任务提交业务验收 |
| S3 | 真实迁移/工厂/私有文件SQLite；调度器按设计关闭；初始启动+两次拥有重启，空任务表及业务哨兵持久；独立离线venv安装入口 | 新安装需要显式wheelhouse；缺前置NOT\_RUN。B4.4已实测私有占用端口/并发/初始化故障/INT与TERM；新安装与完整入口仍按各自前置保留未签收 |
| S4 | 容器daemon/镜像/ID/标签/挂载复核；唯一项目生成Compose JSON；随机回环映射；精确ID清理；创建响应丢失时仅接回本nonce对象；外部网络附着拒绝清理 | B4.4范围的真实Docker/Compose生命周期27场景通过；已有运行时不证明当前根Dockerfile，根镜像新构建、安装/pins/生产依赖仍NOT\_RUN；实际Compose完整入口退出2 |

现行lifecycle selector委托同一控制器，但显式已有运行时的B4.4完整44项已通过；缺运行时或缺必需场景仍非零；Redis与既有MySQL专项、产品权限、人工启动/停止与Docker安装矩阵不在本批变更。keep-conf仅本run，keep-running仅独立容器；清理失败保留私有配置供排查，不删除共享资源。

## 2. 现行权限勘误

| 主体 | /cron\_add | /rbac/users | 依据 |
| --- | --- | --- | --- |
| 种子用户名admin | 403 | 200 | SEED\_ADMIN\_PERMISSIONS裁剪 |
| 业务admin | 200 | 200 | ROLE\_PERMISSIONS.admin |
| Operator | 200 | 403 | cron:write，无user:manage |
| Viewer | 403 | 403 | 只读 |

实现前曾沿用设计错误预期，真实HTTP抓到业务admin新增页为200；已逐项读取policy、路由装饰器与模板，修正测试/设计而非更改授权。合法登录附加的\_cp\_trace按源实现限制为唯一UUID参数；不允许任意query、外源或307/308重放密码。

## 3. 有效断言与排除项保全

| 原断言/边界 | 处置/替代ID |
| --- | --- |
| 内存路由声明、required-content及单界面八条守卫 | \_run\_internal\_smoke/\_check\_result与声明集合保持；既有test\_ui\_test\_contract实跑核对每项一次；不恢复旧UI参数 |
| 登录、任务中心无system err、CSRF、错误页面 | web.login\_identity、web/cron\_list、web.404.False/True；登录表单唯一CSRF、实际主页/身份/角色；404精确状态与页面结构 |
| docs、API test/query | public/docs/等、/api/test、/api/cron/query；API媒体/整数业务码/形状；不再把401/任意业务错当正向 |
| 数据依赖详情、无参数cron/logs、编辑不存在ID、注册配置依赖页面 | 仍保留原内部声明；不把缺夹具/配置依赖的任意错误当live成功；live仅声明自己明确覆盖的只读集合 |
| 初始启动/双次重启、空库 | local.start.0/1/2，真实文件业务库和哨兵；不冒称测试人工restart\_local脚本或任务外联、调度器执行 |
| 安装、CLI、pins、gevent/gunicorn、根Dockerfile、Docker fresh/重启 | 有价值，未删验收义务；安装入口新venv与离线包；未满足项显式NOT\_RUN，当前根镜像与生产矩阵仍未签收 |
| 协议v1、幂等salt、主题/侧栏Cookie、历史视觉基线/截图/复盘证据、MySQL/Redis/Scope专项 | 保持原排除项；本轮不重建、不删除、不扩大已有专项签收 |

## 4. 最新验证命令与实际结果

**2026-11-17 S2最新：PASS，退出0、清理PASS。**77项逐项通过；9条既有纯判定器单测按源码一致直接引用，未重复执行。具体来源、历史差异及失败保全见§8。以下B4.4描述保留其当批范围，不作为S2的替代证据。

B4.4最新：44项真实生命周期、136条定向回归通过，清理PASS，原失败与源码映射见上述分批报告§7。实际Compose完整入口仍因root\_dockerfile\_installation必需NOT\_RUN返回2。此前37项定向/74个HTTP场景的旧来源变化记录保留；本补充不冒称S1–S4整体、安装、根镜像或S2浏览器已全部签收。

## 5. 未完成项与退出边界

- 新安装完整离线包前置及跨解释器验收；当前根Dockerfile新镜像、生产启动/Framework pins/扩展依赖断言。
- B4.4已完成INT/TERM、故障/并发、创建回执丢失、keeper、fresh持久化与外部哨兵；真实跨daemon迁移、SIGKILL恢复及任意故障组合未由这些校准覆盖，不操作全局context来制造通过。
- SIGKILL后的显式单run恢复工具尚未实现；不可按旧目录marker或名字自动认领。未知归属资源宁留ERROR，也不扩大清理范围。
- CI源码接入不代表远端Actions或分支保护已经运行；本轮不连接GitHub。

这些缺口使整项保持未签收。默认image/Compose无当前源镜像前置、local无离线wheelhouse、lifecycle缺运行时或缺必需场景，均返回2；单场景断言失败1、资源/清理错误2、取消130/143，不能将NOT\_RUN或bind拒绝算PASS。

## 6. 七要素复盘

1. **Bug定位：**verify\_all退出无条件stop/default compose down；golden与Compose写根conf/datas；独立Docker脚本固定名删除及任意VERIFY\_CONF清理。live追重定向且丢失expect，仅凭传输状态/弱关键字接受错误。
2. **根因：**工具把“部署环境可操作”误当“本次拥有”，父子脚本各自管理共享资源，成功语义沿用人工观察。设计又按角色标签概括权限，没有把用户名种子裁剪与业务admin拆开逐项验证；现行trace跳转假设未对照源码。
3. **测试漏洞：**旧测试没有外部哨兵/部分初始化清理/归属变更负控，没有登录失败200/302、错误DB角色、API HTTP200业务错码的独立反例；内部工厂绿不能证明live真实身份，静态脚本检查不能证明清理安全。
4. **修复：**四入口不再执行危险旧链；私有配置/资源能力、按创建句柄和精确容器身份；共享HTML/JSON精确契约；显式Web/API凭据；种子与业务admin分开；未实现/未执行的验收不计PASS。
5. **防护测试：**tests/test\_acceptance\_resources.py验证marker/inode/链接/外部进程与输出准入；test\_acceptance\_live\_contract.py逐因校准登录、同源、DOM/身份、JSON；test\_acceptance\_lifecycle.py保留主错/清理错、取消码、local-only零Docker和容器拒绝。真实HTTP响应变异与四主体浏览器在显式live-contract入口运行，边界单独记录。
6. **同类排查：**检查四入口和间接install/venv/process调用方、共享smoke\_http、release解压包调用方、backend lifecycle selector及CI触发；人工启动策略与产品代码保持。真实容器/并发仅按B4.4已执行范围签收；安装/根镜像及其他未验项明确列于上一节。
7. **预防方案：**新增可重放资源/判定控制测试与既有behavior job的live-contract步骤；命令为python -m unittest tests.test\_acceptance\_resources tests.test\_acceptance\_live\_contract tests.test\_acceptance\_lifecycle -v及python scripts/verify\_acceptance.py --profile live-contract --output-dir 新空目录。四个薄包装不允许trap/kill/cp/chmod/docker危险回落的可执行守卫位于TestOwnedLocalLifecycle.test\_four\_wrappers\_are\_only\_readonly\_selection\_and\_exec；TestSingleUiSmokeContract仍实跑原声明。规则同步.cursor/rules/cronpilot-testing.mdc与AGENTS.md，设计角色矩阵落实到四账号真实正反向截图，而非仅复述原规范。

## 7. 可验证本地环境与证据

2026-11-17收尾：B4.4的最终归档/文档门禁/本地环境复核见[分批报告§7.5](test-governance-b4-delivery-2026-11-13.html#b44-closeout)及其收尾结果；原历史记录保留。当前生命周期专项PASS，版本门禁FAIL，安装/当前根Dockerfile/远端NOT\_RUN；独立S2当前已由§8专项补证签收，整项仍未签收。

原服务保持运行：文档入口[本页HTML](http://127.0.0.1:5001/docs/qa/acceptance-lifecycle-live-delivery-2026-11-16.html)及[Markdown](http://127.0.0.1:5001/docs/qa/acceptance-lifecycle-live-delivery-2026-11-16.md)。不需要产品登录即可读文档。自建测试服务随机端口且退出清理，夹具密码不记录、不提供可复用旧会话；复验命令生成新拥有服务并自动登录，期望四角色边界符合上表。

```
python -m unittest tests.test_acceptance_resources tests.test_acceptance_live_contract tests.test_acceptance_lifecycle tests.test_ui_test_contract tests.test_test_governance_validators.TestSmokeResultContract -v
python scripts/verify_acceptance.py --profile live-contract --output-dir /private/tmp/acceptance-live-new-empty
bash scripts/verify_golden_path.sh --output-dir /private/tmp/acceptance-golden-new-empty
python scripts/html_docs_to_markdown.py --check
python scripts/check_doc_completeness.py --check
python scripts/check_doc_links.py --check
```

原始失败、中间复验和最终证据由本轮独立归档，不改历史归档；以实际最终来源和分项结果为准。

[Markdown版](acceptance-lifecycle-live-delivery-2026-11-16.md) · [文档索引](../index.html)

## 8. 独立S2最终源码核对与补证（2026-11-17）

**S2本地声明范围PASS；不是S1–S4整体完成。**只使用自建随机回环端口、私有文件SQLite和测试账号；调度器关闭。真实迁移/工厂启动是S2前置，仅启动一次、零重启，不执行生命周期矩阵、Docker或安装。原5001及其他已有服务不操作，不连接GitHub、不提交发布。

[当前逐项摘要与来源](evidence/acceptance-s2-closeout-2026-11-17/summary.json) · [原始证据/冻结输入/历史原件/修改前报告](evidence/acceptance-s2-closeout-2026-11-17/originals.tar.gz) · [逐成员SHA台账](evidence/acceptance-s2-closeout-2026-11-17/ledger.json) · [文档与本地复核](evidence/acceptance-s2-closeout-2026-11-17/checks.json)。旧证据不覆盖，新证据单独落库；不保存生成凭据、Cookie、Token或完整inspect/config。

### 8.1 复用与补跑依据

- 盘点11个历史live目录，含74项和77项PASS、8张四主体截图及早期FAIL/ERROR。旧最终77项的产品代码与acceptance\_http判定器和当前一致，但acceptance\_resources/verify\_acceptance等控制器字节变化；不能仅看旧总PASS就签当前完整运行链。逐目录SHA差异和退出原因保存于归档audit.json，原文件SHA再次核对未变。
- 直接复用：tests.test\_acceptance\_live\_contract的9条纯判定器单测。测试文件与被测scripts/acceptance\_http.py均和B4.4最终冻结输入逐字节一致，原unit-accepted.log中的9项均ok；包含正/负控、关闭查询检查的变异校准、跨源跳转零后续请求、缺凭据零会话及密码不回显。引用原136条运行中的这9条，不把136条重新算成本轮测试，不重复执行。
- 只补缺失的当前端到端来源链：使用当前白名单源码冻结副本运行现有live-contract，无产品/工具实现改动。实际source\_kind=extracted\_source，原Git HEAD/dirty映射见inputs.json；内层来源前后校验通过，当前代码SHA/执行位与执行输入核对。外部doc/index双索引在运行期间发生变化，记录差异，不宣称整个外部工作区不变，也未关闭冻结来源门禁。

### 8.2 通过、失败、未验证

| 对象 | 结果 | 证据和限制 |
| --- | --- | --- |
| S2真实集合 | PASS：77项唯一ID，0失败/0跳过 | 1启动前置＋四主体各15项Web/公共页面/API共60项＋12响应变异＋3认证拒绝＋1四主体浏览器矩阵。浏览器矩阵内含多次导航；不是77个浏览器用例。 |
| Web与角色 | PASS | 真实CSRF POST登录、任务中心用户名及个人资料账号/DB角色；种子admin、业务admin、Operator、Viewer。cron\_add预期403/200/200/403，rbac/users预期200/200/403/403；拒绝页状态与“无权访问”语义核对。仅GET页面，未提交任务；Operator夹具未绑定组，不能据新增页200声称可成功创建任务。 |
| API | PASS | 无Web Cookie的独立Bearer会话；test/query精确HTTP、JSON媒体、整数业务码和分页形状。缺Token、错Token、停用主体均精确401且原因匹配。四主体循环复用本run配置级Token，不冒称四种用户Token/Scope授权矩阵。 |
| 真实响应负控 | PASS：12种 | 登录200/302、跨源跳转、非预期403、缺main、错用户、错DB角色、失效Session、应403错401、API业务错码/形状/媒体。夹具响应变异仍走真实socket；宏PASS表示检测到指定失败原因，不把变异请求FAIL写成业务成功。 |
| 四主体浏览器 | PASS，8张原截图 | 真实Chromium登录、主页身份、新增页允许/拒绝与用户管理允许/拒绝断言；截图已逐张检查。允许页截图处在进入动画中，保留原图，不将其宣传为画面稳定性或像素基线验收；这是S2权限路径证据，不是B3截图重审。 |
| 来源与清理 | PASS | 退出0；主错误/清理错误均空，cleanup PASS；自建worker由原句柄终止，exit -15是正常teardown；内外两个拥有工作区均删除，未清理外部资源。 |
| 本轮准备与历史失败 | ERROR/FAIL原件保留 | 首次沙箱禁止监听，worker日志Operation not permitted、整体ERROR2且cleanup PASS；仅扩大执行权限后在新目录实跑通过，无产品修复。历史跳转/角色预期失败、来源变化及初始化错误均不倒写通过。 |
| 安装/根Dockerfile、S1–S4整体 | 本S2 NOT\_RUN，不代签 | 继续由独立专项处理；S2结果不改变其他批次的实际状态。GitHub/远端Actions按用户禁令NOT\_RUN。全Scope、用户Token权限矩阵、任务提交/外联未验证；不新增这类义务。 |

```
# 仅S2，输出须新/空；自建真实服务及测试账号，不接现有5001
.venv-py311/bin/python -B scripts/verify_acceptance.py --profile live-contract --output-dir .artifacts/s2-review-new-empty
```

最终执行argv/cwd、解释器和完整冻结输入见归档command.json/inputs.json/final-inputs.tar；不是用示例命令存在证明已经执行。本轮未修改产品、判定器、生命周期逻辑或门禁，也未运行安装/镜像构建。

### 8.3 来源与报告断链复盘

1. **定位：**独立报告S2“待填最终结果”与/tmp历史77项PASS没有当前控制器来源映射。
2. **根因：**分批并行演进时，业务/HTTP判定器不变但资源控制器改变；报告按总结果引用，未将“历史通过”和“当前链路通过”拆开。
3. **测试漏洞：**只数截图/查看PASS不能证明来源一致；B4.4单元或生命周期通过也不能抵扣S2真实浏览器。
4. **修复：**本轮仅补证与报告对齐，逐历史清单比SHA，复用9条稳定单测，当前冻结源码仅跑S2，原失败原件单独归档。
5. **防护验证：**77项唯一/必需/全PASS、12项指定原因负控、8图、来源清单相等、当前代码SHA/执行位和工作区删除均核对，封包成员SHA读回。
6. **同类排查：**历史11个live目录及B4.4单测原件均检查；Web主体与API凭据分开解释；其他专项不代签。
7. **预防方案：**新增本证据包的audit.json/inputs.json/summary.json/ledger.json，把复用理由与差异逐文件保存。复核可从归档中的tools/cronpilot\_s2\_package.py查看完整断言，原始源输入保留；后续只在源码指纹和所声明边界一致时引用历史PASS，使用上方现有live入口补缺口，不新建治理框架。

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
