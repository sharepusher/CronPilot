# unittest discovery修复独立审查 rev.1（2026-11-24）

> HTML 版：[unittest-discovery-independent-review-2026-11-24.html](unittest-discovery-independent-review-2026-11-24.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# unittest discovery 修复独立审查

rev.1 · 2026-11-24 · **结论：发现2项P2，建议补充修订后再关闭完整校准义务。核心模块错绑修复有效；本轮仅Review，未改实现、未暂存、未commit、未push。**

审查对象：[正式修复设计rev.1及B0–B3交付](../design/unittest-discovery-module-binding-repair-design-2026-11-24.html)。入口：[发现与建议](#findings) · [候选/工作区差异](#scope) · [193项日志依赖](#dependencies) · [验证证据](#evidence)。

## 版本记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| rev.1 | 2026-11-24 | 独立复核代码、批准设计及原生档案，重跑定向入口；以真实子进程和拥有副本复现同方法错误原因误收及父SHA/复制字节不一致。只新增本报告、证据及双索引条目，历史交付事实不回写。 |

## 审查契约

| 对象 | 边界与判定 | 结果载体 |
| --- | --- | --- |
| 补丁与失活校准 | 读取真实生产/测试实现；独立故障注入仅在拥有的临时副本，不把定向或反例复现称全量验收 | 正常双入口、元回归、反例原始.log；REPRODUCED表示缺口成功复现 |
| 候选/方法/历史 | 从原生tar成员重新核对，不只相信摘要；区分HEAD+授权差量与混合工作区 | 档案SHA/安全成员路径、方法及skip集合、AST和依赖集合对照 |
| 交付 | 不实施修复、不刷新原批准pin、不改原台账或证据，不签并行API功能 | HTML/生成MD/双索引、新审查证据；后续修复须正式设计并确认 |

## 1. 审查结论与风险分层

动态\_\_name\_\_补丁命中codes实际查找的当前模块，mock一次/原参数和finally恢复检查均存在。原共享删除assertIn的调用与前两个参数保持；原10项方法保留，8项AST未变。正常包名与默认discovery各12项PASS，元回归6项PASS。上述核心结论成立，生产扫描器未因本轮修复被精简。

但进程级失活结果的**原因判定**与临时副本的**字节指纹绑定**仍有缺口，已各自复现；因此不能据现有6项PASS宣称所有无关失败都被排除，或每次独立运行的父SHA必然对应实际消费字节。没有证据说明此前冻结候选实际遭遇竞态；本报告不改签或否定原始1668项运行事实，仅指出防护能力仍不完整。

## 2. 新发现：2项P2

### RDR1 · P2 · 同一失败方法中的无关AssertionError仍可代签失活反例

**位置：**tests/test\_unittest\_discovery\_binding.py:46–49、120–138，尤其131行；159–164的M3调用该判定器。CHILD只保存失败方法ID，不保存用于校验的异常类型/消息/阶段或来源；\_assert\_result核对失败集合、错误为空、退出码及来源路径，但不核对目标方法为何失败。

**独立反例：**在拥有的生产函数副本中，把RET-04错误追加语句换为AssertionError('unrelated assertion sentinel')；这并非批准的RET-04失活变异，而是必须拒绝的错误故障。真实子进程两种加载方式各跑12项，仅test\_shared\_removal因这个无关断言失败，errors/skip为空、退出1。以M3期望的同一方法ID调用现有\_assert\_result，两模式均被接受。由此证明“正确方法ID”不足以证明“正确失败原因”；并非声称原scanner实际有此故障或整个正常6项套件会忽略任意生产错误。

**影响与建议：**当前wrong\_failure反例只换成了另一个方法ID，RuntimeError因进入errors也能拒绝；缺的是同一方法ID下错误消息/阶段/来源的否定路径。建议在CHILD的真实TestResult失败边界采集异常与阶段/来源，针对M1/M2/M3分别校验预期故障，不只匹配ID/非零。新增“同方法、错误AssertionError原因”及“错误来源/阶段”反例，并校准关闭原因检查后这些反例必须失败。保留原断言与方法集合，不能通过把AssertionError全部改列errors或跳过场景凑绿。

### RDR2 · P2 · 父指纹和实际复制/消费字节之间未建立绑定

**位置：**tests/test\_unittest\_discovery\_binding.py:71、78–83及97。先单独digest原文件记录parents，后续copyfile重新读取，再将副本摘要与**此刻再次读取的原文件**比较；未比较副本与已记录parents。变异日志却以早先parents作为parent\_sha256。

**独立反例：**先把全部输入放入拥有的来源目录；在首次父SHA采集之后、SCANNER实际复制之前，仅给该拥有来源追加无行为影响的注释。setUp不报错，记录的父SHA与实际副本SHA不同；两种真实加载方式的全部12项及现有\_assert\_result仍通过。原工作区没有被修改。由此可产生“日志声明旧父SHA，子进程实际执行新字节”的证据。

**影响与建议：**此前宏观冻结候选保护了那轮运行，但README中的独立元回归入口不应依赖外层冻结偶然消除竞态。建议从同一次受控字节读取构建父指纹与副本，验证写入/消费视图；将实际复制的包标记也纳入输入集合，并明确采集期间源漂移的拒绝/重新采集语义。新增复制前、复制中和标记变动等反例；关闭对应绑定检查后反例须失败。不得简单把parents在最后刷新成新值来掩盖未经判定的漂移。

两个发现的原生证据：[首次独立反例日志](evidence/unittest-discovery-independent-review-2026-11-24/independent-counterexamples.log) · [结果摘要](evidence/unittest-discovery-independent-review-2026-11-24/counterexample-summary.json)。反例是对现有判定器的测试，不是实现修复。

## 3. 隔离候选、混合工作区与方法集合

独立重读最终原生run-manifest/result：隔离候选发现/运行1668项，0失败、0错误、24skip，实际通过1644项。历史1660个方法ID全部保留，skip的ID和原因逐项一致；新增恰为本轮2项直接校准及6项进程回归。不是把子进程中的方法观察数叠加成全仓数量。

475项源码指纹相对HEAD的差量恰为tests/test\_api\_gates\_retirement.py与tests/test\_unittest\_discovery\_binding.py。并行app/decorated.py和contracts/api/http-scenarios.json在拥有候选中选用HEAD；HEAD没有的tests/test\_api\_deal\_return.py及其7个方法被隔离。真实工作区这些文件未被回退。故该PASS只属于已记录的授权候选，不能当混合工作区PASS，也没有从原1660项中删测试。

混合首轮1675项确有1失败、46错误、24skip：44项缺历史日志输入，1项候选缺既有运行时而触发安装尝试，2项并行API测试缺request context。首轮原件仍在；候选准备的45项前置问题后来有47项定向准备回归覆盖，但定向结果不将混合首轮改为PASS。并行API的2项错误仍应由源任务处理和按其范围验收。

本审查只读取并核验既有完整unit原件，未再启动约10分钟的完整套件；正常定向及独立反例属于本轮新证据。当前两处P2修复后输入/判定器将变化，届时须按批准设计重验受影响定向及一次稳定完整候选，不能直接沿用旧PASS。

## 4. 193项忽略日志与历史保全

required-ignored-inputs.tar.gz的193个成员都是安全相对路径的常规.log文件，无重复路径或符号链接；逐成员SHA与清单及工作区原件一致。重新按真实RepairFixture.setUp的manifest、history、plan、postimage、before快照及规则集合计算，193项恰为该必需集合中Git可见清单遗漏的项，未发现多塞无关输入或遗漏必需日志。

另在拥有目录故意缺少一项completeness.log，调用真实fixture.setUp得到该路径FileNotFoundError；从归档按原字节补回后，同一真实fixture初始化通过。这里只验证实际输入恢复边界，没有将它冒称44项完整回归或1668项全量新跑。该依赖属于完整unit中既有规则修复夹具；新模块错绑的12项及6项进程回归自身不需要这些历史日志。

三份原生归档（最终完整运行9成员、混合首轮8成员、日志包193成员）均重新校验；134项既有规则/历史保护文件与2份更早原始日志未变。新审查前后还会对整个前轮实现证据树及本轮源码做保全核对。未刷新旧迁移台账、批准pin或历史运行结果。

**处理边界：**193项输入已提供可还原归档，不能据此声称裸HEAD或普通git clone已自足。复现完整候选仍须授权差量、该归档、已知解释器/已安装依赖及候选自己的CI内存配置/既有运行时；不得因为日志被ignore而静默skip规则回归，也不得自动force-add全部本地日志。此限制在原交付已有披露，本审查不重复计作新的P2。

## 5. 处理建议与验收补充

1. 先为RDR1/RDR2补充正式修订设计与逐项验收，经确认后实施；本轮不修改代码。先固定实际输入字节与指纹，再补失活原因判定，避免用错误来源验证错误判定器。
2. 保留现有\_\_name\_\_绑定、mock命中/参数/恢复、原10项及新增方法；保留M1–M3和所有历史失败，不刷新旧pin来绕过新反例。
3. RDR1必须有“同ID、不同异常原因/来源”的实际子进程否定路径和原因守卫关闭校准；RDR2必须有可控采集竞态及父SHA等于实际副本/消费字节的断言与关闭校准。
4. 修复后在固定HEAD+授权差量、193项原字节、既有运行时的拥有候选中完成定向与完整unit，逐项核对原ID和skip；整合并行API须另起相应混合候选，先解决其2项request context错误，不在本修复中代签。

## 6. 本轮验证、复现与唯一审查状态

只读preflight PASS；正常包名12项PASS、默认discovery12项PASS、现有元回归6项PASS；两项独立反例在两入口均复现；缺失/还原日志2个fixture初始化观察符合精确预期。正常元回归日志内的子进程FAILED是受控变异，父层6项最终OK，不能误计为本轮正常套件失败。完整unit结果仅从原件核验，没有新跑全量、产品浏览器、MySQL/Redis或部署验收。

[包入口](evidence/unittest-discovery-independent-review-2026-11-24/normal-package.log) · [默认发现](evidence/unittest-discovery-independent-review-2026-11-24/normal-discovery.log) · [现有元回归](evidence/unittest-discovery-independent-review-2026-11-24/normal-meta.log) · [独立档案核对](evidence/unittest-discovery-independent-review-2026-11-24/artifact-audit.json) · [方法与skip清单](evidence/unittest-discovery-independent-review-2026-11-24/method-identity-audit.log) · [真实fixture缺失/还原观察](evidence/unittest-discovery-independent-review-2026-11-24/dependency-hydration.log) · [文档及保全检查](evidence/unittest-discovery-independent-review-2026-11-24/validation.json)。

在当前审查工作区复现两项反例（源版本须与review-scope.json一致；必须使用外部全新目录，旧结果只读）：

```
.venv-py311/bin/python doc/qa/evidence/unittest-discovery-independent-review-2026-11-24/reproduce-independent-probes.py.log /private/tmp/discovery-review-new-empty
```

该专用复现driver拒绝仓库内输出和已存在目录，已在独立外部新目录实际运行，结果与首次反例一致。[安全复现验证](evidence/unittest-discovery-independent-review-2026-11-24/safe-reproduction-controller.log)；原original-probe-controller.source.log仅作历史源记录，不直接在仓库运行。反例的exit 0表示发现被重现，不是软件缺口已修复。

**当前：独立Review完成，2项P2待后续正式修订；本轮未实施修复。未暂存、未commit、未push。原实现报告、历史证据及并行改动保留；审查仅新增本页/生成MD、新证据和自己的双索引条目。**

[Markdown 版](unittest-discovery-independent-review-2026-11-24.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
