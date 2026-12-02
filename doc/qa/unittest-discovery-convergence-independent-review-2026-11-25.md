# unittest discovery收敛修复独立审查 rev.1（2026-11-25）

> HTML 版：[unittest-discovery-convergence-independent-review-2026-11-25.html](unittest-discovery-convergence-independent-review-2026-11-25.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# unittest discovery收敛修复独立审查

rev.1 · 2026-11-25 · **未发现新增阻断问题；按已批准的固定源码边界，本轮收敛修复审查通过。建议进入本轮关闭/提交范围确认，不继续增加归因机制。本轮未改实现、未扩展验证框架、未暂存或commit/push。**

依据[已确认收敛设计rev.1及C0–C4实际结果](../design/unittest-discovery-minimal-convergence-design-2026-11-25.html)；承接[前轮RRS1独立审查](unittest-discovery-rra1-rra2-independent-review-2026-11-25.html)。此结论限定固定候选及批准的接受域，不代签混合工作区或并行API验收，不改写旧报告与原迁移台账。

## 版本记录

| 版本 | 日期 | 变化 |
| --- | --- | --- |
| rev.1 | 2026-11-25 | 核对准入/消费、健康/失败统一入口、独立失活、46预先固定角色及原始档案；新增8次只用于独立调查的拥有子运行，未加入持久框架。 |

## 审查交付契约

| 对象/调用方 | 边界、非法行为与责任 | 关联、验收与交付 |
| --- | --- | --- |
| 当前测试工具、批准稿与证据；Reviewer | 实现只读；HEAD ab0ee9c112e69edcca479c0714027ca91a0faf5b。临时探针只改拥有副本/进程内替身，不触及产品服务或开发数据库 | 原生.log记录、档案SHA/固定输入与审查前后字节；本HTML/生成MD/双索引 |
| 源码准入及消费；父判定器 | 许可来自父固定基准与静态角色，不由子报告/实际变异决定；未知源码拒绝、实际编译字节漂移另行拒绝 | 真实包名/discovery与编译buffer探针；guard-off逐项分离；不声称支持任意源码归因 |
| 原完整unit/本次复核 | 原1676档案只读验证；本次26项定向不是新全量。原46计划不因新增调查输入扩张 | 9成员完整档案、46角色只读复放、193实际夹具及历史/并行保全；静态文档无需登录，实际浏览器打开 |

## 1. 审查结论与处理建议

没有形成需实施修复的新增发现。固定源码准入已与实际消费形成传递绑定：已批准基准bytes→父端静态角色/精确配方→不可变view→复制/实际编译或schema读取事件；任何一段不一致均拒绝。健康和失败结果统一经过消费与源码检查，随后才对失败做类型、消息、来源、标准断言链与完整异常图检查。

1. 本轮可按批准的固定源码边界验收通过；RRS1由明确拒绝未知源码替代通用AST解释，不再要求继续补AST行号或列归因。
2. 保留当前机制，不再新增验证框架、角色或全量复跑。本次原件/运行时/固定输入已匹配且复放通过，重复跑相同全量不能增加独立覆盖。
3. 后续真正修改目标测试源码时，先Review新基准及相应配方，再更新pin并重跑受影响规定门禁；禁止自动以实际候选重建期望。
4. 保持不commit。若后续提交，先按用户授权确认提交范围；隔离候选排除的并行差量仍归原任务，不能凭本审查代签。

## 2. 逐项核对

| 重点 | 代码/证据及结论 |
| --- | --- |
| 固定准入不是候选自证 | support的TARGET\_SHA256固定为已确认目标文件SHA；expected\_test\_source先验基准与静态case/vector/mode/fault/ordinal，再从同一捕获base独立重放明确T1/T2/C1–C3文字。SOURCE\_ROLES只读映射及内部tuple固定，未从view.chain、子vector或观察到的摘要学习许可。原失败kind由精确预期方法/失败集合绑定。未知case/ordinal/组合及未知目标字节均拒绝。 |
| 与实际消费绑定 | validate\_consumption先把实际source\_to\_code及schema读取事件逐项与view摘要、模块来源/包标记绑定；validate\_assertion\_source再把view目标bytes与独立expected比较。两者检查不同边界，不能互代。本次在临时child驱动器中仅令真实目标编译buffer增加注释，磁盘/view仍为批准源码，原12项全部成功；消费检查精确抛consumed\_bytes\_mismatch，仅关闭消费检查后父判定才接受。不是只伪造报告SHA。 |
| 健康/失败统一入口 | tests/test\_unittest\_discovery\_binding.py的\_assert\_result在失败详情循环前无条件调用消费与源码准入。实际拥有副本只向目标源码加入U+2028注释，健康与真实M3失败各两入口均拒绝unapproved\_assertion\_source；仅关闭源码准入后各自接受，其它检查保持启用。证明首轮“只失败结果检查”的缺口已经修正。 |
| 各守卫独立有效 | 本次源码off4个调查观察、父链off2个真实C1观察、采集器off1个纯采集边界均按预期破坏各自否定断言，各替身调用1次，无无关errors。C1的精确源码先独立获准，链关闭不被源码层遮蔽；采集器直接验证双节点图，关闭采集器才使原始长度断言失败，不以父链拒绝掩盖。持久原原因/整体结果/捕获/复制/消费独立校准在新26项及原全量中保留。 |
| 46角色提前固定 | 原40角色顺序/配方精确保留，site→source失活映射明确，6个RRS1角色在运行前追加。首轮中断档案的freeze已含与最终完全相同的role\_plan\_sha，早于最终完整运行；没有以结果反推角色。最终冻结3101输入包含实际审计执行器.log及plan本体，均与独立pin一致；静态SOURCE\_ROLES与计划逐项一致。复放46子运行、14视图/清理、源码off2/链off2/采集off1、7正控/7采集拒绝/9协议拒绝均PASS。 |
| 原断言/方法与机制 | 目标12方法整个文件保持批准SHA；元14方法ID不增减、原6元方法AST逐项不变。消费/复制/捕获及完整异常图/CHILD原实现保留；通用AST解释函数已移除，未保留另一套位置回退。类型/消息/方法/来源与标准unittest链仍核对。旧AST排版正控接受域收窄已获本设计明确批准，其历史原件保留，不冒称透明注释兼容性通过。 |
| 1676项验收原件 | 核验完整tar总SHA及9个成员SHA、原生manifest/result/freeze：run faa97bb6-a1d3-490c-b934-4e06eb92e968，1676方法、1652实际通过、24原skip、0失败/错误。方法全集与前轮相等、skip ID/原因逐项不变，源码/模式与冻结快照相同。本次没有重新运行完整unit；新26项为定向复核。首轮中断FAIL与准备错误均保留，未重签为PASS。 |
| 193日志与历史 | 原包总SHA/193成员SHA、当前/最终候选字节一致；本次真实RepairFixture.setUp的copy观察集合恰为193个.log，拥有资源清理完成。134历史保护、原迁移台账/批准稿/旧pin及档案保持。首轮完整中断档案及执行器pre-run SHA核对，无需重建或执行旧reproduce-audit.log。 |
| 并行差量隔离 | 当前app/decorated.py、contracts/api/http-scenarios.json和tests/test\_api\_deal\_return.py保持实施C0前像；候选前两项确为HEAD字节，第三文件及其7方法未纳入。README只修改本专项现行说明，原并行追加保留；索引保留旧条目，符号删除登记不删除历史文件。此审查不签并行API/真实后端/浏览器或混合工作区。 |

## 3. 边界与剩余风险

源码pin意味着正常注释、排版及行尾变化也需先Review才能更新基准，这是已批准的输入域取舍，不是本轮新增阻断。没有宣称任意源码异常归因或所有Python支持版本均经本机验证；本机结果为实际Python3.11。原24个skip不是实际通过，相关业务若另有必需验收继续归源任务。固定候选PASS也不能覆盖工作区并行内容。

本次8次真实子运行是独立调查：4次未知源健康/失败、1次健康编译正控、1次真实目标buffer漂移、2次已批准C1源的链边界。它们未加入持久46计划，临时改动的驱动器也不在批准执行器中，不构成原固定审计流水线绕过。调查只验证各predicate的职责与独立性，报告未请求新框架或新实现。

## 4. 最新命令与证据

本次preflight 0c34aaeb-973b-41c4-b54d-e1730c2b0ef8 PASS；定向26项PASS（23.547秒）；独立8子运行及纯采集探针PASS。原完整验收只做档案/输入核验。所有新输出位于本审查目录，旧档案未覆盖。

```
.venv-py311/bin/python scripts/test_preflight.py --output-dir /private/tmp/convergence-independent-review-preflight-20261125
.venv-py311/bin/python -m unittest tests.test_api_gates_retirement tests.test_unittest_discovery_binding -v
.venv-py311/bin/python /private/tmp/cp_conv_review_probes.py
.venv-py311/bin/python /private/tmp/cp_conv_review_archive.py
# 复放冻结候选内已pin执行器，只改变--output到本轮审查目录
.venv-py311/bin/python /private/tmp/cronpilot-convergence-c3-final-20261125/candidate/doc/qa/evidence/unittest-discovery-minimal-convergence-design-2026-11-25/implementation-20261125/binding-audit-driver.log /private/tmp/cronpilot-convergence-c3-final-20261125 --output /Users/summer/projects/opensource/CronPilot/doc/qa/evidence/unittest-discovery-convergence-independent-review-2026-11-25/binding-replay.json
```

- [preflight原件](evidence/unittest-discovery-convergence-independent-review-2026-11-25/preflight.log) · [26项定向原件](evidence/unittest-discovery-convergence-independent-review-2026-11-25/target26.log)
- [独立探针摘要](evidence/unittest-discovery-convergence-independent-review-2026-11-25/probe-summary.json) · [逐项观察](evidence/unittest-discovery-convergence-independent-review-2026-11-25/independent-observations.log) · [原生子进程/校准](evidence/unittest-discovery-convergence-independent-review-2026-11-25/independent-probes.log) · [探针执行器原字节](evidence/unittest-discovery-convergence-independent-review-2026-11-25/probe-driver.log)
- [档案/46/193/历史/隔离核对](evidence/unittest-discovery-convergence-independent-review-2026-11-25/archive-audit.json) · [原生集合核对](evidence/unittest-discovery-convergence-independent-review-2026-11-25/archive-details.log) · [核对执行器](evidence/unittest-discovery-convergence-independent-review-2026-11-25/archive-driver.log)
- [46角色固定输入复放](evidence/unittest-discovery-convergence-independent-review-2026-11-25/binding-replay.json) · [本轮文档门禁、URL与前后保全](evidence/unittest-discovery-convergence-independent-review-2026-11-25/delivery.json)

复现时复制探针执行器到自己的临时路径，显式把输出改为新/空拥有目录；不能覆盖本轮或历史证据。无需再次完整unit，也不得执行旧reproduce-audit.log。最终交付只新增本审查HTML/MD、双索引条目和新证据，当前实现/框架/强制门禁不变。

[Markdown 版](unittest-discovery-convergence-independent-review-2026-11-25.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
