# 测试与门禁精简设计 rev.4 深入评审（2026-11-17）

> HTML 版：[test-and-gate-rationalization-rev4-review-2026-11-17.html](test-and-gate-rationalization-rev4-review-2026-11-17.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 测试与门禁精简设计 rev.4 深入评审

rev.1 · 2026-11-17（Asia/Shanghai）· 对象：[正式设计rev.4](../design/test-and-gate-rationalization-design-2026-11-16.html)；实际被审阅字节以输入SHA锁定。

**结论：E03、E08类清理子例的计数、诊断、完成场景及退出码准确，已补齐rev.3评审F01；E10—E12通过实际严格分支验收的方案边界清楚、可执行。其他范围未扩大。本轮未发现新增的设计阻断项，不建议再为这两项反复升版或恢复广域治理。**

该结论是设计评审意见，不是用户实施确认；本轮不修改正式设计、不实现--tests、不改产品、仓库测试、CI、依赖或远端设置。

## 版本记录

rev.1：复核两个真实类清理场景、六个suite事件边界故障子例；独立比对rev.3归档与rev.4，区分标准库可行性观测和未来严格CLI验收。仅本地Python 3.11运行，不宣称四版本或新严格模式已实跑。

## 1. E03、E08类清理子例

| 核对项 | E03-cleanup | E08-cleanup | 判断 |
| --- | --- | --- | --- |
| 计数 | 预期2、startTest 2、addSuccess 2、唯一成功数2；实际addSkip 1 | 预期2、startTest 2、addSuccess 2、唯一成功数2；实际errors 1 | 正确。类清理事件发生在两个方法普通成功之后，不撤销已经发生的普通成功，也不增加方法启动次数。 |
| 方法集合 | 预期/实际/成功集合相等；未启动集合为空 | 预期/实际/成功集合相等；未启动集合为空 | 正确。必须保留两个普通成功ID，不能为了表示整体失败而清空methods\_passed。 |
| 诊断 | tearDownClass(...)占位事件ID、原因、class\_id、phase=tearDownClass及受影响已选方法 | tearDownClass(...)占位事件ID、异常诊断、class\_id、phase=tearDownClass及受影响已选方法 | 正确。真实事件是\_ErrorHolder，不是第三个方法；类关联表示该类验收受影响，不能标记两个方法未运行或方法体失败。 |
| 其他事件 | skipped=1，failure/error/预期失败/意外成功为空 | skipped=0，error1，其他非成功集合为空 | 正确。skip和error不能相互改名；归因依据是实际事件，不能将SkipTest当普通初始化错误。 |
| 完成场景 | expected\_scenes=[unittest\_selection]；completed\_scenes=[] | expected\_scenes=[unittest\_selection]；completed\_scenes=[] | 正确。方法数已满不代表所选范围成功；完成场景必须等suite及类清理结束后最终判定。 |
| 状态/退出 | FAIL，进程退出1 | ERROR，进程退出2 | 正确。沿用原优先级：无error的必需skip→FAIL；任意errors→ERROR。JSON与进程退出一致。 |

真实suite观测显示两例的事件顺序都是先两次普通成功、再出现类清理诊断。setUpClass原子例依然保留，新增清理子例恰好覆盖“成功计数已满但不能提前PASS”的漏洞；原评审F01在设计与验收要求层面已经闭合。

本轮读取本地TestSuite类清理处理、类/模块异常分派、TestResult.startTest与suite调用实现，并核对[Python官方类与模块fixture契约](https://docs.python.org/3.11/library/unittest.html#class-and-module-fixtures)。标准unittest可在存在skip时仍报告成功；本设计的FAIL/1是严格模式的显式策略，不应从标准wasSuccessful直接推出新模式状态。

## 2. E10—E12实际严格分支验收

**方案准确、可执行。**rev.4不再只要求“构造一份结果后检查自己写的分类器”：它要求真实脚本入口、真实--tests解析与选择收集，保留生产RecordingResult和最终判定/写出/退出路径，只替换suite执行时的事件产生层。预期集合在运行前冻结，因此故障注入不能通过缩小预期消除缺项。

| 子例 | 载荷与计数 | 必须核对的结果 |
| --- | --- | --- |
| E10 | 选择A/B，仅启动A并发送addFailure和stopTest：2/1/0 | failure1、未启动B，FAIL/1；普通失败优先于无解释缺项，但缺项诊断仍保留。 |
| E11缺启动 | 选择A/B，仅完整普通成功A：2/1/1 | 未启动B；无非成功事件但集合缺项，ERROR/2。 |
| E11缺成功 | 仅选择A，启动/结束A但无结果事件：1/1/0 | 未启动列表为空，未普通成功A；无事件的记录不完整，ERROR/2。 |
| E12重复启动 | 仅选择A，startTest两次、addSuccess一次：1/2/1 | 重复启动记录明确，ERROR/2；不能先转set再丢失重复事实。 |
| E12重复成功 | 仅选择A，startTest一次、addSuccess两次：1/1/2，唯一成功数1 | 重复成功通知明确，ERROR/2；集合等于预期仍不能通过。 |
| E12错误身份 | 只选择B，注入同仓可解析但未选中的A：1/1/1 | 预期B、实际/成功A；属于执行记录错误，ERROR/2，不能把A补进预期选择器。 |

本轮六个隔离子进程实验只在标准库TestSuite.run边界作局部patch，使用真实TextTestRunner创建的同一个结果对象发送事件：均得到设计所列计数，原预期suite计数不变、未执行真实方法体、patch离开作用域后恢复。这说明该注入点在当前3.11标准库中可行；它不是对尚未实现的生产严格分支的运行证明。

从生产入口贯通到进程退出也没有结构障碍：当前run\_unittest\_gate.py由main返回状态码，主入口以SystemExit传出；拟新增严格分支沿用该路径即可。测试局部bootstrap应在运行脚本前安装作用域patch，由主入口正常退出，外层自测读取真实进程returncode与result.json，不捕获并改写退出状态。真实选择器加载、身份归一、输出准入、RecordingResult、严格判定和JSON写出都不能被替换。局部patch的作用域和恢复方式符合[Python官方patch.object契约](https://docs.python.org/3.11/library/unittest.mock.html#patch-object)。

### 实施时的核对点（不新增治理要求）

- 只注入该次suite的执行载荷，不影响选择器收集/预期展开；如果使用TestSuite.run类级patch，限制在该子进程内并确认只命中目标执行边界，避免重复重放嵌套suite。对应选择器仍须是仓库内可解析的真实方法。
- 故障子例只证明严格结果处理路径；E01不注入事件的真实suite正控，以及E03/E08真实类清理贯通测试必须保留，避免整套验收只验证替身。
- E10的addFailure须携带真实捕获的断言异常诊断；E12的重复通知与错ID均保留原始记录，不mock最终status。JSON集合、次数、原因及父对象关联和进程退出分别断言。
- 六个故障子例的expected\_scenes均声明unittest\_selection，completed\_scenes均为空。每例新/空输出目录、只清理本次临时资源；不为bootstrap增加生产注入开关、永久入口、依赖或工作流。

这些都是rev.4既有文字的落实，不是要求新平台或扩大测试范围。严格分支尚不存在，因此本轮不执行--tests，也不把标准库观测子进程退出0称为计划中的FAIL/1或ERROR/2验收通过。

## 3. 范围比对与原问题闭合

| 项目 | 比对结果 |
| --- | --- |
| rev.3原件 | 归档HTML/MD成员SHA逐项回读一致；正式rev.4输入另记SHA，评审不回写。 |
| 表格与原12组 | 原11张表中仅事件验收表增加两行；其余10张表不变，原12组所有验收行不变，批次表也不变。 |
| 正文 | 第1/2/3/5/6/7/9/10节及附录A/B共10个章节一致；第4节只增两个子例和E10—E12验收路径；第8节仅版本授权标识；顶部与第11节仅版本记录、Review和证据定位。 |
| 规模与独立批次 | 59项映射、45项条件方法、18/20严格选择、四版本默认discovery、14workflow名称、消费者准入及TS5b证据门槛均保持。 |
| 撤回治理 | 未恢复全仓skip平台、通用子入口封装、全面指纹、YAML解析或跨workflow聚合。局部bootstrap/临时脚本不构成新永久测试入口。 |
| rev.3评审F01 | 在设计/计划验收层面闭合；不代表实际严格实现已经验证。未发现需要继续修订rev.5的新增设计阻断问题。 |

## 4. 证据与实际验收边界

本轮执行8个隔离标准库观测：2个真实类清理suite、6个suite事件载荷注入。仅验证事件时序、计数、诊断和patch机制；完成场景/最终状态/退出码属于文档策略审查，尚未由生产严格CLI执行。运行时仅Python 3.11，不外推为四版本实跑。

[8个场景与范围比对](evidence/test-and-gate-rationalization-rev4-review-2026-11-17/review-observations.json)、[被审设计与实现SHA](evidence/test-and-gate-rationalization-rev4-review-2026-11-17/review-inputs.json)、[观测脚本/原始结果归档](evidence/test-and-gate-rationalization-rev4-review-2026-11-17/raw-observations.tar.gz)、[归档成员SHA](evidence/test-and-gate-rationalization-rev4-review-2026-11-17/archive-manifest.json)。报告HTML/MD、索引、链接、术语、pending、索引检查器自测和源码未变化核验结果见[review-checks.json](evidence/test-and-gate-rationalization-rev4-review-2026-11-17/review-checks.json)；文档检查不替代未来TS4功能验收。

## 5. 最终意见

**建议将rev.4作为技术评审通过的待确认设计交用户Review。**本轮关注项已准确补齐，验收路径能落实到实际严格分支，范围保持收敛；没有依据再增加一轮泛化治理。用户明确确认后，才按原分批与准入条件实施；本轮未开始实施，也未修改正式设计。

[Markdown版](test-and-gate-rationalization-rev4-review-2026-11-17.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
