# Agent规则五项修复独立审查 rev.1（2026-11-23）

> HTML 版：[agent-rule-five-findings-independent-review-2026-11-23.html](agent-rule-five-findings-independent-review-2026-11-23.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Agent规则五项修复独立审查

rev.1 · 2026-11-23 · 状态：审查完成，存在2项P2；不建议无条件验收。

**本轮边界：**只审查与记录建议；不修改现行规则、验证器、测试、增量勘误或旧证据，不commit。独立性指重新对照原源、当前正文、候选归档并设计独立反例；未调用外部Bugbot/安全代理，不把实施自查日志当独立结论。

## 版本记录

| 版本 | 日期 | 变更 |
| --- | --- | --- |
| rev.1 | 2026-11-23 | 首次独立审查：逐源映射、规范完整性、候选/工作区差异及T-EDIT阻断；新增RV1/RV2两项P2，未实施处理建议。 |

## 审查交付契约

| 对象/传输 | 调用方/认证边界 | 唯一性责任 | 缺失/非法行为 | 结果/日志关联 | 浏览器与文档交付 |
| --- | --- | --- | --- | --- | --- |
| 旧源/原迁移账/增量勘误，文件读取 | Reviewer，仓库读权限；无业务账号 | 原迁移账与已归档证据继续原字节 | 不通过重算父指纹或改旧结果解决差异 | 独立源行/正文核对及review-input指纹 | 本报告HTML/生成MD和双索引 |
| 真实CLI反例与函数IO注入 | 拥有临时目录，非开发/生产目标 | 每例恢复148文件归档到独立副本；输出新空且在仓库外 | 不在真实根清空入口或新增探针规则 | probes.json摘要；完整原件归档及逐成员SHA | 明确区分CLI与函数注入；不代签产品浏览器 |
| 当前工作区直接CLI | 只读规则/历史；输出仓库外 | 不豁免T-EDIT，不擅自重置并行追加 | 当前FAIL原样保留，不能记为整合PASS | 新run\_id、实际退出码/原因、输入指纹 | 报告页面实际打开，HTML/MD URL成对核验 |

## 1. 审查结论

**暂不建议无条件验收R1–R5整批修复；新增2项P2，集中在R4验证器的范围与来源集合保证。**未发现现有R1/R2/R3/R5规则正文遗漏已核对的原强制义务；增量勘误与实际目标正文匹配。但工具可以在入口清空或规范输入未经批准变化时误报PASS，因此既有16项通过不足以证明A0/A4范围保证完整。当前整合工作区仍是FAIL，隔离候选通过仅按它的原始捕获范围成立。

证据：[发现清单](evidence/agent-rule-five-findings-independent-review-2026-11-23/findings.json) · [6项独立探针摘要](evidence/agent-rule-five-findings-independent-review-2026-11-23/probes.json) · [独立映射/范围核对](evidence/agent-rule-five-findings-independent-review-2026-11-23/mapping-and-scope.json) · [原始输出归档索引](evidence/agent-rule-five-findings-independent-review-2026-11-23/archive-index.json)。本报告不重签旧结果，也不据此自动开始修复。

## RV1 / P2：AGENTS与测试入口没有批准差量检查，清空仍可PASS

**定位：**`scripts/verify_agent_rule_repair.py:211–215`。

APPROVED含两个非mdc入口，但audit直接continue；run仅记录其当前指纹，不与B0批准的追加差量比较。真实CLI负控分别将AGENTS.md、tests/README.md置空，均退出0/PASS，未修改overlay或任何规则正文。这允许入口边界、专项触发或强制验收操作入口丢失后仍签范围PASS。

**处理建议：**对两个入口建立可追溯的批准差量核对；保留B0原文，仅接受本轮明确追加/修改。合法追加正控、清空/无关段落删改负控必须进入实际CLI回归。并行README段落作为独立待审变化记录，不能靠忽略整个文件放行。

## RV2 / P2：规范输入集合未固定，未知规则及运行中新文件可漏检

**定位：**`scripts/verify_agent_rule_repair.py:269–275`。

开始时glob到的mdc只加入当前指纹，不与批准文件清单比较；结束时只复算原paths，未重新枚举。真实CLI在新alwaysApply规则含“可跳过既有强制验收”的负控下仍PASS；对真实run/audit边界进行确定性文件IO注入，audit后新增mdc也PASS且不在inputs\_after。后一个是函数/真实IO注入，不冒称CLI并发试验。未知规范/输入集合漂移没有按设计阻断。

**处理建议：**固定批准规范文件集合，未批准新增/删除/重命名先FAIL；运行结束重新枚举集合与内容，任何变化ERROR。补实际CLI新增文件反例及真实边界集合漂移校准。不能将T-EDIT加入通配豁免，也不能以source“已全部在glob”替代范围批准。

## 2. 增量勘误与强制义务核对

| 发现 | 原源与当前落点 | 核对内容 | 结论 |
| --- | --- | --- | --- |
| R1 | 旧AGENTS:50、旧project:302–314 → project P17（当前203起） | 重命名/filter/模板语法/其它渲染链路并集、必须执行、完整GET/POST/API/错误路径、无500与数量来源均保留；浏览器/受限角色、双后端等原适用最低验收未被代签。 | 正文与映射一致；规则恢复可认可。 |
| R2 | 旧project:514–522、format:34–39 → F02（66起）/F02-BUILD（74起） | 颜色禁令、语义变量/定义顺序、check与CI阻断、报告/mapping/csv、Vue build、源码/产物同提交及CI均可在真实正文定位。F02-BUILD同级紧邻，不再藏于F14。 | 正文与增量落点一致；构建子义务没有仅映射到F02。 |
| R3 | 旧project:286–301 → P16（130起） | 旧Simpleboot风格保留；Redesign执行Mockup/作用域/UI契约并拒绝旧class；其它交互、排序、页面对比与角色约束未改。 | 未削弱现有UI门禁；产品浏览器未因样本探针被代签。 |
| R4 | 新verify\_agent\_rule\_repair.py及16项回归 | 新空输出、历史树拒写、排他所有权与错误处理已有实际防护；旧危险脚本原件保留且现行入口已警告。 | 存在RV1/RV2；不能因16项通过宣布来源范围完整。 |
| R5 | AGENTS:145/207、project:485–493、backend:255–262 → B-LINT/B22/B-AJAX/T02 | B-LINT与B22正文保留；T02只留触发，B-AJAX保留错误url禁止、表单数据丢失原因、原两views文件自检及顶部非提交资源守卫例外。 | 公共/独有义务分拆合理；未发现上述规范重复全文仍多处展开。 |

独立逐条检查父账SHA、源快照、源段/源行、目标文件/真实正文SHA与摘录：9项变更覆盖49个非空源行、59个核对单元（含标题/上下文），与原账183条组合后174条继续继承。不能把59计作59个独立产品测试，也不能把全文SHA相等当作天然语义证明；上表为重新阅读后人工判断。

132项immutable文件逐一与原设计清单相等，两套旧证据树、原迁移账、旧脚本与旧报告未被本轮实施改写。本轮审查也保护这些原件及全部修复证据。

## 3. 隔离候选与当前工作区

核对owned-candidate.tar.gz逐成员原字节及本轮当前工作区：**捕获的148个文件内，差异仅两处**。这是规则审计子集，包含原证据与验证器依赖，不是2616文件完整工作树；未捕获的产品/其它任务文件不能推断相等。新验证器与测试源码与候选一致。

| 路径 | 差异 | 处理边界 |
| --- | --- | --- |
| .cursor/rules/cronpilot-testing.mdc | 当前T-EDIT在原编辑保护文本后追加三项P2防护；候选未含该追加。 | 旧义务没有被该追加删除；不能为通过复验删追加或忽略该节。 |
| tests/README.md | 当前额外含接口门禁组件与三项P2资源防护两节；候选仅含本轮规则复验入口追加。 | 并行内容原样保留；对两节真实性/完成度不作代签。 |

差异原文分别落[规则差异](evidence/agent-rule-five-findings-independent-review-2026-11-23/.cursor__rules__cronpilot-testing.mdc.candidate-vs-current.log)和[README差异](evidence/agent-rule-five-findings-independent-review-2026-11-23/tests__README.md.candidate-vs-current.log)。原完整16项运行作为可追溯旧候选证据保留，未机械重跑相同套件凑绿；本轮新增独立反例直接显示它的覆盖缺口。

## 4. T-EDIT阻断的判断及处理建议

本轮在当前真实工作区用新空输出再执行一次只读CLI：退出1，`FAIL / unapproved_section_changed:T-EDIT`，run\_id=`78a2a906-2b35-43bc-a28c-2ef51bff4a87`。原因是验证器按B0比较非EDITABLE节，T-EDIT不属于本次批准修改章节；这是范围守卫的保守拒绝，并不证明T-EDIT正文有缺陷。删除追加、把T-EDIT加入全局豁免或无条件允许append，都不是合格处理。

1. 先保留本报告两项P2与现有阻断，不把本轮148文件子集PASS升级为当前整合工作区PASS。
2. 补RV1/RV2的正式修订设计和验收反例，经用户确认后实施。对入口批准差量、规范文件集合及运行中集合变化做精确核对；不减现有测试/验收。
3. 单独核实并行T-EDIT与README两节的源设计、授权、实际实现/验收和适用范围，明确其与本轮规则无冲突后，再经明确确认形成新的整合候选起点。
4. 整合批准以新的显式增量记录绑定候选清单SHA、并行源/证据与覆盖关系；不得改写原migration、原source-baseline、旧PASS/FAIL或历史归档。若需要调整复验入口支持此记录，须纳入修订设计，不能临时改常量绕过。
5. 在包含两项修补和已确认并行追加的同一候选上执行完整专项及新增负控、相应文档检查，保留首轮失败；产品/真后端/浏览器等按实际触发执行，不为本次规则审查盲目运行产品全量。

## 5. 独立探针、复现与声明

| 探针 | 真实观察 | 审查含义 |
| --- | --- | --- |
| 基线候选CLI | PASS / 0 | 正控有效，后续负控均从同一原字节归档另建副本。 |
| AGENTS清空；README清空 | 各自PASS / 0 | RV1误报通过；真实入口与当前仓库完全未改。 |
| 新增未登记mdc | PASS / 0 | RV2：未知规范文件未阻断。 |
| audit后新增规则文件 | PASS / 0，inputs\_after缺该文件 | RV2：实际函数/真实IO确定性注入；不是CLI并发验收。 |
| 当前工作区直接CLI | FAIL / 1，T-EDIT | 来源阻断确实存在，本报告未放宽或消除。 |

复现脚本为新审查证据中的reproduce-probes.log，所有探针修改均只在新建拥有临时副本。原始完整输出归档为independent-probes.tar.gz，逐成员SHA已复核。可用下列命令在另一个新空输出目录复现；不要指定已有输出，禁止运行旧reproduce-audit.log：

```
.venv-py311/bin/python - --source-root /Users/summer/projects/opensource/CronPilot --output-dir /private/tmp/cronpilot-rule-repair-review-next-new-empty < doc/qa/evidence/agent-rule-five-findings-independent-review-2026-11-23/reproduce-probes.log
```

本报告是源文件审查和窄CLI/文件边界探针，不代签产品smoke、浏览器角色、MySQL/Redis、部署或Hook宿主。未修改被审查实现，无“修复完成”或修复七要素冒签；处理建议尚未实施。文档自身检查与URL/浏览器结果见[validation.json](evidence/agent-rule-five-findings-independent-review-2026-11-23/validation.json)。

[Markdown 版](agent-rule-five-findings-independent-review-2026-11-23.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
