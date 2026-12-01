# 测试与门禁精简 TS0 基线冻结与验收（2026-11-17）

> HTML 版：[test-and-gate-rationalization-ts0-2026-11-17.html](test-and-gate-rationalization-ts0-2026-11-17.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 测试与门禁精简 TS0 基线冻结与验收

rev.1 · 2026-11-17（Asia/Shanghai）· 依据：用户已明确确认的[正式设计rev.4](../design/test-and-gate-rationalization-design-2026-11-16.html)。**TS0已完成：原59项方法、断言/输入/fixture和副作用边界冻结，目标运行及旧错误/skip已分类；仅完成基线，不代表后续批次已实施或严格门禁已通过。**

本轮未修改产品、测试、门禁脚本、CI或依赖；未安装jq、未执行--tests、未删除重复步骤、未提交Git或操作远端。仅产生基线证据、报告/索引和设计实施状态记录。测试准备使用现有环境开关，未永久修复已发现的默认隔离缺口。

## 版本记录

rev.1：冻结当前脏工作区的原件，保留初探、首轮、连接审计错误及安全环境复测，不拼接为同一环境全量。开发库表清单前后一致，但字节发生漂移，不能宣称全库原样保全；执行偏差与处置见§5。

## 1. TS0准入与冻结出口

| 项目 | 实际结果 | 边界 |
| --- | --- | --- |
| 授权 | 用户明确确认rev.4，并指定先从TS0开始 | 不以技术评审报告替代用户确认；后续批次仍按各自准入执行。 |
| 源码 | 只读preflight通过；归档450个源码/规范/原设计与映射成员，另补1个Vue消费者输入；合计451个成员逐项SHA回读通过 | 来自脏工作区HEAD 764a3ad117eb0cff4335eb4bb843144d949937f7；不将HEAD替代实际工作字节；不归档conf.ini、开发DB、用户日志、.git或虚拟环境。 |
| 原方法 | 59个原ID AST定位存在，59个在最终目标基线中普通成功 | 逐ID冻结当前行、方法源码、断言/subTest表达式及class helper/fixture引用；完整文件一并保全，不能只凭59行存在就签收未来合并。 |
| 输入/副作用 | 77个断言/subTest表达式定位；14个时间方法类型/字面量、Metrics程序及两项变异、theme/sidebar隐含投影由原文件与方法源码冻结 | 见contract-freeze.json；只读冻结不是重写算法或批准下线。未列方法保持保护。 |
| 条件集合 | 45项条件方法与当前类/方法装饰器逐ID相等；行为18项及文档20项集合重新展开核对 | 45是静态集合，不是本轮skip数；HTTP11未请求实际服务验证。 |
| 当前数量 | 测试文件顶层类内AST方法声明1502；最终所选独立方法244 | AST不是动态生成、继承、load\_tests或运行时覆盖总量；不拿声明数评价全仓实际覆盖。 |
| 并行变动 | 测试前后相关源码字节、模式与HEAD一致，450个归档成员在文档状态更新前校验一致 | 后续每批准入还须重查当前字节，不能用本次归档覆盖并行修改。 |

## 2. 最终签收采样：逐范围原生结果

Python 3.11.4；Flask 2.3.3、SQLAlchemy 2.0.36；SKIP\_INTEGRATION=1。采用现有unittest测试载荷加仓库外临时观察器，不是新严格执行器。观察器保留预期/实际方法、普通成功、skip/failure/error、子用例事件、wall time与实际Popen次数。连接审计拒绝本轮父进程的非内存SQLite目标；TS3b需在进程启动前设置TEST\_DATABASE\_URL=sqlite:///:memory:及CRONPILOT\_SCHEDULER\_ENABLED=false，其余组使用原受控fixture。

| 范围 | 预期/启动 | 普通成功 | skip | failure/error | wall秒 | Popen | 分类 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TS1 | 23 | 23 | 0 | 0/0 | 21.844 | 0 | 当前受控环境普通成功；非后续新契约签收 |
| TS2a\_TS3a | 72 | 72 | 0 | 0/0 | 0.740 | 0 | 当前受控环境普通成功；非后续新契约签收 |
| TS2b | 46 | 46 | 0 | 0/0 | 0.190 | 0 | 当前受控环境普通成功；非后续新契约签收 |
| TS2c | 13 | 13 | 0 | 0/0 | 0.898 | 7 | 当前受控环境普通成功；非后续新契约签收 |
| TS3b | 19 | 19 | 0 | 0/0 | 4.371 | 0 | 当前受控环境普通成功；非后续新契约签收 |
| TS4\_behavior | 18 | 5 | 13 | 0/0 | 0.298 | 2 | 基线观察完整；严格所选范围未满足（jq缺失） |
| TS4\_doc | 20 | 20 | 0 | 0/0 | 1.862 | 1 | 当前受控环境普通成功；非后续新契约签收 |
| TS5a | 33 | 33 | 0 | 0/0 | 0.008 | 0 | 当前受控环境普通成功；非后续新契约签收 |

最终采样合计244个唯一方法，231普通成功、13 skip、0 failure/error；59个映射方法全部普通成功。13个skip均属于ReleasePublishExecutionTest且原因为jq缺失，不能借原生suite的成功状态把TS4行为范围标成通过。doc20的原生成功也不等于尚不存在的严格CLI已通过。原UI契约扫描与旧按钮扫描各执行一次，均退出0。

所有raw方法ID及真实skip原因在归档观察JSON中；本次未执行同源全量discovery（保留至后续最终复核），未执行完整JS/HTTP/browser/visual门禁或真实后端验收。行为组中的既有Node/图像负控有实际执行，不外推为完整前端/视觉验收。

## 3. 成本与后续准入

Metrics模块本次wall约0.898秒，实测Popen 7次：五个普通fallback程序各一次，独立删除导出/损坏方法的两个变异各一次。TS2c未来必须保全这些参数、导出与操作链，并独立复核7→3启动数；本次不提前修改或承诺全仓提速。TS1约21.844秒，计时包含加载和fixture；不因它较慢就削减角色/路径保护。

本轮最终采用每组一次串行样本，原初探与审计前结果、两次受保护的持久化目标拒绝单独保留，不计入最终244个唯一方法。原始记录确有重复执行，不能将244说成整个会话总执行次数；目的分别是补齐完整控制台证据与隔离核验，不是多轮性能压测。后续TS2c比较才按批准要求做同环境少量重复中位数。

| 后续批次 | 必须满足的原准入 |
| --- | --- |
| TS1 | 重查两模块及渲染依赖当前字节；新增精确正向身份与目标负控；目标角色真实POST登录/浏览器证据。本次原弱断言通过不代替修强。 |
| TS2a/b/c | 按59项台账保全旧输入、类型、精确值、副作用；只跑对应目标模块与受影响集成，不借基线去改其他保护。TS2b仍可选。 |
| TS3a/b | 消费者证明后才退役；theme/sidebar投影保持；真实路由/角色验证继续必要。凡使用当前smoke测试，须保持已证明的内存URI、关闭scheduler及连接前核对，不能使用有风险的默认准备方式。 |
| TS4 | 准备既有jq工具后，在未来真实严格分支验18/20全部普通成功以及E01—E12/清理子例；本轮没安装工具或实施入口。 |
| TS5a/b | 原扫描基线不代替共享实现校准；无远端对应事件/源码/必需阻断证据，TS5b仍NOT\_RUN并保留旧步骤。 |
| TS6 | 按实际完成批次汇总，保留全量发现及原发布义务；不得把TS0标成全项目完成。 |

## 4. 原始证据与复验

[原始源码归档](evidence/test-and-gate-rationalization-ts0-2026-11-17/baseline-sources.tar.gz)、[450个成员SHA](evidence/test-and-gate-rationalization-ts0-2026-11-17/baseline-source-manifest.json)、[59项原断言/输入与副作用冻结](evidence/test-and-gate-rationalization-ts0-2026-11-17/contract-freeze.json)、[分组计数、skip及成本摘要](evidence/test-and-gate-rationalization-ts0-2026-11-17/baseline-summary.json)、[命令、控制台、方法观察、初探/拒绝记录和采集脚本](evidence/test-and-gate-rationalization-ts0-2026-11-17/raw-baseline.tar.gz)、[原始产物逐成员SHA](evidence/test-and-gate-rationalization-ts0-2026-11-17/raw-baseline-manifest.json)、[资源前置](evidence/test-and-gate-rationalization-ts0-2026-11-17/resource-before.json)与[资源后置](evidence/test-and-gate-rationalization-ts0-2026-11-17/resource-after.json)。原始产物先生成于/private/tmp，归档后逐成员回读核验；没有原始测试输出散落doc树。

每组实际命令、返回码和TS3b额外环境在raw-baseline.tar.gz的command-executions.json；方法集合/诊断在各组observation.json；stderr与stdout在console日志。采集工具为本次仓库外观察器，不登记为新产品门禁。第三方可先逐成员复算SHA，再对照contract-freeze中的旧ID、原表达式与方法结果；重跑须使用新/空证据目录和明确的内存/关闭调度器环境，不能直接重放未准备的默认smoke。

现有preflight根集合不含frontend；本批另对实际消费者CronFormValidator.vue定向冻结1个原件，见[补充输入归档](evidence/test-and-gate-rationalization-ts0-2026-11-17/supplementary-inputs.tar.gz)与[SHA清单](evidence/test-and-gate-rationalization-ts0-2026-11-17/supplementary-inputs-manifest.json)。冻结后只重跑受影响TS4行为组，仍为18启动/5成功/13缺jq跳过；未修改全局指纹算法。最终分组表采用该次wall time。

## 5. 执行偏差复盘与资源边界

| 要素 | 事实与处理 |
| --- | --- |
| 定位 | 开发库前后SHA变化，表清单一致。连接审计定位到test\_real\_smoke\_observes\_every\_declared\_scenario\_once→\_run\_internal\_smoke→create\_app(testing)→scheduler.start→持久化jobstore；只关闭scheduler后，又在业务库连接前发现默认data-test.sqlite。 |
| 根因 | 现有配置中scheduler默认开启且jobstore URL与testing业务URI独立；TestingConfig在模块导入时读取环境，smoke后置赋值过晚。本轮最初只读了业务内存URI与测试fixture，没有在运行前完整追踪app工厂、scheduler和配置导入时机。 |
| 测试/验证漏洞 | 只读preflight明确不验证资源；最初按内存业务URI推定全链路隔离，缺少SQLite连接目标证据。原生测试PASS掩盖了持久化初始化副作用。 |
| 处置（无产品修复） | 停止默认路径；在测试进程内增加连接前拒绝非内存目标的临时观察措施；仅在受影响组进程启动前设置现有TEST\_DATABASE\_URL与关闭scheduler开关，再复测。没有修改生产/测试代码，没有还原或手工写开发库，没有停止外部服务。 |
| 防护验证 | 两条持久化目标均被连接前拒绝并产生ERROR证据；最终准备后的TS3b 19/19成功，仅记录:memory:。其余最终组父进程SQLite连接记录也均为内存；子进程Metrics/文档工具按冻结源码核对，不假称父进程审计覆盖外部或所有子进程。 |
| 同类排查 | 核对本次所有目标组fixture和actual Popen拥有者，确认正常组为内存/纯函数/临时文件场景；不外推为全仓默认测试已安全。现有默认smoke准备缺陷仍未永久修复，后续修复需遵守单独授权范围。 |
| 预防落点 | 新增可复验措施已保存在raw-baseline.tar.gz的capture-observe.py：SQLite连接事件记录并在非内存目标连接前拒绝；command-executions.json明确TS3b导入前环境。后续批次使用相同资源准入核对，不能复用未准备的默认命令；持久化产品守卫/全仓治理不在本批实现。 |

**数据保全限制：**首次未加连接保护的运行可能参与开发jobstore字节变化；期间也观察到其他5001服务进程，无法把完整字节漂移唯一归因。未保留业务库前置内容副本，不能逐页复原或宣称全库字节未变。已确认开发库表清单保持，后续受保护采样不连接持久化目标；不以表清单正常代替数据完整性证明。该限制明确保留，不悄悄覆盖初始SHA。

## 6. 本批签收与当前状态

**TS0冻结出口满足：**59项原ID与原保护可定位，输入/fixture/副作用已保全；450个源码成员及原始产物归档核验通过，目标现有错误与skip已如实分类。TS0的PASS仅指冻结与基线记录完成，不代表旧默认隔离缺陷已修复、TS4已严格通过或后续批次已完成。

文档/索引/同步/链接/术语/pending、自测、归档及源码无漂移的最新命令结果见[delivery-checks.json](evidence/test-and-gate-rationalization-ts0-2026-11-17/delivery-checks.json)。纯测试观察与文档变更保留现有服务状态，无重启。后续按原批准入继续；若自身输入变化，只重核受影响批次。

[Markdown版](test-and-gate-rationalization-ts0-2026-11-17.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
