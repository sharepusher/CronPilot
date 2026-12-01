# API门禁rev.2最小修复方案独立评审

> HTML 版：[api-gates-rev2-minimal-repair-independent-review-2026-11-30.html](api-gates-rev2-minimal-repair-independent-review-2026-11-30.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# API门禁rev.2最小修复方案独立评审

rev.1 · 2026-11-30 · 评审对象：[正式设计rev.2 §10及§6](../design/api-gates-automation-design-2026-11-23.html#two-findings-minimal-repair)。**结论：1项P1、1项P2，建议修订后再确认实施。**F2核心实现方向与主要验收充分，不要求增加通用机制。本轮仅评审，未改设计稿、实现、测试、依赖或CI。

## 版本记录

rev.1（2026-11-30）：完成修改范围、四版本依赖和线程隔离验收的独立评审；区分已知依赖阻塞、必要接线遗漏与非阻断覆盖说明。

## 1. 范围、独立性与执行状态

用户原文：“对 rev.2 最小修复方案进行独立评审，重点检查修改范围是否最小、四版本依赖兼容性及线程日志隔离的验收是否充分，严格按当前工作方式落库，先不要实施。”本轮由**未参与方案编写的独立子代理**进行只读评审，主代理复核元数据/源码定位及持久化结果；未将方案作者自评冒称独立结论，也未调用专用Bugbot服务。

评审起点HEAD为a811d764a3a21081deaea4854663a4c632a21fd1，源HTML SHA256为`6527d3bae77259ce1e4e0beafc43fd436ae1e26213ce1c3d8423a7567398b98f`；对应未提交设计、上轮审查及其它文档差量均保留。源HTML/MD前像、逐文件起点和元数据原件在本轮证据归档中。定位行号均取该SHA的HTML，未来改稿后应按锚点/段落重新定位。

本评审状态：已完成独立分析与证据核对，文档交付结果见§7；无待实施动作。两项发现尚未修改，rev.2仍待确认，源设计中的实施状态没有被本评审改签。建议只描述下一次修订的必要差量，不自动授权修订或实施。归属仅本报告HTML/生成MD、双索引新增条目与本轮证据；不建新的实现状态台账。

读取了现行AGENTS/project/testing/documentation规则、rev.2、unit workflow、两个requirements、实际API测试消费者、http\_resources/http\_contract、smoke隔离实现及回归、Request ID日志路径和tests/README。只读取已安装分发元数据和源文件，不安装包、不导入应用连接资源、不启动服务/容器、不运行全量或本批实现验收、不连接GitHub、不提交推送。按当前P-E2/T04，对具体假设检查证据，不重跑上轮缺陷复现或历史完整unit。

## 2. 可行动的评审发现

| 优先级/编号 | 源设计定位 | 问题与最小建议 |
| --- | --- | --- |
| P1 / R1 | §10.3 L67、§10.5 L84、A1 L90及风险L100 | 现有core精确pin已使3.8/3.9安装不可达，却把四版本M1成功作为M2进入前提。应明确既有阻塞和独立归属，并解耦局部F2实施顺序；完整四版本签收继续阻断，不静默降级。 |
| P2 / R2 | §10.3 L66、范围L74及L81 | 新增requirements-api-gates.txt为job输入，却冻结旧paths，漏掉后续仅依赖文件变更触发。应在现有push/PR paths各加该精确路径，配置回归同时校验，不新建workflow。 |

### R1 · 四版本兼容性已有确定反例，M1→M2不可达

**事实：**requirements-core.txt:26/28/29精确固定apispec6.10.0、flask-marshmallow1.5.0、marshmallow4.3.0；本轮读取这些**相同版本**的METADATA，Requires-Python均为`>=3.10`。webargs8.7.1（第30行）要求`>=3.9`，另排除3.8。正常遵守Requires-Python的安装器不能在3.8/3.9满足上述固定core；这不需要反复联网安装才能识别。

| 实际读取的包/版本 | Requires-Python | 3.8 | 3.9 | 3.10/3.11 |
| --- | --- | --- | --- | --- |
| apispec 6.10.0；flask-marshmallow 1.5.0；marshmallow 4.3.0 | >=3.10 | 不满足 | 不满足 | 满足该字段 |
| webargs 8.7.1 | >=3.9 | 不满足 | 满足该字段 | 满足该字段 |
| openapi-spec-validator 0.7.2；openapi-schema-validator 0.6.3 | >=3.8.0,<4.0.0 | 满足该字段 | 满足该字段 | 满足该字段 |
| jsonschema 4.23.0 | >=3.8 | 满足该字段 | 满足该字段 | 满足该字段 |

这里“满足该字段”仅是元数据约束判断，**不是解析、安装、pip check或测试PASS**。没有证明3.10/3.11的完整依赖闭包可安装，也不能用本机3.11已装的某个传递包不支持3.8推断API三个直接pin无解：安装器可在允许区间选择其它版本。记录了元数据文件来源、内容SHA和字段，不引用网络最新版本推断当前pin。

**设计影响：**rev.2已经提醒“元数据不等于安装成功”和“若现有core另有失败则停”，这些边界是正确的；缺口在于目前已有确定反例，却仍把它当未来未知风险，并要求M1四版本成功后才进入独立M2。设计的“不改core pin/不缩矩阵”与这一阶段门槛共同使F2无法进入；不是本次API三包导致Python不兼容，也不应将既有core问题全算成新修复范围。

**最小修订建议：**在原§6/10.3/10.5/A1明确3.8、3.9为已知core前置阻塞，并给出由后续独立确认处理的归属。可用解释器的F1接线验证与F2日志局部修复应允许按各自批准范围独立推进；若用户选择保持严格串行，就明确整个方案当前停在前置，不能暗示两项均可开始。保留3.8–3.11四格及相应完整签收阻断，不能把暂不能执行的两格改成PASS/豁免。改变core pin或项目支持版本需要单独确定范围，不是本次顺手修复建议。

**证据与复核：**归档dependency-metadata.log记录精确版本和约束，七份\*.metadata.log是本机分发原文件，workspace-before.json及设计前像绑定审查输入。第三方可用`importlib.metadata.distribution`读取相同版本的Requires-Python并与两个requirements对照。未执行pip install，不冒称真实安装失败原生日志。

### R2 · 补安装却遗漏新增输入的CI触发接线

**事实：**当前.github/workflows/unit-tests.yml的push.paths（L6–20）及pull\_request.paths（L22–36）都有requirements-core.txt/requirements-test-browser.txt，却均没有requirements-api-gates.txt。源设计L66/74/81又要求触发/过滤保持不变。首次更改workflow本身会触发unit，但不能保证后续依赖变更触发。

**具体反例：**后续PR仅修改requirements-api-gates.txt中的一个有效依赖行或pin，新增安装命令的真实输入与解析结果已变，然而两个事件paths均不匹配，unit workflow不会因这份文件启动。静态“命令包含-r requirements-api-gates.txt”回归照样可通过，CI闭环仍有遗漏。这是新增输入的必要接线，不是要求全仓取消paths过滤。

**最小修订建议：**在原workflow的push.paths及pull\_request.paths各加一行该精确路径；同步§10.3/10.4/明确不做中的窄范围描述，允许此必要接线。原有配置回归同时验证安装消费和两个事件过滤，保持其他触发条件、矩阵、required结果和上传不变。无需新增workflow、依赖解析器或取消所有paths；不会扩大生产变更范围。证据为归档workflow-input-check.log中的实际源码和零匹配核对，未查询或触发远端Actions。

## 3. 修改范围是否最小

**总体判断：**F1沿已有job补装现有requirements，F2仅包装拥有服务的Thread target，均比独立平台、发现集合拆分、复制整套Flask Context或改变全局handler更局部。README/依赖用途说明/原测试模块/正式设计/双索引的配套差量合理；没有依据要求新建runner、通用协议、审批机制或改业务接口。

“最小”不能机械理解为完全不改触发过滤：R2两行属于补齐新增输入的最低闭环。R1也不意味着应把大规模依赖迁移并入本批；最小处理先是明确已知阻塞和批次关系，保留完整签收边界。对其它core历史兼容、生产日志、API Response旧修复、版本/发布事实漂移及历史证据均不顺手修复。

`pip check`覆盖新venv的完整已安装集合，不仅API三个包；在无system-site-packages、只安装明确两文件的前提下是合理的一致性检查。本轮未发现可证实的新增干净闭包冲突，不将当前散装开发环境的额外包差异当作方案缺陷；也不为避免失败删除此检查。安装元数据和真实解析/安装始终分开。

## 4. 线程日志隔离与验收是否充分

**核心方案可接受：**在\_make\_test\_app有效范围内捕获\_SMOKE\_ACTIVE布尔值，在线程自己的context执行set与finally reset，只运行同一个serve\_forever；当前server为threaded=False，因此请求与业务日志都在这个拥有线程。外层smoke的callHandlers拦截范围持续到shutdown/join后才退出，生命周期匹配。没有理由扩大共享smoke接口，或复制Flask请求/Session/其它ContextVar；同线程Token恢复要求正确。

| 验收面 | 独立判断 |
| --- | --- |
| A3真实HTTP正控 | 200且errcode=0、实际业务调用观察、内部业务完成日志/明确哨兵零外泄，能够防止“根本未请求”假通过。实施时需确保INFO事件实际可达，并等待响应/日志观察完成；不应mock掉业务logger。 |
| A3无关线程/handler | 独立线程Event同步写入且恰好收到、同handler退出后仍可写及root/子logger恢复，可检出全局静默或关闭外部handler的错误修复。受控拥有文件/内存handler避免触碰开发日志。 |
| A4失活负控 | 临时拥有副本仅撤去新标记设置/恢复，仍走真实请求与同一零泄漏断言，必须由目标日志导致FAIL；无关异常、启动错误、timeout或skip不能冒充检出。该负控针对原泄漏根因，充分且不需要通用变异平台。 |
| A4异常传播/退出 | service body精确RuntimeError发生在调用者主线程，能证明其finally会shutdown/join、socket关闭、dispatcher/handler/level恢复及原异常传播。这覆盖的是拥有服务退出，不是serve\_forever自身异常。 |
| A5–A7上层 | 共享隔离回归、实际API场景完整HTTP、默认unit四版本和README规定的unit/js/http/browser保留现行义务；不同层不代签。不因最小实现删除必需检查，也不新增真实MySQL/Redis/部署/产品重启。四版本可达性按R1明确处理。 |

**C1 · 非阻断边界澄清建议：**A4不直接观察服务线程Token恢复，也不覆盖target异常；建议表述准确并在实现逐行Review确认同线程finally reset。专用Thread结束后不复用，单独漏reset只把标记留在即将销毁的线程context，对独立线程/后续请求没有已证明的可观察影响；因此不为“必须单独检出漏reset”新增阻断门禁。若维护者希望覆盖target finally，可局部将serve\_forever换成受控抛异常函数，在包装外同线程捕获并读取context前后值；这只是局部补充，不应长成新执行框架。本轮没有编写该测试或方案实现。

## 5. 建议的确认边界

1. 先在原设计明确R1已知阻塞及其与M2的关系；不转成默认升级core、缩Python支持或放行未验四格。
2. 补R2的两个事件精确路径与相应配置回归要求；其余现有范围保持。
3. C1只澄清A4的异常来源和证据边界。保留原F2布尔隔离方案、真实socket/外部线程正控/目标失活回归，不加通用机制。
4. 修订稿另行获得明确确认后才实施；本轮审查结论不是设计修订或实施授权，未更改源rev.2或其待确认状态。

## 6. 证据、可重复性与限制

[本轮只读原件与分析记录](evidence/api-gates-rev2-minimal-repair-independent-review-2026-11-30/review-originals.tar.gz) · [归档及逐成员SHA](evidence/api-gates-rev2-minimal-repair-independent-review-2026-11-30/manifest.json)。包含源HTML/MD前像、起点工作区SHA、workflow源码、已安装元数据原件/提取结果、预检及独立代理分析记录；分析记录明确不是原始测试stdout。归档成员回读SHA相符，未改原有审查、设计或历史证据。

可复核入口：`git status --short`、`nl -ba requirements-core.txt`、`nl -ba .github/workflows/unit-tests.yml`及`importlib.metadata.distribution`。元数据属于已安装对应版本的本地原件，不声称已检查包索引全历史或重新解析全部传递版本。本轮没有新的socket、四版本安装、unit、浏览器、Actions或部署验收；已知file协议浏览器策略限制不重试、不换工具绕过。

本次预检run\_id为1865d9d6-65a2-4367-9a41-47e51191e2f3，PASS仅证明源码/已安装元数据可读取，不证明资源目标或方案实施通过。未针对旧设计生成新运行、未复活旧CLI/pin准入器、未为审查做大规模重跑。

## 7. 本轮文档交付验证

2026-11-30实际结果：HTML/MD同步、索引完整性（497份HTML）、链接（3911引用、0断链）、术语、pending、索引4项回归及git diff --check均退出0；HTML/MD本地文件存在。沿已知file协议浏览器策略限制，没有重新尝试或声称浏览器可见验收。源设计HTML/MD与本轮输入逐字节一致、实现文件未改；检查期间观察到两份无关并行文档变化，未接管、还原或纳入本评审改动。仅文档交付检查通过，四版本安装与实现验收仍未运行。

本轮是独立审查与新评审文档创建，未修正源设计或实现，所以不虚构“修复完成”的七要素复盘。R1/R2已提供定位、因果、反例、最小建议与证据；若后续获批修复，仍按P09补实际最小修复、防护结果、同类排查及新增预防措施。

[Markdown 版](api-gates-rev2-minimal-repair-independent-review-2026-11-30.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
