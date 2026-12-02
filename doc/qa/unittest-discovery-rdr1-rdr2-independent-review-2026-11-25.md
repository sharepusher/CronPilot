# RDR1/RDR2修复独立审查 rev.1（2026-11-25）

> HTML 版：[unittest-discovery-rdr1-rdr2-independent-review-2026-11-25.html](unittest-discovery-rdr1-rdr2-independent-review-2026-11-25.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# RDR1/RDR2修复独立审查

rev.1 · 2026-11-25 · **发现2项P2：RRA1、RRA2。建议暂不关闭RDR1；本轮只审查，未修改实现、未暂存、未commit/push。**RDR2核心字节绑定及本轮历史/隔离核对通过。本结论不替代并行API验收。

承接[批准修订设计rev.1及E0–E4记录](../design/unittest-discovery-rdr1-rdr2-revision-design-2026-11-24.html)。本页是增量审查，不改写原批准稿、迁移台账、历史报告或1676项当时的PASS。入口：[发现](#findings) · [已核实项目](#verified) · [处理建议](#recommendations) · [命令/证据](#evidence)。

## 版本记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| rev.1 | 2026-11-25 | 独立代码、真实子进程反例、四守卫关闭、档案/方法/日志/隔离核对；记录两项原因绑定残余缺口，不实施修复。 |

## 审查交付契约

| 对象/调用方 | 边界与责任 | 结果/非法行为 | 交付 |
| --- | --- | --- | --- |
| 当前测试实现、批准稿及历史原件 | 只读；HEAD为ab0ee9c112e69edcca479c0714027ca91a0faf5b。反例仅在拥有临时副本中变异，不在真实工作区改测试 | 按失败原因、位置、实际字节和记录集合分别核对，未知异常不能代签 | 本页HTML/生成MD/双索引及新证据目录 |
| 真实包名/discovery子进程 | 保留原12个目标方法、父判定器及消费校验；新反例的view/派生链与实际消费一致 | 目标无关失败被接受才构成反例；健康与真实M3各两入口正控均须有效 | 原生.log记录，未产生新生产行为，无产品浏览器验收声明 |
| 原完整unit与补充审计 | 原档案、运行前冻结输入及原SHA为权威；只把复放审计输出改到本轮新目录 | 不重跑同源全量，不把定向/档案核验说成新的1676项运行；不签混合工作区 | 9成员档案核验、方法/skip/193日志/134保护及隔离记录 |

## 1. 审查发现

### RRA1 · P2 · AST绑定只到行号，同一行其它断言可冒充目标调用

**定位：**`tests/discovery_binding_support.py:216–225、244–249`。`_site`仅返回lineno/end\_lineno，父判定只比较行号；CHILD虽记录lasti（309行），判定未使用。唯一attribute名为assertIn的AST节点并不能证明该行唯一执行点。

**真实复现：**只在拥有目标测试副本的原共享断言所在同一行前插入以下内容，原断言原样保留，生产scanner字节完全不改：

```
self.codes(); getattr(self, 'assertIn')('shared_asset_removal', set(), 'RET-04 shared_asset_removal guard'); 原共享assertIn调用
```

`self.codes()`维持校准mock一次及原参数；动态取得的另一assertIn故意失败，最后原共享断言尚未执行。两个真实入口均运行12项、仅目标共享方法失败、errors/skip为0；消息、标准assertIn/fail链、当前文件SHA、父view与实际消费均匹配。父`_assert_result`两次都接受为M3，尽管生产RET-04仍启用。原目标AST节点仍唯一，但失败来自同一行的另一调用；这违反批准稿§4.1“同一行多执行点无法唯一归因时失败”。原生证据见[probe-observations.log](evidence/unittest-discovery-rdr1-rdr2-independent-review-2026-11-25/probe-observations.log)及[完整子进程记录](evidence/unittest-discovery-rdr1-rdr2-independent-review-2026-11-25/probes.log)。

**建议：**将实际traceback执行偏移/可用列位置绑定到父源码的精确目标表达式；受支持Python版本缺少可靠归因能力时，对同一行多执行点明确拒绝。不能只扩大行范围或依靠消息/标准断言链，也不能由变异配方白名单替原因守卫拒绝。补包名与discovery的真实同一行负控，以及仅关闭位置检查后该否定断言必须失败的校准。

### RRA2 · P2 · 异常链采集使用真值判断，可丢失实际存在的假值cause/context

**定位：**`tests/discovery_binding_support.py:312–318`。`exc.__cause__ or exc.__context__`、后继选择及`while node`均按真值而非“是否None”判断异常对象。异常对象可定义假值布尔语义，因此不是None并不保证为真。

**真实复现：**在拥有副本中按原M3关闭RET-04，保留原共享assertIn；捕获该真实内置AssertionError，为它设置一个`__bool__`返回False的ValueError子类cause，然后bare raise保留原traceback。两入口各12项且仅共享方法失败，错误/skip为0；原生日志明确打印`FalsyCause: unrelated hidden cause`，但CHILD输出`chain=[]`，父原因守卫据此接受。该反例并未伪造子报告；是实际异常三元组经过采集后丢失链信息。证据同上。

**建议：**存在性、优先级和遍历终止均显式比较None，保留cause/context语义、visited与长度上限；不要对异常对象调用布尔转换。补真实假值cause及context反例（包括布尔转换本身抛错的对象），要求链存在时准确记录并按原因策略拒绝；独立关闭链拒绝检查应真实破坏否定用例。不得仅在父端增加另一字符串白名单。

**影响范围说明：**两个反例是本次新增的拥有副本输入，并非原1676项运行的批准变异配方；原E4补充审计不会允许未知配方。本发现不声称篡改原档案或绕过外层批准配方审计，而是证明原因predicate本身仍未完整履行批准的独立义务。不能让另一SHA/配方检查掩盖原因守卫的边界缺口。两项均属测试判定准确性问题，未发现新的产品权限缺陷。

## 2. 已核实项目与边界

| 项目 | 结论与证据 |
| --- | --- |
| 真实原因、原M1–M3与已有拒绝向量 | 本次独立定向26项通过；健康与真实M3各两入口正控有效。当前无关消息、生产来源、另一行raise、普通ValueError链、缺/重复详情等既有向量有效；RRA1/RRA2说明覆盖尚不完整。见target26.log及probes.log。 |
| 四守卫独立失活 | 额外分别只关闭实际support的原因、采集漂移、复制和消费函数；各自负控确实产生1项预期断言失败、替身实际调用一次、无无关errors。消费向量在实际编译buffer追加注释，子12项仍PASS、实际摘要不同；其它输入/方法/退出检查仍启用。现有独立失活校准有效，不因两个新反例而概括为全部失效。见guard-off-summary.json/guard-off-review.log。 |
| 父SHA、复制、派生及实际消费 | 未发现新缺口。当前源码与原固定候选匹配，base/initial不可变，复制写捕获bytes；派生链由initial重放校验before/after。实际source\_to\_code及schema完整read记录真实buffer。补充审计在新输出目录复放PASS：3042输入、14视图、24子运行、14清理及已批准派生/缓存/buffer负控均核对；运行时版本和全部已装包清单一致。见binding-replay.json。 |
| 1676项原完整验收 | 核验原tar总SHA、9个成员SHA及原生runner/result/freeze：运行e871baef-001a-4fd2-8a51-c70351aa96e1实际PASS，1676项、1652实际通过、24原skip、0失败/错误。原1660与前轮1668集合保留，新增8项精确，skip的ID/原因逐项相同。未重跑完整unit，不将本次定向或4项预期失活失败叠加为方法总数。见archive-audit.json/archive-details.log。 |
| 原断言/方法与强制验收 | 目标12方法保留，本轮唯一目标AST变化为批准msg，去除该keyword后与E0完全一致；原6元方法AST不变、总14。独立计算476源码相对HEAD差量仅3个测试文件。生产scanner/common/schema、runner、CI、规则、依赖/pin未在本轮变更；全量与补充审计要求未降低。见source-audit.json/source-audit.log。 |
| 193日志、台账与历史 | 原日志包总SHA/193成员SHA均一致，当前字节保全；实际运行RepairFixture.setUp并观察真实copy调用，其.log依赖集合恰为193项，无遗漏/额外，拥有夹具清理完成。134项历史保护及实施E0的3112文件核对只见授权差量；旧台账、批准pin、前两轮设计/审查/失败和完整档案不变。见archive-audit.json；旧reproduce-audit.log未执行。 |
| 并行差量隔离 | 实际工作区app/decorated.py、contracts/api/http-scenarios.json和tests/test\_api\_deal\_return.py均与实施E0前像一致；候选前两者确实选择HEAD字节，HEAD无第三文件、候选也未纳入其7方法。没有回退/删除源工作区内容，隔离PASS不能签混合工作区及并行HTTP/浏览器/真实后端。README既有前缀保留；仅新增本审查文档/证据及索引行。 |

## 3. 处理建议

1. 暂不把RDR1标为完整关闭；保留RDR2核心修复及1676项原PASS事实，新增本页两项P2，不重写历史证据。
2. 先为RRA1/RRA2补正式修订设计与逐项验收，再确认后实施。新增同一行精确位置和真实假值链负控/独立失活校准，保持原断言、12/14方法集合、193输入与原强制门禁；可扩现有方法的向量而不删原方法。
3. 实施改变相关源码后，按T04执行受影响定向及同一固定候选的完整unit和补充绑定审计；重新逐项核对方法/skip、父SHA和历史/并行保全。不要只更新期望消息或配方以求通过。
4. 本轮未实施修复；不提交。并行API验收继续归源任务，不能将隔离候选通过当作并行问题已修。

## 4. 本次命令、原件与复现

证据目录：`doc/qa/evidence/unittest-discovery-rdr1-rdr2-independent-review-2026-11-25/`。preflight运行7444f1fb-2369-4b6d-bb88-dc4783c04ce7实际PASS；本次定向26项PASS，四个故意关闭guard的否定用例各真实FAIL且属于预期校准，不是业务测试错误。完整unit使用核验过的历史同源原件，没有宣称本次重跑。

```
.venv-py311/bin/python scripts/test_preflight.py --output-dir /private/tmp/cronpilot-rdr-review-preflight-20261125
.venv-py311/bin/python -m unittest tests.test_api_gates_retirement tests.test_unittest_discovery_binding -v
.venv-py311/bin/python /private/tmp/cp_rdr_independent_probes.py
.venv-py311/bin/python /private/tmp/cp_rdr_guard_review.py
.venv-py311/bin/python /private/tmp/cp_rdr_review_archive_audit.py
.venv-py311/bin/python /private/tmp/cp_rdr_source_review.py
.venv-py311/bin/python /private/tmp/cp_rdr_review_binding_replay.py
```

对应执行器原字节已保存为[probe-driver.log](evidence/unittest-discovery-rdr1-rdr2-independent-review-2026-11-25/probe-driver.log)、guard-off-driver.log、archive-audit-driver.log、source-audit-driver.log及binding-replay-driver.log。复现前复制到自己的临时脚本，显式把输出改为新的拥有目录；probe会拒绝已存在输出，不能直接覆写本轮或历史目录。绑定复放仅改变结果写入位置，其余审计逻辑和原固定候选/冻结输入保持不变；原runner和绑定结果不覆写。全量复现所需193日志/已有运行时/CI内存配置仍按原修订设计前置执行，不自动安装，不操作用户服务。

汇总：[反例摘要](evidence/unittest-discovery-rdr1-rdr2-independent-review-2026-11-25/probe-summary.json) · [守卫关闭摘要](evidence/unittest-discovery-rdr1-rdr2-independent-review-2026-11-25/guard-off-summary.json) · [档案/历史核对](evidence/unittest-discovery-rdr1-rdr2-independent-review-2026-11-25/archive-audit.json) · [源码/隔离核对](evidence/unittest-discovery-rdr1-rdr2-independent-review-2026-11-25/source-audit.json) · [消费审计复放](evidence/unittest-discovery-rdr1-rdr2-independent-review-2026-11-25/binding-replay.json)。本页文档门禁和最终只读范围核对见[review-delivery.json](evidence/unittest-discovery-rdr1-rdr2-independent-review-2026-11-25/review-delivery.json)。

[Markdown 版](unittest-discovery-rdr1-rdr2-independent-review-2026-11-25.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
