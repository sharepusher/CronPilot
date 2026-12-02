# unittest discovery RDR1/RDR2正式修订设计 rev.1（2026-11-24）

> HTML 版：[unittest-discovery-rdr1-rdr2-revision-design-2026-11-24.html](unittest-discovery-rdr1-rdr2-revision-design-2026-11-24.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# unittest discovery：RDR1/RDR2 正式修订设计

rev.1 · 2026-11-24 · **2026-11-25按已批准rev.1完成E0–E4；验收通过，未commit、未push。**无产品/API/前端可见变更。

承接[独立审查的两项P2](../qa/unittest-discovery-independent-review-2026-11-24.html)，保留[原修复设计及B0–B3证据](unittest-discovery-module-binding-repair-design-2026-11-24.html)。入口：[字节绑定](#rdr2) · [原因守卫](#rdr1) · [逐项验收](#acceptance) · [历史/并行隔离](#isolation) · [唯一状态](#state)。

## 版本记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| rev.1（实施记录） | 2026-11-25 | 按批准方案完成E0–E4；1676项、24项原skip，补充绑定审计及保全通过。批准方案原文及历史计划保留，实际验收与七要素见第10–11节；未commit。 |
| rev.1 | 2026-11-24 | 首次修订方案：受控字节视图绑定初始复制、派生变异、实际编译与schema读取；真实失败类型/消息/断言位置核对及独立关闭原因守卫；E0–E4分批、方法/193日志保全和隔离候选验收。 |

## 交付契约矩阵

| 对象/调用方 | 认证/唯一性与输入责任 | 非法/缺失行为 | 结果、浏览器与文档交付 |
| --- | --- | --- | --- |
| 父进程采集/复制/变异，拥有文件 | 原工作区只读，单次受控采集的bytes为权威；父SHA与复制同源，变异有显式链 | 类型、集合、身份、采集中漂移或未知变异失败，不刷新期望掩盖 | base/derived/copy摘要、原生边界日志与差量；本页HTML/生成MD/双索引；产品浏览器不适用 |
| 两个真实unittest子进程入口 | 隔离解释器进程，不建模块别名；父进程持有不可变期望，实际编译/数据读取产生消费记录 | 缓存绕过编译、来源错误、消费摘要不符、遗漏或未知事件不能PASS | 完整方法、来源、消费、错误和退出证据归档.log/tar；不与父层方法数相加 |
| TestResult失败记录与父判定器 | 从实际异常三元组采集，不由场景名称推导成功原因 | 同ID但错类型、消息、阶段、调用位置或异常链均拒绝；RuntimeError不代签 | 精确原因策略与关闭守卫校准；不改变生产扫描器/原断言 |
| 完整unit、历史与并行内容 | HEAD+前轮授权差量+本轮确认差量；193日志按旧SHA还原；只读既有运行时、CI内存配置 | 缺前置NOT\_RUN/ERROR，不skip；混合工作区与隔离候选不能互相签收 | 原始失败和原迁移账保留；不操作用户服务、开发/生产资源，不代签并行功能 |

## 1. 问题、根因与设计目标

RDR1：CHILD当前仅序列化失败方法ID，\_assert\_result据方法集合/退出码/来源路径判断失活。独立审查已在拥有副本中让同一test\_shared\_removal抛无关AssertionError，两入口均被当作M3目标失败接受。现有直接校准对无关AssertionError/RuntimeError的防护有效，缺口位于更外层进程结果判定器，不能笼统说原校准全部失效。

RDR2：setUp先记录parents，再copyfile重新读原件，最后与“再次读原件”的摘要比较。来源在采集与复制之间变化时，副本和新原件一致，但parents仍旧；独立反例仅追加注释即可使两个入口都通过却记录错误父指纹。目标是绑定实际数据流，不能以最后重算摘要或只核对\_\_file\_\_路径替代。

本方案保留动态\_\_name\_\_、mock一次/原参数、finally恢复、原共享删除assertIn及原方法集合；只补失活原因与字节身份。历史1668项隔离unit的PASS仍是当时运行事实，本方案不改签；修订后输入改变必须重新验收。

## 2. 范围、组件与备选取舍

确认后仅改：tests/test\_unittest\_discovery\_binding.py；tests/test\_api\_gates\_retirement.py中既有校准的诊断msg（不改变异常类型/匹配的共享标记/调用/恢复）；新增tests/discovery\_binding\_support.py纯测试工具；tests/README.md本专项追加；本设计、生成MD、自己的双索引条目及新证据。不改app、生产scanner/common/schema、统一runner、CI、规则、依赖或旧批准pin。helper不定义TestCase、不导入其它测试类形成重复发现。

helper职责分为输入采集/复制与派生视图、子进程实际消费/失败采集、父验证三个部分。父测试使用模块对象support调用和patch.object(support, ...)校准，不缓存会使补丁落空的函数别名；目标测试继续绑定\_\_name\_\_。必要时按AST结构组织helper，不为最少行数把全部逻辑塞入CHILD字符串。

推荐保留标准unittest和标准SourceFileLoader加载行为，只在拥有子进程观测实际source\_to\_code数据及schema文本读取；不另造MetaPathFinder、不复制生产load/验证算法。备选仅“多记消息+复制后hash”仍有错误来源、缓存及读取竞态；全局模块别名、改discovery根、按结果刷新parents、过滤失败/删用例均不采用。当前API已读本机unittest、pathlib、importlib和实际common.load，定位见[API核对记录](../qa/evidence/unittest-discovery-rdr1-rdr2-revision-design-2026-11-24/api-boundaries.log)；这里没有宣称其它Python版本已运行。

## 3. RDR2：采集、初始复制、变异与消费绑定

### 3.1 受控输入集合与一次权威采集

基础输入为目标retirement测试、生产retirement.py、common.py、retirement.schema.json；当前实际存在的Python包标记scripts/api\_gates/\_\_init\_\_.py同等纳入。tests/\_\_init\_\_.py及scripts/\_\_init\_\_.py当前缺席，记录缺席而非制造文件。只跟踪实际Python包链，不递归复制无关目录。实际存在/缺席集合与类型在采集前、复制结束、每次子运行前后核对；新增/删除/换类型或符号链接均拒绝，不自动接受新marker。

入口先登记清理、固定路径/类型/身份/模式及包标记集合，再用不跟随符号链接的受控文件句柄读取；在支持的macOS/Linux使用O\_NOFOLLOW并核对lstat/fstat的常规文件身份，读取中尺寸/身份/模式变化失败。每项一次采集为不可变bytes；SHA和复制都使用这个同一对象。支持平台缺必要能力必须明确ERROR/NOT\_RUN，不退回可跟链接的弱分支。

复制只write捕获bytes，不重新开原件“学习”新内容。写后摘要须等于捕获SHA，模式/集合也一致。原件的后续新鲜读取只用于漂移观察，不能覆盖捕获bytes或parents；采集窗口内源改变、读失败或marker变化即停止，不在同次运行静默重试。采集开始前已完成的合法编辑可成为新的捕获视图，不能声称拥有更早的父SHA。跨文件一致性依入口身份/集合与结束新鲜观察核对，不能把单文件逐一稳定冒称全仓原子快照。

### 3.2 不变式及变异链

```
正常：SHA(捕获bytes) = base_parent_sha = initial_copy_sha = 每次实际消费sha
变异：base_parent_sha = initial_copy_sha（不改写）
      变异before_sha = 当前已登记derived视图sha
      变异after_sha = SHA(由该视图按唯一配方生成的bytes)
                   = 写入副本sha = 每次实际消费sha
```

base和derived映射只从权威bytes创建，父进程保持只读期望；\_mutate从已登记视图计算diff/结果，先确认磁盘副本仍等于该视图，唯一目标匹配后写入，再验证。连续负控有逐步before/after链，不能始终把第一代parents冒充最近父项。正常与变异要区分，不能要求合法变异的消费SHA等于未变的base。未知额外变化、孤立diff或不一致before SHA失败，不把磁盘新内容当作新批准基线。

### 3.3 实际消费观测，禁止“预哈希即消费”的替代

**Python源码：**子进程在加载目标模块之前包装标准SourceFileLoader.source\_to\_code，仅对拥有根内源码记录。直接从该方法收到的不可变bytes计算摘要，随后把**同一个对象**交还原source\_to\_code编译；记录实际loader.name、解析路径、摘要及编译成功事件。无重新打开文件取hash，无自写生产算法。拥有根外依赖按原方法执行，不改变导入协议或加sys.modules别名。

父端校验全部事件的路径/类型/摘要及集合，不只看最后一个。目标测试两种模块名映射到同一物理输入；健康模式只允许对应别名，M1的discovery已知会额外导入包名版本，必须明确登记这一允许事件，不能因此放开任意别名。包标记如果实际编译也必须有消费记录，缺席的包必须保持namespace；包被外部常规包抢占、未知拥有源码被加载均失败。

环境仍禁写bytecode，但这不等于禁读已有pyc。若pyc绕过source\_to\_code导致必需编译记录缺失，明确拒绝；不能用\_\_file\_\_或磁盘事后摘要补造记录。当前每次拥有根全新，正常不应有缓存；负控须覆盖合法缓存导致执行但缺源码编译证据的边界。

**schema：**真实common.load调用Path.read\_text后直接json.loads。子进程仅在逻辑schema路径的Path.open文本边界提供由一次受控读取bytes构成的BytesIO/TextIOWrapper，保持传入encoding/errors/newline语义；在实际完整read返回时记录同一原始buffer的SHA，再由原Path.read\_text/common.load交给真实json.loads。其它路径完全委托原方法，不能重写unique/schema验证或伪造读取成功。局部包装在finally恢复；非完整读取、路径越界/换链接、解码错误或无真实schema消费记录均拒绝。

父期望摘要只保存在父的不可变视图；子报告是观测值而非批准来源，不能读回子报告来重建期望。消费集合必须覆盖应有源码、实际包标记及schema；所有重复读取事件均匹配derived视图。记录真实控制程序字符串与命令摘要，子输出新鲜且有完整性校验；来源/方法/退出检查继续保留。

可观察漂移边界包括采集、复制、编译buffer、schema读取和前后集合。若来源ABA变化实际被编译/解析读取，消费摘要必须捕获；未在任何边界被读到且已恢复的写入没有改变实际消费，本方案不承诺内核级监控每一次写入。不得用原件最后已恢复为由放行实际消费过的新字节。

## 4. RDR1：真实失败原因、阶段与守卫关闭校准

### 4.1 从真实异常三元组生成证据

在TestResult.addFailure(test, err)的真实入口、调用super之前采集：完整实际test.id；err的真实类型身份/限定名、消息；异常cause/context类型与消息；traceback中的源码路径、函数名、行位置及已绑定的消费SHA。保留原failures/errors/skipped与原生日志。addError保持独立；意外subTest失败或缺失/重复详情不得合并成预期单一失败。不采集frame.locals或任意业务对象。

父端从自己持有的derived测试源码bytes建立唯一AST断言位置表，绑定文件SHA/函数/表达式位置，不从子报告自行学习期望位置，也不硬编码会因加行失效的旧行号。核对最后所属项目源码帧及标准断言调用链：生产函数里抛的AssertionError不能被视作测试assertIn失败。同文件/同函数但另一个raise或伪造标记也必须拒绝。消息只是维度之一，不能替代位置和阶段。

原因链与栈记录设置visited及有限长度，重复/截断/无法序列化按协议错误拒绝。AST定位不接受整个函数或整个with主体作宽范围；同一行多执行点无法唯一归因时失败，不放宽匹配。除位置外还核对真实标准assertIn/fail或assertRaisesRegex退出调用链，防止同一行在参数求值或其它raise处伪造消息。

### 4.2 三类既有变异的批准原因策略

| 场景 | 模式/期望失败 | 必须匹配的原因 |
| --- | --- | --- |
| 健康正控 | 包名与discovery均原12项，失败/错误/skip为0 | 无失败详情；方法及消费集合完整，不允许孤立详情 |
| M1固定包名patch | 包模式健康；discovery仅test\_disabled\_scanner\_calibration失败 | 真实内层共享断言未抛出，失败位置在该方法的assertRaisesRegex退出；不是生产函数抛错、别的方法或mock调用检查失败 |
| M2删除共享断言 | 两个模式仅上述calibration失败 | 同一“共享断言未抛出”阶段；已登记的唯一M2变异/派生SHA仍独立核对 |
| M3关闭生产RET-04 | 两个模式仅test\_shared\_removal失败 | 真实内置AssertionError，缺shared\_asset\_removal的原assertIn调用位置；限定消息及原RET-04标记，最后项目帧不能落在scanner/common等其它函数 |

为M1/M2在原校准的assertRaisesRegex上下文增加专用msg：CAL-RET04 EXPECTED\_SHARED\_ASSERTION\_NOT\_RAISED。原AssertionError类型、RET-04共享标记匹配、self.test\_shared\_removal、mock一次/原参数、finally恢复全部保留。预期标准消息为“AssertionError not raised : ”加该msg；M3为“'shared\_asset\_removal' not found in set() : RET-04 shared\_asset\_removal guard”。匹配须完整锚定，且同时满足消费SHA和AST位置；版本差异只能有源码依据的显式策略，不能见到FAIL后自动放宽。

### 4.3 同方法无关异常必须拒绝，关闭原因守卫必须破坏否定用例

负控使用真实子进程：在拥有scanner里让共享删除路径抛无关AssertionError（与审查相同）；再使其抛**完全伪造M3标记/消息**但来源仍为生产函数。两种模式均只产生同一test\_shared\_removal失败，方法/退出/来源文件和消费SHA其它维度合法。调用M3原因策略时必须分别以wrong\_message或wrong\_origin/phase拒绝；RuntimeError仍在errors拒绝。另测同一方法内错误raise位置、异常链伪装、缺少或重复原因记录。

关键校准只将实际support.validate\_failure\_reason替换为no-op，其它计数、方法、退出、输入/消费检查保持启用；须证明替身实际被调用及参数/阶段正确。输入字节按已登记的负控视图合法，故不能靠“场景标签不同”或另一SHA白名单提前拦截来冒充原因守卫生效。no-op后同一负控原本“必须拒绝”的断言应真实失败，元校准才可通过；若仍被其它守卫拦住、替身未命中、发生不相干异常或没注入故障，校准FAIL/ERROR。保持现有整个\_assert\_result关闭校准，不能用它代替独立原因守卫关闭。

## 5. 防护测试布局与错误分类

原RetirementTests的12个方法及DiscoveryBindingTests的6个方法ID全部保留。helper仅工具不产生额外发现；新增下列8个顶层元测试ID，场景细分用有界子向量，不与全仓方法数混加：

```
test_reason_rejects_same_method_unrelated_assertion
test_reason_rejects_forged_marker_and_wrong_origin
test_reason_guard_disabled_calibration
test_capture_drift_and_inventory_rejected
test_copy_binding_and_lineage_rejected
test_actual_consumption_binding_rejected
test_input_guards_disabled_calibration
test_marker_and_cache_boundaries
```

新输入/原因校验使用显式条件抛出明确错误类型及reason\_code/stage/path，不用可能被-O取消的裸assert作为守卫；否定用例匹配真实边界，不捕获任意Exception当成功。需要兼容原父断言的校验异常可继承AssertionError，但新反例仍必须核对精确类型/原因。未知IO、导入、超时或协议异常列ERROR，不能转成某个预期拒绝。关闭guard的元校准必须让对应否定断言失败，不能用subTest在中间吞掉它。

采集漂移guard、复制绑定guard、消费绑定guard分别校准，必要时直接在实际校验函数的边界做单独正负控，避免其它防线遮蔽。尤其消费绑定用在真实get\_data→source\_to\_code或schema完整read边界注入无行为变化的注释/空白：磁盘前后和其它维度仍合法，子12项本身通过，但消费SHA错误应拒绝；仅关闭消费检查后，该否定断言须失败。复制guard的独立校准不靠后续消费检查“替它通过”。

旧RDR2 driver以copyfile为注入点；实现更换读取/写入方式后，旧脚本不再触发注入或报AttributeError不能当修复证据。迁移新向量到真实采集/写入边界，记录fault\_injected及实际路径/阶段；未触发则NOT\_RUN/ERROR。旧脚本和日志保持历史，不重写。新driver默认外部新/空输出，拒绝历史目录/符号链接，不覆写证据。

## 6. 原断言、193项日志、历史与并行隔离

以原1660方法集合、前轮新增8项形成的1668为本次起点；本轮新增8项后隔离完整unit预期1676项（新增14元方法中的8项，不重计原6项）。RetirementTests仍12项，元类由6增至14；顶层新ID明确登记，不能从实际结果本身反推期望。原共享assertIn及两参数、原10项中的8个未变AST方法继续核对；只允许本页明确的诊断msg变化。24项旧skip的ID与原因逐项比对，新增/变因须Review，不计为PASS。

当前观察HEAD为ab0ee9c112e69edcca479c0714027ca91a0faf5b。E0先核对该起点、前轮授权discovery差量和并行清单；有漂移先列影响，不无声换基线。最终拥有候选用该HEAD+前轮授权差量+本修订，app/decorated.py、contracts/api/http-scenarios.json和HEAD没有的7项API测试保持源任务隔离，真实工作区不回退/删除。若确认时HEAD已整合并行内容，必须另核对整合起点与影响，不能擅自撤HEAD已包含的改动。

193项必需.log沿用前轮required-ignored-inputs.tar.gz及其成员清单，归档总SHA与逐成员SHA双重核对，精确对应原RepairFixture读取集。只向本次拥有候选安全还原：拒绝绝对/越界/重复/链接或未知成员；缺、篡改、额外成员均失败，不skip。只读既有虚拟环境，候选conf.ini复制conf.ci.ini内存配置，PIP\_NO\_INDEX=1，不进入自动安装。先核对44项规则/3项离线准备前置，能复用同源原件才复用；缺前置不能再耗时跑全量凑结果。

原迁移台账、所有批准pin、前轮设计/审查/原生失败/完整unit档案与193原件不改写。本轮输入快照、原因证据、关闭校准和结果全部新目录，原134项规则/历史保护、193日志、前两份原始日志及前两轮完整证据树前后核对。并行API的2项request context问题不在本范围，不代签其HTTP/浏览器/真实后端。已有1668项PASS不可当本修订PASS，隔离PASS不可当混合工作区PASS。

## 7. E0–E4分批（本页局部批次）

| 批次 | 工作 | 退出条件 |
| --- | --- | --- |
| E0 批准/冻结 | 用户明确确认本页rev.1；冻结批准稿、HEAD/前轮差量/并行清单/旧方法与193成员；先建立七要素骨架和唯一义务矩阵 | 所有权、起点、完整输入与原件可核对；设计确认前不改实现 |
| E1 RDR2 | helper的捕获/复制/派生链、实际编译/schema读取观测及独立输入守卫校准 | 真实消费正控与竞态、marker、缓存、错误字节反例通过；旧双入口12项仍通过。原因P2此时尚未关闭 |
| E2 RDR1 | 真实异常记录、专用阶段msg、AST断言位置/消息策略及独立原因guard no-op校准 | M1–M3真实预期原因匹配；同方法无关/伪造消息来源反例拒绝；关闭原因guard确实破坏否定用例 |
| E3 集成/输入预备 | 原12+元14全通过、源码结构/原断言/方法集合与历史校验；补README/文档，再冻结完整拥有候选及193日志/运行时 | 故障确实注入、各guard真实命中、无并行混入；前置47可复用或定向确认，不把方法数跨层相加 |
| E4 完整验收/交付 | 同一候选现有统一unit完整门禁一次；补真实逐项证据和七要素；HTML/MD/双索引和范围复核 | 1676项完整集合、0失败/错误、skip逐项；输入前后稳定。源码/依赖变动按T04重验，不为汇报再跑；不commit/push |

## 8. 批准时逐项验收矩阵（历史计划；实际结果见第10节）

| ID/边界 | 正控 | 负控/关闭校准与强制结果 |
| --- | --- | --- |
| V01 原断言/方法 | 目标12、元14及全量1676明确ID；原断言两参数及未变AST、动态patch/mock/恢复仍在 | 漏旧方法、重复别名发现、未知skip、扩大消息正则/删断言不能通过；保留M2 |
| V02 原件采集/包集合 | 现有5个文件一次权威bytes采集；缺席marker如实记录；采集前合法编辑的视图正确入账 | 采集窗口变字节/身份/模式、删/加/换marker、链接、读失败必须精确拒绝；不得用最后fresh hash更新parents |
| V03 复制/派生链 | 捕获SHA=初始复制；M1/M2/M3唯一配方得到已登记derived SHA；重复受控变异逐代关联 | 捕获后源变化、写入不同bytes、错误before/after、未登记变化拒绝；各实际校验边界独立guard-off不能由其它防线代签 |
| V04 实际消费 | 实际编译bytes、schema真实完整read与derived一致；重复事件全部正确；命令/控制程序摘要可追溯 | 只在编译/读取buffer改注释/空白而磁盘恢复或未变，方法仍全通过时必须按消费错误拒绝；消费guard no-op后否定断言失败；缺编译事件/合法pyc绕过、外部包抢占/未知事件拒绝 |
| V05 原因正控 | 健康零失败详情；M1包正控/M1发现、M2双模式、M3双模式匹配各自真实类型/消息/AST阶段/来源 | 缺/重复详情、错方法、错异常链、错位置、缺stage标记均拒绝；不能仅正则扫stdout或只看失败ID |
| V06 同方法无关异常 | 输入与消费合法，目标方法和退出形态与M3一致 | 无关AssertionError、伪造完整消息但生产来源、同函数错误raise点、RuntimeError，均精确拒绝；原同方法反例必须真正注入并执行两入口 |
| V07 原因guard失活 | guard启用，上述错因负控被该原因边界拒绝 | 只关闭原因predicate、其它维度合法且guard替身实际命中，负控“应拒绝”断言真实失败；否则校准失败。原整个结果guard no-op校准保留 |
| V08 193日志/历史 | 归档与193成员SHA一致、精确还原集合，真实fixture可构造；旧档案/台账/134保护指纹不变 | 缺一/改一/多一/危险成员失败，不改旧pin、不忽略日志；只在拥有目录做还原反例，原件只读 |
| V09 完整unit | 固定候选统一入口，原1668+新增8=1676；实际0失败/错误，24旧skip ID/原因一致单列 | 定向不代签全量；前置不足NOT\_RUN/ERROR非零，运行中变动ERROR保留原件；混合API未纳入不得签其功能 |
| V10 文档/隔离 | Ruff、HTML生成MD/双索引/链接/术语/pending、开发库只读表清单、源/证据/并行快照核对 | 仅授权路径差量，原README/索引其它条目保留；无开发/生产写入、用户服务重启或Git提交 |

确认后现行命令（输出改用各次新的外部空目录；不是本轮已执行结果）：

```
.venv-py311/bin/python scripts/test_preflight.py --output-dir /private/tmp/rdr-preflight-new-empty
.venv-py311/bin/python -m unittest tests.test_api_gates_retirement -v
.venv-py311/bin/python -m unittest discover -s tests -p 'test_api_gates_retirement.py' -v
.venv-py311/bin/python -m unittest tests.test_unittest_discovery_binding -v
PIP_NO_INDEX=1 .venv-py311/bin/python -m unittest tests.test_agent_rule_repair tests.test_codex_runtime -v
PIP_NO_INDEX=1 .venv-py311/bin/python scripts/run_test_gates.py --gates unit --output-dir /private/tmp/rdr-unit-new-empty
```

全部命令在计划候选根运行，解释器复用已安装3.8–3.11受支持版本，本机观察为3.11。完整unit的同源子结果可映射多个同层义务，按T04复用，不为重复清单重跑；修订后的测试/helper/控制程序/输入任何变化均使相关旧证据失效。新增jsonschema等已安装依赖版本也须记录，不只记录preflight原四项。

**E4补充绑定审计：**冻结清单不仅包含runner原有源码指纹，还包含README、实际fixture/schema/包标记、193输入及相关权威资料。runner的原PASS与补充审计PASS均必需，不缩改runner指纹。对普通case，将捕获base SHA和每个实际消费事件对齐E3运行前固定视图；负控只允许已登记的派生链。不能用子记录或结束时新算的hash反向重建期望。缺事件/链、未知角色或不匹配均失败，原始日志保留；不新造运行时批准文件或改统一runner。该原字节核对过程的执行器和结果与本批新证据同存，修订后完整候选不可只凭方法数量宣称同源。

## 9. 风险、复盘与回退

主要风险是采集器本身漏掉缓存/namespace/schema，或错误数据被当作期望学习；用实际消费记录、明确输入集合、真实子进程反例和分别关闭关键guard校准防护。另防AST位置策略过宽、msg单独伪造、subTest吞失败、测试误递归发现自身及默认壳入口缺venv触发安装。所有子进程限本次拥有、30秒上限；超时ERROR，只处理本次PID/临时目录，清理在初始化前登记。

确认后同批七要素在本页补真实结果：①RDR1/RDR2路径与原反例；②失败原因信息丢失/父指纹读写分离的行为根因；③同ID错因和复制/消费竞态盲区；④最小实际改动；⑤V01–V10及guard-off实际结果；⑥同类输入/patch目标/失败分类排查；⑦新增8项持久测试和受控输入/消费记录的可复现预防。批准时没有实现结果，未填PASS；本轮真实结果与七要素见第10–11节。回退仅撤本轮确认hunk，保留历史、193原件和并行内容，不整文件checkout、不删除他人工作。

## 10. 唯一执行状态与实际验收（2026-11-25）

**E0–E4已完成，RDR1/RDR2本轮修复验收通过；未暂存、commit或push。**用户确认原文、rev.1批准稿SHA及批准前像见[authorization.json](../qa/evidence/unittest-discovery-rdr1-rdr2-revision-design-2026-11-24/implementation-20261125/authorization.json)和同目录before.log。HEAD仍为ab0ee9c112e69edcca479c0714027ca91a0faf5b；批准正文与旧台账、历史报告/证据不重写。本节与第11节为批准方案的增量执行事实，第8节planned矩阵保留为批准记录。

E0固定批准、工作区与193成员；E1输入视图/实际消费正负控通过；E2真实原因策略与独立原因守卫失活校准通过；E3目标12+元14、原断言/方法AST、preflight与47项前置通过；E4统一unit完整门禁及补充绑定审计均PASS。完整运行ID：e871baef-001a-4fd2-8a51-c70351aa96e1，开始2026-11-25T02:28:49.011789+00:00，结束2026-11-25T02:39:22.196879+00:00。共1676项，实际通过1652，旧skip24，失败0、错误0；原1660及前轮1668集合均保留，24项skip ID与原因逐项不变，不算通过。

| 验收ID | 实际结果与证据 |
| --- | --- |
| V01 原断言/方法 | PASS。目标12、元14；原6元方法AST完全不变；本轮目标唯一AST变化为批准的msg，原正则/动态patch/mock一次与原参数/finally保留；相对原HEAD的8个其它方法AST及共享assertIn原两参数不变。[AST摘要](../qa/evidence/unittest-discovery-rdr1-rdr2-revision-design-2026-11-24/implementation-20261125/assertion-preservation.json)、[方法原件](../qa/evidence/unittest-discovery-rdr1-rdr2-revision-design-2026-11-24/implementation-20261125/method-preservation.log)、[完整集合/skip核对](../qa/evidence/unittest-discovery-rdr1-rdr2-revision-design-2026-11-24/implementation-20261125/method-set-audit.log)。 |
| V02 采集/包集合 | PASS。不可变单次捕获与base同源；采集前合法编辑正控通过；窗口内字节、身份、模式变化，删除、链接、缺文件、读失败，marker加/删/换类型均按明确原因拒绝。采集guard单独no-op令否定断言真实失败。[26项目标原生记录](../qa/evidence/unittest-discovery-rdr1-rdr2-revision-design-2026-11-24/implementation-20261125/e3-target26.log)和完整门禁同源记录。 |
| V03 复制/派生 | PASS。初始复制写捕获bytes；不可变initial/base与连续派生before/after逐代重放。错误复制、未知磁盘变化、篡改链before/after被拒绝；复制guard独立关闭校准有效。实际driver不再依赖旧copyfile注入，故障在新捕获/写入边界真实触发。 |
| V04 实际消费 | PASS。实际source\_to\_code参数与schema完整read原buffer逐事件绑定。真实buffer仅追加注释/空白时12项仍通过，但父端以consumed\_bytes\_mismatch拒绝；只关闭消费guard使否定断言真实失败。合法pyc使12项执行但缺编译事件，按missing\_consumption拒绝；未知/缺失事件、namespace被外部包替换拒绝。控制程序SHA、24个子运行与14次清理已在补充审计核对。 |
| V05 原因正控 | PASS。M1包正控、M1 discovery/M2双入口的专用未抛断言原因、M3双入口的原共享assertIn原因均匹配真实异常、完整消息、源码SHA、AST位置及标准断言链。错类型、异常链、缺/重复详情及缺完整标记拒绝。 |
| V06 同方法无关异常 | PASS。两入口真实scanner无关AssertionError均wrong\_message；伪造完整M3消息但生产来源均wrong\_origin；同方法其它raise点wrong\_phase；真实异常cause链unexpected\_exception\_chain；RuntimeError独立进入errors并拒绝，均不代签目标失活。 |
| V07 原因guard失活 | PASS。只patch.object实际support.validate\_failure\_reason为no-op，输入/方法/退出/消费检查仍启用；应拒绝断言真实失败，且替身一次调用、参数为该真实详情/shared/当前view。原整个结果guard关闭校准仍保留并通过。 |
| V08 193日志/历史 | PASS。原归档总SHA和193成员SHA匹配，拥有候选精确恢复；缺/多/改/链接/越界/重复成员反例拒绝，47项真实fixture/运行时前置通过。原193日志、134项保护记录及前两轮证据树与E0快照均未变。[恢复与拒绝摘要](../qa/evidence/unittest-discovery-rdr1-rdr2-revision-design-2026-11-24/implementation-20261125/required193-restore.json)、[范围/保全原件](../qa/evidence/unittest-discovery-rdr1-rdr2-revision-design-2026-11-24/implementation-20261125/workspace-scope-audit.log)。 |
| V09 完整unit | PASS。固定候选HEAD+授权3测试源码差量；1676=原1668+新增8，0失败/错误，24项原skip不变。runner源码/指纹未改；补充审计按预先冻结的3042个输入逐项核对，并从固定bytes重放批准配方，未从子结果或结束时新hash学习期望。[摘要](../qa/evidence/unittest-discovery-rdr1-rdr2-revision-design-2026-11-24/implementation-20261125/full-unit-summary.json)、[绑定审计](../qa/evidence/unittest-discovery-rdr1-rdr2-revision-design-2026-11-24/implementation-20261125/binding-audit.json)、[完整原生档案](../qa/evidence/unittest-discovery-rdr1-rdr2-revision-design-2026-11-24/implementation-20261125/full-unit-originals.tar.gz)、[逐成员SHA](../qa/evidence/unittest-discovery-rdr1-rdr2-revision-design-2026-11-24/implementation-20261125/full-unit-archive-manifest.json)。 |
| V10 文档/隔离 | 代码Ruff通过；文档生成MD/双索引/链接/术语/pending、开发库只读表清单和最终范围复核以[delivery-checks.json](../qa/evidence/unittest-discovery-rdr1-rdr2-revision-design-2026-11-24/implementation-20261125/delivery-checks.json)实际记录为准。既有README前缀及索引其它条目保留；未操作用户服务或开发/生产资源。最终源文档执行事实晚于候选冻结，按文档门禁单独验证；不冒称冻结候选包含后写的结案文字。 |

**范围限制：**只读复制为拥有候选；候选选HEAD的app/decorated.py及contracts/api/http-scenarios.json，未复制HEAD没有的并行7个API方法，实际工作区内容保持E0原样。该完整unit PASS只签本轮隔离候选，不签混合工作区或并行API的HTTP/浏览器/真实后端。上一轮混合工作区失败、安装前置失败和历史unit均保留，不以本次PASS改写。

完整复现：先按[冻结/193恢复driver原件](../qa/evidence/unittest-discovery-rdr1-rdr2-revision-design-2026-11-24/implementation-20261125/freeze-driver.log)建立新的拥有候选及既有运行时，输出目录改新/空；依次执行preflight、47项前置、统一unit及[补充绑定审计driver](../qa/evidence/unittest-discovery-rdr1-rdr2-revision-design-2026-11-24/implementation-20261125/binding-audit-driver.log)。命令中的候选、原件根和输出必须显式替换为本次拥有路径；不要在真实仓库运行旧reproduce-audit.log，不因缺193日志或运行时而进入安装。原始preflight、命令、结果、冻结与运行时信息均在完整档案内。

```
PIP_NO_INDEX=1 <已安装python> scripts/test_preflight.py --output-dir <新的preflight目录>
PIP_NO_INDEX=1 <已安装python> -m unittest tests.test_agent_rule_repair tests.test_codex_runtime -v
PIP_NO_INDEX=1 <已安装python> scripts/run_test_gates.py --gates unit --output-dir <新的gate目录>
<已安装python> <本轮绑定审计driver> <含candidate/freeze.json/gate的拥有根>
```

## 11. 复盘：同方法错因与父SHA/实际消费脱节（七要素）

1. **定位：**tests/test\_unittest\_discovery\_binding.py原CHILD只报失败ID、原setUp先hash再copyfile；独立审查两入口同方法无关AssertionError被接纳，受控注释追加导致父SHA与复制/消费不一致。原反例、失败和193日志保持历史，定位见前轮独立审查及本轮e2-reasons.log、e3-target26.log。
2. **根因：**外层判定把“哪个方法失败”当成“为何失败”，未传递异常语义；摘要与复制两次读取来源，最后fresh hash能掩盖前后父指纹分离，磁盘路径也不能证明编译/解析所用bytes。
3. **测试漏洞：**旧M1–M3只验证失败ID/来源/退出，缺同ID错因与伪造消息来源；旧复制正控未覆盖采集窗口、派生链及编译/schema buffer，整个结果guard关闭也不能证明独立原因guard有效。
4. **实际最小修复：**新增纯测试support，统一不可变捕获、复制、派生和实际消费；真实addFailure三元组与父AST/标准断言链匹配；目标原校准只增专用msg，原12方法及断言保留。生产扫描器、schema、runner、CI、规则、依赖和pin未改。
5. **防护与真实结果：**新增8个固定元方法覆盖V02–V07；原6元方法AST不变。定向26通过；完整1676项中1652实际通过、24旧skip不变；原因/采集/复制/消费guard分别no-op使对应否定断言真正失败；补充绑定审计24子运行、14base及14清理通过。原断言与方法保全见V01，不将子方法重复计入全量。
6. **同类排查：**本工具全部采集/复制/变异、四个基础输入及三处包marker、每个实际编译和schema事件均覆盖；原生产模块字符串patch与共享依赖不批量替换。所有预期失败详情逐条核对，错误/skip独立；新守卫均显式raise且不依赖-O可取消的裸assert。本轮不扩至并行API的2项request-context问题，保留其源任务验收责任。
7. **新增预防：**持久化新增8个元测试及support独立guard-off校准；第三方可执行python -m unittest tests.test\_unittest\_discovery\_binding -v。tests/README.md新增原因/字节绑定及193日志复现说明；完整签收同时要求原统一runner PASS和运行前固定输入补充审计PASS，防止仅看数量/方法ID或事后摘要通过。回退仅撤本轮hunk，保留旧台账、历史和并行工作。
[Markdown 版](unittest-discovery-rdr1-rdr2-revision-design-2026-11-24.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
