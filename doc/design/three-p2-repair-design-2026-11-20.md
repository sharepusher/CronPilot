# 三项P2补充修复设计（2026-11-20）

> HTML 版：[three-p2-repair-design-2026-11-20.html](three-p2-repair-design-2026-11-20.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 三项P2补充修复设计

rev.1 · 2026-11-20（Asia/Shanghai）· **用户已明确确认rev.1；按批实施，禁止commit。**依据：[四项修复复审与Bugbot](../qa/four-findings-repair-review-2026-11-20.html) R1—R3。本文补充[原四项设计rev.1](four-findings-repair-design-2026-11-20.html)的日志隔离和异常清理契约；原设计的其它能力、历史验收与冻结证据继续有效，不以本设计替换或重签。

授权记录：用户明确确认按rev.1分批实施，先日志隔离，再清理重试和SIGTERM，每批验证及七要素复盘，全部通过后汇总交付，不commit。以下保留原方案；实际进展见[分批记录](../qa/three-p2-repair-delivery-2026-11-20.html)。原设计轮仅授权正式设计。下文所有代码调整、测试名、CLI扩展与验收均为**拟实施**；本轮只写文档、索引及只读核查记录。确认后按B1→B2→B3→B4分批实施，每批完成防护测试和七要素复盘，全部必需验收PASS后才汇总交付。commit仍需另行明确授权。

[交付契约](#contract)[根因与影响](#causes)[API依据](#sources)[日志方案](#logging)[清理状态](#retry)[取消协议](#signals)[分批](#batches)[验收](#acceptance)[风险](#risks)[本轮检查](#actual)

## 版本变更记录

| 版本 | 状态 | 变更 |
| --- | --- | --- |
| rev.1 / 2026-11-20 | 待确认、未实施 | 固化3项复现根因；日志按上下文隔离；删除阶段能力与重试；SIGTERM协作取消及错误结果；补齐正负控、失活校准、真信号与真实Docker矩阵。 |

## 1. 前置交付契约矩阵

| 对象/调用方与传输 | 所有权与唯一性 | 缺失/异常/取消 | 响应、日志与证据 | 验收/交付 |
| --- | --- | --- | --- | --- |
| R1：默认smoke CLI、unittest；真实工厂及test client，标准Python logging | 仅抑制当前smoke执行上下文的记录分发；不关闭、移除、修改既有外部处理器，不停原scheduler；同进程smoke禁止重入/重叠 | 工厂、seed、请求、清理异常仍恢复；不得以全局disable或提高root级别屏蔽外部日志；同进程无关线程日志继续可达 | smoke前/后外部正常记录可写入；本轮标记记录零泄漏；原始smoke计数/错误仍经显式结果输出，不依赖文件日志判定PASS | 自有临时文件/内存处理器，真实43场景及失败路径；不配置开发日志目标 |
| R2：所有OwnedDockerService消费者；Docker CLI与daemon | 同进程意图、原daemon、精确容器ID、run\_id、已核验image/mount/port及私有目录身份；磁盘收据不授予接管权 | 已发删除且缺席确认失败→ERROR、保留能力；重试先查原ID，再决定核验/精确rm；查不到、查失败、查到其它ID必须分别处理 | 创建状态与删除阶段分开记录；主错/清理错保留，最后全部终态确认才cleanup PASS、closed=true | MySQL/Redis真实类替身矩阵+拥有daemon实测；不得按name rm、prune或删除残留卷凑PASS |
| R3：verify\_backend\_create\_recovery CLI主线程；OS SIGTERM/SIGINT，Docker子进程 | 仅作用于此CLI执行期和本次owners；保存/恢复旧signal handler；信号只标记取消，不在任意指令处抛异常 | 前后命令检查点协作取消；清理期间延后响应重复信号，仍按有界命令执行；缺席/身份未知仍ERROR而非成功 | 取消总status=ERROR、reason=cancelled；独立signal/phase/cleanup结果；SIGTERM正常收尾退出143，SIGINT退出130；清理失败也不改为0 | 真实子进程信号+模拟Docker；两后端真实创建取消；不向用户进程组发信号 |
| 内部证据JSON与/doc设计、后续验收 | 结果字段仅测试工具内部证据，不修改Web/API返回结构或业务权限；源码、测试、驱动与依赖绑定当前候选 | NOT\_RUN/FAIL/ERROR不得计PASS；证据落盘失败非零并保留诊断；历史归档保持原字节 | 脱敏JSON摘要、原始.log/.tar.gz、完整命令、层级、清理与资源所有权；复盘同批补齐 | HTML→Markdown、双索引、完整URL/HTTP200/浏览器可读；无前端可见变更，不需要页面对比Demo |

## 2. 问题、根因与影响范围

| 问题与已复现触发 | 行为层根因/测试漏洞 | 影响范围与限制 |
| --- | --- | --- |
| R1：已有FileHandler时执行真实smoke；43场景通过却写入6387字节、44条请求完成日志。[既有探针结果](../qa/evidence/four-findings-repair-review-2026-11-20/smoke-logging.json) | 把“跳过setup\_logging、保留handler列表”当成“日志隔离”；已有handler仍接收传播记录。现有用例只比较handler列表，未测文件字节和实际分发。 | 同进程预先安装日志的测试发现、嵌入调用及开发工厂之后的smoke会污染外部日志。单独CLI未安装处理器时未必触发；不表示开发库或生产鉴权再次越界。 |
| R2：rm已删容器→首次\_id\_present超时→再次close对不存在容器inspect而失败。[Bugbot探针](../qa/evidence/four-findings-repair-review-2026-11-20/cleanup-retry.json) | 删除动作与确认阶段都塞在created→removed转换之间，异常时丢失“已发删除”的事实；重试重复要求活容器身份。替身删除后仍返回有效inspect，掩盖真实daemon语义。 | 所有OwnedDockerService的MySQL/Redis调用者；暂时查询故障会使私有配置、能力和ERROR收据无法闭环。不能据此声称误删外部容器；原身份拒绝边界继续保留。 |
| R3：验证进程在create阶段收到SIGTERM，退出-15、无result.json、拥有资源/私有配置仍在。[既有真实信号探针](../qa/evidence/four-findings-repair-review-2026-11-20/sigterm.json) | 仅靠except BaseException/finally，以抛KeyboardInterrupt代替OS取消。默认SIGTERM不产生Python异常，根本不进入finally；异步直接raise又可能打断状态提交/清理。 | 新验证CLI被CI/终端管理器终止时的资源泄漏和证据缺失。此次仅修该入口及其资源调用链，不升级其它验收器的信号协议，不保证SIGKILL、主机掉电或跨进程接管。 |

## 3. 设计前已核对的实现/API依据

本轮先读取源码再确定下述调用契约；[输入指纹](../qa/evidence/three-p2-repair-design-2026-11-20/source-before.json)绑定包含未跟踪文件的当前候选，不用HEAD替代。实施前若变更须重读受影响位置。

- scripts/smoke\_routes.py:155–245：ExitStack拥有完整工厂/请求生命周期，现有setup\_logging局部patch不屏蔽输出。tests/test\_smoke\_resource\_isolation.py全文：当前六项防护及异常分支。
- app/logging\_config.py:149–208：root安装两个文件handler，app.logger传播。读取当前解释器标准库logging.Logger.callHandlers源码：它遍历当前logger/祖先处理器并处理lastResort。因此只拦当前上下文的该分发点，能覆盖root和propagate=false的普通logger，不必改外部处理器。
- scripts/backend\_test\_resources.py:OwnedDockerService的初始化、\_record、\_verify\_info、assert\_identity、\_create\_container、reconcile、\_id\_present、close；已核对能力注册、原ID查询、匿名卷与目录清理顺序。tests/test\_backend\_test\_resources.py:RecoveryDaemon及TestBackendCreateRecovery：替身inspect没有检查created状态。
- scripts/verify\_backend\_create\_recovery.py全文：owners在创建前登记；create仅创建不启动DB；正常/丢回执/collision六场景；finally遍历owners并写结果。新增检查点须覆盖这条真实控制流，不能只测新helper。
- 读取已安装subprocess.run源码：有timeout且TimeoutExpired时杀掉并等待该Popen子进程，但不证明Docker daemon已终止create。检查点返回后仍须协调daemon，不能从CLI结束推断容器未创建。读取signal.signal/getsignal说明、threading.main\_thread实现；handler只能由主线程安装，保存/恢复按原值。ContextVar使用set返回token及reset(token)对称恢复。
- scripts/acceptance\_resources.py:spawn已有pthread\_sigmask和拥有进程管理，但属于其它资源控制器；本设计不直接拼接其进程接管能力，也不扩展到原项目服务。

## 4. R1：按执行上下文隔离日志

1. 在smoke脚本内新增局部日志上下文，先于工厂及任何资源初始化进入，晚于本次session/engine/scheduler清理退出。保留现有setup\_logging局部替换，防止工厂关闭原处理器。
2. 用本轮ContextVar标记smoke作用域；临时包装logging.Logger.callHandlers：仅标记有效的当前执行上下文停止向外部分发；未标记的调用原样转发到进入前保存的方法。返回时恢复原方法和token，不调整root/子logger级别、disabled、propagate、formatter、filter、handler顺序，不关闭原stream。
3. 该方案也覆盖已有独立子logger与lastResort，不仅root；本次上下文中新注册的普通handler不会接收smoke记录。新helper只统计抑制量，不保存敏感LogRecord内容；路由错误仍通过原smoke结果返回，禁止以抑制日志吞掉异常。
4. 由于smoke原有配置/scheduler patch本就是进程共享，增加非阻塞重入保护：同进程重叠或递归smoke在改共享状态前以smoke\_scope\_busy拒绝，不尝试并发工厂。该保护只串行化smoke；另一个不带smoke上下文的普通线程日志必须继续写入。跨线程/任务显式复制本轮ContextVar会继承抑制；本smoke不启动工作线程或后台任务。
5. 在工厂前、工厂失败、seed失败、请求检查失败、清理失败和连续两轮均验证恢复。直接调用handler.emit或自定义重写callHandlers不属于标准日志契约；仓库当前链路未使用此绕过方式，实施时再次搜索，若出现则暂停并补设计，不假称覆盖。

**取舍：**不选全局logging.disable、临时抬高root级别或移除/关闭handler，因为会丢失无关线程记录或破坏外部处理器；也不只向root加filter，因为祖先logger的filter并不等价于所有子logger传播过滤。测试将使用自有临时文件，绝不调用开发setup\_logging准备fixture。

## 5. R2：保留删除阶段和精确重试能力

创建状态继续表达创建事实；新增内部removal\_state和**仅内存的删除授权快照**，由当前对象的有效意图与完整身份核验建立。收据可记录阶段和非秘密身份，但不能从收据恢复授权。值域拟为idle / issued / absence\_confirmed；目录回收另记已完成标记。新增值必须逐一检查\_record、close、消费者及测试，禁止仅改赋值点。

| 当前阶段/观察 | 允许动作 | 终态/异常 |
| --- | --- | --- |
| idle、已知容器ID | 校验本进程登记、原daemon、完整容器身份及目录；保存原ID/run/image/mount/匿名卷/目录inode快照，登记issued后才发送精确ID的rm -f -v | 身份或意图不匹配，禁止rm；登记失败不发送命令，非PASS |
| issued、第一次或重试 | 校验内存授权仍归本对象、字段未变、daemon相同；使用原精确ID查询，不先inspect不存在容器。目录仍存在时须核验身份，不跟随替换目录 | 查询异常/歧义→ERROR并保留能力和配置；不能解释为缺席 |
| issued、原ID确实仍存在 | 重新完整inspect身份；匹配才允许重发同ID删除。每次close至多一个rm尝试，禁止无限循环 | daemon/ID/image/run/mount/端口变化均拒绝；不扩大到同名或同标签其它容器 |
| issued、同daemon原ID确认不存在 | 无需对已删除对象inspect；记absence\_confirmed及creation\_state=removed，继续核验已记录的镜像声明匿名卷、再清理本次私有目录 | 卷残留/查询失败、目录身份不符/清理失败仍ERROR；绝不额外rm卷或删目录凑通过 |
| absence\_confirmed、后续步骤此前失败 | 同进程授权继续有效，仅重试未完成阶段；已由本对象成功回收的目录不重复要求存在，未完成的目录丢失/替换不能自动视作自身回收 | 收据成功写入cleanup PASS且所有终态确认后才closed=true并注销能力。收据写失败保持非PASS，可再次close补齐；已closed再次close零Docker/文件副作用 |

初次rm正常返回或抛异常都走相同原ID终态核验；“删除已发送”不等于“删除成功”。未发删除、没有本进程授权、只有旧JSON或丢失授权快照时，不能套用此捷径。未知创建仍执行原reconcile规则，不能以查0宣称未创建。首次主错误与后续清理错误保留独立事实；后续重试成功可更新最终cleanup，但不得擦掉失败事件历史。

**替身修正：**RecoveryDaemon容器删除后inspect必须抛与真实适配层一致的ResourceError/docker\_command\_failed；ps/info故障可在指定次数注入并恢复。此替身仅表示daemon状态，不复制close算法。真实Docker用“命令已成功执行，随后丢弃查询回执”的窄注入验证相同路径。

## 6. R3：SIGTERM协作取消与清理保护

### 6.1 生命周期与命令边界

1. 拟新增scripts/verification\_cancellation.py，定义可恢复的CLI取消上下文与明确的取消异常。仅main主线程在任何资源分配前安装SIGTERM/SIGINT处理器；保存精确旧handler，正常、失败、取消均恢复。非主线程请求安装应在分配前明确ERROR，不降级为无防护继续执行。库调用verify本身不偷偷改全进程handler；CLI显式传入本轮控制器，测试必须覆盖main入口。
2. handler只保存首个信号及pending标志；重复信号不异步raise、不重新进入清理、不输出日志或做Docker/文件IO。无信号时正常控制流及六场景不变。信号到达后禁止开启下一场景/新owner；命令前后与场景边界设检查点。
3. OwnedDockerService新增可选取消控制器参数，默认None保持其它消费者行为；CLI创建的所有owner均注入同一控制器。拟新增控制器提供checkpoint与defer两个内部方法：前者在命令边界检查pending，后者以可恢复计数延后检查。\_docker在真正subprocess.run前检查，正常响应后再次检查；若已有命令异常则保留原异常并让控制器保留取消事实。回执后取消可使create进入原unknown/reconcile通路，不丢本次创建意图。
4. 必须区分“create还未发出就取消”与“create已发出后取消”：取消异常携带operation及dispatched阶段；只有明确before/create且尚未执行Popen时，\_create\_container可记not\_created。其它结果未知仍unknown。异常类型和元数据在共享helper中定义并由backend消费，避免循环导入；禁止对所有取消统一视作未创建。
5. 不主动杀进程组或用户Docker；已运行的Docker CLI等待其现有timeout返回（普通命令30秒、rm45秒），subprocess超时只回收自己的CLI子进程，随后仍核验daemon。命令前后检查的取消不穿透受保护的close流程。

### 6.2 清理、退出及重复信号

- close从入口使用本对象控制器的defer作用域，到身份/查询/删除/卷/目录/收据完整阶段延后取消检查，包括正常场景调用close及finally。SIGTERM/SIGINT在此期间仍只标记pending，不能中断状态提交。退出保护后，下一个检查点触发取消；即使信号只在最后清理/写结果期间到达，也要在最终结果提交与main返回前检查pending，不得残留status PASS。
- verify的finally继续逆序遍历所有owner；一个清理失败不阻止其它owner。每个owner一次有界close，不在finally无条件重试凑绿；R2支持后续同进程明确重试。无法确认的资源保留ERROR与私有配置，不以超时等于取消成功。
- 取消时总status=ERROR、reason=cancelled；新内部cancellation字段记录首个signal、观察阶段及是否延后到清理完成。cleanup独立为PASS/ERROR，保留primary\_error及cleanup\_errors；被取消的验证无论已完成几场景都不能整体PASS。证据写失败也非零；不得把原始带凭据异常返回摘要。
- 取消已收尾时SIGTERM退出143，SIGINT退出130；清理失败仍保持取消退出码并在JSON标ERROR。无取消时沿用0/PASS、1/断言FAIL、2/环境或资源ERROR；缺前置继续NOT\_RUN/非零。main在旧handler恢复的紧邻边界再次核对取消状态，恢复之后到进程退出间新到达的外部信号按旧handler处理，不承诺不可实现的退出后写证据。
- 不承诺SIGKILL、掉电、进程被强制第二阶段杀死、输出文件系统不可写时仍能产生完整JSON；外部管理器必须给予足够grace。单个命令有timeout，整个清理长度取决于已分配owner数量及剩余步骤，不宣称30秒内必结束；证据记录实际取消至退出时长。重复SIGTERM不会缩短保护，CI若升级SIGKILL则属于上述限制。

### 6.3 真信号验收与真实daemon边界

默认单测由父进程通过ready/ack管道等待拥有子进程到达明确阶段，再向**该子进程PID**发真实信号。PATH中自有临时Docker替身或适配层只模拟外部资源，禁止访问真实Docker、开发DB与网络。不能把mock signal.signal或raise KeyboardInterrupt当真信号验收。必须等待子进程退出、检查结果/私有文件/模拟资源及拥有子进程清理。

真实Docker补证不在默认发现自动运行：扩展现有验证器增加显式--cancel-at {create-response,cleanup}，由受控父驱动向拥有子进程发送一次真实SIGTERM。create-response场景在真实create返回、ID由调用者接收前发就绪通知并等待父信号确认；因此仍是未登记ID的协调路径，不是假装发请求前取消。cleanup场景在真实rm成功后、确认前通知父驱动。协调管道在实现前设计到新驱动中，不开放任意信号目标；正常CLI默认不启用故障注入。子进程保留正常daemon/原ID收据，父驱动只做只读最终核对，不接管删除能力。若子进程未闭环则该场景ERROR、保留现场，不按label跨run清理。

## 7. 拟改动范围及不变量

- 脚本：scripts/smoke\_routes.py（局部日志/重入）；scripts/backend\_test\_resources.py（删除阶段、控制器及清理保护）；scripts/verify\_backend\_create\_recovery.py（取消上下文、结果和显式故障场景）；拟新增scripts/verification\_cancellation.py及真实子进程验收驱动scripts/verify\_backend\_cancellation.py。
- 测试：tests/test\_smoke\_resource\_isolation.py、tests/test\_backend\_test\_resources.py；拟新增tests/test\_backend\_verifier\_cancellation.py，检验真实控制器/main/子进程。现有单测与原六场景必须保留。
- 预防落点：tests/README.md增加三类专项命令及边界，.cursor/rules/cronpilot-testing.mdc用简短定位同步；AGENTS仅必要入口索引，不复制整份细则。确认前不改这些执行规范/实现文件。复盘写回本文对应批次，生成MD；验收报告另落doc/qa并双索引登记。
- 保持原内存连接/调度/外发守卫、业务权限/CSRF、Request ID caller/route/fixture pin、冻结原件/图片pins及已有历史归档。app/、模板、CSS/JS、依赖、数据库/配置、其它验收CLI、CI矩阵不在实现范围。无前端可见变更，无业务API字段变更，内部证据JSON新增字段不冒称业务API变更。

## 8. 分批方案与出口

| 批次 | 改动/依赖 | 独立出口 |
| --- | --- | --- |
| B0 输入冻结 | 确认本文后重核当前源码/依赖/未提交归属，列唯一验收义务、所有权、证据目录；复用原复现而不覆盖它 | 源指纹和当前三问题关联可追溯；未扩大范围；不在本批写修复 |
| B1 日志隔离 | 仅smoke及其隔离测试；先补会在旧代码上失败的文件泄漏断言，再实现上下文与重入 | L1–L5全部PASS、当前声明smoke全跑、原资源隔离不回退；同批七要素复盘 |
| B2 清理重试 | backend资源类/替身/测试及窄真实rm-query场景；先修正替身，新增旧实现可失败的重试测试；不依赖信号实现 | D1–D5及两后端真实原六场景/新增重试场景PASS；未知资源保留ERROR；同批复盘 |
| B3 信号闭环 | 依赖B2；取消helper、可选控制器、CLI结果/main、真信号测试及显式真实驱动 | S1–S7实际PASS、SIGTERM/SIGINT非零、重复信号及失败清理可定位；两后端真实取消签收；同批复盘 |
| B4 汇总验收/可复验环境 | 同一最终源码候选完整统一unit/js/http/browser门禁、相关静态/文档门禁；复核旧F3/F4不变量；本轮源码/驱动已变化，不复用上轮全量PASS为最终结果 | 必需场景全PASS、零遗漏/伪skip、完整证据和复盘，保留5001及文档可达；实现期间任何app产品字节变化均另审范围并触发重启/真实登录要求；无commit |

## 9. 防护测试与验收标准（全部为计划，未执行修复验收）

测试名为拟新增契约，实施时可按测试组织命名调整，但不得减少下列义务；新增自定义判定器必须含合法正控、目标负控、只关闭目标防护的失活校准及无关异常辨别。变异校准不得接触真实外部文件/Docker。

| ID | 输入/真实层与替身 | 明确断言 |
| --- | --- | --- |
| L1 | 真实工厂及完整smoke；预置自有root文件handler、独立propagate=false子logger及lastResort；前/内/后各发唯一标记 | smoke正常场景全部成功；文件/内存无任何内部标记，前后外部标记各一次；处理器身份/顺序/级别/filter/formatter/关闭状态不变，退出后正常可写 |
| L2 | 工厂前失败、db初始化后失败、seed/请求/cleanup失败 | 每阶段实际发内部标记但外部零新增；精确原异常/原失败结果保留，原logger方法/context/scheduler/配置恢复；后续正常日志成功 |
| L3 | 自有普通线程在smoke内通过ready/ack发外部标记；连续两轮；递归/并发smoke | 无关线程标记正常恰好一次；两轮无串扰；重叠在改共享配置前明确scope\_busy；不清空外部日志验证“零泄漏” |
| L4 | 只关闭日志分发守卫，保留其它资源守卫；正常/无关异常正控 | 同一哨兵观察器捕获内部标记并失败；无关异常不被错误归因成日志拒绝。默认校准只写自有临时文件 |
| L5 | 现有预导入磁盘配置、内存连接/start/外发、原scheduler作业与所有失败恢复测试 | 原防护全部PASS；未新增磁盘连接/后台作业/外发，当前43声明场景数量按代码自动核对，不硬编码旧数量凑通过 |
| D1 | 两后端：真实资源类+删除后inspect拒绝的状态替身；rm成功→首个ps或info超时/ResourceError→恢复→再次close | 首轮ERROR、closed=false、配置保留；次轮cleanup PASS、目录回收、卷确认、能力注销；容器已不存在时不发inspect/rm，最终额外close零命令 |
| D2 | rm回执前/后超时，原容器仍在或已消失；清理查询连续失败；卷残留/目录删除/最终收据写失败后恢复 | 仍在者必须重核再精确rm；已删者只继续未完成阶段；未知/失败永不PASS；主错和历史清理失败不丢，重试有界 |
| D3 | daemon、原ID/run/image/mount/端口、目录inode任一改变；无意图/旧收据/异进程对象；目标阶段守卫失活 | 精确原因拒绝、零越权删除/目录回收；仅移除目标守卫后由替身记录越界动作证明测试敏感，其它拒绝仍生效 |
| D4 | MySQL/Redis拥有真实daemon，只用已有不可变镜像；原normal/lost-response/collision各场景+rm成功后丢首次查询回执 | 真实容器/匿名卷消失、私有目录回收、独立哨兵身份不变；新重试第一次ERROR第二次PASS；无启动DB/pull/prune；缺环境NOT\_RUN且不签B2 |
| D5 | 正确替身上运行现有mysql/redis/backend资源测试 | 所有既有意图未知/歧义/外部卷拒绝及清理否定路径仍通过；不通过放宽inspect语义修绿 |
| S1 | 真实main子进程+自有Docker替身；SIGTERM在分配前、意图后发create前、create等待中、create返回登记ID前、ID已登记后 | 不再分配下一资源；确定未发送才not\_created；已发送未知按本进程reconcile；退出143、status ERROR/reason cancelled，cleanup事实准确、结果已写；所有拥有子进程回收 |
| S2 | 信号在rm已生效但确认前、卷检查/目录清理/最终收据阶段；重复SIGTERM，SIGTERM后SIGINT | 清理不重入/不异步跳出；仅保留首个取消信号；其它owner仍清理；最后场景取消不漏成PASS；旧handler恢复 |
| S3 | 取消叠加daemon失联/身份改变/查询失败/配置或结果写失败 | 非零；cleanup ERROR、closed=false与保留目录按实际阶段；取消和主错/清理错分开；不假称资源已回收，结果写失败也不能成功 |
| S4 | 无信号正控、真实SIGINT、自定义旧handler、主线程正常/异常恢复，非主线程安装 | 无取消六场景不变；SIGINT退出130；旧handler对象恢复、不误调用旧handler造成提前退出；非主线程分配前ERROR；helper默认不影响其它资源调用者 |
| S5 | 仅关闭SIGTERM处理器的目标变异；同一拥有子进程观察器 | 默认信号终止被观测为未闭环并使判定器失败；不把非零退出本身当清理通过；父进程只回收自有模拟资源 |
| S6 | 两后端真实create-response/cleanup两个阶段，通过拥有父驱动向明确子PID发SIGTERM | 4项取消场景都实际运行、退出143且cleanup PASS，status必须ERROR/cancelled；真实容器/卷终态、配置删除及哨兵不变。外层驱动只有满足全部期望才PASS；内部取消ERROR不能改写成普通PASS |
| S7 | 有界取消：自有替身CLI阻塞到timeout；重复信号；ready/ack及总测试watchdog | 有限命令/有限owner清理后退出，记录耗时及命令次数；不无限retry，watchdog触发记ERROR而非skip。watchdog只能操作拥有子PID，不能kill用户进程组 |
| G1 | 同一最终候选统一门禁+F3/F4回归、静态/双格式/索引/本地URL | unit/js/http/browser全部必需PASS；新测试被发现并执行无skip抵扣；pin/历史原件不变；检查复盘7项及预防落点可执行；文档实际200且可浏览 |

### 9.1 拟执行命令

```
# B1
.venv-py311/bin/python -m unittest tests.test_smoke_resource_isolation tests.test_ui_test_contract -v
.venv-py311/bin/python scripts/smoke_routes.py --check
# B2：现有命令，新增场景在确认后接入现有验证器
.venv-py311/bin/python -m unittest tests.test_backend_test_resources tests.test_backend_mysql_contracts tests.test_backend_redis_contracts -v
.venv-py311/bin/python scripts/verify_backend_create_recovery.py --backends mysql redis --mysql-image <已安装不可变ID> --redis-image <已安装不可变ID> --output-dir /private/tmp/cp-p2-retry-new-empty
# B3：以下测试模块/驱动/参数均为拟新增，当前不可作为已执行命令
.venv-py311/bin/python -m unittest tests.test_backend_verifier_cancellation -v
.venv-py311/bin/python scripts/verify_backend_cancellation.py --backends mysql redis --mysql-image <已安装不可变ID> --redis-image <已安装不可变ID> --output-dir /private/tmp/cp-p2-cancel-new-empty
# B4：统一门禁，目录须新/空；浏览器运行时按本机实际已有值
TEST_DATABASE_URL=sqlite:///:memory: CRONPILOT_SCHEDULER_ENABLED=false .venv-py311/bin/python scripts/run_test_gates.py --gates unit js http browser --executable-path '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' --output-dir /private/tmp/cp-p2-final-new-empty
.venv-py311/bin/python -m unittest tests.test_request_id_acceptance tests.test_retire_button_permissions tests.test_doc_debt_reconciliation -v
.venv-py311/bin/ruff check app/
.venv-py311/bin/python scripts/check_doc_debt_reconciliation.py --check
.venv-py311/bin/python scripts/check_doc_image_assets.py --check
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_postmortem_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
.venv-py311/bin/python scripts/check_terminology.py --check
bash scripts/check_pending_sync.sh
git diff --check
```

Ruff还须检查本轮新增/修改工具和测试；若旧文件已有违规须精确区分，不把已存在问题悄悄一起改。新增test/helper实际方法ID、完整矩阵、命令/源SHA/依赖、场景边界、正负控与变异结果写进当批证据。真正Docker缺镜像/daemon不得拉取或构建解围，记NOT\_RUN；对应必需签收仍未完成。

## 10. 复盘与预防措施（拟落地，实施时补实际结果）

- B1按“Bug定位→把处理器保存等同隔离的根因→缺零写入断言→上下文修复→L1–L5→其它logger/lastResort同类排查→测试与README命令”七要素补齐。可落地预防：外部handler自有哨兵及无关线程正控进入默认发现，关闭日志守卫时用例必须失败。
- B2按“删除动作/确认耦合→失真替身→阶段能力修复→D1–D5→其它资源清理的删除后查询同类排查→替身删除后拒绝inspect与重试矩阵”补齐。预防固化在tests/test\_backend\_test\_resources.py与testing规则，不能只重述已有规范。
- B3按“默认OS终止不走finally→异常模拟不等价信号→协作取消→S1–S7→其它入口只读排查并单列未修复范围→真信号子进程测试”补齐。预防固化在拟新增测试模块及tests/README；新增资源控制器不得以raise KeyboardInterrupt代签SIGTERM。

## 11. 风险、回滚与范围控制

- Logger方法临时包装是进程级操作，必须用当前上下文判断并拒绝重叠smoke；失败恢复和无关线程正控为必需门禁。不能为实现方便全局吞日志或修改生产日志配置。将来smoke若新增后台线程须另审上下文传播。
- 删除重试不能从日志/文件重建所有权。原daemon不可达、身份未知或匿名卷仍在时宁可ERROR保留现场；不提供自动跨run残留回收，也不承诺外部强杀之后自动恢复。
- 信号延后意味着不会立即退出；必须将实际清理预算告知调用方并保留超时证据。重复信号不强制越过清理，外部SIGKILL可破坏闭环。控制器异常/恢复失败均应非零，不能复用外部handler或全进程忽略信号。
- 工具内部证据状态新增字段可能影响consumer，实施前全仓搜索creation\_state、cleanup、closed和结果读取点，逐点核对；无产品API变化。CLI默认不启用故障注入；真实验收脚本必须限定自身创建的子进程。
- 回滚按批只撤回本轮所属差量，不git reset整个脏工作区；保留复现、失败和验收原始档案。回滚修复即重新标待修复，不用历史PASS证明当前正确。

## 唯一执行状态 · 2026-11-24

需求：三项P2，用户已明确确认rev.1分批实施、每批验证和七要素复盘、不commit。已完成日志隔离、清理重试、SIGTERM实现及专项：19/43、56/真实8场景、取消专项9方法/真实4场景；复盘和原始证据见[验证记录](../qa/three-p2-repair-delivery-2026-11-20.html)。最终完整unit/js/http/browser已实际执行，源码前后无变化：unit1660/24可选skip/1失败/0错误，其余三门禁PASS。当前阻塞：范围外retirement失活校准绑定模块错误；最小一行修复见[待确认补充设计](test-discovery-calibration-repair-design-2026-11-24.html)。下一步：确认该窄修复后双模式校准及完整门禁重签；不跳过测试、不修改他人差量、不commit。

## 12. 本轮实际完成与确认门禁

本轮仅设计文档、生成Markdown、双索引及只读源码/文档验证。未新增或修改实现、测试、运行器/CI行为、执行规则，未运行拟新增修复验收，未commit。已读取实现和既有复现证据；历史110项回归及上轮归档仅作输入，不能称本设计修复已经通过。

设计源指纹、实现字节前后比较、HTML/Markdown同步/索引/链接检查、HTTP200与浏览器可读验证记录在[本轮文档检查](../qa/evidence/three-p2-repair-design-2026-11-20/document-checks.json)。现有5001保留，不重启产品；交付URL无需登录，可直接打开查看待确认状态、三项方案与验收矩阵。

**确认对象：**本文rev.1的日志上下文边界、删除阶段能力、协作取消/143与130退出语义、B1–B4及全部必需验收。收到明确确认后方可实现；任何后续补充改变方案须更新版本并再次确认。本页不表示授权commit。

[Markdown 版](three-p2-repair-design-2026-11-20.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
