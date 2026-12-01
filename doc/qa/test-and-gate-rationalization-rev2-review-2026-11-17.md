# 测试与门禁精简设计 rev.2 深入评审（2026-11-17）

> HTML 版：[test-and-gate-rationalization-rev2-review-2026-11-17.html](test-and-gate-rationalization-rev2-review-2026-11-17.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 测试与门禁精简设计 rev.2 深入评审

rev.1 · 2026-11-17（Asia/Shanghai）· 对象：[正式设计rev.2](../design/test-and-gate-rationalization-design-2026-11-16.html)。**结论：六项旧问题已实质回应，治理范围明显且合理收敛；可作为分批确认的基础。TS4还需补一个结果事件边界，TS5b继续保持证据不足不删步骤的条件限制。不建议再把全案推翻或恢复广域治理。**

本轮只是评审，不是用户实施确认；不修改rev.2原件、不实现--tests、不改产品/测试/CI/依赖或远端设置。文档检查PASS不等于拟实施功能已验证。

## 版本记录

rev.1：重新核对59项映射、45个条件方法、18/20严格选择范围、四个工作流修改表、独立批次准入与退出；用5组标准库内存示例核对结果计数。原rev.1评审保留，下面逐项区分“设计已回应”“实际尚未实施”和“仍需补充”。

## 1. 六项问题是否真正补齐

| 原问题 | rev.2核对与证据 | 结论 | 仍须遵守的边界 |
| --- | --- | --- | --- |
| R01 skip漏项 | 当前AST受条件装饰器控制集合与矩阵逐ID相等：HTTP11、文档16、Pillow3、Node1、Vue1、jq13，合计45。5个行为选择器展开18个唯一方法，文档模块20项。 | 设计层已补齐。 | 是条件集合，不是45项实际skip；18/20尚未执行新模式，环境准备不能替代实际非skip结果。 |
| R02 ID/委托状态不清 | 已定义规范ID基于同仓物理文件、raw保留、重叠/歧义拒绝；原suite与所选范围分离；跨job自动借绿被撤回，app-only文档不请求已明确。 | 主体已补齐；TS4的非普通unittest事件还需小补充，见F01。 | 旧unit顶层skip语义刻意未改，是已声明保留的局限；不得再宣传全仓skip已加固。 |
| R03 UI守卫映射遗漏 | 59项旧ID当前均存在，补入test\_mode\_cookie\_exception\_is\_bound\_to\_module\_class\_and\_existing\_method→无模块豁免的新目标；文件表也列明TS3b替换。旧mode方法中的隐含theme默认投影有独立保留目标。 | 已补齐，前后矛盾已消除。 | 59行存在只证明定位；实施仍要按实际删除/替换ID差集核对输入、期望与投影。 |
| R04 路径检查与GitHub语义混淆 | 撤回有限YAML解析器和14workflow仿真；只对四个实际修改workflow核对事件/路径/条件/required证据；tag/manual被明确列为非PR范围。 | 设计层已补齐，处理方式合理。 | 真实远端证据未获取，不能写成CI已签收；TS5b没有证据时保留重复步骤是正确出口，不是设计失败。 |
| R05 全模板范围与触发/错误行为不一致 | 明确app/templates/\*\*与旧CLI/检查器/自测/YAML依赖；根缺失、不可读非零，合法空根与违规report/check分开；CWD锚定和错误边界加固不再冒称完全兼容。 | 已补齐。 | 新fail-closed限旧按钮pass；不能外推现有其他UI pass读取失败问题也已修。临时树/模拟IO验收，不损伤真实模板。 |
| R06 治理过大/总锁步 | 撤回全仓skip协议、通用子入口封装、全面指纹、跨workflow聚合及YAML解析；保留一处可选严格执行分支。TS1/2/3/5a不再依赖TS4/5b，收益与新增严格调用成本分账。 | 已合理收敛；不必继续机械缩小到失去保护。 | TS4仍是小型执行器功能，不是零成本；只做所列语义和必要校准，不临场恢复已撤回事项。 |

## 2. 唯一需要在TS4开工前补清的结果契约

### F01 · P2 · 选择方法与结果诊断事件需分开计数，补齐非普通成功的优先级

rev.2已经比前版具体：必需skip失败、TestResult.errors优先ERROR、实际方法集合必须等于预期、methods\_passed必须等于预期。但它仍把“raw与canonical逐项对应”主要表述为方法ID，没有明确类级跳过和子用例事件如何归因；expectedFailures/unexpectedSuccesses也未列入判定表。

这不是当前18/20项已发现的运行错误：本轮没有执行新模式，仓库当前也未找到expectedFailure声明。它是新增通用模块/类/方法选择入口的一处有限边界缺口；不用恢复全仓skip策略就能补上，不应据此阻断其他批次。

本轮只用标准库内存示例观察到：

| 示例 | 预期方法 | testsRun | addSuccess数 | skip事件ID | expectedFailure/unexpectedSuccess | wasSuccessful |
| --- | --- | --- | --- | --- | --- | --- |
| Normal | 1 | 1 | 1 | — | 0/0 | True |
| ClassSkip | 2 | 0 | 0 | `setUpClass (__main__.ClassSkip)` | 0/0 | True |
| SubtestSkip | 1 | 1 | 0 | `__main__.SubtestSkip.test_matrix (row='not-run')` | 0/0 | True |
| ExpectedFailure | 1 | 1 | 0 | — | 1/0 | True |
| UnexpectedSuccess | 1 | 1 | 0 | — | 0/1 | False |

类级setUpClass跳过时：两个预期方法都没有startTest，skip只有一个setUpClass(...)诊断事件；不能将它当成包外选择器，或只因实际方法少了就覆盖成无原因的ERROR。子用例skip带参数的事件ID也不是一个新的选中方法。expectedFailure时，普通failure/error/skip均可为零且wasSuccessful=True，但没有普通成功事件；用testsRun减这三类就会误算成功。rev.2的“成功数”应明确指普通成功回报，不是剩余计数公式。[Python官方TestResult语义](https://docs.python.org/3.11/library/unittest.html#unittest.TestResult)。

**推荐只补一张小优先级表：**①收集/选择器/导入或执行error→ERROR/2；②没有error时，任何方法/类/子用例skip、普通断言失败、expectedFailure或unexpectedSuccess均视为严格必需成功未满足→FAIL/1；③没有上述事件但实际/成功集合不完整→ERROR/2；④唯一完整普通成功集合且所有非成功事件为空→PASS/0。原错误/失败/skip列表全部保留，不由后续集合缺项掩盖首因。

把选中方法raw/canonical ID与诊断事件分开：事件可记录父方法或类/阶段，不参与选中方法去重；methods\_passed来自普通成功回报。类级skip、子用例skip、预期失败和意外成功可在拟test\_unittest\_selection的一张合成表中一起校准，无需新模块/依赖/平台。也可显式不支持expectedFailure选择，但仍须非零并给出明确原因。

**最小验收：**正常通过、类级skip、子用例skip、预期失败、意外成功、初始化error+缺项六行有唯一状态/退出码，诊断保留父对象；默认discovery行为和schema不变。只需要补TS4契约，不改变59项业务处置或其他批次顺序。

## 3. 治理范围是否合理收敛

**合理。**rev.1把多种验收治理能力当共同前置，rev.2明确了撤回项且没有借“结果更准确”重写整个系统。所选范围验收报告仍是证据文件，不是新永久CLI；这避免制造一套与现有runner并行的聚合平台。

保留严格选择入口有独立价值：unittest默认允许skip且总运行数包含跳过，不能满足“这18/20项必须实际成功”的要求。复用已有执行器且不改变默认分支，比重做全仓策略稳妥。支持模块/类/方法是小范围通用能力，但实现时应只按本稿收集、唯一性、结果和输出边界完成，不附加插件发现、重试、动态分片、跨workflow下载等功能。

收益描述也更准确：fallback少4次解释器启动、条件满足后少4次术语扫描/1次UI自测，是确定的结构变化；时间表仍跑14行主要改善维护。新增18项严格调用可能重复core已跑的部分，rev.2已明确它是可靠性成本，并未伪称净提速。TS0应记录这部分实际成本；没有证据不能承诺全仓方法或CI时长一定下降。

尚未处理的全仓skip假绿、部分输入指纹遗漏、其他UI读失败及真实部署/基线限制，应保留为后续项。**“本期撤回”是合理的范围决策，不等于问题已修复。**本次不建议再把这些事项塞回精简主路径。

## 4. 每批实施与验收是否准确可执行

| 批次 | 评审结论 | 必须保留的准确出口 |
| --- | --- | --- |
| TS0 | 可执行 | 冻结相关源码、原输入与断言；计数是AST口径，不冒称runtime覆盖；已有失败不授权任意修复。 |
| TS1 | 可执行，正反契约准确 | Operator新建页200；trace旧入口合法302至本记录再验证详情，不能改成全200。登录、错误正文、错记录/站外负控以及真实角色/scope拒绝都必要。 |
| TS2a | 可执行 | 精确状态/文本/tone表蕴含旧弱断言；HTTP/异常/模型列/SQL过滤保留。预期必须独立冻结，不能由生产函数即时生成。 |
| TS2b | 可执行，低优先级 | 14输入行及类型保全；没有明显耗时收益承诺。不要求对该小批跑无关真实后端。 |
| TS2c | 可执行，收益可度量 | 将旧参数/操作语句全部搬入，不只保留泛化probe；两变异独立解释器，正常7→3实测；其他Metrics保护不动。 |
| TS3a | 条件可执行 | 消费者/支持边界证据先行；helper、注册、夹具和9旧方法同批；有消费者则仅停本子批。产品变更执行import/ruff/路由和目标角色预览。 |
| TS3b | 条件可执行，原映射缺口已闭合 | theme/sidebar投影、上下文键与守卫取消豁免都在范围内；只退役mode，不重命名跨层对象；真实主题/侧栏刷新保持。 |
| TS4 | 补F01后可执行；无需全案返工 | 18/20精确展开、零skip/零非成功、错误优先级、输出准入、默认分支兼容；doc专用环境不得因复用执行器而引入未声明的应用依赖。 |
| TS5a | 可执行，错误语义有意加固 | 旧规则全模板、其他UI仍Redesign；临时树验证范围与CWD、根缺失/读取错误、report/check。强化边界按新契约验，不能假称所有旧异常语义均等价。 |
| TS5b | 只有条件性可执行；当前不能保证签收 | 只读设置+对应事件/最新提交真实执行/阻断证据齐备才删步骤；没有证据就保留，非本地检查绿即完成。 |
| TS6 | 可执行，汇总应按批而不是全项目 | 完成、未选、未跑/失败分别列出；只对本批受影响边界验收，不把局部PASS升级为全量交付。 |

### TS5b的授权/环境限制应对用户明确

设计没有授权commit、push、真实远端workflow运行或修改保护设置。未提交工作区的修改不可能仅凭现有HEAD的Actions结果证明已执行；这意味着在当前授权下，TS5b可能只能完成本地核对并保持未签收。rev.2已允许该出口，因此这不是新增技术阻断，更不是要求现在索取权限。

后续若用户另行授权提交/远端验证，再核对该候选提交对应事件、required来源及失败传播。GitHub对路径/分支过滤未运行、条件skip和依赖失败有不同语义，保留check名字仍不能替代动作证据；该限制在rev.2已正确写出。[GitHub官方必需状态检查说明](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks)。

### 非阻断的实施注意点

- 18/20是本轮快照。类/模块选择器能自动扩展新方法，但仍要用本次保全台账证明旧必要方法未消失；动态展开集合完整只证明所选集合执行完，不代替版本间覆盖保全。
- 读取失败测试可用受控IO异常或临时树，不用破坏真实模板权限；设置依赖缺失的校准也不需要卸载用户Pillow/Node。
- 新严格模式须保持标准库驱动路径；doc job只装专用依赖，不能为ID归一而导入需要Flask/SQLAlchemy的应用工厂。现有执行器本身是标准库，这一点可按计划保持，无需扩依赖。
- TS5a或TS4新增自测属于允许扩充，不需要假造旧ID；实际删改旧契约必须对照59项台账。不要为压低最终数字丢掉负控。

## 5. 证据、局限与实际核验

本轮重新从源码AST计算：59项旧ID均存在；UI守卫替换确已入表；45项条件矩阵与当前装饰器集合相等；严格选择器无重叠并精确展开18项；文档模块20项。原59项设计结构核验结论得到独立重算，但不声称逐行实现或全部测试已通过。

另执行5组标准库内存示例：普通成功、类级skip、子用例skip、expectedFailure、unexpectedSuccess；它们只说明unittest事件语义，**不是拟实现--tests的测试结果，也没有运行仓库产品测试**。当前仓库未发现expectedFailure声明，F01应按新增接口边界看待，不能描述成现有18项已发生假绿。

证据：[独立观测与标准库示例](evidence/test-and-gate-rationalization-rev2-review-2026-11-17/review-observations.json)、[rev.2与实现字节指纹](evidence/test-and-gate-rationalization-rev2-review-2026-11-17/review-inputs.json)、[采集脚本/原始观测](evidence/test-and-gate-rationalization-rev2-review-2026-11-17/raw-observations.tar.gz)、[成员SHA](evidence/test-and-gate-rationalization-rev2-review-2026-11-17/archive-manifest.json)。新增原始产物先写仓库外，归档逐成员回读。没有写业务/测试/CI实现，没有修改rev.2或原评审原件。

**并行修改边界：**收尾发现生命周期/验收相关脚本相对本轮输入快照发生变化，精确路径以review-checks.json为准；rev.2原HTML/MD未变，本次关键测试、59项映射与所选方法未变。这些生命周期/验收脚本处于rev.2保留/不扩展范围，未作为F01标准库结论的依据；本报告不评审它们的新字节，不把全目录指纹检查写成无漂移。文档检查状态与输入漂移分别记录。

最终文档同步/索引/链接/术语/pending及索引检查器自测、开发SQLite只读表清单、原设计保持不变、实现漂移清单和归档核验结果见[review-checks.json](evidence/test-and-gate-rationalization-rev2-review-2026-11-17/review-checks.json)。数据库表清单不证明全库逐字节未变。自动浏览器file协议受既有安全策略限制，未绕过，也不宣称画面验收。

## 6. 最终评审意见

**建议保留rev.2主体，补TS4的一小段结果事件优先级后，交用户分批确认。**六项原问题不是原样遗留：R01/R03/R04/R05/R06在设计层已闭合；R02的ID/范围主体已闭合，剩F01只影响TS4新严格执行入口。没有发现需要推翻TS1/TS2/条件TS3/TS5a的依据，也不建议再开启一轮广域治理。

即使后续用户确认，也应区分：小范围精简可独立实施；TS3仍需消费者准入；TS4补充后才能做；TS5b只有拿到实际CI证据才能删步骤。**本轮没有实施授权、没有修改设计，更没有将未执行能力标为已交付。**

[Markdown版](test-and-gate-rationalization-rev2-review-2026-11-17.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
