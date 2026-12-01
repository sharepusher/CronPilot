# 测试与门禁精简设计 rev.3 深入评审（2026-11-17）

> HTML 版：[test-and-gate-rationalization-rev3-review-2026-11-17.html](test-and-gate-rationalization-rev3-review-2026-11-17.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 测试与门禁精简设计 rev.3 深入评审

rev.1 · 2026-11-17（Asia/Shanghai）· 对象：[正式设计rev.3](../design/test-and-gate-rationalization-design-2026-11-16.html)，以本报告输入SHA锁定，不能以未来同URL内容替代。

**结论：四类事件归因、普通成功计数和退出优先级正确；12组场景的数值和预期判定准确，能够实施。验收完整性还有一个P2小缺口：尚未覆盖“所有方法已成功，类清理再发生skip/error”。建议在既有E03/E08各补一个子例，TS4签收前落实；不推翻主体、不恢复广域治理。其他范围未扩大。**

本轮仅做评审和标准库内存观测，不修改正式设计、不实现--tests、不改产品/仓库测试/CI或依赖，不代表用户实施确认。

## 版本记录

rev.1：独立核对全部12组、额外4个边界场景；区分真实unittest suite结果和合成结果记录故障。对照rev.2归档逐表、逐批次和未涉及章节核查范围。本轮实际观测运行时为Python 3.11；没有声称新严格执行器或3.8—3.10已运行通过。

## 1. 四类事件归因与计数

| 对象 | 独立核对结果 | 评审判断 |
| --- | --- | --- |
| 类级跳过 | setUpClass抛SkipTest：2个预期方法，startTest 0，addSuccess 0，addSkip 1；类装饰器skip：2个startTest、0成功、2个方法skip。前者对象是\_ErrorHolder，后者是普通方法对象。 | 正确。类/阶段诊断与方法身份分离，不能伪造启动，也不能把一个类事件计成两个skip。E03/E04有必要分别保留。 |
| 子用例跳过 | 一个父方法，一行成功、一行skip：startTest 1、普通成功0、子事件skip 1，原ID带参数；两个子行均skip时仍仅一个启动方法、0成功，但skip为2。 | 正确。事件归到父方法、保留参数ID；raw/canonical方法列表不含子行。methods\_skipped在新模式被明确为事件诊断列表，命名虽历史化但含义已经写清。 |
| 预期失败 | expectedFailure方法断言失败：普通成功0、expectedFailures 1，failures/errors/skip均0，wasSuccessful为真。方法内抛RuntimeError且属于预期失败时也进入expectedFailures，不进入errors。 | 正确。严格要求普通成功，因此FAIL/1是有意收紧，不应因异常类型本身擅自改成ERROR。判断依据是实际事件集合。 |
| 意外成功 | expectedFailure方法通过：unexpectedSuccesses 1、普通成功0，wasSuccessful为假。 | 正确。不是addSuccess，不能纳入methods\_passed。保留事件本身，给出FAIL/1。 |
| 普通成功 | 普通方法通过或多个subTest全部通过：父方法仅一个addSuccess；testsRun只表示startTest次数。 | 正确。结果通知次数、唯一成功数、成功ID集合三者一起检查，不能用testsRun减各失败数，也不能对集合去重后忽略重复通知。 |

新增phase、parent\_method\_id/class\_id只服务本次严格模式的诊断。类fixture诊断对象不具有普通选中方法的身份；不能直接把其id送进仓库模块归一逻辑。方法/子用例事件应按对象上下文归因，避免仅靠拆分含参数的字符串猜父方法。模块fixture在文中作为同类占位事件说明出现，不构成新平台或新模块fixture管理器的授权。

本轮读取了本地TestCase.run/subTest、TestSuite类fixture处理和TestResult的事件方法；并核对[Python 3.11官方TestResult文档](https://docs.python.org/3.11/library/unittest.html#unittest.TestResult)及[Python 3.8官方契约](https://docs.python.org/3.8/library/unittest.html#unittest.TestResult)。官方成功状态允许预期失败；新严格模式拒绝该事件属于本设计的验收策略，不是对unittest标准行为的误述。只验证了本地3.11事件，不冒称四版本实跑。

## 2. 退出优先级

| 优先级 | rev.3规则 | 判断与边界 |
| --- | --- | --- |
| 1 | 选择/导入/收集/初始化或执行记录错误，以及任意TestResult.errors → ERROR/2 | 正确。重复启动/重复成功、非预期身份均走此层；与FAIL事件并存仍ERROR。保留全部诊断，不提前删掉其他事件。 |
| 2 | 无第1层错误时，任意skip、普通failure、expectedFailure、unexpectedSuccess → FAIL/1 | 正确。类初始化skip造成方法缺项时，skip应先于无原因缺项分类。E10中无解释未启动与普通失败并存按FAIL，是明确的优先级选择；仍须报告缺项，不能把FAIL解释成完整执行。 |
| 3 | 无以上事件，但实际/普通成功集合、次数或完成性不满足 → ERROR/2 | 正确。漏运行或漏成功记录不得通过；这一层不覆盖已明确归因的skip。 |
| 4 | 预期/实际/普通成功集合一致、每项恰一次，所有非成功事件为空 → PASS/0 | 正确。必须在suite和类清理阶段全部完成后判定；完成场景仅PASS时写unittest\_selection。 |

不是把所有异常统一归为ERROR：被expectedFailure吸收的异常属于expectedFailures事件。也不是只比较“成功数=预期数”：类清理可在所有方法addSuccess之后另报skip/error，仍必须分别FAIL/ERROR。全量诊断保留与最终status独立，两者不能相互替代。

## 3. 12组验收逐项评审

| 组 | 预期数 / 启动次数 / 普通成功次数 | 应有判定 | 准确性与可执行条件 |
| --- | --- | --- | --- |
| E01 | 1 / 1 / 1 | PASS/0 | 普通方法和多行全成功subTest分别观察均吻合；“无”指无非成功事件，不是不产生成功子行通知。 |
| E02 | 1 / 1 / 0；skip1 | FAIL/1 | 普通方法SkipTest可真实触发；缺工具应受控模拟，不卸载用户依赖。 |
| E03 | 2 / 0 / 0；类skip1 | FAIL/1 | 真实suite吻合；要断言类/阶段、两个未启动ID和仅一条事件。建议补清理skip子例，见F01。 |
| E04 | 2 / 2 / 0；方法skip2 | FAIL/1 | 真实suite吻合；与E03不同，类装饰器仍产生逐方法startTest。 |
| E05 | 1 / 1 / 0；子skip1 | FAIL/1 | 真实suite吻合；参数事件ID不进入实际方法集合。多次子skip的事件数也应按实计数。 |
| E06 | 1 / 1 / 0；expectedFailures1 | FAIL/1 | 真实suite吻合；应显式断言errors/failures为空且wasSuccessful为真，防止只测退出非零。 |
| E07 | 1 / 1 / 0；unexpectedSuccesses1 | FAIL/1 | 真实suite吻合；不允许归到普通成功集合。 |
| E08 | 2 / 0 / 0；errors1 | ERROR/2 | 真实suite吻合；建议补所有方法成功后的类清理error子例，见F01。 |
| E09 | 5 / 5 / 0；五种非成功事件各1 | ERROR/2 | 真实suite可稳定复现，必须failfast=False；五方法都继续跑完，逐类列表全部保留。 |
| E10 | 2 / 1 / 0；failures1 | FAIL/1 | 必须受控漏执行或注入结果记录，默认suite遇到普通失败会继续运行，不能误写成标准suite自然短路。优先级与设计一致。 |
| E11 | 2 / 1 / 1，另例1 / 1 / 0 | ERROR/2 | 两项都可用受控故障记录构造：缺启动、启动但缺成功。不是给普通真实suite找一个会静默漏掉的方法。 |
| E12 | 重复启动1 / 2 / 1；重复成功1 / 1 / 2；错ID1 / 1 / 1 | ERROR/2 | 三项均可控重放；错ID需明确expected为B、actual/success为A；重复成功另断言唯一成功数1，不能仅验集合相等。 |

12组是12个验收分组，不是只需12个测试方法：E01、E11、E12本就有多个子例，必须逐个独立断言。真实suite用例覆盖标准库事件，E10—E12的故障记录验证执行器判定/输出边界；不能用只重写设计规则的平行分类器自证。实施时应通过同一个生产严格分支或其实际结果归并函数处理合成记录，并至少保留真实suite到命令退出/result.json的贯通验证；用既定test\_unittest\_selection模块即可，无须新框架。

## 4. F01 · P2 · 验收缺少所有方法成功后的类清理事件

**性质：**测试完整性缺口，不是rev.3退出语义错误，也不是已实现代码的Bug。本轮额外真实suite观测：两个方法均普通成功后，tearDownClass抛SkipTest，会得到预期2、启动2、普通成功2、skip1；抛RuntimeError则同样2/2/2但errors1。两者都是标准unittest行为。

**风险：**现有E03/E08类fixture事件都发生在启动前，E09也没有成功方法；因此“成功数已满即提前PASS”的实现错误，可以在当前12组内不被上述场景直接发现。rev.3正文要求清空所有非成功事件，理论上已经正确，但对应验收还未锁住这个执行时序。

**最小建议：**在E03添加tearDownClass SkipTest子例：2/2/2、skipped=1、unexecuted为空、类phase=tearDownClass、FAIL/1；在E08添加tearDownClass RuntimeError子例：2/2/2、errors=1、unexecuted为空、ERROR/2。两例均保留两个普通成功ID，completed\_scenes为空，进程退出与JSON一致；判定应在suite完全结束后进行。

这两个子例属于现有类fixture/结果优先级契约的校准，不增加文件、依赖、工作流、选择范围或新能力。建议TS4验收清单补入后签收；不需要重启其他批次设计，也不把它升级为全案阻断。其他额外观测（两条子用例skip、预期异常）验证现有规则可涵盖，属于可选子例，不要求穷举所有组合。

## 5. 与rev.2比对：范围未扩大

| 对比对象 | 独立核验结果 |
| --- | --- |
| 历史原件 | rev.2 HTML/MD归档成员SHA逐项回读匹配；rev.3输入HTML/MD另记SHA，评审不回写。 |
| 10张原表 | 7张逐字节序列化一致；仅交付契约中的TS4行、严格结果状态行、TS4批次验收行改变，新增一张12组事件验收表。 |
| 其他批次 | 全部非TS4批次行一致。独立批次准入、消费者条件退役和TS5b远端证据门槛保持。 |
| 其他章节 | 第1/2/3/6/7/9/10节及附录A/B共9个章节内容一致；第4/5节仅严格事件契约和对应状态变动，第8节仅TS4验收与版本授权标识，第11节仅Review/文档证据定位。 |
| 规模与边界 | 59项方法处置映射、45项条件集合、18/20项严格选择、四版本discovery与14workflow名称均保留；默认discovery/schema未被授权修改。 |
| 已撤回事项 | 没有重新引入全仓skip策略、通用子入口封装、全面指纹、YAML解析器或跨workflow聚合。新增字段及优先级只属于既定--tests严格分支。 |

## 6. 证据与评审边界

本轮共观察20个受控子场景：14个真实标准库suite场景（其中4个为额外边界），6个直接构造的结果记录故障。12组设计计数全部吻合；退出码是依据文档评审所得预期，不是已存在严格CLI的运行结果。没有编写严格执行器或永久自测，没有执行尚不存在的--tests命令。

[20个场景观测及范围差异](evidence/test-and-gate-rationalization-rev3-review-2026-11-17/review-observations.json)、[正式设计和实现输入SHA](evidence/test-and-gate-rationalization-rev3-review-2026-11-17/review-inputs.json)、[采集脚本/初始观测/所读标准库实现归档](evidence/test-and-gate-rationalization-rev3-review-2026-11-17/raw-observations.tar.gz)、[归档成员SHA](evidence/test-and-gate-rationalization-rev3-review-2026-11-17/archive-manifest.json)。初始观测归档保持原样，公开观测JSON后续只补范围核验字段。最新文档验收命令和结果见[review-checks.json](evidence/test-and-gate-rationalization-rev3-review-2026-11-17/review-checks.json)；这些检查只验证报告与索引，不替代TS4验收。

## 7. 最终评审意见

**rev.3主体合理准确，原TS4事件缺口已在设计语义上补齐，治理范围没有扩大；12组准确且可执行，但还不能称为边界完整。**建议只补F01的两个类清理子例，并在实施时区分真实suite与故障记录的验证层次。无须再增加治理平台，也没有推翻其他批次的依据。本轮保持正式设计及实现不动，交由用户Review。

[Markdown版](test-and-gate-rationalization-rev3-review-2026-11-17.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
