# 四项审查问题分批修复、验证与复盘（2026-11-20）

> HTML 版：[four-findings-repair-delivery-2026-11-20.html](four-findings-repair-delivery-2026-11-20.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 四项审查问题分批修复、验证与复盘

rev.3 · 2026-11-20（Asia/Shanghai）· 用户已明确确认[修复设计rev.1](../design/four-findings-repair-design-2026-11-20.html)并授权分批实施。**R0—R5完成：四项修复范围内全部必需验收通过。**未commit；原5001保持运行。

**后续复审：**[本轮复审确认3项P2](four-findings-repair-review-2026-11-20.html)，日志隔离、Docker清理重试及SIGTERM仍待修复。以下PASS保留为当时声明场景的执行事实，不代表新增边界已经签收。

## 版本记录

rev.3：追加后续复审问题链接，不修改历史结果或实现。rev.2：最终统一门禁PASS、真实Docker六项及四主体最终导航补证PASS，14项静态检查通过；保留首轮失败、可选skip、历史原件与完整复盘。rev.1：逐批追加实际源码、命令、结果、七要素复盘和验收限制；不以定向成功代替全部完成。原审查结论不变，机器诊断封装迁移逐字节保全。

## 最终交付结果

- F1：创建前固定内存、全生命周期守卫及原状态恢复；默认smoke当前43个声明场景全部通过。
- F2：本进程创建意图/身份协调、未知终态保留ERROR、确认容器/声明匿名卷消失后才删除配置；MySQL/Redis共6项真实daemon场景及最终cleanup PASS。
- F3：只重审并更新目标模板SHA、4处定位及契约pin，caller/表达式/route/分组不减少；四主体完整/partial、反向POST与合法模态提交/最终导航/DB副作用补证PASS。整体B8 runtime未重签。
- F4：除referenced\_by外元数据保持冻结，旧引用保留、真实新引用可增长；原件/像素/来源/历史pins及实际引用两个门禁同时PASS。

**Agent自证：**最终统一run `d6abc2b8-d649-48d0-b382-53c76826b56d` 为PASS；1528方法发现/执行，1504普通成功、24既有可选skip、零failure/error；unit/js/http/browser各PASS，JS6文件、HTTP11场景、通用浏览器14场景。本次新增23个方法；相关新增方法均实际执行，没有以skip抵扣。24 skip原因是显式关闭live集成及本地缺jq的发布shell可选用例，不属于本修复必需项，也不算普通成功。[最终摘要](evidence/four-findings-repair-implementation-2026-11-20/r5-final-summary.json) · [原生逐方法/命令/截图完整归档](evidence/four-findings-repair-implementation-2026-11-20/r5-signed-gates.tar.gz)。

14组静态/文档检查全通过：Ruff app与本轮工具测试、470 HTML注册、链接、复盘完整性、双格式、图片保全与实际资产、UI契约、颜色、术语、4条索引测试、pending-sync、diff空白检查。[实际命令/结果](evidence/four-findings-repair-implementation-2026-11-20/r5-static-checks-signed.json)。最终源码前后无变化、app/产品字节对设计基线无变化，[来源核对](evidence/four-findings-repair-implementation-2026-11-20/r5-source-after.json)；70份图片/原件/冻结记录保持原字节，[保全核对](evidence/four-findings-repair-implementation-2026-11-20/protected-evidence-check.json)。

```
# 最终实际执行，输出目录已使用；复验需改为新的空目录
TEST_DATABASE_URL=sqlite:///:memory: CRONPILOT_SCHEDULER_ENABLED=false .venv-py311/bin/python scripts/run_test_gates.py --gates unit js http browser --executable-path '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' --output-dir /private/tmp/cp-four-repair-signed-20261120
# 两后端真实创建/清理实际执行：使用已存在的不可变镜像，无pull/启动DB
.venv-py311/bin/python scripts/verify_backend_create_recovery.py --backends mysql redis --mysql-image sha256:c62ad261f3b62ee5f30c1841801f6edbc6104a9f39f1e3457fbcae69462589ab --redis-image sha256:b7f611844a190e9c2588502856f17b049d15b6c3f2c1a7f717fab2944147ea8a --output-dir /private/tmp/cp-four-r2b-signed-20261120
```

## R1 · smoke隔离 · PASS

实际执行：`.venv-py311/bin/python -m unittest tests.test_smoke_resource_isolation tests.test_ui_test_contract -v`，14项普通成功、无skip/failure/error；默认环境独立执行`.venv-py311/bin/python scripts/smoke_routes.py --check`，当前43项声明请求场景全部通过。SQLite开发库事后表清单存在；这不作为此前库字节未变化证明。[本批证据](evidence/four-findings-repair-implementation-2026-11-20/r1.json)。后续仅将新增方法名改成中性清理表述，行为不变，最终统一发现已覆盖当前字节。

1. **Bug定位：**smoke\_routes.\_make\_test\_app在工厂创建后改URI，默认发现中的真实smoke可连接磁盘目标并启动原scheduler。
2. **根因：**以环境变量代替对已导入配置类的控制，又以页面响应成功推断资源安全，遗漏db绑定与scheduler初始化的先后关系。
3. **测试漏洞：**原test\_real\_smoke只观察路由场景与响应，没有预导入配置、外层磁盘哨兵、原scheduler状态及失败清理验证。
4. **修复：**工厂改为全生命周期上下文；创建前固定内存URI/池/作业/开关；保留wrapper身份但临时委托拥有的未启动scheduler；连接前拒绝非内存、拒绝start/外发，且被上层吞掉的违规仍使整轮失败；配置、日志和scheduler状态退出恢复，清理提前登记。
5. **防护测试：**新增TestSmokeResourceIsolation六个方法，覆盖config预导入+磁盘哨兵、连续执行、原内存scheduler作业保留、非内存守卫/目标失活/底层未调用、start/HTTP阻断、factory初始化后失败、seed/请求失败和清理失败；复用原8条UI契约用例保全实际场景集合。
6. **同类排查：**全仓调用搜索确认\_make\_test\_app实际调用由\_run\_internal\_smoke拥有；CLI选项拒绝测试的patch名称继续有效。守卫只限smoke，不禁止其它测试有归属的临时文件或真实后端。
7. **新增预防方案：**tests/test\_smoke\_resource\_isolation.py进入默认发现，验证资源边界与旧对象恢复，且通过目标守卫失活校准；执行命令见本节。tests/README、测试规则与AGENTS在整合批同步该入口。

补充lint观察：新改动导入顺序已整理；scripts/smoke\_routes.py原\_seed\_test\_data的既有I001不做范围外重排。最终必需Ruff为app/，另检查本轮新增测试/工具。R1没有修改产品或CI字节，不重启原5001。

## R2a/R2b · Docker创建回执与清理 · PASS

定向命令：`.venv-py311/bin/python -m unittest tests.test_backend_test_resources tests.test_backend_mysql_contracts tests.test_backend_redis_contracts -v`，52项普通成功。真实入口verify\_backend\_create\_recovery.py以现有MySQL/Redis不可变image ID执行，两个后端各normal/lost-response/collision共6项PASS、cleanup PASS，源码前后SHA一致。未启动数据库，未pull或改镜像标签。[最终结果](evidence/four-findings-repair-implementation-2026-11-20/r2b-result.json) · [完整收据](evidence/four-findings-repair-implementation-2026-11-20/r2b-signed.tar.gz)。

1. **定位：**OwnedDockerService在create响应丢失时container\_id为空，close原本跳过容器却移除配置并写cleanup PASS。
2. **根因：**把“没有接到ID”等价为“没有产生资源”；没有本进程创建意图能力与未知终态，也没有将清理错误和原错误并列保存。
3. **测试漏洞：**旧create failure替身没有daemon已创建副作用；原身份fixture缺HostConfig/mount，不能覆盖真实实例的卷与端口。首轮新测试也曾使用固定fake ID，多个仍存活fixture互相覆盖registry，已改为每owner唯一ID而未放宽生产检查。
4. **修复：**创建前持久记录意图及身份，加入本进程意图registry；未知回执按唯一候选精确核对；瞬时查0不算成功；拒绝daemon/ID/标签/镜像/挂载/端口变化。rm后独立确认容器和匿名卷均消失，之后才清私有目录；未知/失败保留目录与ERROR。主错误及清理错误同时保留，重复close幂等。
5. **防护测试：**TestBackendCreateRecovery覆盖两后端normal/lost-response、延迟发现/始终不可见、多个候选/身份/挂载/端口变化、已知ID替换、rm前后超时、意图写失败、目录清理失败、外部卷仍被引用、目标身份检查失活与无关daemon错误、取消主错与清理错；真实Docker额外验证同名哨兵不被采用。
6. **同类排查：**全部OwnedDockerService调用、worker lease及verify\_backend\_contracts结果消费已复核；没有替换另一OwnedContainer类或扩展跨run接管。旧primary-error文件语义保留，新增cleanup字段不返回凭据。
7. **预防：**新增生产类故障矩阵、镜像声明卷检查及verify\_backend\_create\_recovery.py真实入口，结果绑定源码前后SHA；新增命令与NOT\_RUN边界在整合批登记。明确“超时后查0”和“rm返回”均不足以证明清理。

### 本批真实运行发现与收尾复盘

**定位/根因：**首轮Redis sentinel被backend\_mount\_changed拒绝，因为镜像除配置bind外还声明/data匿名卷，而初稿实现/fixture假定只有一个bind。行为根因是只核对创建参数，没有在创建前读取镜像声明的卷。**测试漏洞：**模拟inspect同样省略/data，不能证明真实镜像结构。**修复：**创建前读取immutable image的Config.Volumes，严格限定MySQL /var/lib/mysql、Redis /data；实际卷与声明一致并钉住卷名，显式外部卷仍拒绝。**防护：**新增镜像声明不符在create前拒绝及显式外来/data卷拒绝用例，并按最终源码重跑两后端真实矩阵。**同类：**MySQL也读取声明并检查显式mount/VolumesFrom；两个后端rm-v后均验证匿名卷消失。**预防落点：**生产类\_create\_container镜像声明检查、TestBackendCreateRecovery.test\_declared\_image\_volumes\_checked\_before\_create\_and\_explicit\_external\_volume\_rejected及真实入口。

初次ERROR如实保存在[原始归档](evidence/four-findings-repair-implementation-2026-11-20/r2b-initial.tar.gz)；保留资源由当前root Agent针对刚创建的精确ID、daemon/image/标签/挂载/目录inode逐项核对后收尾，独立manual-reviewed-cleanup.json记录PASS，未创建按旧receipt自动接管的通用工具。中间通过产物另存，最终源码再次重跑，不以旧SHA代签。Docker标签inspect与列表曾不一致，改用已列表并按完整ID确认的缓存镜像，未拉取或改tag。

## R3 · Request ID受审契约 · PASS\_LOCAL\_CONTRACTS

命令：`.venv-py311/bin/python -m unittest tests.test_request_id_acceptance tests.test_retire_button_permissions -v`，19项成功、无skip；旧48个权限/状态/孤儿/完整与partial渲染组合保全。真实浏览器四主体分别UI POST登录，完整/partial列表检查、4条同浏览器会话直接POST反向403零保护写入、业务admin合法scope的“原因→模态→确认→响应→DB”通过，9张截图。[契约差量](evidence/four-findings-repair-implementation-2026-11-20/r3-contract-diff.json) · [浏览器结果](evidence/four-findings-repair-implementation-2026-11-20/r3-browser-result.json) · [完整证据与实际驱动脚本](evidence/four-findings-repair-implementation-2026-11-20/r3-browser-evidence.tar.gz)。

1. **定位：**\_dashboard\_rows当前权限条件与受审source SHA失配，导致两个CoverageOracle用例在正控失败。
2. **根因：**后续权限修正没有把冻结源码契约复核纳入该批签收；与当前模板是否正确是独立问题。
3. **测试漏洞：**源码守卫已正确报错；流程遗漏正控复跑。原变异测试泛选第一个source，没有明确锁定本次目标模板。
4. **修复：**审查当前两处权限条件并逐项比较全部source/caller/表达式/route/分组，确认仅目标模板SHA及4项定位行号变化；只更新这些字段和CONTRACT\_SHA256。未改模板、调用ID、表达式或覆盖集合。
5. **防护：**新增目标模板字节变异→reviewed\_source\_changed，关闭该目标检查后仅该mutant放行、route错误仍拒绝；原pin/元数据/运行证据stale拒绝用例保持成功。四角色真实UI登录、partial和合法模态提交已重新执行。
6. **同类：**其余reviewed\_source\_sha256全部一致；caller集合、表达式、route方法集合完全相等；旧B8/gates/执行/浏览器原件未改或重签。
7. **预防：**新增目标模板专属校准用例进入默认发现；tests/README/AGENTS登记“受审源码变更→差量审查+契约测试”的可执行入口。

**证据边界：**浏览器为系统Chrome+Playwright独立测试驱动，真实页面UI登录/partial/模态/合法提交；反向POST使用同browser context的HTTP客户端，不冒称是点击不存在的按钮。内存DB，scheduler仅记录remove、禁止start/outbound；没有执行真实JobStore或合作方。只关闭F3契约问题，完整B8 runtime仍NOT\_RECERTIFIED。拥有fixture已Ctrl-C停止并清理，不影响5001。

验证脚本两处定位修正也保留：最初只监听/cron\_list而遗漏同生产route别名/，以及确认按钮与底层按钮同名；读取实际响应/DOM后分别改为两个合法路径、dialog内按钮定位。没有改产品或放宽断言，最终四主体全流程重跑成功；生产浏览器脚本应使用路径身份集合和对话框作用域定位，归档驱动可复验。

## R4 · 截图不可变元数据与引用增长 · PASS

`.venv-py311/bin/python -m unittest tests.test_doc_debt_reconciliation -v`：25项普通成功，无skip/failure/error。真实仓库check\_doc\_debt\_reconciliation.py --check与check\_doc\_image\_assets.py --check同时退出0；原32份原件保全、像素映射和历史引用检查仍通过。[本批结果](evidence/four-findings-repair-implementation-2026-11-20/r4.json)。

1. **定位：**既有asset全字典相等判定把referenced\_by派生索引一同冻结，合法新增引用导致文档CI失败。
2. **根因：**保全语义没有区分原始内容/来源事实与未来使用索引，迁移阶段的“原数据不变”被沿用为全生命周期字典不变。
3. **测试漏洞：**原迁移测试没有迁移后新增HTML/Markdown图片引用的组合正控，因此两个门禁各自合理却互相冲突。
4. **修复：**除referenced\_by之外全部字段精确冻结；旧引用集合不得减少，新引用合法且存在。唯一性、路径及符号链接在扫描内容前检查；直接复用原图片检查器核对实际引用集合、PNG字节/元数据，不复制解析算法。冻结文件、pins、原件、manifest合法新增引用均未改。
5. **防护：**新增5项方法覆盖完整合成仓库的两个真实CLI正控、不可变字段/未知字段改变、删旧引用、重复资产/引用、虚假引用/越界/符号链接、目标元数据/引用守卫失活且无关原件损坏仍拒绝。合成fixture仅独立钉住输入记录SHA，未替换生产判定算法；外部哨兵内容未被守卫读取。
6. **同类：**检查覆盖所有冻结existing-assets，而非只豁免冲突截图；现有图片检查器不变；历史mapping、protected-evidence、originals和历史复盘保持校验。
7. **预防：**保留迁移后引用增长的两个CLI组合正控及独立不可变内容负控，tests/test\_doc\_debt\_reconciliation.py默认发现可复验；文档规则和AGENTS同步“引用增长不代表内容可变”的操作边界。

## R5整合中发现的证据封装冲突与复盘

首轮统一门禁：1528方法发现/执行，24 skip、1 failure、0 error；失败为术语仓库扫描，JS/HTTP/browser其它层通过。原轮完整保存在[失败归档](evidence/four-findings-repair-implementation-2026-11-20/r5-initial-failed-gates.tar.gz)，不覆盖。调整后定向tests.test\_check\_terminology + tests.test\_smoke\_resource\_isolation共19项成功，术语CLI退出0；最终统一轮另行重跑。

1. **定位：**上轮审查的unit-result.json包含原生测试方法标识，新隔离测试的方法名称也与业务术语扫描相撞；首轮静态结果JSON再次嵌入相同诊断。
2. **根因：**把原生机器诊断直接放入扫描业务文案的JSON载体，未在归档步骤区分原生数据和供文档阅读的摘要；新增测试命名未先过术语检查。
3. **测试漏洞：**先跑的术语检查早于新原始结果落库；此前通过不涵盖后写入的诊断文件，完整发现才暴露这个顺序问题。
4. **修复：**先在pending补丁记录登记，再将两个原始JSON按完全相同字节迁移为.log载体并同步审查报告链接；只把新增测试方法名改为中性的清理语义，不改测试行为或术语扫描器。原审查结论、方法集合/数据均保留。
5. **防护：**迁移前后SHA相等校验；现有真实仓库术语扫描及13条术语回归、新隔离6条回归合计19项通过；最终全量重跑。历史受保护70份图片/保全/原件等文件核对无变化。
6. **同类排查：**首轮静态结果同样保留原字节日志；本轮最终原生unit结果放完整归档，JSON摘要仅状态/计数/链接，不复制方法/诊断正文。
7. **预防：**tests/README、文档规则和AGENTS新增可执行的原生诊断封装纪律：原字节.log/tar、先登记迁移和SHA、更新引用、落盘后再跑check\_terminology；不扩大术语豁免。证据见[字节保全记录](evidence/four-findings-repair-implementation-2026-11-20/r5-evidence-packaging.json)。

## 四主体最终导航与稳定截图补证 · PASS

四主体完整矩阵在新拥有fixture重新执行。业务admin的合法下线等待实际600ms延迟导航完成：POST响应头、发送头、最终GET URL诊断值与最终GET响应头均为同一ID；页面随后按既有契约清理地址栏诊断值，不把地址栏值误当网络证据。最终行已下线、下线入口消失且DB/操作记录/调度调用符合预期；9张稳定截图（关闭有限动画）已生成并复核。[最终结果](evidence/four-findings-repair-implementation-2026-11-20/r3-final-navigation.json) · [实际驱动、网络/DB观察及截图归档](evidence/four-findings-repair-implementation-2026-11-20/r3-final-navigation.tar.gz)。

**补证驱动复盘：**定位为截图早于结果导航；根因是只等POST响应/模态关闭，没有等待延迟导航及稳定绘制。原验证漏洞是DB已成功而截图仍可显示旧行。修正为导航前读取响应体、随后等待导航响应、核对该响应URL/头与最终行，并禁用截图有限动画；中间尝试也发现导航后再取旧响应body已失效、地址栏诊断值会主动清理，已按真实协议修正，未放宽网络ID断言或改产品。防护是最终同一驱动中同时断言POST和GET ID、DB及行状态；同类检查了partial截图时机；预防措施已固化在归档cp\_four\_r3\_browser.py的导航前响应读取与导航后行断言。全部失败/中间原始观察保留在补证归档，不冒称它们通过。

## 本地复验、清理与交付边界

无需登录，打开本页HTML及Markdown，核对顶部最终PASS和各批复盘，下载r5-signed-gates.tar.gz与r3-final-navigation.tar.gz核对实际结果。HTML/Markdown/归档200、落盘字节相等、开发库表结构检查及浏览器打开记录见local-delivery.json。原5001服务保持运行；本轮未改变产品Python/模板，不重启。临时HTTP/浏览器fixture均由本轮句柄停止并执行清理，真实Docker资源全部按本轮身份回收，初次保留资源的精确人工核对收尾记录单列。

本次只签四项修复和既定必需验收；未声称远端Actions、生产部署/合作方、新安装/根镜像、整体B8 runtime或受信任Linux视觉基线重签。此前审查轮未保存开发库前置副本，仍不能证明或排除它对历史数据的影响，本轮不恢复或覆盖数据。历史未签收项不因本修复变成PASS；未commit。

```
http://127.0.0.1:5001/docs/qa/four-findings-repair-delivery-2026-11-20.html
http://127.0.0.1:5001/docs/qa/four-findings-repair-delivery-2026-11-20.md
```

[Markdown 版](four-findings-repair-delivery-2026-11-20.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
