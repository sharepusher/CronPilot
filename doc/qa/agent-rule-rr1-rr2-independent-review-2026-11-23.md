# Agent规则RR1/RR2修复独立审查 rev.1（2026-11-23）

> HTML 版：[agent-rule-rr1-rr2-independent-review-2026-11-23.html](agent-rule-rr1-rr2-independent-review-2026-11-23.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Agent规则RR1/RR2修复独立审查

rev.1 · 2026-11-23 · 审查结论：未发现新增阻断问题，支持在本轮规则工具范围关闭RR1、RR2。

**范围与独立性：**重新对照批准设计、当前源码、旧原件及归档，独立构造真实CLI和生产函数/文件IO探针；不把实施自查当结论。未调用外部审查代理。只新增本报告/证据和自己的双索引项；不改实现、测试、入口、规则、旧计划/迁移/勘误/历史，不stage、commit或push。

## 版本记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| rev.1 | 2026-11-23 | 首次独立审查本轮RR1/RR2修复：实际消费绑定、元数据共源、漂移、校准、历史与并行隔离；无新增可确认缺陷。 |

## 审查交付契约

| 对象/边界 | 责任与信任 | 判定与原件 | 交付/限制 |
| --- | --- | --- | --- |
| 批准设计、原父项与当前代码，只读 | 用户已确认rev.1 D0–D4；机器报告不授予批准 | 固定路径/摘要/消费来源逐点阅读；旧结果和指纹不更新求绿 | 本HTML、生成MD、双索引；原设计保持 |
| 实际CLI与归档重放 | 本次拥有新空输出；无业务账号/DB/产品服务 | 从原candidate-inputs归档提取267文件，逐成员验证，再独立运行 | 子集重放不冒称完整checkout或产品回放 |
| 元数据/漂移与守卫校准 | 只在拥有临时副本操作；真实生产模块/IO，层级单列 | 精确状态/原因/对象和输出无写入断言；变异PASS是校准的预期破坏态 | 不冒称OS并发覆盖；不改真实原件 |
| 文档GET与范围核对 | 保留业务服务，预览无需登录；并行成果只读排除 | HTTP200/逐字一致、实际打开HTML；原件字节/成员和本轮差量核对 | 不签并行功能/发布/部署；本轮不commit |

## 1. 审查结论与建议

**RR1、RR2修复符合已确认rev.1方案，未发现需要新增P0–P3条目的可确认缺陷；支持关闭这两项在本轮规则文本与证据工具范围内的审查项。**实际消费overlay同时绑定批准路径与原父SHA；批准元数据读取、验hash、解析与初始view共源，嵌套对象只读；可观察持存漂移及原规范集合变化阻断。现有守卫失活校准有明确隔离边界，未见由无关异常冒充检出的情况。

当前267输入与本轮实施归档逐字一致；本次独立11项探针及14项定向回归均满足断言。原完整44项运行保留为其当时的同源原始事实，本次没有重复声称重跑全量或全仓验收。原30项测试AST正文逐一不变，原迁移台账、9项勘误、全部规范入口与历史证据保全成立。

**处理建议：**保留当前最小实现和固定批准指纹，不再为相同候选重复执行完整矩阵；只有相关源码、依赖、参数、规范或受信来源变化时依testing T04重验。并行接口门禁文件维持排除，不纳入本轮成果或功能签收。不需要为关闭RR1/RR2修改旧计划、后像或历史，也不据此自动commit。

这不是原子文件系统快照保证；采样间瞬时复原或结束后修改仍是设计明示限制。本次三份元数据加载后持存变化均已检出，该限制没有被用来豁免RR2旧反例。规则工具通过也不代签产品smoke、受限角色浏览器、MySQL/Redis、接口阶段、发布或部署。

## 2. 逐项实现与批准绑定核对

| 审查面/定位 | 重新核对的行为 | 结论与证据 |
| --- | --- | --- |
| RR1：checked\_overlay:229–233；read\_overlay:241–244；run:479 | 路径绝对化/无symlink后必须等于root/OVERLAY；run预检和消费层复用同一检查。替代参数不会被静默忽略；相同字节、根内副本、大小写别名及另一硬链接名均不能成为批准原件。 | 符合固定路径策略。独立同字节与变更acceptance替代CLI均ERROR/overlay\_location，且拒绝前未创建输出；现有14项含其它路径反例。 |
| RR1：check\_overlay\_fingerprint:236–238；validate\_revision:253–257 | 固定父项和read\_overlay消费view键用同一个原父SHA验证；解析使用view中的已验字节，没有重新读另一磁盘文件。原parent SHA与原overlay未改。 | 独立固定原件篡改CLI FAIL/revision\_parent\_fingerprint；正控实际消费路径/SHA与批准项相等；未以非空解释或结构合法替代批准。 |
| RR2：load\_pinned\_json:77–83；load\_manifest/load\_revision | read\_regular返回的拥有bytes直接用于hash及json.loads；无digest→read\_text双读。字典递归只读、列表转tuple，解析对象不共享外部可变引用。原MANIFEST\_SHA/REVISION\_SHA/history pin原样。 | 三份加载器及独立深层写入拒绝、字节view对照通过；当前数据均来自固定计划链，不自签approved。 |
| RR2：bind\_authority:218–220；check\_snapshot\_history:223–226；run:480–481 | 引导字节存只读上下文，初始collect后逐字比较，先于输出所有权与语义消费；history快照pin显式复核，不只假定引导时验过。 | 独立三份加载完成后追加换行都ERROR/authority\_changed\_during\_capture，输出目录未生成。RR2旧持存窗口未再误报PASS。 |
| 漂移：collect:192–211；run:502–510 | 结束collect独立读盘，重枚举规则集合、类型、依赖字节及历史成员；未复用引导/初始缓存填平结果。变化覆盖暂得PASS，异常为ERROR。 | 独立同时追加history换行和隐藏其它后缀规则，整体ERROR/inputs\_changed\_during\_run，并列出两类变化；定向覆盖三份元数据多个阶段。 |
| 原语义、义务与验收 | R1–R5和check\_overlay语义检查保留，原30个方法AST正文不变；更早来源拒绝仍配原生产语义函数负控。入口后像、8mdc、Seed/Session/Scope/编辑保护与强制渲染、构建、lint、浏览器/后端义务不改。 | 原账183项+9项overlay仍组合读取，49源行/59单元和174继承条目原样；机械检查不冒称新的独立产品测试。 |

## 3. 守卫失活校准审查

- **路径守卫：**现有测试在生产run/read\_overlay共享检查处禁用；本次另在拥有副本源码只关闭overlay\_location判断，真实CLI立即接纳同字节替代路径。该PASS是故意破坏状态，说明原拒绝判定能发现守卫丢失，不是修复产生的新误报。
- **消费指纹：**直接对生产read\_overlay隔离校准，只关闭消费hash核对后未批准解释能进入解析；另注入无关RuntimeError明确向上传播。此处不经整run，是为避免原历史/父指纹等价守卫遮蔽目标；层级标注与设计一致。
- **元数据初始绑定：**快照history pin和引导→view字节关系分别有精确拒绝断言；联合关闭两个等价守卫时，原历史换行反例产生错误PASS，判定器能检出保护失活。没有把另一层的拒绝当作被关闭守卫仍有效。
- **hash/解析共源：**源码变异只恢复第二次读盘解析，在实际读后换入同长度内容，解析值与已验字节对应值不等，正控oracle能检出；不是只搜索源码字符串。
- **结束观测：**用初始缓存代替结束新读的变异会漏掉持存变化，原ERROR判定能识别。无关异常单独为ERROR，不按预期负控成功计数。

上述现有两类14项方法本次实际重跑PASS、零skip；原完整44项与校准原件不改。独立路径源码变异及其它探针原始结果封装归档；未把故障注入测试称为所有真实并发窗口均验证。

## 4. 历史证据、范围及并行隔离

本次在原371件历史来源基础上，加入本轮RR设计/实施原件形成**439件只读保全输入、7个证据树**；这只是审查来源快照，不是新增运行时批准或第二份迁移台账。逐文件字节、树成员、全部实施归档及逐成员SHA均独立核对。固定manifest、plan、history清单与overlay原件没有因新Review更新，批准提案保留设计pending字段符合既定授权方式。

实施时记录的4处并行排除是contracts/api/schemas/retirement.schema.json、scripts/api\_gates/http\_resources.py、scripts/api\_gates/retirement.py、scripts/check\_api\_retirement.py；原D0/当时指纹及排除记录不改。它们不在267审计依赖、371历史或18设计来源中，也未被本轮验证器/专项测试/直接UI检查依赖导入。本次额外记录当前只读范围观察，不把旧排除记录当作并行任务当前完成状态，不还原、不清理、不提交这些文件。

本轮审查只增报告/生成MD、新审查证据和自己的双索引行。受审两份Python源码、全部入口/规则、旧设计/原始结果均保持；原267候选已与当前字节核对。本报告认可的是该工具子集，不声明完整工作树冻结。开发库仅读.tables，与先前表名清单比较；没有执行产品重启、Docker、安装或业务资源操作。

## 5. 实际命令、结果与复现

本轮只读preflight在探针和定向套件前PASS（run\_id=`db9e14bf-1161-4b63-aaa8-daf7e3fae63b`）。独立11项探针满足各自精确预期；当前实际CLI run\_id=`57c4ebc7-7e82-4620-b573-2cc129a37f44`，归档重放run\_id=`41633edd-b84c-49e3-98a1-c649cc5a9c4a`，两者输入267项及规范清单前后稳定，并与原候选相等。

```
.venv-py311/bin/python scripts/test_preflight.py --output-dir /private/tmp/cronpilot-rr-independent-review-preflight-20261123
.venv-py311/bin/python -m unittest tests.test_agent_rule_repair.TestOverlaySourceBinding tests.test_agent_rule_repair.TestAuthoritySnapshotConsistency -v
```

实际定向14项PASS、0skip，16.200秒；原始日志为targeted-14.log。这不是本轮重跑全部44项。复现preflight须换新空目录。独立探针脚本为reproduce-probes.log，它会创建本审查证据目录（须不存在）和自己的临时副本；在原仓库直接重复会拒绝覆盖，建议在拥有仓库副本将新证据目的地改为另一个新目录后运行。不要修改固定父项/pin或在真实根注入反例；不执行旧危险reproduce-audit.log。

证据：[11项独立探针摘要](evidence/agent-rule-rr1-rr2-independent-review-2026-11-23/probes.json) · [14项原始日志](evidence/agent-rule-rr1-rr2-independent-review-2026-11-23/targeted-14.log) · [探针原始归档/成员SHA](evidence/agent-rule-rr1-rr2-independent-review-2026-11-23/archive-index.json) · [义务/历史核对](evidence/agent-rule-rr1-rr2-independent-review-2026-11-23/mapping-preservation.json) · [审查差量隔离](evidence/agent-rule-rr1-rr2-independent-review-2026-11-23/scope-review.json) · [分层结果/文档验证](evidence/agent-rule-rr1-rr2-independent-review-2026-11-23/validation.json)。

本次未修复实现，不作新的修复七要素完成声明；前轮真实七要素继续保留在源设计§10。审查通过不授权commit或扩大验收。文档自身门禁、HTTP逐字一致与真实浏览器展示按独立层级记录，不用HTTP200代替工具或产品验收。

[Markdown 版](agent-rule-rr1-rr2-independent-review-2026-11-23.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
