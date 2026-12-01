# RRA1/RRA2修复独立审查 rev.1（2026-11-25）

> HTML 版：[unittest-discovery-rra1-rra2-independent-review-2026-11-25.html](unittest-discovery-rra1-rra2-independent-review-2026-11-25.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# RRA1/RRA2修复独立审查

rev.1 · 2026-11-25 · **发现1项P2：RRS1。建议暂缓RRA1完整关闭；RRA2及现有独立校准核对通过。本轮只审查，未修改实现、未暂存、未commit/push。**

依据[批准修订设计rev.1及F0–F4记录](../design/unittest-discovery-rra1-rra2-revision-design-2026-11-25.html)；承接[前轮独立审查](unittest-discovery-rdr1-rdr2-independent-review-2026-11-25.html)。保留原迁移台账、批准稿、原1676项PASS和历史记录，不代签并行功能验收。

## 版本记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| rev.1 | 2026-11-25 | 独立真实子进程反例、三类独立失活、固定40角色及原始档案核对；记录源码分行语义残余缺口。 |

## 审查交付契约

| 对象/调用方 | 边界、唯一性责任与非法行为 | 关联、验收与交付 |
| --- | --- | --- |
| 测试源码、批准稿及历史证据 | 只读HEAD ab0ee9c112e69edcca479c0714027ca91a0faf5b；反例仅在拥有临时副本变异，真实工作区不改实现、不操作产品资源 | 本页HTML/生成MD/双索引与新证据目录；浏览器打开本页，不声明产品浏览器验收 |
| 包名与默认discovery真实子进程 | 原方法、原断言、真实采集与父判定保留；分别检查原因、位置、复制及实际消费字节，未知配方不能进入批准集合 | 原生日志关联向量、入口、父SHA、图与消费记录；健康及真实M3为正控 |
| 固定候选、原完整unit及补充审计 | 固定输入/角色计划与原档案为权威；复放只更换结果输出位置，不刷新原pin、不把档案核验称为新全量运行 | 40角色实际消费、1676方法/24原skip、193日志、历史保全和隔离逐项核对；不签混合工作区 |

## 1. 审查发现

### RRS1 · P2 · 源码分行规则与AST行号不一致，导致误拒及紧凑else拒绝不稳定

**定位：**`tests/discovery_binding_support.py:358、366–374`。`data.decode().splitlines()`将U+2028等额外Unicode字符当作换行；Python编译器在注释中不按这些字符增加AST物理行号。后续以AST行号索引该列表，读取了另一行的前缀/后缀，守卫因而没有在检查实际目标物理行。

**真实复现：**在拥有副本中保留真实M3、原共享assertIn及其AST形状，仅在其前添加包含实际U+2028的合法注释。包名与discovery两入口均产生预期的真实原断言失败，但父位置守卫错误拒绝为`ambiguous_assertion_site`。只添加注释便改变判定，不符合源位置绑定义务。

第二组在原调用外使用紧凑`else: 原共享assertIn`，并在前方保留空物理行：普通注释版本两入口均按保守策略拒绝；只向该注释添加实际U+2028，AST形状完全不变，索引却移至空行，两入口均被父判定接受。其余原因、标准断言链、原方法、父view及实际消费检查保持启用。这证明原设计的紧凑控制头歧义拒绝依赖注释内容，不能视为完整关闭。

```
# comment[实际U+2028]
        if False:
            pass

        else: 原共享assertIn调用
```

独立探针共10次真实子运行：健康正控2、真实M3正控2、注释误拒2、普通紧凑else拒绝2、含分隔符紧凑else被接受2。组件探针另核实U+000B/U+000C/U+001C/U+0085/U+2028/U+2029均可出现在合法注释中，AST形状不变却造成位置误判；LF/CRLF正控有效。原生逐项记录见[观察原件](evidence/unittest-discovery-rra1-rra2-independent-review-2026-11-25/line-separator-observations.log)、[完整子进程](evidence/unittest-discovery-rra1-rra2-independent-review-2026-11-25/line-separator-probes.log)和[组件行语义记录](evidence/unittest-discovery-rra1-rra2-independent-review-2026-11-25/line-separator-component.log)。

**边界：**这些新输入不在原40个批准配方内，外层配方审计会拒绝未知输入；本发现不声称绕过原冻结批准计划或污染原1676项档案，也不声称前轮动态assertIn反例仍可通过。缺口是独立位置守卫的源码行一致性和保守拒绝策略未完整成立，不能以外层白名单替代。

**建议：**先补正式修订设计，明确与Python编译器一致的LF/CRLF/CR物理行处理及UTF-8字节列截取，保留注释内其它分隔符，不放宽AST/原因拒绝。验收须成对覆盖注释不变性、紧凑else稳定拒绝、上述分隔符和LF/CRLF/CR及混合行尾，两入口真实消费绑定，并仅关闭位置守卫使相应否定用例真实失败。

## 2. 已核实项目

| 项目 | 结论与限制 |
| --- | --- |
| 原RRA1与RRA2向量 | 独立定向26项PASS，原目标12方法字节不变，原6元方法AST不变、总元方法14。原A1同一行动态调用、A2/A3紧凑控制头及C1/C2/C3假值cause/context/共享图向量有效；本次新分行反例是新增覆盖缺口。 |
| 完整cause/context采集 | 双边按is not None采集、对象身份去重、共享节点、suppress\_context信息和根消息一致；图协议校验、节点/消息限额及环/悬空边拒绝保留。固定审计7个纯采集正控、7个采集拒绝、9个协议拒绝核对通过。 |
| 三类守卫独立失活 | 本次额外只关闭位置守卫、父链守卫和实际采集器，分别调用现有真实负控/纯采集边界：3项均产生预期断言失败，各替身实际调用1次，errors为0。采集器校准直接断言真实图，不以父链拒绝遮蔽丢边。见independent-guard-off.json/log。 |
| 40角色预先固定与实际消费 | 运行前freeze-before-audit-pin已固定40角色及计划SHA；旧24角色逐项来自前轮原生档案，新增16角色在完整运行前固定。最终冻结仅增加审计执行器，其余原输入SHA不变。独立复放原已pin执行器PASS：3067输入、40子运行、14视图/清理；位置失活2、链失活2、采集器失活1；配方重放、实际消费、真实图及采集器/控制器hash均绑定，未由运行后观察反推期望。 |
| 父SHA、复制及消费一致性 | 捕获、复制、派生及实际消费核心函数与F0的AST不变；当前源码/模式和原native快照吻合，固定候选3067输入、解释器及包清单稳定。原目标、schema实际read及source\_to\_code实际buffer绑定仍有效，未以报告自述代替消费字节核验。 |
| 1676项原完整验收 | 核验原tar总SHA及12成员SHA、run/result/freeze原件，运行f5052ac9-cac9-4fa4-b0e1-bcc75d36457a：1676项、1652实际通过、24原skip、0失败/错误。方法集合及skip ID/原因与前轮原档案一致。本次没有重复完整unit；定向及故意失活校准不叠加进1676。 |
| 193日志与历史保全 | 193日志包/成员SHA、当前与候选字节核对；实际RepairFixture.setUp复制的.log集合恰为193，清理完成。134项历史保护保持，原迁移台账、批准pin、历史失败及原完整档案未改写；未执行旧reproduce-audit.log。 |
| 并行差量隔离与验收义务 | app/decorated.py、contracts/api/http-scenarios.json及tests/test\_api\_deal\_return.py均保留F0前像；固定候选前两者选择HEAD字节，未消费第三文件的7个并行方法。原断言/方法、生产scanner、测试runner、规则及强制验收未削弱；隔离候选PASS不代签并行功能或混合工作区。 |

## 3. 处理建议

1. 记录RRS1为1项P2，暂缓RRA1完整关闭；保留已有效的原向量、RRA2和原1676项PASS事实，不覆盖历史结论。
2. 正式修订设计先Review、确认后再实施。补物理行一致性与两入口成对验收，保留原断言、方法、完整异常图、独立失活和40角色的批准绑定。
3. 实现改变后依T04重建受影响固定候选，定向、完整unit及补充绑定审计均履行；新向量预先固定，继续核对193日志、方法/skip、历史与并行边界。本轮不实施、不commit。

## 4. 命令、证据及复现

本次preflight运行2f28d44f-f71e-4274-9f22-385ce0e42ca3 PASS；定向26项PASS。预期守卫失活的3项FAIL仅用于校准，均无无关errors。原全量由原件核验，未再次运行。preflight在反例探针后执行，未将其描述为探针前新启动。

```
.venv-py311/bin/python scripts/test_preflight.py --output-dir /private/tmp/cronpilot-rra-review-preflight-20261125
.venv-py311/bin/python -m unittest tests.test_api_gates_retirement tests.test_unittest_discovery_binding -v
.venv-py311/bin/python /private/tmp/cp_rra_review_probes.py
.venv-py311/bin/python /private/tmp/cp_rra_review_guards.py
.venv-py311/bin/python /private/tmp/cp_rra_review_evidence.py
```

执行器字节保存为probe-driver.log、guard-driver.log、archive-audit-driver.log。复现须复制到自己的临时脚本，改为新的拥有输出目录；探针拒绝已存在目录，禁止直接覆盖原件。固定补充审计使用原候选内已pin的binding-audit-driver.log，参数仍为原候选父目录，仅以--output写本审查新目录binding-replay.json。

- [反例摘要](evidence/unittest-discovery-rra1-rra2-independent-review-2026-11-25/probe-summary.json) · [26项原生日志](evidence/unittest-discovery-rra1-rra2-independent-review-2026-11-25/target26.log) · [preflight原件](evidence/unittest-discovery-rra1-rra2-independent-review-2026-11-25/preflight.log)
- [三类独立失活摘要](evidence/unittest-discovery-rra1-rra2-independent-review-2026-11-25/independent-guard-off.json) · [失活原件](evidence/unittest-discovery-rra1-rra2-independent-review-2026-11-25/independent-guard-off.log)
- [40角色复放](evidence/unittest-discovery-rra1-rra2-independent-review-2026-11-25/binding-replay.json) · [档案/方法/日志/隔离核对](evidence/unittest-discovery-rra1-rra2-independent-review-2026-11-25/archive-audit.json) · [原生核对细节](evidence/unittest-discovery-rra1-rra2-independent-review-2026-11-25/archive-details.log)
- [文档门禁、URL与审查前后保全记录](evidence/unittest-discovery-rra1-rra2-independent-review-2026-11-25/review-delivery.json)
[Markdown 版](unittest-discovery-rra1-rra2-independent-review-2026-11-25.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
