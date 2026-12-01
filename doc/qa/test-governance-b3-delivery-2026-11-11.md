# 测试治理B3专业复核、实施与验证

> HTML 版：[test-governance-b3-delivery-2026-11-11.html](test-governance-b3-delivery-2026-11-11.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 测试治理B3专业复核、实施与验证

rev.5 · 2026-11-13 · **B3本地工作已按本轮范围收尾；版本门禁仍失败，未宣称全部验收通过或已发布。按用户明确要求不连接GitHub：远端Actions为NOT\_RUN／未验证，不再安排登录、上传或远端执行。12页截图画面已获用户确认；可信基线未启用，未重拍、未修改可信ref。**

## 版本记录

rev.5：按用户明确确认更新本地图片审查结论；12图SHA见[确认记录](evidence/test-governance-b3-image-review-2026-11-13/user-content-review.json)。只更新本地文档，不重跑业务测试、不改原始证据，不连接GitHub，不改变失败或未验证项。

rev.4：按用户最新指令完成本地收尾，撤销后续连接GitHub的行动安排；保留远端未验证与实际失败，截图审批独立待确认。仅更新文档及本轮核验记录；原rev.3等文档双格式保存在[修订前原文归档](evidence/test-governance-b3-local-closeout-2026-11-13/documents-before-local-closeout.tar)。[本地收尾状态](evidence/test-governance-b3-local-closeout-2026-11-13/local-closeout.json)与[本轮文档门禁结果](evidence/test-governance-b3-local-closeout-2026-11-13/checks.json)可复验。下列1380条全量、9条补充和行为门禁为上一轮实际执行记录，本轮纯文档更新不冒称重新跑过。

rev.3：核清最新追踪改动，重跑冻结全量及独立行为门禁；分列通过、失败、跳过和未验证，保留远端访问阻断及历史失败，不新增治理范围。修改前rev.2原文双格式见[修订前原件](evidence/test-governance-b3-closeout-2026-11-13/report-before-closeout.tar)。

rev.2：补齐持久冻结全量、6组JS、完整HTTP/真实浏览器矩阵、源码执行位与CSS/SVG覆盖复核；记录收尾自查和会话证据缺口。rev.1及其当时状态保存在[原始文档修订归档](evidence/test-governance-b3-2026-11-11/report-revision1.tar)，不反向将过程失败改为通过。

## 交付契约矩阵

| 对象/调用方 | 认证与资源 | 关联/缺失行为 | 保证与交付 |
| --- | --- | --- | --- |
| 本地/CI统一runner | 标准库发现、拥有的随机端口内存服务；真实登录/CSRF | run\_id、命令/时间/退出码、Git可见源码清单/执行位；必需完整PASS | unit/JS/HTTP/browser分开，不重复合计 |
| 视觉比较 | 独立审批提交只读；当前捕获写新目录 | 完整场景、SHA、环境与尺寸；缺审批NOT\_RUN且非零 | 候选CANDIDATE不能当批准或比较通过 |
| 用户复验 | /docs匿名；原有服务保留/恢复，调度器关闭 | HTML/MD/索引与原件归档 | 本地事实、远端配置和实际Actions执行明确分开 |

## 0. 2026-11-13收敛核验：现在还剩什么

目的只保留为“最新代码的测试能实际执行、结果如实区分、失败可追溯”。本轮没有修改产品代码、workflow或门禁行为，没有再次生成或批准截图基线，也没有将任何待发布内容改成已发布。以下为本轮结果；后续章节保留此前实施与验收历史，不得用旧结果覆盖本节状态。

| 状态 | 项目与实际结果 | 证据及边界 |
| --- | --- | --- |
| 通过 | Python3.11冻结全量：1380条执行，1356通过、24跳过，0失败、0错误；新增验收工具另跑9条通过。 | 两次独立执行，不能写成同一次1389条全量通过。快照是私有测试fixture提交，不是远端发布提交。 |
| 通过 | 6组JS、11条拥有HTTP、14条浏览器行为；86条路由无500冒烟。 | 行为门禁保留原始日志/截图；路由冒烟保存工具输出观察摘要，不冒称完整原始stdout归档。行为截图属于运行证据，不是新基线或基线确认。 |
| 通过 | 文档完整性、链接、双格式同步、复盘、图片、历史原件保全、OPT、术语、pending-sync、diff、Ruff：12项通过。 | 原始命令、退出码、日志保存在本轮归档。术语通过来自工作区已有追踪脚本更新，本轮未增加豁免或修改检查器。 |
| 失败 | 版本门禁：Unreleased仍有2个小节、18个实质列表项。 | 这是尚未发布的事实，不通过挪入正式版本制造绿灯；发布仍受阻。 |
| 跳过／未验证 | 全量中的11条集成用例由独立HTTP门禁通过；另13条发布脚本用例因本地缺jq跳过。 | 不重复合计11条，不将13条记作通过；远端Python3.8–3.11支持矩阵未验证；按用户要求本轮不安排远端执行。 |
| 未验证 | 最新代码的远端Actions，尚无本次run URL。 | 按用户明确指令不连接GitHub，当前状态NOT\_RUN／未验证；本轮不查询远端、不安装CLI、不请求登录、不提交/推送、不创建PR、不触发Actions。此前访问限制和旧提交查询仅是历史记录，不再作为待用户解决的行动项；远端当前状态未重新查询，不能把旧查询写成当前事实。 |
| 画面已确认／基线未启用 | 原Linux12页截图画面已获用户确认；捕获状态保留CANDIDATE，可信ref未改、视觉比较未运行。 | 不要求用户因日志追踪改动重新确认截图。与B3本地收尾分开登记；原视觉门禁及阈值保持，缺审批仍不能给出视觉比较PASS。 |

[机器结果摘要](evidence/test-governance-b3-closeout-2026-11-13/summary.json) · [本轮原始执行证据](evidence/test-governance-b3-closeout-2026-11-13/validation-originals.tar) · [逐文件SHA与归档读回台账](evidence/test-governance-b3-closeout-2026-11-13/archive-ledger.json) · [新增9条定向输出](evidence/test-governance-b3-closeout-2026-11-13/supplement.log)。

### 源码核对

相对Linux候选，冻结时只有6个追踪相关Python/测试文件变化；模板、CSS、JS均相同，见[差异清单](evidence/test-governance-b3-closeout-2026-11-13/candidate-delta.json)及[实际差异](evidence/test-governance-b3-closeout-2026-11-13/candidate-delta.patch)。验证期间又新增4个Request ID验收工具/测试文件；产品代码字节和执行位未变。新增测试另跑9条通过，其输入SHA及稳定性见[补充验证来源](evidence/test-governance-b3-closeout-2026-11-13/supplement.json)。因此不声称“当前工作区全部文件已由该次1380条覆盖”。

### 远端历史记录（本轮不连接GitHub）

以下为用户禁止连接前已保存的查询结果，不是本轮新查询：当时GitHub公开API及浏览器显示远端为旧代码。最近旧版[Unit tests运行](https://github.com/sharepusher/CronPilot/actions/runs/41968353968)失败：3.8/3.9失败于setup-python，3.10/3.11失败于测试步骤。这里只核实失败阶段，尚未取得足够日志证明各自根因，也不能推定本地B3已修复全部远端问题。[原始job响应](evidence/test-governance-b3-closeout-2026-11-13/remote-unit-jobs.json)及[运行列表](evidence/test-governance-b3-closeout-2026-11-13/remote-runs.json)完整保留。

**当前处置：**用户已明确禁止连接GitHub，远端验证保持未验证，不再以取得写入身份、推送或创建PR作为本地收尾的下一步。原始[变更清单](evidence/test-governance-b3-closeout-2026-11-13/workspace-change-inventory.json)与旧运行响应保留。本地范围收尾不等于远端CI通过，不等于版本发布，也不等于截图基线批准。

### 收敛复盘与预防

本次状态修正的七要素：定位为文档仍安排远端登录/上传；根因是旧收尾路线未同步用户最新边界；测试漏洞是格式/链接检查不识别授权状态；修正为远端NOT\_RUN并移除当前执行安排；防护为本轮三份相关文档定向核对和原件SHA校验；同类排查覆盖父设计与候选说明；预防落在本报告顶部状态及local-closeout.json的github\_connection\_allowed=false，后续复验先读此边界。以下保留此前收敛复盘。

1. **定位：**此前把非视觉CI执行和截图独立审批共同描述为B3阻断，用户无法判断工作目的与剩余项。
2. **根因：**将整个治理设计的最终状态当成单批交付目标；没有在结果开头按当前代码、运行环境和验收边界分开。
3. **测试漏洞：**本地通过不能证明尚未推送的远端代码；冻结快照通过也不能覆盖验证期间新加的工具。
4. **修正：**仅在现有报告前置本节清单，截图单列；原件与历史结论保持，不改门禁或发布状态。
5. **防护验证：**本轮冻结全量、独立HTTP/浏览器、增量9条及源SHA核对；原始归档逐文件读取校验。
6. **同类排查：**核对最近远端main、历史job阶段与本地源码；检查是否存在旧PASS冒充新验收、skip算通过或候选算批准，本节均明确区分。
7. **预防方案：**本报告本节作为唯一当前交付清单；本轮及后续未经用户重新授权均不连接GitHub；远端结论保持未验证。若用户另行重新授权验证，仍须实际run URL、head\_sha和job/step才能声称通过。第三方可用summary.json、source-origin.json、supplement.json和archive-ledger.json对照原始tar核验，不新增工具框架、规则或治理批次。

## 1. 准确性、合理性、专业性与必要性

**B3方向准确且有必要，但必须校正实施方式。**原视觉workflow在基线缺失或平台不符时先用待测版重建再自比，能制造假绿；原unit workflow未执行已有Node及实时HTTP，触发路径也遗漏共享helper和多数脚本。直接查看旧audit\_logs.png是“页面不存在”，另外四页与其字节相同，不能证明目标页面。旧图片全部保留，没有删除或改标批准。

**合理的范围**是保留Python3.8–3.11 discovery和快速单元，增设Node/拥有服务的HTTP与浏览器job，采用同一入口而非另建测试框架。JS自动发现避免手抄清单；完整场景与精确成功/拒绝语义避免“有响应即通过”。浏览器矩阵证明页面身份和指定权限边界，不能替代所有业务表单动作、真实MySQL/Redis或调度器验收；B4/B5不借此关闭。

**专业修正**是分离捕获、独立Review、只读比较及结果签收；核对源码与执行位，保全失败/跳过/未运行。视觉比较读取维护者在独立基线数据分支Review后固定的完整提交SHA，不能信任待测PR指定的ref。首次引入/有意更新基线走独立审批提升流程，避免审批PR与旧比较相互阻塞。仓库变量写权限与分支审查保护须由维护者配置，YAML存在不代表远端保护已经启用。

## 2. 实施与规范落点

- `scripts/run_test_gates.py`提供unit/js/http/browser/visual清单、逐门禁命令/日志/结果、完整场景核对及源码/执行位漂移阻断；缺工具或前置不足不冒充PASS。原始输出拒绝doc目录，新/空目录保护保留已有证据。
- `run_unittest_gate.py`保留标准discovery，逐方法ID、skip原因、fail/error单列。discovery门禁PASS不表示方法零跳过；实际HTTP另在必需job全部执行。
- `verify_test_governance_b2.py --complete`运行两个原HTTP模块全部11条；CSRF正向使用完整合法数据，精确要求创建成功，独立DB观察确认拒绝不写入、成功有副作用。socket/工厂/登录/CSRF/DB真实，scheduler/外部trigger明确替代。
- `verify_test_governance_browser.py`真实Chrome登录非种子gov-admin，12页要求200、同源最终路由与正确main/heading；gov-viewer两条反向403有身份/原因和截图。只回收本次子进程。
- `visual_baseline_contract.py`与`verify_visual_gate.py`检查批准状态/Reviewer/引用、干净源版本及摘要、完整截图SHA、平台/viewport/浏览器/Playwright；尺寸差失败，阈值固定0.5%。两旧视觉CLI也进入候选/只读入口，不可原地更新。
- unit workflow保留支持矩阵并增加行为job；visual workflow移除自动重建，读取`CP_VISUAL_BASELINE_REF`完整40位审批提交；独立candidate workflow只生成CANDIDATE。helper、脚本、JS、模板及依赖触发覆盖，失败仍上传。工具依赖独立锁定于`requirements-test-browser.txt`，不改变运行时pin。
- 规范、README、AGENTS、依赖RFC、索引和Unreleased引用同步；原始运行产物忽略于`/.artifacts/`和`/artifacts/`，避免把私有fixture Git仓库或原始产物混入项目提交。可审查证据以完整归档+SHA落库。

## 3. 2026-11-12历史验证（本轮见§0）

| 范围与源码边界 | 实际输出 | 证据 |
| --- | --- | --- |
| 持久冻结完整discovery，副本字节与执行位已核对；不复制开发DB，使用CI配置 | 1365方法运行，1341通过、24跳过，0失败/错误；497.207秒。跳过为11条在此层禁用的live HTTP及13条jquery环境用例，不计通过。 | [完整run manifest](evidence/test-governance-b3-2026-11-11/persistent-unit-manifest.json) · [计数/skip摘要](evidence/test-governance-b3-2026-11-11/persistent-unit-summary.json) · [完整方法ID和原始日志](evidence/test-governance-b3-2026-11-11/persistent-unit.tar) · [原HEAD/dirty/副本HEAD/源清单](evidence/test-governance-b3-2026-11-11/persistent-source-origin.json) |
| 同一冻结源码的实际Node、HTTP与浏览器 | 6组JS PASS；11条HTTP PASS、0skip；12正向页+2个viewer反向403共14场景PASS；源码/执行位前后相同。 | [实际命令与环境](evidence/test-governance-b3-2026-11-11/persistent-behavior-manifest.json) · [DB/执行副作用](evidence/test-governance-b3-2026-11-11/persistent-behavior-http-observations.json) · [浏览器观察](evidence/test-governance-b3-2026-11-11/persistent-behavior-browser.json) · [原始截图/日志](evidence/test-governance-b3-2026-11-11/persistent-behavior.tar) |
| 冻结全量之后的元数据覆盖补充，仅改前置检查器及其测试 | 最新43项定向校准PASS、0skip；补CSS/SVG与ignore策略的指纹输入。产品/静态输入与冻结副本逐字节及执行位核对相同，不冒称新方法已在前一轮全量中运行。 | [43项原始日志](evidence/test-governance-b3-2026-11-11/controls-final-43.log) · [输入等价与后续修改边界](evidence/test-governance-b3-2026-11-11/final-input-equivalence.json) · [最新元数据](evidence/test-governance-b3-2026-11-11/current-preflight-observation.json) |
| 视觉比较前置 | NOT\_RUN：visual\_baseline\_review\_missing，子命令2，行为矩阵总体1。必需项未满足，继续阻断。 | [具体结果](evidence/test-governance-b3-2026-11-11/persistent-behavior-visual.json) |
| 本地候选历史捕获 | 12场景，CANDIDATE、acceptance=NOT\_RUN、dirty=true；不是Linux可信基线，不标批准。 | [候选版本](evidence/test-governance-b3-2026-11-11/candidate-run-manifest.json) · [候选审查数据](evidence/test-governance-b3-2026-11-11/candidate-review.json) · [原始捕获](evidence/test-governance-b3-2026-11-11/original-runs.tar) |
| 文档/图片/历史引用/lint/配置检查 | 实际命令与退出码逐项记录；版本门禁因Unreleased仍非零。未把计划/待验移入正式Release。 | [最新逐项门禁结果](evidence/test-governance-b3-2026-11-11/final-checks.json) |

最新定向命令：`.venv-py311/bin/python -m unittest tests.test_run_test_gates tests.test_test_governance_validators tests.test_test_preflight tests.test_testing_documentation -v`。完整和行为门禁的精确argv/cwd由各manifest保存，目录位于工作区持久产物区。三层计数不能相加。Node6组来自实际自动发现，后续增减以清单为准。原始S1/S3记录和来源差异仍保留，不能称其证明后续并行改动。

## 4. 七要素复盘

| 要素 | 事实与措施 |
| --- | --- |
| Bug定位 | CI视觉自建基线自比、漏跑JS/实时HTTP、CSRF允许403/任意业务错、旧图片错页；运行缺场景/源版本约束。 |
| 行为根因 | 把命令退出0或截图产出当验收，将捕获/审批/比较共用写路径；手抄执行入口，未构造完整成功前置。 |
| 测试漏洞 | 缺生产JS损坏、403冒充CSRF、缺/重复场景、审批缺失和源码漂移负控；未从独立DB检查副作用。 |
| 修复 | 统一发现/执行、拥有HTTP/浏览器矩阵、精确CSRF与DB断言、独立基线审批/只读比较、完整结果和归档边界。 |
| 防护测试 | test\_run\_test\_gates校准合法完整PASS及SKIP/NOT\_RUN/ERROR、重复/缺/额外场景；临时副本真实Node先正控，再损坏生产JS要求非零；审批/哈希/平台/版本/403/像素/源码漂移与证据覆盖负控。 |
| 同类排查 | 两旧视觉CLI与两HTTP模块同步核对；所有CJS自动发现，CI触发覆盖共享helper；保留并行Request ID管理页变更并纳入冻结回归，不修改其他批次业务设计。 |
| 预防方案 | `python -m unittest tests.test_run_test_gates tests.test_test_preflight -v`进入标准discovery；`python scripts/run_test_gates.py --list --gates unit js http browser visual`可核查真实清单。test\_preflight记录文本源/执行位与CSS/SVG；runner拒绝doc原始输出并检查前后变化，所有措施有路径和可复现命令。 |

## 5. 收尾自查、修复与证据限制

**原始产物入库：**定位为66张未登记PNG及机器测试ID进入文档源；根因是运行产物与文档层混用；漏洞是只测新/空目录。已将前五轮141份原始文件完整封存并逐文件SHA回读，报告使用摘要及member定位，原数据不改写。新增doc路径拒绝测试；同类检查覆盖五个拥有目录。预防落在runner目录守卫、忽略原始产物及入库前归档/门禁，不增加图片或术语豁免。[原路径/归档SHA台账](evidence/test-governance-b3-2026-11-11/original-runs-ledger.json)、[修复前失败](evidence/test-governance-b3-2026-11-11/checks-before-packaging/final-checks.json)均保留。

**冻结副本执行位：**定位为复制后shell从可执行变为644；根因是copyfile只保留字节，原检查仅核SHA；两个离线脚本测试因此报权限错误。已改用copy2并逐项比对模式；前置增加shell输入及source\_modes，runner检查模式漂移，新增执行位校准。所有冻结源同类核查后新全量通过。预防位置为scripts/test\_preflight.py、run\_test\_gates.py与tests/test\_test\_preflight.py，不靠“注意复制”口号。

**并行半成品：**旧临时冻结时管理页模板上下文和旧批次断言尚未同步，产生另两项失败；当前由其原工作更新，本轮保留且重新冻结验证，没有为绿灯回退功能或改业务期望。测试漏洞是稳定SHA不代表跨批次语义已完成；采取冻结来源记录、完整回归及与当前产品输入等价核对，预防“定向通过冒称全量”。

**会话恢复缺口：**早期未归档的/private/tmp临时全量目录和执行会话恢复后不可取回；不能补造原始日志，也不能把未取回的完成状态记为PASS。[可核对的观察与限制](evidence/test-governance-b3-2026-11-11/session-recovery.json)明确区分对话观察与原始文件。仓库内已归档原件SHA仍完整；最终重跑改为工作区持久目录并入库归档，模式/源码均验证。这是对临时产物耐久性假设的修复；原有归档未删除。

**AGENTS命令位置：**此前按首次出现文本插入，误入侧边栏规则inline命令；已恢复原侧边栏命令，按“快速命令”章节锚定放回两条新入口并读回。[实际位置核对](evidence/test-governance-b3-2026-11-11/agents-command-review.json)记录结果；今后同类局部更新按章节定位和双处读回执行，避免把源规范与快捷命令混在一句中。

## 6. 原件保全与本地复验

[前五轮原始归档](evidence/test-governance-b3-2026-11-11/original-runs.tar) · [S3原始归档](evidence/test-governance-b3-2026-11-11/delivery-run.tar) · [最终全量原始归档](evidence/test-governance-b3-2026-11-11/persistent-unit.tar) · [最终行为原始归档](evidence/test-governance-b3-2026-11-11/persistent-behavior.tar)。各归档的ledger记录每个member的SHA与原路径；最终原始目录持久保留在工作区.artifacts，私有fixture Git提交不是项目commit。历史32图原件/像素与53复盘引用继续由原保全门禁核查；全部旧视觉基线字节保持原样。

```
.venv-py311/bin/python scripts/run_test_gates.py --list --gates unit js http browser visual
.venv-py311/bin/python scripts/run_test_gates.py --gates js http browser --output-dir .artifacts/b3-review-new-empty
.venv-py311/bin/python scripts/run_test_gates.py --gates visual --output-dir .artifacts/b3-visual-new-empty
```

目录须新/空。浏览器依赖、安装及可选系统Chrome路径见tests/README.md；合法行为矩阵预期PASS，当前未审批视觉预期非零。/docs匿名可读，报告HTML/MD和归档链接可直接复验；正常POST登录及主页仅作为服务健康证明，权限保证来自独立gov-admin/viewer矩阵。服务恢复时显式关闭调度器，不触发既有任务。

## 7. 历史完整签收条件（2026-11-12）

下列仅保留历史完整视觉签收要求，不是当前执行安排。按用户最新要求不连接GitHub，远端保持未验证；12页截图画面现已确认；可信基线未启用，不重复截图；本轮现状以§0为准。

1. 从干净且可追溯的源码通过visual-baseline-candidate workflow生成Linux候选；Reviewer独立审查完整截图、中文字体/页面身份、源版本、环境与SHA，不能拿本地dirty候选直接批准。
2. 基线经受保护的visual-baselines数据分支PR独立审批，将CP\_VISUAL\_BASELINE\_REF设置为其完整审批提交SHA；保护变量写权限、基线分支和workflow的Review规则。脚本不伪装这些远端设置已完成。
3. 真实执行远端Actions，取得合法已审批基线比较PASS及所需job证据。缺环境/基线保持阻断；版本Unreleased残留仍阻断发布。本轮未推送、未发布或项目commit。

接口依据已核对[GitHub contexts官方说明](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts)与[checkout ref/path定义](https://github.com/actions/checkout/blob/main/action.yml)；固定审批SHA是本项目可信来源设计，官方API可用不代表远端配置生效。

收尾自证：冻结副本中86条路由冒烟全部通过（仅无500渲染保证，不替代精确业务成功）；原始日志见[路由输出](evidence/test-governance-b3-2026-11-11/route-smoke-final.log)。恢复后的本地服务已用浏览器实际POST登录并进入任务中心，[UI观察记录](evidence/test-governance-b3-2026-11-11/browser-login-recovery.json)仅作为健康检查。报告HTML/MD与原始归档的最终可达性和SHA见[HTTP复验](evidence/test-governance-b3-2026-11-11/http-delivery.json)。

2026-11-12后续：已按用户要求生成[Linux12页候选审查包](test-governance-b3-linux-baseline-candidate-2026-11-12.html)，当前待用户确认；本轮未配置可信ref或执行远端Actions验证。此前本地/macOS及其他阶段证据保持原状态，不能混称Linux签收。

[Markdown版](test-governance-b3-delivery-2026-11-11.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
