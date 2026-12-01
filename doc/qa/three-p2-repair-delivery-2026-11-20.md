# 三项P2分批修复、验证与复盘（2026-11-20）

> HTML 版：[three-p2-repair-delivery-2026-11-20.html](three-p2-repair-delivery-2026-11-20.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 三项P2分批修复、验证与复盘

rev.2 · 2026-11-24 · 按用户已确认[设计rev.1](../design/three-p2-repair-design-2026-11-20.html)实施；未commit。**三项修复已有专项通过证据；完整验收被范围外发现模式校准测试阻断，未整体签收。**

## 版本记录

rev.2：记录最终稳定门禁及唯一失败、范围外一行测试补充设计，未冒称全部通过。rev.1：逐批追加实际验证与七要素复盘；没有执行的场景不得标PASS。

## B0 · 范围与授权

仅本轮smoke、资源清理、取消控制器及其验证工具/测试/文档；不改app产品字节、业务契约pin或冻结历史证据。[授权与输入指纹](evidence/three-p2-repair-implementation-2026-11-20/authorization.json)；执行前已用AST核对大文件函数/类插入作用域。

## B1 · 日志隔离 · PASS

实际执行：python -m unittest tests.test\_smoke\_resource\_isolation tests.test\_ui\_test\_contract -v：19项、零failure/error；python scripts/smoke\_routes.py --check：43项声明场景全部通过。[测试日志](evidence/three-p2-repair-implementation-2026-11-20/b1-tests.log) · [smoke日志](evidence/three-p2-repair-implementation-2026-11-20/b1-smoke.log) · [旧实现失败校准](evidence/three-p2-repair-implementation-2026-11-20/b1-red.log)。以下为本批七要素复盘。

1. **Bug定位：**smoke跳过setup\_logging后，既有root/独立logger处理器仍收到测试记录。
2. **根因：**用处理器列表恢复代替对实际日志分发的隔离，忽略标准logging传播到外部文件的行为。
3. **测试漏洞：**只验证handler身份，没有前/内/后字节断言，也没有无关线程正控。
4. **修复：**本轮ContextVar标记作用域，临时包装标准Logger.callHandlers，仅抑制当前smoke；覆盖工厂前至清理后；保存/还原原方法与标记。非阻塞锁拒绝重入和重叠smoke，原处理器保持不动。
5. **防护测试：**新增5项方法覆盖完整真实smoke、root/独立logger/lastResort、工厂/seed/请求/清理失败、db初始化后失败、无关线程、两轮及重入、关闭目标守卫的变异和无关异常。
6. **同类排查：**核对app/logging\_config.py的root传播；搜索标准日志绕过，当前smoke链路未调用handler.emit或重写callHandlers；保持原内存/scheduler/外发六项防护。
7. **预防方案：**默认发现中的TestSmokeLoggingIsolation以自有文件哨兵零泄漏及无关线程正控为稳定契约；命令python -m unittest tests.test\_smoke\_resource\_isolation -v。后续同步tests/README与testing规则定位。

## B2 · 清理重试验证记录

56项定向用例通过；MySQL/Redis共8项真实场景及cleanup通过。[实际结果](evidence/three-p2-repair-implementation-2026-11-20/b2-real-result.json) · [原始归档](evidence/three-p2-repair-implementation-2026-11-20/b2-real.tar.gz)。2026-11-23核对源码与归档指纹一致；后续取消接入修改资源类，最终仍须重跑受影响验收。

1. 定位：close在rm成功后查询异常，后续inspect已删除对象。
2. 根因：删除动作与缺席确认未分阶段，异常时丢失删除进度。
3. 测试漏洞：RecoveryDaemon在deleted后仍返回有效inspect。
4. 修复：独立removal\_state与内存授权快照，重试先查原ID，终态确认后继续卷/私有目录/收据，全部成功才注销能力。
5. 防护：删除后info/ps超时与资源错误、收据写失败、身份变化、连续查询失败与卷/目录恢复；旧实现先失败，修复后56项通过。
6. 同类排查：核对所有creation\_state、closed及cleanup消费点；其它消费者默认行为保持，未知创建仍走原协调。
7. 预防：tests/test\_backend\_test\_resources.py固定删除后inspect拒绝，默认发现包含重试与文件保留断言；命令python -m unittest tests.test\_backend\_test\_resources -v，真实验证器加入remove-query-retry场景。

## B3 · 取消基础实现验证（2026-11-23，尚未签收）

新增VerificationCancellation，信号只记录首个请求；Docker命令前后检查，close期间延后取消，取消结果与cleanup独立，CLI返回143/130。[第一组真实信号测试](evidence/three-p2-repair-implementation-2026-11-20/b3-first-tests.log)：3项方法通过，其中create/rm×SIGTERM/SIGINT四个子进程场景；默认资源回归56项通过。尚欠完整S1–S7与真实Docker取消及最终门禁，不标B3完成。

1. 定位：原验证CLI默认SIGTERM直接终止，不执行finally。
2. 根因：将Python异常清理等同OS信号清理，缺少合作取消边界。
3. 测试漏洞：仅模拟KeyboardInterrupt，未实际向子进程发信号。
4. 当前修复：局部信号控制器保存/恢复handler，明确发送前/后取消，资源类可选控制器，清理延后检查，main独立输出取消状态。
5. 已做防护：tests.test\_backend\_verifier\_cancellation的真实信号、重复信号首个优先、清理完成、handler恢复与非主线程拒绝；3方法通过。剩余矩阵未执行。
6. 同类排查：资源类所有Docker命令经过\_docker；verify所有owner在create前登记；其它CLI尚未接入控制器，不扩大本批承诺。
7. 预防措施：新增真实子进程信号测试进入默认发现；命令python -m unittest tests.test\_backend\_verifier\_cancellation -v。完整main与故障矩阵继续补齐，不能以本组基础验证代签全部。

## B3 · 最终候选补证（2026-11-23）

75项资源/隔离/取消定向方法PASS；Request ID/下线权限/图片保全44项PASS。8项取消专项方法含真实子进程info/image/create/inspect/rm/volume × SIGTERM/SIGINT，以及main入口四阶段、发送前/后判别、清理失败、处理器恢复/非主线程、失活校准与超时原错保留。[专项原始日志](evidence/three-p2-repair-implementation-2026-11-20/b3-final-tests.log) · [75项日志](evidence/three-p2-repair-implementation-2026-11-20/final-targeted.log)。

MySQL/Redis两个真实阶段共4项PASS，全部子进程退出143，内部ERROR/cancelled且cleanup PASS；容器、匿名卷与配置已回收，独立哨兵身份不变。握手有30秒超时。[结果](evidence/three-p2-repair-implementation-2026-11-20/b3-signed-cancel.json) · [原始归档](evidence/three-p2-repair-implementation-2026-11-20/b3-signed-cancel.tar.gz)。接入控制器后的正常8场景另见[真实正常回归](evidence/three-p2-repair-implementation-2026-11-20/b3-real-normal-result.json)。

1. Bug定位：默认SIGTERM不进入Python finally，拥有资源遗留。
2. 根因：将异常模拟当作OS取消证明；未定义命令已发送与未发送、清理保护和退出边界。
3. 测试漏洞：原测试没有真实main子进程、实际信号与资源终态断言。补证中main测试还因macOS符号链接临时路径被拒绝，修正为resolve后的自有路径，未放宽守卫，失败日志保留。
4. 修复：局部信号作用域只记录首个请求；可选控制器检查Docker命令前后；create按发送阶段保守分类；close完整延后检查，取消/主错误/cleanup分别记录；main非零143/130及最终结果重核。
5. 防护验证：上述8方法、75定向与4项真实Docker取消均实际通过；关闭SIGTERM处理器的目标变异在分配前被观察为未闭环，不能以非零退出代签清理成功。
6. 同类排查：核对资源类统一\_docker出口和全部owners预登记；默认未注入的其它工具不更改信号行为；SIGKILL、掉电、外部强制杀死仍不作保证。
7. 预防：tests/test\_backend\_verifier\_cancellation.py进入默认发现；tests/README.md“三项P2资源防护”及testing规则增加真信号/终态/重试定位，第三方可运行python -m unittest tests.test\_backend\_verifier\_cancellation -v重现。真实层必须另运行verify\_backend\_cancellation.py，单测不代签。

## B4 · 统一验收记录

首轮及第二轮失败/源码变化原件分别保留在b4-initial-gates.tar.gz、b4-second-invalid.tar.gz。main测试符号链接路径问题已修正；规则验收与API门禁的范围外失败未经本轮修改；运行期间范围外源码变化使整轮ERROR。当前已启动沙箱外完整矩阵，结果结束后追加，未结束前不标最终通过。

## 最终稳定门禁 · FAIL（2026-11-24）

unit执行1660方法，24可选skip，1失败、0错误；JS/HTTP/browser各PASS，源码前后无变化。唯一失败是API retirement的失活校准patch绑定错误模块；属本轮rev.1范围外，尚未改代码。[结果摘要](evidence/three-p2-repair-implementation-2026-11-20/b4-final-summary.json) · [完整原始归档](evidence/three-p2-repair-implementation-2026-11-20/b4-final.tar.gz) · [一行修复待确认设计](../design/test-discovery-calibration-repair-design-2026-11-24.html)。新增晚到取消测试通过，当前取消专项9方法；早期8方法结果作为历史阶段事实保留。

## 本地复验

1. 无需登录，打开本报告，核对最终FAIL及单项原因。
2. 执行python -m unittest tests.test\_backend\_verifier\_cancellation -v，期望9方法通过，取消结果与清理独立。
3. 查看真实取消JSON，期望四场景PASS、子进程143、cleanup PASS；原始归档包含资源收据。
4. 按待确认设计对比包模式与discover复现，预期当前包模式通过、discover校准失败；不得把它跳过签收。

当前5001未运行，独立文档预览5873保持运行；开发库事后表清单存在，129个app基线文件字节不变。没有commit。本轮七要素复盘已逐批记录，预防措施位于专项测试、tests/README和testing规则。整体未完成的唯一门禁阻断须按补充设计确认后处理。

[Markdown 版](three-p2-repair-delivery-2026-11-20.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
