# 测试与门禁精简方案专业复核（2026-11-16）

> HTML 版：[test-and-gate-rationalization-review-2026-11-16.html](test-and-gate-rationalization-review-2026-11-16.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 测试与门禁精简设计 rev.1 专业复核

rev.1 · 起草：2026-11-16 · 复核完成：2026-11-17（Asia/Shanghai）· 结论：**方向合理、主要代码事实成立，但不建议按现版本整体批准实施；须修订关键执行契约后再审。**对象：[正式设计rev.1](../design/test-and-gate-rationalization-design-2026-11-16.html)。本轮不修改该设计原件、不实施测试/产品/CI变更，不将文档检查通过当成设计技术正确。

## 版本记录

rev.1：逐项核对A01—A13处置、58项方法映射、skip边界、ID实际形态、CI触发与阻断语义、扫描范围和成本。新增运行证据仅为unittest收集元数据，不执行测试方法、DB夹具或网络探测；GitHub行为依据官方文档，远端仓库设置未连接。

## 1. 总体判断

**合理性：**把独立风险保全作为底线、先修弱断言、只合并同层等价覆盖、无消费者产品残留与测试同批退役，符合本项目的主要风险。保留多角色/组、历史输入、真实后端和独立视觉基线是合理的保守选择。

**准确性：**trace入口的合法302目标判断、旧按钮全模板与UI扫描Redesign范围的区别、Metrics的7次到3次子进程算术，以及58项旧方法在源码中的存在性均得到复核。没有证据要求推翻这些核心判断。

**完整性与可实施性：**skip例外清单不完整；委托结果的规范ID、状态和跨job签收方法没有定义；CI路径检查不能证明必需状态会正常上报；UI守卫替换未进入映射且附录相矛盾。上述缺口会让实施者在“误阻断”和“放宽规则假绿”之间临时选择，不能仅靠实施阶段再看解决。

**投入产出：**纯用例合并中有明确低成本收益，但方案将结果协议、指纹扩展、有限YAML解析器和多job依赖治理一并放到精简主路径，工程范围偏大。它更接近“精简+验收治理加固”，应拆成独立可签收范围；不应为了移除少数重复扫描，先建设一套更昂贵的治理机制。

## 2. 已确认合理且应保留的设计决策

| 对象 | 复核结果 | 专业判断/边界 |
| --- | --- | --- |
| TS1 两项允许路径 | /job\_log\_item\_list已有记录时是授权后的302→该JobLog详情；新建页Operator允许200。 | 目标、记录与页面身份校验正确；不能把所有302一律当错。测试应验证行为，页面class只作身份辅助，不能绑定无关CSS样式细节。 |
| TS2a 告警/徽章 | 7个告警旧方法与9个徽章旧方法可分别归并一张精确表。 | 同对象同层重复可合并；保留每个状态/未知值与旧中文断言。只因方法名不同而保留重复没有必要。 |
| TS2b 时间工具 | 14个零/空/非法输入确实可整理为4表。 | 主要收益是可读性和维护；0与字符串0不能合并；跨界/时区/迁移不同风险应留。无需把它列成高收益性能优化。 |
| TS2c Metrics | 5个正向子进程+2个变异=7；正向共用一次生产fallback初始化、两负控独立=3。 | 是可验证的成本收益；前提是原参数/操作与链式语义全部搬入，不能只测泛化probe标签。上下文/普通指标保护保持。 |
| TS3 条件退役 | 旧Bootstrap helper当前只见定义/注册/测试，旧mode字段当前未见页面消费者；theme/sidebar仍有消费者。 | 仓库支持边界内的消费者检查后退役合理；无需证明互联网不存在任何外部调用，但不得把“未发现”表述为已经证明所有扩展不依赖。 |
| 四版本与14工作流保留 | 与当前Python3.8—3.11支持及发布/视觉/安装等不同契约相符。 | 本轮作为安全底线合理；并非永久最优结论。工作流数不是KPI，后续可凭成本数据评估工具自测的版本分配。 |
| 历史/诊断与当前验收分开 | 坏状态复现与冻结证据有不同目的。 | 保留档案并停止将其算当前产品正确性覆盖，合理；尚未修复的退役事务缺陷不得随清理消失。 |

## 3. 需要修订的事项（按实施后果排序）

### R01 · P1 · TS4a实施前阻断 · skip清单漏列当前真实依赖边界

**依据：**设计§5.1只明确HTTP与doc\_debt例外，另要求新/未知skip阻断；当前还有3项受Pillow控制的图像判定校准、1项Node生产JS变异校准，以及Vue源码缺失条件。四版本unit只安装requirements-core.txt，其中没有Pillow；behavior安装浏览器依赖和Node，但只运行JS/HTTP/browser，并未运行这些Python校准方法。因此既不能假设它们在unit一定执行，也不能因为behavior装了依赖就宣称它们已有必需执行拥有者。

**后果：**直接照当前不完整例外实施：core-only环境的合法缺依赖skip将被新策略挡住；如果临时豁免整个文件/模块，又会把必须执行的视觉判定器校准放掉。Node在host runner上可能预装，但unit job没有显式保证；不能把环境巧合当契约。Vue文件作为现行源输入通常应当存在，不能与可选依赖混为一类宽免。

**推荐修订：**补齐“条件→具体ID→运行环境→是否允许跳过→必需拥有者→触发依赖→验收状态”矩阵。建议把3项图像校准及Node变异明确安排到已有3.11+Pillow+Node环境非skip执行；四版本core按明确的工具边界记录委托。不要为凑齐unit而未经版本窗验证，将3.11工具专用依赖直接复制到全部四版本。区分本地探索NOT\_RUN与CI必需FAIL/NOT\_RUN，不取消关键校准。

**修订验收：**用core-only、具备Pillow/Node、缺Node、缺jq、Vue缺失五组环境/私有夹具校准；每个允许skip有精确原因与拥有者，3项图像和Node校准在指定job实际非skip；未知skip仍拒绝。

定位：`doc/design/test-and-gate-rationalization-design-2026-11-16.md §5.1` · `requirements-core.txt` · `requirements-test-browser.txt` · `tests/test_run_test_gates.py:51,219` · `tests/test_test_governance_validators.py:178` · `tests/test_form_name_guard.py:82` · `.github/workflows/unit-tests.yml:53–94`

### R02 · P1 · TS4a实施前阻断 · 跨层委托缺少ID和结果状态协议

**依据：**本轮只执行收集元数据：同7个任务HTTP方法在run\_unittest\_gate式discover下ID以test\_cron\_ops\_integration开头；http\_scenes目录以tests.test\_cron\_ops\_integration开头。原始集合不相等，规范化后才相等。设计要求“同源生成/具体ID匹配”，却未规定规范ID、别名唯一性、重复检测和如何关联。当前unit/behavior/doc job互相独立，run\_test\_gates仅汇总本次选中门禁，没有跨workflow同输入签收能力。

**后果：**同一用例可能被误认为未知skip/缺场景；若用模糊后缀匹配补救，可能把不同模块误合并。即使ID解决，app-only变更会触发unit/behavior但未必触发doc-completeness，后者拥有的doc\_debt不能满足“同输入已完成”的全局声明。方案目前未明确unit-only、unit+http、跨job、与本次范围无关的委托各返回什么状态/退出码。

**推荐修订：**明确规范ID为仓库模块路径+类+方法，基于确认的仓库模块映射归一，保留原始ID，拒绝归一后的重复/歧义。定义suite成功、所选必需范围满足、尚未验证的跨层委托三种不同事实；规定manifest字段和退出策略。选择一个最小实现：本地同run合并已有结果，跨job依赖以现有必需checks证明；或将完整验收限制在明确聚合命令。对未触发且与本次范围无关的文档工具，不伪造当前SHA已执行。无需建设远端平台，但不能用叙述替代该协议。

**修订验收：**同一方法在discover/显式包导入两种入口下能规范匹配；缺拥有者、错原因、错SHA、重复/歧义ID、只有unit、unit+http完整/不完整、app-only未选doc等状态表逐项有唯一结论。不能只跑一个正常PASS。

定位：`scripts/run_unittest_gate.py:28` · `scripts/run_test_gates.py:22–48,146–151,190–194` · `scripts/verify_test_governance_b2.py:168–196` · `.github/workflows/unit-tests.yml` · `.github/workflows/doc-completeness.yml` · `doc/qa/evidence/test-and-gate-rationalization-review-2026-11-16/review-observations.json`

### R03 · P2 · TS3b实施前阻断 · 58项映射不包含已要求替换的UI守卫方法

**依据：**正文§4.5要求移除test\_ui\_test\_contract的旧模式豁免和对应“豁免允许”测试；当前TestUiResidueGuard.test\_mode\_cookie\_exception\_is\_bound\_to\_module\_class\_and\_existing\_method就在L148，但planned-method-mapping.json中没有它。末尾全文件表还将test\_ui\_test\_contract列为“保留，本设计不删减；沿用现有执行与边界”。58条旧ID本身均存在，不代表全部拟删除/替换方法均已覆盖。

**后果：**正文、机器映射与附录给出相反处置，100%旧ID映射验收无法按本稿满足。实施者可能漏改守卫导致新测试被旧豁免放行，或按正文删测试却无法通过保全台账。

**推荐修订：**把该旧方法加入替代映射，新目标应验证所有模块中的旧mode写入均拒绝，原协议/主题/侧栏允许与语法错误负控保留；附录改为“局部替换/收紧，其余保留”。再逐文件核对runner/判定器自测等新增修改范围，区分保留契约、可改实现和允许退役。58应表述为当前列明条数，不能当完整性证明。

**修订验收：**从实际补丁提取删除/重命名/行为收紧的旧测试ID，对照机器映射；集合差为空。UI豁免不再存在，原因明确的拒绝正/负控仍在；附录与正文同源一致。

定位：`tests/test_ui_test_contract.py:148` · `doc/qa/evidence/test-and-gate-rationalization-design-2026-11-16/planned-method-mapping.json` · `doc/design/test-and-gate-rationalization-design-2026-11-16.md §4.5、附录`

### R04 · P2 · TS4b/TS5b实施前阻断 · 路径文本抽取不足以证明GitHub必需检查的可用性

**依据：**有限语法检查能发现一些路径遗漏，但设计把“14个workflow均可识别”作为要求，当前baseline-candidate只有workflow\_dispatch，release只有tag push/manual，并不是PR路径门禁。更关键的是，路径列表只是触发条件一部分；分支/事件、条件跳过、依赖失败、continue-on-error和同SHA状态也影响阻断。保留check名字和确认远端required成员是必要条件，仍不充分。

**后果：**按GitHub官方语义：workflow被路径/分支过滤跳过时，其必需检查可能一直Pending阻塞合并；job因条件跳过可报告Success；依赖失败后被跳过的job未必替失败祖先阻断。现稿没有定义不相关PR的状态策略、受影响PR的有效状态，以及tag/manual-only工作流如何被有限解析器标为不适用。现在不能声称本地路径表通过即等价于远端保护。

**推荐修订：**将路径覆盖静态检查与真实调度/必需状态验收分开。先列出逐workflow事件、分支、路径、job条件、依赖、必需上下文；候选/tag/manual标为该PR检查不适用而非错误。自定义语法解析限于明确的规范格式，未知格式失败只是防漏，不能证明平台语义；如维护成本不合理，采用专用工具验证或收窄为明确的文本格式契约。未获远端只读设置证据前保留重复步骤的条件是正确的，应继续保留。

**修订验收：**分别校准相关/不相关PR、仅workflow文件改变、分支过滤、tag/manual、条件skip、祖先失败、错SHA与预期必需上下文；本地模拟与真实Actions结果分列，未验证远端保持NOT\_RUN。不得通过自动修改分支保护来完成本批。

定位：`doc/design/test-and-gate-rationalization-design-2026-11-16.md §5.2、§6` · `.github/workflows/visual-baseline-candidate.yml:3–4` · `.github/workflows/release-asset.yml:3–8` · `.github/workflows/visual-regression.yml:17–18` · `GitHub官方文档（§5引用）`

### R05 · P2 · TS5a实施前需补明确依赖 · 全模板扫描扩大后，对应CI触发范围尚未具体落定

**依据：**按钮规则全app/templates与UI主扫描只Redesign的区别，设计判断正确。但ui-contract.yml当前paths仍只订阅app/templates/redesign/\*\*。新增非Redesign模板会触发unit（app/\*\*），并不因此触发UI生产仓库扫描；test\_check\_ui\_contract主要检查合成输入，不等价于全模板扫描生产树。正文泛称新模板应触发，工作流处置表却没有明确这项需要扩大的路径。

**后果：**把算法并进去而不同时更新消费者触发依赖，将造成新全模板规则在部分模板变化时不运行。该问题是设计的执行边界缺项，不是宣称已实施的新代码存在漏扫。原按钮CLI旧实现还按CWD相对路径扫描、读失败会中止；新UI扫描器部分读取失败仅warning后继续，薄包装如何保留错误语义也需要写清。

**推荐修订：**TS5a同批明确ui-contract的app/templates/\*\*触发，以及共享实现/旧CLI/自测变更的归属；不修改其他UI规则扫描范围。规定不可读/缺目录/扫描异常的门禁状态与CLI退出码，避免旧fail变新skip。测试保留全模板规则与其他Redesign规则的独立输入边界。

**修订验收：**临时树在Redesign外注入两旧类，新CLI和共享规则都拒绝；该路径单独变更能选择所属workflow。加入不可读、缺目录、包装器正常与异常退出控制；不在真实模板中制造违规。

定位：`scripts/audit_button_classes.py:18–37` · `scripts/check_ui_contract.py:285–300` · `.github/workflows/ui-contract.yml:6–17` · `tests/test_check_ui_contract.py` · `doc/design/test-and-gate-rationalization-design-2026-11-16.md §6.1`

### R06 · P2 · 方案比例性与分批建议 · 精简收益与治理扩张没有分账，主路径依赖过重

**依据：**7个主批次实际展开12个执行单元。按当前映射，56个合并/退役旧方法最终对应11个计划方法，毛减量45，约占当时1,494个声明方法的3%；这是未计新增校准/策略测试之前的结构算术，不是最终净减量。确定的运行减少仅Metrics少4个子解释器、重叠触发时少4次术语扫描和少1次UI自测；时间表驱动通常仍执行14输入行。全量四版本、JS/HTTP/browser/visual及14工作流均保留。

**后果：**同时，TS4要改变结果协议、精确skip策略、多个子入口失败分类、源码输入集合和自定义workflow解析，风险与维护量可能大于这些微小重复执行的节省。把全部TS4设为所有TS5的前置，会使低风险规则共用/去重被不必要地绑定；新机制也可能反而增加测试和CI时间。设计并未虚报净减量，但标题与验收应更清楚体现这一点。

**推荐修订：**分成三条独立线：①低风险维护精简（状态/徽章、fallback，时间表低优先级）；②弱断言与结果可靠性修复；③有前置证明的CI去重及条件退役。只有每项删重真正需要的触发/阻断证明作为前置，完整skip/指纹重构不作为简单规则共用的普遍前置。TS0只采集能指导决策的目标成本，避免为快速纯函数强制完整性能工程。总耗时、机器消耗、维护行数与新增保护成本分账；验收不强求“总方法必须下降”。

**修订验收：**每批说明明确收益/成本与所需前置；无关键风险的测试整理可以单独签收，未通过的可靠性或视觉/部署义务保持各自未通过状态，不互相洗绿，也不将与该批无关的缺环境变成全部精简的永久阻塞。

定位：`doc/design/test-and-gate-rationalization-design-2026-11-16.md §7、§8` · `doc/qa/evidence/test-and-gate-rationalization-design-2026-11-16/planned-method-mapping.json` · `tests/test_metrics.py` · `doc/qa/evidence/test-and-gate-rationalization-review-2026-11-16/review-observations.json`

## 4. 建议的批准边界与调整后顺序

这是评审建议，不是用户已经确认实施。本轮没有将任何批次标为已批准/完成。建议先提交设计rev.2，补齐R01—R05；R06用于控制范围与优先级。原rev.1保留原字节，待用户决定是否修订。

| 对象 | 评审建议 | 理由/准入 |
| --- | --- | --- |
| TS0 | 可保留轻量基线 | 固定当前源码、原输入/副作用与现有失败；不重复制造大而全台账。 |
| TS1 | 方向可接受，优先实施候选 | 合法302与身份断言正确；保持目标角色/范围正反路径及原因明确负控。 |
| TS2a/TS2c | 可作为首批精简候选 | 同层重复与子进程收益明确；原参数与完整预期保全即可。 |
| TS2b | 可选的维护性整理 | 输入不减少，没有显著运行收益依据；避免占用高优先级修复资源。 |
| TS3a | 有证据后可条件退役 | 旧helper与注册/测试同批；发现支持范围内消费者就停该子批。 |
| TS3b | 先补R03后再条件退役 | theme/sidebar保全合理，但守卫替换映射与附录必须先统一。 |
| TS4a | 修订R01/R02后再审 | 环境与委托状态的实质缺口，不能靠扩大skip例外解决。 |
| TS4b/TS5b | 缩小范围并补R04后再审 | 输入补漏可独立推进；有限文本检查与远端阻断是不同证据。 |
| TS5a | 补R05后可独立共用规则 | 旧CLI不必退出；实际触发/读取失败语义同批对齐，不必等整个skip体系重做。 |
| TS6 | 按批收尾，取消不相关的总锁步 | 历史/当前能力分列；遵守已选范围与既有必需门禁，不能以局部完成冒称全量通过。 |

## 5. 平台语义依据与推论边界

GitHub明确区分workflow因路径/分支过滤未运行与job条件跳过：前者的required checks可能保持Pending，后者可能报告Success；依赖失败后被跳过的job需要特别处理，不能只依赖needs的存在。required结果还与当前SHA及触发事件有关。[GitHub：排查必需状态检查](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks)。

paths与branches需共同满足，tag推送不评估路径过滤；PR和push的比较基准也不同。因此本地列出某条路径只能证明配置中有该字符串/匹配关系，不能证明GitHub调度和合并阻断端到端正确。[GitHub：workflow触发与路径语法](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#onpushpull_requestpull_request_targetpathspaths-ignore)。本报告不推断本仓远端当前已经存在Pending或保护漏洞，只评估设计还缺少什么证明。

unittest发现和显式模块导入会影响模块身份；本报告的前缀差异来自当前代码的实际元数据收集。参数化可以保留可区分的子例，但方法数减少不意味着输入行减少；运行成本需实际测量。[Python：test discovery](https://docs.python.org/3.11/library/unittest.html#test-discovery) · [Python：subTest](https://docs.python.org/3.11/library/unittest.html#distinguishing-test-iterations-using-subtests)。

## 6. 证据、范围与最新验收

全58项旧ID在当前AST中存在；不代表58项已执行，也不代表映射覆盖全部拟修改项。静态发现45个受skip装饰器控制的方法，**不是本轮有45项实际skip**。本轮只运行一次定向unittest元数据收集，0个测试方法执行；导入前设置SKIP\_INTEGRATION，未初始化测试夹具或连接本地服务。7个ID的原始集合不相等，按规范前缀转换后相等；这只是证明缺少规范化的具体问题，不等于已修复runner。

证据：[观测摘要](evidence/test-and-gate-rationalization-review-2026-11-16/review-observations.json)、[被评审源码与设计SHA](evidence/test-and-gate-rationalization-review-2026-11-16/review-inputs.json)、[原始元数据及采集脚本归档](evidence/test-and-gate-rationalization-review-2026-11-16/raw-review.tar.gz)、[逐成员SHA](evidence/test-and-gate-rationalization-review-2026-11-16/raw-review-manifest.json)。全部新原始产物先生成于仓库外，再归档回读；不修改原设计、原审计、产品、测试、门禁或依赖。

当前开发SQLite只读表清单将随文档检查记录，不据此宣称全库字节未变。没有运行产品单测/HTTP/browser/visual/真实后端或远端Actions，也没有启动/重启产品服务。自动浏览器本地file协议受既有安全策略限制，不绕过、不宣称画面验收。

最终命令与结果见[review-checks.json](evidence/test-and-gate-rationalization-review-2026-11-16/review-checks.json)：文档索引、链接、HTML↔MD、术语、pending卫生与索引检查器自测；并核对原设计/被评审源码SHA及归档成员。此PASS仅针对评审交付文档，不是设计技术通过或产品全量验收。

## 7. 最终评审意见

**推荐“修订后再审”，不推荐直接按rev.1整体开工。**保留TS1、TS2和条件退役的核心方向；先补完整skip环境矩阵、规范ID与委托状态表、UI守卫映射、工作流/必需状态证明以及全模板扫描触发边界。将广泛验收治理从小范围精简的共同前置中拆开，避免精简工程本身继续膨胀。

本轮只是问题定位与设计评估，没有执行修复，不虚构“已落实”的复盘防护或预防措施。后续若修订设计，保持待确认状态；若获确认再实施，按所属批次完成验证、七要素复盘与可验证本地交付。

[Markdown版](test-and-gate-rationalization-review-2026-11-16.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
