# Agent规则RV1/RV2修复独立审查 rev.1（2026-11-23）

> HTML 版：[agent-rule-rv1-rv2-independent-review-2026-11-23.html](agent-rule-rv1-rv2-independent-review-2026-11-23.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Agent规则RV1/RV2修复独立审查

rev.1 · 2026-11-23 · 审查完成：2项P2，建议暂不关闭来源绑定与漂移保证。

**本轮范围：**只审查和记录建议；不实施修复、不修改批准提案、入口、规则、测试、旧迁移台账及历史证据，不commit。独立性指重新阅读实际实现与批准附件、复核归档并构造新反例；未调用外部审查代理，不将原实施自查作为本次独立结论。上一设计§11及其运行事实保留，新增发现以本报告为准。

## 版本记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| rev.1 | 2026-11-23 | 首次独立审查RV1/RV2及精确文字整合；新增RR1/RR2两个P2，处理建议尚未实施。 |

## 审查交付契约

批准依据为用户对修订设计rev.1 C0–C4及§5精确文字的明确确认；固定提案摘要为`8d8449ccfe24e11f71401353638010286f377737e01014bdf056fb25ab6ecf89`。候选报告不授予批准，原提案pending/PROPOSAL字段保留不是新的缺陷。

| 对象/边界 | 审查责任 | 失败与证据 | 交付方式 |
| --- | --- | --- | --- |
| 批准附件、入口、规范及历史，只读 | 核对实际字节、路径、集合、旧义务；不改受审对象 | 新发现单列，不重签或覆盖旧PASS/FAIL | 本HTML、生成MD、双索引 |
| CLI及函数/文件IO探针 | 从已归档267文件子集复制到拥有临时目录；无业务账号、服务或DB连接 | 正控实际CLI；RR1实际CLI；RR2确定性加载边界IO注入，不冒称操作系统并发CLI | 原始输出tar.gz、成员SHA、可复现脚本 |
| 规则/测试工具验收 | 本轮执行新增三类14项定向；原完整30项只引用其原始同源证据 | 定向通过不覆盖本报告新反例；产品/真后端/浏览器角色验收不代签 | 命令、状态、输入及适用层级分列 |
| 文档预览GET | 保留业务服务，仅打开本报告 | HTTP/字节和真实浏览器展示单独记validation.json | HTML/MD完整URL成对提供 |

## 1. 审查结论

**发现2项P2（RR1、RR2），不建议无条件关闭本轮来源绑定与漂移检测保证；未发现新的P0/P1。**两个入口逐字等于批准后像，全部8个mdc与C0一致，T-EDIT/README精确整合成立。原迁移账183条、9项overlay及241件历史文件/成员均未改变；重新核对的规则义务和强制验收未见本批删弱。问题集中在“工具实际消费的批准输入”与“已验证/记录的输入”之间仍存在不一致路径。

当前默认候选确实能通过；既有30项完整运行及本次14项定向运行均有真实通过记录。这些事实保留，但不覆盖下面两个新增反例。RR1不意味着真实原overlay已被改写；RR2不意味着真实241件历史已损坏。两项均在拥有临时副本复现。

证据：[发现清单](evidence/agent-rule-rv1-rv2-independent-review-2026-11-23/findings.json) · [独立反例摘要](evidence/agent-rule-rv1-rv2-independent-review-2026-11-23/probes.json) · [义务及历史核对](evidence/agent-rule-rv1-rv2-independent-review-2026-11-23/mapping-and-preservation.json) · [原始归档指纹](evidence/agent-rule-rv1-rv2-independent-review-2026-11-23/archive-index.json)。

## RR1 / P2：实际消费的overlay未绑定固定批准父文件

**定位：**`scripts/verify_agent_rule_repair.py:429–430、416–417、208–209`。run对传入overlay仅要求位于源根内且存在；validate\_revision校验plan.parent\_sha256中固定路径的原overlay，但audit实际解析调用方另传的overlay\_path。两者可以是不同文件。

**复现：**保留固定父overlay及全部批准输入原字节，另建源根内unapproved-overlay.json，仅将第一项义务的interpretation改为未批准文字，真实CLI通过--overlay指向它。实际退出0/PASS，run\_id=`22fa7d6c-9fea-465a-acfc-88b1e16ca176`。替代文件被采集并消费，而固定父文件依然通过指纹校验。语义检查只要求解释非空等结构条件，不能代替对已批准原件的绑定。

**影响：**即使没有修改固定计划，审计也可用未批准的勘误解释给出mapping/RV通过，违背原账与原overlay组合读取、历史不重算及固定来源的保证。当前默认命令未利用此路径，不能据此认定现有目标正文已被削弱。

**处理建议：**把消费overlay的路径身份和快照SHA同时绑定到已批准父项，或直接由固定计划选取唯一原件；同字节替代路径是否允许须显式设计。新增真实CLI正控、不同路径同字节及未批准解释/验收字段反例，拒绝须匹配具体来源原因；保留原勘误及所有语义检查，不重算旧指纹。

## RR2 / P2：历史清单加载与快照采集间的持存漂移可漏检

**定位：**`scripts/verify_agent_rule_repair.py:90–102、177–196、203–215、428–432`。load\_revision先对磁盘历史清单验hash并解析为history，collect稍后又读取该清单形成view；validate\_revision没有核对view中历史清单的hash是否等于固定plan.history\_preservation.sha256，也未确认已消费history与这份view字节来自同一次读取。

**复现：**在真实load\_revision返回后、第一次collect前的确定性函数边界，仅向临时历史清单追加一个换行并持续保留。生产run仍返回PASS，run\_id=`6fb21b54-f14b-46bb-80ea-95bd305b1f05`，inputs\_before与inputs\_after相同，却记录历史清单实际SHA=`adc113c4e9b79365d83cee7f42458c4df517fb10e41d9adbb23b4b679e4392e5`，不同于批准SHA=`eb527951ab6d7c4eec42d60ff60514558e68e5a3ba25a0462fcce445070d89e6`。对这一完全相同的持存候选正常CLI再跑，立即ERROR/history\_manifest\_fingerprint。

**影响与边界：**可以形成“已PASS但按自身记录字节无法复现PASS”的候选。它不是瞬时修改后复原，也不是结束重扫之后的未知变化；漂移发生在本轮加载到采集的已知步骤之间且持续存在。此探针为函数/真实IO注入，未声称完成系统并发攻击；原始历史文件内容仍按旧已解析history验证，并未在本例绕过241件原件保全。

**处理建议：**批准元数据采用一次读取、hash和解析共用同一拥有字节，并将消费对象与最终快照绑定；至少对快照中的历史清单再次校验固定摘要。同步排查manifest、plan、history的digest/read/collect多次读取边界。补加载完成到采集前的持存字节替换负控、相同候选可复现正控及精确原因断言；不能靠增加轮询或仅结束重算旧快照解决。

## 2. 已核对的一致性、义务与验收边界

| 审查面 | 独立核对结果 | 限制 |
| --- | --- | --- |
| 固定计划与入口 | 提案SHA与代码常量一致；AGENTS/README均等于独立附件完整后像。AGENTS只增批准路由段，README只替换批准复验节，其余字节保留。 | 计划固定不是外部审批系统；RR1需继续绑定实际消费父项。 |
| 规范集合与一般漂移 | 根AGENTS及8mdc固定；递归树不按后缀过滤，额外相关AGENTS缺席也记录；语义读取快照，结束重扫集合/类型/字节。隐藏/嵌套/晚到/删除/换型等现有测试及guard校准通过。 | RR2覆盖此前未测试的加载→采集窗口；不宣称原子文件系统快照或检测瞬时复原。 |
| T-EDIT与README | 8mdc本批零改动；T-EDIT未加入EDITABLE，只接受固定全文与精确追加附件。README两个并行节原字节/顺序保留，额外追加、更改阶段授权等仍拒绝。 | 仅文字准入；接口导出FAIL/stage\_authorized=false及三项P2未整体签收的历史观察不改、不代签当前并行功能。 |
| 原账与历史 | 183条原账、9项overlay、49源行/59核对单元、174继承条目原字节保留；241件历史及四个树成员完全相等。全部既有实施归档SHA及逐成员SHA复核通过。 | 语义阅读与机械hash分开；RR1不能用结构检查代替原件绑定。 |
| 强制义务 | 重新阅读P17渲染链路完整请求矩阵、F02颜色/F02-BUILD构建、P16模板分支、B-LINT/B22/B-AJAX唯一归属及例外；Seed/Session/Scope/编辑保护入口仍在。无本批删义务、降阈值或放宽实际产品门禁。 | 规则正文完整不等于相关产品功能已验收；本报告没有执行产品smoke、角色浏览器或真实后端。 |
| 测试与最小范围 | 既有完整30项原始证据保留，267输入仍与当前一致；本轮新增三类14项定向PASS。实际受审四文件未改，既有实施及设计证据未改；本轮仅增审查文档/证据和自己的双索引项。 | 14项是定向，原30项是历史同源引用，不冒称本轮重跑全量；两项新反例尚未进入生产回归。 |

## 3. 处理建议与准入条件

1. 保留本报告两项P2及全部旧运行事实，暂不将来源保证视为已关闭；无需回退当前正确的入口与T-EDIT/README文字整合。
2. 补正式最小修订设计与逐项验收，经明确确认后再改验证器及既有测试文件；本次审查不实施。
3. RR1绑定实际消费overlay身份/固定SHA；RR2统一批准元数据的读取、解析和快照来源，加入两个真实边界反例，并做目标guard失活校准。
4. 保留原16项及现有30项独立价值，完整同候选专项、实际CLI、新反例、Ruff、文档/范围/历史检查按触发执行；不得以新增少数用例替代现有必需矩阵。
5. 所有新输出继续仓库外新空目录，所有旧计划/账/overlay/历史原件只读。并行功能验收由所属任务处理，不因消除本轮工具误报而自动放行。

## 4. 复现、验证证据与局限

可复现脚本为[reproduce-probes.log](evidence/agent-rule-rv1-rv2-independent-review-2026-11-23/reproduce-probes.log)，先核对当前267文件与原K3候选一致，分别复制新临时子集。运行如下；脚本自动创建自己的新临时目录，禁止改成真实仓库注入：

```
.venv-py311/bin/python - < doc/qa/evidence/agent-rule-rv1-rv2-independent-review-2026-11-23/reproduce-probes.log
.venv-py311/bin/python scripts/test_preflight.py --output-dir /private/tmp/cronpilot-rv-independent-review-preflight-20261123
.venv-py311/bin/python -m unittest tests.test_agent_rule_repair.TestRevisionEntries tests.test_agent_rule_repair.TestNormativeInventory tests.test_agent_rule_repair.TestApprovedIntegration -v
```

上述preflight命令记录本轮实际路径，复现须换新目录。本轮preflight PASS；14项定向PASS零跳过，原始日志为targeted-14.log。首次探针脚手架使用未resolve的macOS /var临时路径，正控被现有symlink\_path正确拒绝；仅修正脚手架临时路径后复现，不改生产实现，首轮原样保留。探针最初先于本轮preflight执行，因此仅声明窄CLI/文件边界复现，不冒称具备预检前置的完整套件；14项定向在preflight之后执行。

本轮未修复实现，不作修复七要素或“修复完成”声明。新发现、行为根因、测试缺口和预防方案见RR1/RR2；真正修复时须按P09同批补真实七要素结果。文档自身门禁、URL及浏览器记录见[validation.json](evidence/agent-rule-rv1-rv2-independent-review-2026-11-23/validation.json)。无commit、stage或push，无产品服务重启。

[Markdown 版](agent-rule-rv1-rv2-independent-review-2026-11-23.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
