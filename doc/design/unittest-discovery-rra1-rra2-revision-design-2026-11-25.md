# RRA1/RRA2正式修订设计 rev.1（2026-11-25）

> HTML 版：[unittest-discovery-rra1-rra2-revision-design-2026-11-25.html](unittest-discovery-rra1-rra2-revision-design-2026-11-25.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# RRA1/RRA2正式修订设计

rev.1 · 2026-11-25 · **2026-11-25按已批准rev.1完成F0–F4，修复验收通过；未暂存、未commit/push。**无产品/API/前端可见变更。

承接[RDR1/RDR2独立审查的RRA1、RRA2两项P2](../qa/unittest-discovery-rdr1-rdr2-independent-review-2026-11-25.html)，保留[原rev.1设计、E0–E4及1676项验收事实](unittest-discovery-rdr1-rdr2-revision-design-2026-11-24.html)。入口：[AST归因/拒绝](#site) · [完整异常链](#chain) · [独立失活校准](#calibration) · [逐项验收](#acceptance) · [历史/隔离](#isolation) · [唯一状态](#state)。

## 版本记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| rev.1（实施记录） | 2026-11-25 | F0–F4按批准方案完成；1676原集合/24原skip及40角色补充审计通过，原件保全；实际逐项验收及七要素见第11–12节，未commit。 |
| rev.1 | 2026-11-25 | 采用跨受支持版本一致的保守AST拒绝策略；cause/context双边完整采集；位置、链拒绝及实际共享采集器分别失活校准；扩现有方法向量，保持1676集合；F0–F4与逐项验收。 |

## 交付契约矩阵

| 对象/调用方 | 输入责任/唯一性 | 缺失或非法行为 | 验收与交付物 |
| --- | --- | --- | --- |
| 父原因判定器/AST位置守卫 | 只读父持有derived源码，绑定已消费SHA、目标类/方法及精确表达式结构；子行号是观测而非期望来源 | 同一行额外执行点、模板不符或无法唯一归因明确拒绝；不能退回仅行号匹配 | 两真实入口、有效M1–M3正控、同一行负控及位置guard单独no-op |
| 实际异常采集器/父链守卫 | 从addFailure真实err三元组采集cause和context全部可达边；不对异常求真值，不从stdout猜链 | 链存在即原因拒绝；协议缺失/悬空/环/超限不能作为无链放行；采集失败ERROR | 真实假值cause/context、双边/共享节点、采集器与父链守卫分别失活校准；原生日志 |
| 完整unit/补充绑定审计 | 运行前固定HEAD+授权源码/README/fixture/schema/193日志及控制程序；新向量配方和角色预先固定 | 源/依赖漂移阻断；未知角色/配方/消费事件失败；旧PASS不代签新源码 | 同一候选1676集合、24原skip逐项、完整档案及新审计；不签并行API |
| 文档/工作区 | 本页唯一状态，原设计/审查/台账/日志只读；共享索引只追加本页 | 未确认不得改实现；不以整文件回退处理混合差量，不清理他人工作 | HTML/生成MD/双索引、逐项证据及同批七要素；无产品浏览器验收，不重启用户服务 |

## 1. 问题、根因与目标

RRA1：当前`_site`仅返回目标Call的起止行，`validate_failure_reason`仅比较行号；唯一同名attribute调用不代表该行只有一个执行点。审查在原共享断言同一行前加入self.codes()及动态取得的另一assertIn，原断言未执行，生产RET-04仍有效，两入口却被接纳为M3。原生日志所载lasti对应列22–115，原目标表达式列117–205，证明同一行并非同一表达式。见[位置原件](../qa/evidence/unittest-discovery-rdr1-rdr2-independent-review-2026-11-25/same-line-position-proof.log)。

RRA2：当前用cause or context选择后继，while node按真值遍历；实际存在但\_\_bool\_\_返回False的cause被丢成空链。审查两入口原生输出明确显示隐藏cause，结构化详情却chain=[]并获接受。目标是消除语义信息丢失，不以另一SHA/配方白名单替独立原因检查，也不把原1676项当时PASS改成历史失败。

## 2. 范围与取舍

**确认后拟改：**tests/discovery\_binding\_support.py；tests/test\_unittest\_discovery\_binding.py内私有辅助及现有新增8个元方法中的向量；tests/README.md本专项追加；本页执行记录、生成MD、自己的索引条目及新证据/审计driver。**目标tests/test\_api\_gates\_retirement.py整文件字节保持当前起点不变**，原12方法、共享assertIn、专用msg、动态patch、mock一次与原参数/finally均保留；原6元方法AST不改，总14不增减。无需新TestCase、新顶层test\_\*方法、额外生产依赖或新模块别名。

不改app、scanner/common/schema、统一runner、CI、规则、依赖、批准pin、原台账和旧证据。保留RDR2捕获/复制/派生/实际消费与四守卫已有校准。新因果检查不得前置到复制、变异白名单或父期望生成处，以免其它检查掩盖独立guard-off结果。

**选定方案：**跨Python3.8–3.11使用同一保守源结构策略，歧义时拒绝；本次不新增按解释器版本放行同一行多执行点的字节码分支。备选“3.11利用lasti/列定位、旧版回退行号”会引入CACHE及编译器生成with退出点差异，不采用。将来若要接受紧凑表达式，须另有精确编译位置契约与版本实证，不能在本修复里自动降级。API已核对实际ast遍历、现有helper及unittest上下文退出实现，见[本轮API核对](../qa/evidence/unittest-discovery-rra1-rra2-revision-design-2026-11-25/design/api-boundaries.log)。本机只观察3.11，不宣称其它解释器已运行。

## 3. RRA1：精确受约束表达式与歧义拒绝策略

### 3.1 新的独立位置守卫

拟新增实际共享`support.validate_assertion_site(detail, kind, view)`，由validate\_failure\_reason调用。期望只由父view.data目标源码构建；先按类/直接所属方法确定作用域，遍历不把嵌套类/函数的同名调用算成目标。建立AST父子关系与语句区间，目标须唯一且源位置完整。返回/检查精确表达式及所在语句的结构身份；不将“整函数范围”“整个with体范围”当位置证据。现有真实类型、完整消息、最后项目帧路径/函数/SHA和标准unittest调用链检查继续有效。

### 3.2 两种原因分别限定结构

| 原因 | 允许的唯一源结构 | 位置与阶段 |
| --- | --- | --- |
| shared / M3 | 独立Expr，其value恰为self.assertIn调用；原shared\_asset\_removal常量、原self.codes()调用、原RET-04诊断常量按AST完整匹配，参数/关键字不扩白。括号、换行、空白/注释可变化，不改变语义AST | 最后项目帧对应该表达式的源行，且标准链结尾必须为assertIn/fail。原self.codes()是受约束表达式内已知参数调用，不错误地按“Call数量必须1”拒绝合法原断言；其求值抛错仍须由最后项目帧及标准链拒绝 |
| calibration / M1、M2 | 唯一单item With，其context\_expr为原self.assertRaisesRegex及原类型/正则/msg；body保持单独行的self.test\_shared\_removal()调用。上下文头与body分行；不得多context manager、紧凑单行with或额外body语句 | 最后项目帧只能归到该with头部，标准链为\_\_exit\_\_/\_raiseFailure，表明“期望异常未抛出”；不能因编译器给with退出标行而接受整个body范围。原外层patch/try/finally不被删除 |

### 3.3 必须拒绝的歧义

对目标表达式或with头部涉及的物理行，检查所有相交的可执行语句以及控制头/withitem；允许必要父控制块包围，但父头部不能与目标共用物理行。除批准模板内的节点外，出现同一行的其它Expr/Assign/Raise、分号追加、动态getattr断言、紧凑if/with头体、条件/布尔/逗号表达式包装、另一assert或嵌套可执行体，均以明确`ambiguous_assertion_site`或`unsupported_assertion_shape`拒绝。语法/位置字段无法读取为协议ERROR，不填整行默认范围。检查节点关系，不以简单搜索分号字符误拒字符串/注释。

读取源码、唯一AST目标和最后项目帧SHA仍须匹配实际消费；不能从子报告的“建议目标”建立期望。lasti保留作原生诊断，不再暗示本修订使用了它作精确许可。同一行出现合法但本策略不能证实唯一性的语法也拒绝，属于明确取舍，不能把该拒绝改为skip或放宽原断言。若受支持解释器不能把真实calibration退出归到头部，则该场景ERROR并补定位，不扩大范围求绿。

## 4. RRA2：完整cause/context采集协议

### 4.1 单一真实采集实现

拟把异常链采集组织为helper内唯一`EXCEPTION_CAPTURE`受控代码段，CHILD直接组合并执行该同一代码段；纯采集器用例也执行父持有的同一段原字节，而非另写算法。只处理真实err三元组的异常对象；记录代码段SHA，child控制程序SHA仍独立记录，并由运行前固定源码校验。故障关闭须打在实际解析到的函数/命名空间，不能patch一个未使用别名。现有4基础输入+实际包marker的受控复制集合不扩大，helper不被额外复制进子测试包，不制造新导入别名。

### 4.2 图结构与完整性

新增版本化`exception_graph`：根节点为真实异常；节点含本次顺序整数ID、实际类型限定名、受限消息及suppress\_context布尔元数据；每节点分别记录cause\_id/context\_id（无边为null）。两条边都按`is not None`判断和遍历，不能用or、if exception、while exception，也不能对异常对象调用bool/hash/eq/repr。以id(exception)作内部索引并保留引用，外部不输出内存地址。读取/消息序列化失败明确ERROR，不替换成空图。

**字段固定：**exception\_graph对象使用version=1、root\_id=0、nodes列表；节点字段为id、type、message、suppress\_context、cause\_id、context\_id。ID为从0连续生成的真实整数（不接受bool），引用为合法ID或null；type/message为字符串，suppress\_context为真实bool。不接受缺字段、未知版本或不可达额外节点；父端不从子图补默认值。协议错误使用独立RuntimeError派生的ObservationProtocolError及明确reason\_code，不继承AssertionError；预期链/位置拒绝仍使用FailureReasonMismatch，避免无关协议错误被否定用例捕获为成功。

显式cause不掩盖另一个context；suppress\_context只说明原生展示策略，不授权丢弃审计边。cause与context指向同一节点只登记一次、保留两条边，这是共享引用而非环；维护访问路径检测真正的自环/回环。完整图超过原8个非根链节点限额、深度8、单消息4096字符时ERROR，最多18条边；不截断后声称完整。traceback另设256帧上限，缺失、异常结构或超限同样ERROR，不采集locals。限制较原单路径更严格，不能用截断缩小异常链以通过。

保留旧`chain`字段及普通单链用例的原断言：它作为兼容投影，用明确None判断依次优先cause、否则context，指向同一已采集图，不重新读异常“学习”另一版本。投影不代替完整图。原普通ValueError cause的类型/消息列表保持原预期；只有root无cause且无context时，才可形成合法无链。隐藏context、共享节点或假值对象不能因此变空。

### 4.3 独立父链守卫

拟新增`support.validate_exception_chain(detail)`，承接validate\_failure\_reason中全部链检查，覆盖兼容投影及新图。调用顺序明确为：原真实类型与完整消息检查→链守卫→原来源/位置/标准调用链检查，避免新增图一致性错误遮蔽原wrong\_type/wrong\_message断言。链守卫先检查字段类型及图版本/结构、根与详情类型/消息一致、引用/环/限额；未知或损坏协议为ObservationProtocolError。结构合法后，兼容chain或完整图任一表明有链，均用原`unexpected_exception_chain`拒绝，保留原合成负控断言。即使两种表示的链存在性矛盾也不放行；已因有链被拒绝的样本不得冒称某种协议错误校准已通过。只有chain为空、根双边为空且图无其它节点并通过完整一致性检查，才可能放行；缺新字段不能按旧协议默认空链。

所有链相关拒绝统一归此实际函数，外层不得残留另一个not detail['chain']拦截来遮蔽链guard关闭。类型/消息、位置、来源/消费及计数/方法/退出仍分别启用。UNKNOWN/IO/导入/超时、原生unittest格式化器异常均不能变成已采集“无链”。

## 5. 新向量与独立失活校准

原目标12、元14及原1676方法ID全部保留，新增场景只扩既有新增元方法/私有辅助，原6元方法AST不变。原采集/复制/消费/整个原因与整个结果guard校准继续保留。新增三种实际边界独立校准：位置guard、父链guard、共享采集器。每个负控先记录故障确实注入、当前view/派生链与实际消费合法；no-op后，原本“必须拒绝/必须采集”的断言必须真实失败，替身实际调用一次并核对参数，不能靠subTest吞失败或捕获任意异常。

| 向量 | 真实子进程/结果 | 预期 |
| --- | --- | --- |
| A1 同一行审查反例 | 原scanner不变；self.codes()+动态另一assertIn+原断言同一行；包名/discovery各12项、仅shared失败 | 位置guard拒绝歧义；原断言未执行不能代签M3。只关闭位置guard，同一合法view仍通过其它维度，“应拒绝”断言必须失败 |
| A2 紧凑if | M3拥有变异；if头和原共享断言同一行，两入口仅shared失败 | 按保守策略拒绝；分行if或try包围但目标独立行且模板/来源成立的正控须允许 |
| A3 紧凑with | M2拥有变异令calibration退出失败；assertRaisesRegex头与body同一行，两入口仅calibration失败 | 拒绝，不能以整个With体范围通过；原多行with的M1/M2正控仍成立 |
| C1 假值cause | 真实M3内置AssertionError，挂\_\_bool\_\_返回False的cause，再bare raise；两入口 | 图/投影保留cause，父链guard拒绝；不由原生日志推断。只关闭父链guard，其它维度合法时“应拒绝”断言必须失败 |
| C2 假值context且被抑制 | 真实M3异常挂假值context，suppress\_context=True；两入口 | 不因原生不展示而省略context，链拒绝；目标AST仍是独立行原断言，不能先被位置guard遮蔽 |
| C3 cause/context共享节点 | 真实M3异常的两边指向同一假值节点；两入口 | 图为根+1节点、两条边，不误报环；父链guard按链存在拒绝 |

**纯采集器边界：**从真实捕获的异常构造无链、假值cause/context、两条不同分支、共享节点、嵌套假值、\_\_bool\_\_会抛错的节点、自环/双节点环、超节点/深度/消息、读取或消息转换失败等有界向量。检查真实类型/消息/边/抑制标记及布尔转换计数为0；不把\_\_bool\_\_会抛错用例交给原生formatter再将其ERROR误认采集成功。独立关闭实际共享采集器返回空图时，假值边“必须被采集”的原始断言应失败，命中一次；此校准不调用父链策略，避免策略或协议检查替采集器代签。实际子进程的采集器代码段SHA须与该单一实现一致。

**位置/链的独立性：**位置校准使用A1，链本来为空且类型/消息/调用链/来源/消费均合法；链校准使用C1，目标源表达式独立行、来源/标准调用链/消费均合法。只patch实际support对应函数，不关闭整个validate\_failure\_reason；原整体关闭用例仍保留。未知异常、替身未命中、未注入故障或仍被另一检查挡住都不能算该校准PASS。

## 6. 固定角色、方法数与补充审计

设计保持全量**1676**方法、目标12、元14；不将子运行或纯采集向量叠加为方法数。当前24个子运行作为旧角色序列保留，新真实场景与专门no-op重建输入按下表计划，合计**40个子运行**，14个父base视图/清理。纯采集器向量不计入子运行数。其它AST源形状正负控在实际位置组件的结构分析边界验证，不额外启动子进程；组件PASS不能冒称完整子进程PASS，真实来源/消费组合仍由原M1–M3及下表40角色验证。

| 角色组 | 数目 | 说明 |
| --- | --- | --- |
| 原24角色 | 24 | 原健康/M1–M3、错因/输入/消费/缓存及原no-op顺序与义务保留 |
| A1–A3 | 6 | 3场景×两入口 |
| 位置guard关闭 | 2 | A1两入口，在独立校准方法内重建合法负控 |
| C1–C3 | 6 | 3场景×两入口 |
| 链guard关闭 | 2 | C1两入口，在独立校准方法内重建合法负控 |

F3在完整运行前固定新审计的角色/入口/顺序、允许变异配方及期望拒绝原因；原24角色的期望不删除，不沿用旧driver硬编码24作为新完整集合。父BINDING\_EXPECTED增加明确向量角色（旧调用可固定legacy角色+父方法内顺序，不从返回值推导）；新driver对固定40角色、新旧控制程序/采集器SHA、父base/derived/复制/消费及新异常图观测逐项核对。所有BINDING\_MUTATION仍由固定父字节重放，不能接受任意新配方或从运行末尾日志反学清单。私有辅助或断言需额外子运行时，须在F3冻结前明确修订本表与原因；不能看到实际数量后补期望。

40角色中非空异常图是已登记负控观测，不算真实无链正控。对“chain必须拒绝”角色验证实际图符合预先固定边/节点及类型/消息；父拒绝是否正确由真实原因守卫与no-op证明，两层不互相代替。丢角色/事件、未知别名、图/投影与固定向量不符或source漂移均失败。原runner及其指纹范围保持不变，runner PASS与新补充审计PASS仍均必需。

## 7. 1676项、193日志与并行隔离

起点HEAD目前仍ab0ee9c112e69edcca479c0714027ca91a0faf5b；F0重新核对，不能把HEAD相同当工作区字节相同。父设计E0–E4的原1676/1652/24、运行ID及tar成员SHA保持历史；本次确认后源码变化须重新跑同一新固定候选完整unit，不重签旧结果。原1660、前轮1668和当前1676的ID都须保留，24项skip ID及原因逐项一致，不计PASS；新增方法或改skip不是本页授权。

候选用固定HEAD+此前授权测试差量+本修订，当前累计相对HEAD仍预期3个测试源码差量，但本修订只改helper/meta两个源码文件，目标retirement测试不再改。app/decorated.py及contracts/api/http-scenarios.json选HEAD；HEAD没有的tests/test\_api\_deal\_return.py及其7个并行方法不纳入拥有候选，真实工作区原样保留。若HEAD或并行整合起点变化，先列新起点/归属，不撤已进入HEAD的内容。README和索引保留全部既有前缀/其它行；本页不批准并行API验收或提交。

193项忽略日志继续使用原required-ignored-inputs.tar.gz及逐成员manifest，包SHA和193成员SHA双核对；实际RepairFixture读取集仍需精确相等，缺/多/改/绝对路径/越界/重复/链接成员拒绝。只向新的拥有候选还原，原件只读；44项规则及3项离线准备前置按T04同源可复用，否则定向确认。只读既有虚拟环境，conf.ini取CI内存配置，PIP\_NO\_INDEX=1，不进入自动安装。

保全原迁移台账、批准pin、134项保护、193日志、最初失败、历次设计/审查/完整档案及本次独立审查两反例原件。F0存批准前像/指纹，所有新运行用新的外部空目录，原生输出归档为.log/.tar.gz并校验成员SHA；JSON只放摘要/命令/链接。禁止在真实仓库运行旧reproduce-audit.log。新图/位置协议不能改写旧报告格式以伪造“历史也已覆盖”。

## 8. F0–F4分批（本页局部批次）

| 批次 | 工作 | 退出条件 |
| --- | --- | --- |
| F0 批准/冻结 | 用户确认本页rev.1；存确认原文、批准稿、当前源码/方法/1676/193/历史及并行前像；建立本页七要素骨架 | 起点及归属可核对，未确认不改实现 |
| F1 RRA1 | 独立位置guard、两类精确模板与歧义拒绝；A1–A3及位置单独失活 | 新反例拒绝，原M1–M3/无歧义正控不误拒；位置no-op确实破坏否定断言。RRA2此时未关闭 |
| F2 RRA2 | 单一真实采集代码段、完整双边图/兼容投影、独立父链guard；C1–C3、纯采集与两种no-op | 假值/抑制/共享与异常边界准确；采集器及链guard分别失活有效，原有校准保留 |
| F3 集成/冻结候选 | 12+14定向、原断言/方法AST、README追加、新40角色/配方/控制程序及完整输入预先固定；193前置就绪 | 仅授权差量、所有故障实际命中；47前置同源PASS或定向补；不根据结果补期望 |
| F4 完整验收/交付 | 同一候选统一unit一次及补充审计，原1676/24skip与历史/并行核对，文档门禁及七要素补实际结果 | runner及审计均PASS，完整原件可复现，纯设计/旧PASS不代签；不commit/push |

## 9. 批准时逐项验收方案（历史计划；实际结果见第11节）

| ID/义务 | 正控与预期 | 负控/独立失活及证据 |
| --- | --- | --- |
| V01 AST模板/作用域 | 原共享表达式、原多行calibration及M1–M3双入口原因匹配；空白/注释/括号不改变AST时允许；分行try/if包围不掩盖原目标 | 错接收者/参数、嵌套同名方法、缺/多目标、位置字段缺失明确拒绝/ERROR，不放宽到整函数/with体 |
| V02 同一行拒绝 | A1生产scanner保持原SHA；A2/A3均为拥有变异且12项中只出现指定失败 | 两入口分别按歧义/形状原因拒绝；原共享断言在A1保留却未执行。字符串/注释中的分号不误判；元组/条件包装和额外执行语句拒绝 |
| V03 位置guard失活 | A1类型/消息/来源/标准链、空异常图与消费全部合法 | 仅关闭实际validate\_assertion\_site；其余守卫启用，替身一次及原参数，“应拒绝”断言必须真实失败；其它guard或未知异常挡住不算 |
| V04 完整异常图 | C1–C3两入口捕获真实err；cause/context同时记录，抑制标记保留，共享引用不是环；普通旧chain断言不变 | 假值边、嵌套假值、另一分支丢失均不允许；无链正控必须根双空。采集失败不能返回空图 |
| V05 有界/非法协议 | 实际单一采集器纯向量验证\_\_bool\_\_/hash/eq不调用，图与投影一致 | 真正环、超限、消息失败、缺版本/根/边、重复/悬空/不可达节点及空chain伪装图均ERROR或明确链拒绝；不以任意Exception作成功 |
| V06 采集器失活 | 真实假值异常对象经过同一EXCEPTION\_CAPTURE原字节应保留边；代码段SHA与child匹配 | 仅关闭实际采集函数返回空图，原“应采到边”断言必须失败，命中一次；不调用父拒绝策略替采集正确性代签 |
| V07 父链guard失活 | C1采集完整非空图，AST位置/来源及其它结果维度全部合法 | 仅关闭实际validate\_exception\_chain，不残留外层旧chain判断；两入口对应“应拒绝”断言真实失败，命中/参数准确 |
| V08 原断言/方法 | 目标文件字节不变，12目标/14元，原6元AST不变；原1676精确集合 | 删断言/删方法、重复发现、新增顶层方法或skip变化不能签收；M2及原各guard关闭仍须保留并通过 |
| V09 字节与40角色 | 原RDR2捕获=base=复制、派生链与实际编译/schema消费继续匹配；新40角色在F3预先固定 | 未知角色/配方/事件/采集器hash、消费/源码漂移、缺编译/缓存及错误buffer仍失败；不能只检查最终数量 |
| V10 193日志/历史 | 包与193成员SHA、实际fixture依赖集、134保护及全部旧证据前后相同 | 缺/多/改/危险成员拒绝，旧反例原件与1676档案不重写，fixture前置不足NOT\_RUN/ERROR而非skip |
| V11 完整unit | 同一固定候选1676发现/执行，0失败/错误，24原skip ID/原因一致；runner PASS及新补充审计PASS | 旧1676/本轮定向不代签新源码；输入改变按T04重验，保留首轮失败；不重复计算40子运行 |
| V12 文档/隔离 | Ruff app+修改测试、HTML生成MD/双索引/链接/术语/pending、索引4回归、只读开发库表及工作区前像核对 | 并行差量不混入，服务不重启，无开发/生产写入、stage/commit/push；文档后写状态单独门禁，不冒称冻结候选含后写结案文字 |

确认后在相应拥有候选执行（目录须每次新/空；本段不是当前已跑结果）：

```
PIP_NO_INDEX=1 <已安装python> scripts/test_preflight.py --output-dir <新preflight目录>
<已安装python> -m unittest tests.test_api_gates_retirement -v
<已安装python> -m unittest discover -s tests -p test_api_gates_retirement.py -v
<已安装python> -m unittest tests.test_unittest_discovery_binding -v
PIP_NO_INDEX=1 <已安装python> -m unittest tests.test_agent_rule_repair tests.test_codex_runtime -v
PIP_NO_INDEX=1 <已安装python> scripts/run_test_gates.py --gates unit --output-dir <新gate目录>
<已安装python> <F3预先固定的新补充审计driver> <固定候选和新原始输出>
```

相同候选、命令、解释器/已装依赖、CI配置与完整输入匹配时按T04复用同层证据；源码/helper/控制程序/期望角色有变化就重跑受影响门禁及规定上层。本机只有3.11真实结果，不能将AST语法兼容或模拟缺位置当成3.8–3.10已验。平台/环境不足如实NOT\_RUN，不能降断言、放开歧义或自动安装。

## 10. 风险、七要素骨架与回退

主要风险：保守AST策略误拒原模板；图采集把共享引用当环或漏抑制context；no-op被其它检查遮蔽；改child角色后沿用旧24计数；原生formatter自己求真值影响采集器测试。分别以原M1–M3正控、双边图/DAG纯向量、三独立校准、F3预先40角色及formatter之前的实际共享采集器边界防护。未知异常仍ERROR，不伪装为目标原因。

七要素骨架（实施后同批补实际结果）：①定位本次两P2与审查原件；②行号代替表达式、真值代替存在性的行为根因；③同一行和假值/双边链的测试盲区；④实际最小helper/meta修改；⑤V01–V12及三新增独立校准真实结果；⑥全部原因分支/图遍历/父字节与并行边界排查；⑦持久化现有方法内新增向量及README复现、新固定审计。批准时未填修复PASS；本轮实际结果见第11–12节。回退仅撤本页批准hunk，旧台账/193/全部历史和并行改动保留，不整文件checkout或删他人文件。

## 11. 唯一执行状态与逐项实际验收（2026-11-25）

**F0–F4完成，RRA1/RRA2修复验收通过；未stage/commit/push。**确认原文与批准稿SHA见[authorization.json](../qa/evidence/unittest-discovery-rra1-rra2-revision-design-2026-11-25/implementation-20261125/authorization.json)，批准前像、旧台账/历史保持原字节。本节是执行事实，第9节保留批准时计划。原目标retirement测试整文件不变，原6元方法AST不变，12/14及全量1676方法集合不增减。

F0批准/起点与并行冻结；F1保守AST位置/歧义拒绝及单独失活通过；F2完整cause/context双边图、兼容投影、父链守卫/实际共享采集器分别失活通过；F3定向26、保全、40角色/配方预先固定、候选preflight和47前置通过；F4原统一unit与补充绑定审计均PASS。完整运行ID：f5052ac9-cac9-4fa4-b0e1-bcc75d36457a，开始2026-11-25T03:37:21.951825+00:00，结束2026-11-25T03:47:46.892459+00:00；1676项、1652实际通过、24原skip、0失败/错误。方法全集与24项skip ID/原因逐项等于前轮，不将skip算通过、不叠加40个子运行或纯向量数量。

| ID | 实际结果与证据 |
| --- | --- |
| V01 AST模板/作用域 | PASS。原M1–M3和两入口正控保持；严格匹配共享独立Expr及calibration多行单item With；4项结构正控、7项形状/作用域/语法/位置缺失负控通过。真实with退出只按头部，不扩整块；原self.codes()参数保留。 |
| V02 同一行拒绝 | PASS。A1原生产scanner有效但另一断言同一行先失败，两入口按ambiguous\_assertion\_site拒绝；A2紧凑if、A3紧凑with两入口均拒绝。仍核对12方法/指定单一失败/0 errors/skip、来源及实际消费，未用配方白名单替位置检查。 |
| V03 位置guard失活 | PASS。A1两入口分别只关闭实际validate\_assertion\_site；其它维度合法且启用，原应拒绝断言真实失败，替身一次调用及参数正确。原整体原因/结果guard关闭均保留。 |
| V04 完整异常图 | PASS。C1假值cause、C2假值context且抑制、C3共享节点两入口均保留准确节点/边/消息/标记，chain不再丢空，父链guard按unexpected\_exception\_chain拒绝。新图与旧普通ValueError单链断言均通过；共享节点非环。 |
| V05 有界/协议 | PASS。7项真实异常采集正控、7项采集拒绝（含从实际CHILD函数AST执行的真实260层traceback）、9项非法图协议负控通过。未调用异常对象的bool/hash/eq/repr；环/节点/消息/读失败与悬空/重复/缺边/缺根等精确分类，未知协议用非AssertionError的ObservationProtocolError，不截断放行。 |
| V06 采集器失活 | PASS。实际共享EXCEPTION\_CAPTURE在parent与CHILD使用同一原字节，SHA核对；仅关闭实际导出采集函数返回空图，原“应采到边”断言真实失败、命中一次且对象身份正确；不调用父链策略代签。原生formatter的求真值不混入此边界。 |
| V07 父链guard失活 | PASS。C1两入口完整非空图及合法位置/来源/消费；仅关闭实际validate\_exception\_chain，外层没有旧chain判断遮蔽。原应拒绝断言真实失败，替身一次及真实详情参数正确。 |
| V08 原断言/方法 | PASS。目标12方法文件整字节等于F0；元14集合不增减、原6方法AST不变；原1676全集精确相同。原M2及采集/复制/消费/原因/结果失活用例保留。[保全摘要](../qa/evidence/unittest-discovery-rra1-rra2-revision-design-2026-11-25/implementation-20261125/preservation-check.json)、[完整方法/skip原件](../qa/evidence/unittest-discovery-rra1-rra2-revision-design-2026-11-25/implementation-20261125/method-set-audit.log)。 |
| V09 字节/40角色 | PASS。先由原24历史序列+批准新增向量固定40角色，不从新日志学习。base/derived/配方逐字节重放，实际编译/schema消费、包/别名、方法/退出、所有新异常图及采集器/控制程序SHA核对。完整3067输入及CI配置前后稳定；14base/14清理、位置2/链2/采集器1独立失活均有记录。[运行前角色计划](../qa/evidence/unittest-discovery-rra1-rra2-revision-design-2026-11-25/implementation-20261125/approved-role-plan.json)、[固定输入](../qa/evidence/unittest-discovery-rra1-rra2-revision-design-2026-11-25/implementation-20261125/candidate-freeze.json)、[审计结果](../qa/evidence/unittest-discovery-rra1-rra2-revision-design-2026-11-25/implementation-20261125/binding-audit.json)。 |
| V10 193/历史 | PASS。原包/193成员SHA与实际RepairFixture复制依赖集精确相等；134保护及F0旧文件/旧设计/审查/失败/完整档案不变。缺/多/改/链接/越界/重复成员反例拒绝；原台账与批准pin不重写。[还原校验](../qa/evidence/unittest-discovery-rra1-rra2-revision-design-2026-11-25/implementation-20261125/required193-restore.json)、[历史与隔离原件](../qa/evidence/unittest-discovery-rra1-rra2-revision-design-2026-11-25/implementation-20261125/workspace-scope-audit.log)。 |
| V11 完整unit | PASS。同一冻结候选完整1676项，1652实际通过、24原skip不变、0失败/错误；runner与补充审计均通过。新源码没有借用旧1676 PASS。[汇总](../qa/evidence/unittest-discovery-rra1-rra2-revision-design-2026-11-25/implementation-20261125/full-unit-summary.json)、[完整原生档案](../qa/evidence/unittest-discovery-rra1-rra2-revision-design-2026-11-25/implementation-20261125/full-unit-originals.tar.gz)、[成员SHA校验](../qa/evidence/unittest-discovery-rra1-rra2-revision-design-2026-11-25/implementation-20261125/full-unit-archive-manifest.json)。 |
| V12 文档/隔离 | 源码Ruff及开发库只读表清单/原件/并行前像核对通过；HTML生成MD、双索引、链接、术语、pending、索引4回归及HTTP/浏览器文档交付以[最终文档检查](../qa/evidence/unittest-discovery-rra1-rra2-revision-design-2026-11-25/implementation-20261125/delivery-checks.json)为准。未改产品/规则/runner/CI/依赖/pin；真实工作区并行内容不回退、不提交。 |

**签收范围：**拥有候选选HEAD的app/decorated.py、contracts/api/http-scenarios.json，排除HEAD没有的并行7项API方法；实际工作区并行文件与F0相同、原README前缀保留。本次只签隔离候选，不签混合工作区或并行API的HTTP/浏览器/真实后端。最终源文档后写执行结果另跑文档门禁，未把候选冻结之后的文字冒称原运行输入。

复现：按[冻结/193还原执行器原件](../qa/evidence/unittest-discovery-rra1-rra2-revision-design-2026-11-25/implementation-20261125/freeze-driver.log)改为新拥有目录，保留既有运行时、CI内存配置和PIP\_NO\_INDEX=1，先preflight/47前置，再统一unit及已固定[绑定审计执行器](../qa/evidence/unittest-discovery-rra1-rra2-revision-design-2026-11-25/implementation-20261125/binding-audit-driver.log)；角色/输入/控制程序先冻结，禁止覆盖历史输出或执行旧reproduce-audit.log。实际命令、完整输出、环境、冻结与结果均在本轮tar内，不需重跑已匹配的同候选流程凑数。

## 12. 复盘：同一行归因与假值异常链遗漏（七要素）

1. **定位：**support原\_site/validate\_failure\_reason只比行号，CHILD.failure按真值遍历异常链；独立审查的真实两入口A1/C1原件保持不变。本次位置与完整图结果见f1-target26.log、f2-target26.log、f3-target26.log及最终原生档案。
2. **根因：**用“同一源行”替代目标表达式身份；用异常对象真假替代cause/context是否存在，并以单路径投影代替完整双边信息。其它SHA/配方防线不能弥补原因predicate的语义丢失。
3. **测试漏洞：**旧同函数错误raise位于另一行；旧链用普通真值ValueError，没有假值、抑制context、共享分支及独立采集器失活。原四守卫失活有效但未覆盖这些具体边界，不能把它们概括为全部失效。
4. **实际最小修复：**仅helper/meta两个测试源码；新位置guard采用原AST模板和歧义拒绝；单一EXCEPTION\_CAPTURE完整图/兼容投影及独立父链guard，保留原类型/完整消息/来源/标准链/消费检查。目标测试整文件、原断言/方法、生产代码与门禁不变，README只追加本专项。
5. **防护与真实结果：**A1–A3/C1–C3双入口、位置2/父链2/采集器1独立no-op通过；7采集正控、7采集拒绝、9协议负控、4/7位置结构向量有效。定向26、完整1676集合及40角色审计均通过，24skip不变、不算通过，原件与SHA可复现。
6. **同类排查：**两种原因分支、目标作用域/紧凑语法、全部cause/context选择和遍历、投影、共享/环/限额、真实traceback与原生formatter边界均纳入；明确协议ERROR不被AssertionError否定用例吞掉。原RDR2父字节/实际消费和全部旧校准保留；193实际fixture、历史及并行差量精确核对，不代签并行功能。
7. **新增预防：**现有元方法内持久化新向量、三独立失活及非法协议分类；复现python -m unittest tests.test\_unittest\_discovery\_binding -v。README新增入口；完整签收同时固定40角色/配方和实际控制程序/采集器SHA，要求原runner+补充审计双PASS，防止仅凭行号、空chain或最终数量交付。回退只撤本轮hunk，保留全部历史和并行内容。
[Markdown 版](unittest-discovery-rra1-rra2-revision-design-2026-11-25.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
