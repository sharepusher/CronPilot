# 默认unittest discovery模块绑定与守卫校准修复设计 rev.1

> HTML 版：[unittest-discovery-module-binding-repair-design-2026-11-24.html](unittest-discovery-module-binding-repair-design-2026-11-24.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 默认 unittest discovery 模块绑定与守卫校准修复设计

rev.1 · 2026-11-24 · **rev.1已获用户明确确认；按B0–B3实施，不commit、不push。**无前端可见变更、无业务API变更。

入口：[推荐方案](#solution) · [逐项验收](#acceptance) · [唯一执行状态](#state)。本页补足[工作区既有并行草稿](test-discovery-calibration-repair-design-2026-11-24.html)的调用命中、失活校准、无关异常及默认发现验收要求；不覆盖原稿、不替并行任务确认实施。

## 版本记录

| 版本 | 日期 | 变化 |
| --- | --- | --- |
| rev.1 | 2026-11-24 | 正式设计rev.1及确认后的实施记录：两种实际加载路径、命中/异常/恢复、持久回归及三类失活变异；B0–B3本轮隔离候选完成，首轮混合FAIL保留，最终隔离unit通过。实际结果和七要素见第6–7节。 |

## 交付契约矩阵

| 对象/调用方 | 认证/唯一性责任 | 缺失或非法行为 | 关联与验收/交付 |
| --- | --- | --- | --- |
| 默认discovery、包名unittest和CI unit，本地子进程 | 不新增认证；每个进程按本次实际加载模块查找同一生产函数绑定，不要求两个独立进程共享模块对象 | 补丁未命中、方法漏跑、意外skip、异常来源不符均失败；不改发现矩阵 | 方法ID/命令/解释器/输入SHA及stdout/stderr；HTML/生成MD/双索引；产品浏览器不适用 |
| RET-04共享资产保护及失活校准 | 真实check\_retirement正负控；失活替身只在有界测试上下文 | 共享删除必须精确shared\_asset\_removal；替身无错误时原断言必须失败；其它异常不代签 | 实际调用一次、参数正确、退出恢复；独立负控与临时副本变异日志 |
| 文档与历史结果 | 本页状态唯一，原日志只读；并行一行候选单列 | 历史FAIL不得改成PASS；有实现候选不代表本轮获准或已验收 | 本页新证据目录；不改迁移台账、批准pin、旧证据或源任务进度 |

## 1. 问题、证据与根因

基准提交ab0ee9c112e69edcca479c0714027ca91a0faf5b中，tests/test\_api\_gates\_retirement.py的test\_disabled\_scanner\_calibration写死tests.test\_api\_gates\_retirement.check\_retirement。默认命令实际运行1660项、1失败、24跳过；唯一失败为该方法的“预期AssertionError未抛出”。包名入口运行原10项全部通过。原始[默认失败日志](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/historical-default-discovery.log)与[包名定向日志](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/historical-package-retirement.log)保持原字节；这些是先前运行，非本轮修复验收。

codes方法从其定义模块的全局字典查找check\_retirement。默认unittest discover -s tests加载test\_api\_gates\_retirement，而包入口加载tests.test\_api\_gates\_retirement；写死后者会导入/修改另一个模块对象。实际codes仍调用原扫描器，发现共享删除错误，test\_shared\_removal正常通过，导致外层assertRaises失败。这是测试替换位置错误，不是生产保护放行。已读生产retirement/common实现、测试全文、run\_unittest\_gate、run\_test\_gates及CI调用链确认；不凭名称推断。

CI和本地统一runner最终使用run\_unittest\_gate中的标准discover，无top\_level\_dir覆盖；因此只改README为包名命令、只在包模式验收或调整发现根，都会掩盖原故障。两种路径均保留，不以全局sys.modules别名将它们伪装为同一模块。

**并行边界：**本轮读取期间，工作区已出现同题草稿和动态\_\_name\_\_一行候选；它们不是本轮写入。本页只冻结观察SHA，不回退、覆盖、暂存或替其签收。确认后B0先核对当时实际差量，只有候选与批准设计一致时才整合，不能把存在的候选或草稿当用户确认。见[源观察记录](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/source-observation.json)。

## 2. 推荐修复与备选

**推荐：**在当前测试模块中使用patch(\_\_name\_\_ + '.check\_retirement', return\_value=([], []))并取得mock引用；保持codes从同一模块全局查找的调用路径。补丁上下文中执行原test\_shared\_removal，验证抛出的仍是缺少shared\_asset\_removal导致的断言；mock须assert\_called\_once\_with(self.plan, self.inventory, self.root)。调用次数为零、参数错或调用到另一模块均失败。退出后按对象身份验证原check\_retirement绑定恢复。

保留test\_shared\_removal中的assertIn('shared\_asset\_removal', self.codes())语义，并加固定诊断标记（例如RET-04 shared\_asset\_removal guard）；校准保留预期AssertionError且用assertRaisesRegex约束标记。这样不会把任意AssertionError视为成功。合法正控、共享删除、数据语义、旧路由、类别、扫描覆盖/残留/路径边界等原10项一个不少，不改输入规约或生产返回值。

补充两种无关异常子场景：有界替换当前类的test\_shared\_removal，使其分别抛出AssertionError('unrelated assertion sentinel')和RuntimeError('unrelated runtime sentinel')；调用真正的校准方法，前者必须被校准拒绝，后者必须传播并由外层精确匹配。它们是校准判定器的反例，不将预期外异常直接算PASS；同时核对正常/异常退出后函数绑定恢复。不得使用except Exception: pass。

新增持久化进程级回归tests/test\_unittest\_discovery\_binding.py：用sys.executable分别启动真实包名入口和仅匹配test\_api\_gates\_retirement.py的discovery，新进程避免父进程sys.modules污染；核对方法集合、退出码、零failure/error和本专项零skip。只允许规范化两个已知模块名前缀，类名/方法名不裁剪。显式列出原10项保护清单；新增方法必须另列，不能从结果自身反推期望集合。子进程不发现自身文件，避免递归启动完整套件。

三个失活变异只在本次拥有的临时副本中运行：M1恢复固定包名patch（discovery须仅校准失败，包模式可通过）；M2移除共享删除断言（两入口须校准失败）；M3关闭生产RET-04共享删除检查（两入口须共享删除负控失败）。变异位置唯一匹配、记录父SHA及变异diff；不触碰真实源码、不放宽测试预期，不以导入错误/超时/其它失败充当校准成功。

临时副本最小读取集为目标测试、retirement.py、common.py、retirement.schema.json及这些目录中实际存在的包标记；按原目录结构复制原字节，保留namespace形态，不额外添加tests/\_\_init\_\_.py。所需jsonschema来自当前已安装环境；不安装依赖。子进程工作目录为副本根，环境只保留明确需要项，禁止用PYTHONPATH回落真实工作区。先核对导入文件路径位于副本，再承认变异结果；缺前置ERROR而非命中成功。每次新/空目录，捕获stdout/stderr，超时建议30秒，超时失败且只终止本次子进程。

备选一：只改一行，解决当前命名但缺少命中、异常来源和持续双入口保护，故不推荐作为完整交付。备选二：统一discovery顶层目录或整体改成模块导入，可影响全套测试身份/补丁并掩盖原入口，不在本修复范围。备选三：sys.modules别名或跳过该用例，会掩盖模块分裂或削弱断言，拒绝采用。

## 3. 范围与风险

- 确认后实现仅允许tests/test\_api\_gates\_retirement.py、tests/test\_unittest\_discovery\_binding.py及tests/README.md中本专项双入口/校准说明；本设计、生成MD、双索引与新证据同步。无产品、CI、runner、规则、依赖或schema实现变更。
- scripts/api\_gates/retirement.py只读，除临时拥有副本M3；不改守卫、阈值、扫描范围、现有skip集合或失败退出语义。不改既有迁移台账、pin与历史证据。tests/README共享，任何并行追加整段保留。
- 风险：补丁仍指向错误模块、无关异常假阳性、父进程缓存掩盖真实加载、子进程递归、变异跑到真实源码。分别用mock命中、精确异常、双进程、单文件pattern、路径/SHA校准阻断。回滚只撤本轮已确认hunk，不整文件还原；不删除原证据。

## 4. 分批实施与依赖

| 批次 | 工作与退出条件 |
| --- | --- |
| B0 批准与起点 | 用户确认本页rev.1后，记录HEAD/源码/环境/并行差量与唯一义务矩阵。并行一行候选逐字核对，不重新覆盖。冻结预期方法集合与旧断言；源变更先审归属。 |
| B1 实际绑定与校准 | 测试模块局部补丁、实际命中、目标断言标记、无关异常/恢复校验。两个真实入口都通过后进入B2；同批建立七要素复盘骨架，不预填PASS。 |
| B2 持久双入口/失活回归 | 新增独立子进程回归和M1–M3；检查方法集合不缩水、来源正确、目标失败精确、所有临时资源拥有且清理。只针对本模块运行，禁止递归全仓。 |
| B3 稳定候选验收与交付 | 补齐README、设计实际结果和双索引后冻结所有unit依赖，运行一次完整统一unit门禁。重跑受影响义务及规定上层，不以定向代签。纯测试工具修复不新造业务浏览器/MySQL义务；并行三项P2若其候选或依赖变动，仍按其原required矩阵复验，不由本页代签。 |

## 5. 逐项验收方案（批准基线；实测见第7节）

```
.venv-py311/bin/python scripts/test_preflight.py --output-dir /private/tmp/discovery-binding-preflight-new-empty
.venv-py311/bin/python -m unittest tests.test_api_gates_retirement -v
.venv-py311/bin/python -m unittest discover -s tests -p 'test_api_gates_retirement.py' -v
.venv-py311/bin/python -m unittest tests.test_unittest_discovery_binding -v
.venv-py311/bin/python scripts/run_test_gates.py --gates unit --output-dir /private/tmp/discovery-binding-unit-new-empty
```

以上保留批准时的命令模板；实际运行见第7节。每次运行必须换新的空目录。解释器限定仓库支持的Python3.8–3.11，当前本地为3.11；不得冒称其它版本CI通过。完整unit已经执行双入口回归时，可依T04复用其同源子结果，不为清单重复再跑相同进程。执行前先preflight，PASS只表示元数据。完整unit以1660项历史清单为对照，按明确新增ID计算预期；不机械锁死1660，不允许少跑旧方法。

| ID | 实际边界/断言 | 通过标准与证据 |
| --- | --- | --- |
| A1 加载/命中 | 包与discovery两独立进程；生产函数从实际模块globals查找 | 各自原10项及新增项齐全，零专项skip；mock一次且参数正确，补丁位置为codes实际查找位置。记录方法ID/模块名/文件路径。 |
| A2 真实正负控 | 生产扫描器合法输入、共享删除以及全部原负控 | 合法零错误；共享删除精确shared\_asset\_removal，其它原断言不减少。未装schema验证器不算通过。 |
| A3 校准/恢复 | 实际mock返回([],[])，原共享断言确实失败；无关AssertionError及RuntimeError | 固定来源标记匹配；无关断言不能满足校准、运行时异常传播；正常及异常退出恢复函数对象身份；零调用不能通过。 |
| A4 判定器失活 | M1错模块、M2断言缺失、M3生产RET-04失活 | 实际子进程精确匹配上文失败方法集合；不能只检查非零或输出含FAIL。每项含未变正控、唯一变异diff/父SHA、导入来源及原始日志；移除元回归守卫须让对应反例不能被误签。 |
| A5 统一完整unit | 原CI/本地run\_test\_gates调用链，不改top\_level\_dir、过滤或runner | required gate实际PASS、failures/errors空、discovered=run且方法集合完整。可选skip逐ID/原因列出，新增/原因变化必须评审；不把skip计PASS。源码/依赖运行前后稳定，否则整轮ERROR并保留现场。 |
| A6 文档/隔离/历史 | HTML生成MD、双索引、README局部差量、SQLite表清单及输入指纹 | 文档门禁通过；不操作开发/生产资源。测试后只读sqlite3 -readonly datas/job\_log.sqlite .tables对照；旧历史原件SHA不变；无无关修改、stage/commit/push。 |

文档检查命令：html\_docs\_to\_markdown.py --check；check\_doc\_completeness.py --check；check\_doc\_links.py --check；check\_terminology.py --check；bash scripts/check\_pending\_sync.sh；python -m unittest tests.test\_check\_doc\_completeness -v。Python lint按现行B-LINT执行ruff check app/；新测试文件只检查其适用配置，不为凑绿改变lint规则。

## 6. 七要素复盘：默认发现的模块错绑与守卫校准

1. **定位：**tests/test\_api\_gates\_retirement.py的test\_disabled\_scanner\_calibration；原默认发现1660项中该方法失败，包模式10项通过。原日志归档保持。实施中新增元校准首轮也失败，定位tests/test\_unittest\_discovery\_binding.py的test\_result\_checks\_reject\_unrelated\_outcomes内subTest。
2. **行为根因：**codes从当前定义模块globals查函数，原固定tests.test\_补丁修改了另一个模块；包模式无法暴露这个差异。新增元校准首轮则因subTest记录并抑制断言失败，外层assertRaises无法观察关闭判定器后的异常；这不是生产RET-04放行。首轮隔离构造还把Git可见文件当完整依赖，遗漏被忽略的193项历史日志；壳入口按候选目录寻找既有虚拟环境，缺前置转入安装路径。这是本轮候选准备缺口，已按实际清单/目录修正，未改生产脚本。
3. **原测试漏洞：**只用单一加载路径、仅期待任意AssertionError，未断言实际mock命中。新增元校准在双层调用中错误地沿用subTest，首轮真实失败揭示这一盲区，原件不删除。
4. **实际最小修复：**保留并行已有\_\_name\_\_候选，在其上增加mock一次/原参数、指定断言标记及finally恢复；共享删除assertIn的原调用及两个参数不变。新增两个无关异常用例、6项持久进程回归及README局部追加。仅元校准需要传播异常处去掉subTest，其它场景subTest保留。未修改生产扫描器、runner、CI、规则、schema或依赖。
5. **新增防护与实际结果：**B1两个真实CLI各12项PASS；B2最终6项PASS，M1固定包名、M2缺失断言、M3生产RET-04关闭均精确命中指定失败方法。另有6类错误结果拒绝及元判定器关闭校准；异常、skip、漏方法、错来源和错误退出码不能代签。首轮B2失败保留，移除subTest后只重跑受影响B2，再进入完整unit。首轮混合候选暴露前置与并行问题后，修正隔离输入，最终授权候选通过；两个候选各运行一次，首轮不改签。结果见第7节。
6. **同类排查：**全tests AST识别unittest.mock导入/别名以及patch、object、dict、multiple，记录636处调用；剩余固定测试自身模块名目标为0，明确共享tests.integration\_base引用1处保留。动态/object及生产模块目标按清单人工核对，不全局替换；任意运行时赋值别名不作静态穷尽承诺。原10项方法全部保留，8项AST未变；134项规则/历史证据文件和归档指纹不变。
7. **可落地预防：**新增tests/test\_unittest\_discovery\_binding.py自动纳入默认发现；固定两个子进程入口、显式12项方法集合、三类唯一变异和六类错误结果，并用test\_result\_checks\_disabled\_calibration确保判定器被关闭后反例会失败。复现：python -m unittest tests.test\_unittest\_discovery\_binding -v。子进程仅发现目标单文件，避免递归；实际路径必须是拥有副本，超时/导入错误不得算命中。

## 7. 唯一执行状态与逐项实测证据

**用户确认：**2026-11-24确认按本页rev.1的B0–B3实施，保留历史、隔离并行差量，完成后逐项证据和七要素，不commit。确认原文、HEAD、范围及起点见[授权](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/authorization.json)和workspace-before.json。**当前B0–B3本轮隔离候选完成；混合工作区未整体签收。未暂存、未commit、未push。**

| 义务/批次 | 实际结果 | 证据 |
| --- | --- | --- |
| A1/A2 · B0/B1 | 原10项保留，8项AST不变，共享断言原两参数不变；包名与默认discovery两个真实CLI各12项PASS/零skip。实际mock一次、参数正确。 | [断言保全](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/assertion-preservation.json) · [包入口](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/b1-package.log) · [默认发现](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/b1-discovery.log) |
| A3 · B1 | 目标错误标记匹配；无关AssertionError被拒、RuntimeError传播；正常/异常退出恢复原函数身份，原12项在后续子进程和全量中再次覆盖。 | 上述两个B1日志的对应方法结果；[本轮精确增量](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/tests__test_api_gates_retirement.py.this-task.diff.log) |
| A4 · B2 | 最终6项进程级测试PASS/零skip；M1包模式正控通过、discovery仅校准方法失败；M2两模式仅校准失败；M3两模式仅共享删除失败。10次子进程各执行12项，仅作子观察、不与全仓方法数相加。判定器关闭及6类无关结果反例有效，临时目录均清理。 | [最终日志，含变异diff/父SHA/实际来源/方法集合](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/b2-final.log) · [首轮subTest问题原件](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/b2-first-failure.log) |
| A5 · B3 | 统一完整unit实际PASS：发现/运行1668项，失败0、错误0、可选skip24项；实际通过1644项。原1660个方法ID全保留；本轮新增8项。另7项并行新增API测试及对应产品/契约差量从最终候选明确隔离，在真实工作区原样保留。24个skip的ID和原因与历史一致，不计为PASS。运行IDf6562aaa-3d25-4142-9e30-12a4529d4693；候选运行中源码/模式稳定。 | [全量摘要](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/full-unit-summary.json) · [方法/skip对照](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/method-delta.log) · [完整原生运行档案](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/full-unit-originals.tar.gz) · [逐成员SHA及复原校验](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/full-unit-archive-manifest.json) |
| A6 · 保全/隔离 | 开发库只读表清单前后相同，原README全部字节作为前缀保留，134项规则与历史证据指纹不变；文档/Ruff最终结果见closure-validation.json。隔离候选475项源码稳定，相对HEAD仅两个授权测试差量；当前混合工作区保留并行API差量，不作整体PASS声明。 | [历史保全](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/historical-preservation.json) · [工作区/并行边界](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/workspace-isolation.json) · [交付验证](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/closure-validation.json) |

**隔离运行与首轮保留：**普通检出先因磁盘不足退出128，未运行测试，只清理本次失败候选。首次COW混合候选跑1675项，结果1失败/46错误/24skip：44项缺Git忽略的受保护日志依赖，1项因未准备既有运行时转入安装尝试并失败，2项为并行新增API测试缺request context；本轮新增8项均通过。[混合首轮全部原件](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/first-mixed-unit-originals.tar.gz)、first-mixed-unit-summary.json及first-mixed-unit-failures.log保留，绝不改写成PASS。

随后建立独立HEAD+本轮授权源码候选，原1660个方法全保留，加本轮8项；只在拥有副本里将app/decorated.py和contracts/api/http-scenarios.json选回HEAD，排除HEAD没有的并行test\_api\_deal\_return.py，真实工作区不动。按受保护manifest/history/plan补193项被Git忽略的明确输入，逐字SHA核对；固定复用既有.venv-py311，PIP\_NO\_INDEX=1，候选conf.ini仅为CI内存库。44项规则+3项离线运行时的准备回归47项PASS后才启动该候选完整unit；该轮源码475项前后稳定，相对HEAD的源码差量确实仅两个测试文件。[最终候选及隔离证明](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/scoped-candidate-freeze.json)；准备回归及完整命令/环境/时间均在最终原生档案内。未更改任何测试断言来忽略上述错误。

**可还原的历史输入：**[193项明确必需的原字节归档](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/required-ignored-inputs.tar.gz)及[逐成员SHA](../qa/evidence/unittest-discovery-module-binding-repair-design-2026-11-24/implementation/required-ignored-inputs-manifest.json)均已校验。干净克隆不能把Git忽略文件当作不存在的依赖；复现时只在拥有候选中按原路径还原该归档并核对SHA，固定既有运行时后再测。没有修改Git ignore或把这些原件自动暂存；归档不等同原文件已经进入Git历史。

**并行归属：**本轮只增量修改两个测试文件、README本专项补充、本页HTML/MD和自己的双索引条目、新证据。并行API产品/场景/测试、发布说明、三项P2文档及旧草稿保持，不回退或代签；首轮混合unit包含并行输入并保留FAIL；最终unit明确隔离到HEAD+授权差量，未减少原1660项，仅排除7项HEAD没有的并行API新用例及其产品/契约差量。不能代签并行HTTP/浏览器/真实后端或独立发布，也不能把隔离通过冒称混合工作区通过。既有批准pin、原迁移台账和旧证据未刷新。代码输入与运行同源；本页追加实测结果后独立执行文档门禁，不冒称unit重新读取了最终交付文档。

**复现顺序：**①按第5节先执行只读preflight，预期仅元数据PASS；②双入口或持久回归，预期原12项及6项元回归全部通过；③使用新空目录执行统一unit，预期零failure/error且完整集合，skip逐项列明；④只读核对开发库表和文档门禁。已通过的同候选覆盖依T04复用，不为重复汇报再启动完整unit。没有执行本机以外Python版本CI、业务浏览器或真实MySQL/Redis验收。

[Markdown 版](unittest-discovery-module-binding-repair-design-2026-11-24.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
