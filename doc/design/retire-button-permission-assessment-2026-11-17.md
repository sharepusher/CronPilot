# 下线按钮权限展示准确性评估与修正方案 v1.1

> HTML 版：[retire-button-permission-assessment-2026-11-17.html](retire-button-permission-assessment-2026-11-17.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 下线按钮权限展示准确性评估与修正方案 v1.1

日期：2026-11-17（Asia/Shanghai）｜状态：用户已确认；两处入口修复、回归与真实浏览器验证完成｜依据：当前工作区，含既有未提交改动。

**确认记录：**用户明确确认“Operator 权限按现有设计保持不变”，授权按本方案修复两处入口、修正测试、浏览器验证和复盘。本轮依该确认实施。[实施验收与复盘](#delivery) · [原确认方案Before/After](#page-compare)。第8节保留前期评估记录，第9节为最新交付依据。

## 版本记录

v1.1｜2026-11-17：记录明确确认、最小模板修复、48场景矩阵、三处守卫变异校准、四角色CUA浏览器验证、本地交付与七要素复盘。

v1.0｜2026-11-17：核实普通行与调度异常行两处权限展示、后端拒绝链及错误测试预期；给出最小修正、页面对比与分层验收。

## 交付契约

- 对象/传输：任务中心完整SSR页面及partial=1返回的rows HTML；均复用redesign/\_dashboard\_rows.html。
- 调用方/认证：已登录Web用户；展示使用has\_perm，后端继续使用cron:retire及资源Scope授权。独立access\_token API不在本次安全结论内。
- 责任：每个下线入口独立校验对应能力；重新调度/编辑/暂停/恢复继续对应cron:write。任务状态与角色权限是两层条件。
- 非法/缺失：无下线能力不输出可触发下线的DOM；绕过UI直接GET/POST仍拒绝。匿名请求维持登录跳转，不改变响应契约。
- 响应/日志：不改变JSON字段、HTTP语义或Request ID链；拒绝可能记录permission:deny审计，不能笼统声称零数据库写入。
- 浏览器验收：目标角色真实POST登录，普通行、调度异常行、筛选partial刷新及管理员有效下线；已执行的截图、状态断言及替身边界见§9。
- 文档交付：本HTML、同名Markdown及doc双索引；本轮修复与验证以§9记录为准。

## Operator现行权限基线（2026-11-17补充）

本节厘清已确定的产品角色契约；本轮经用户确认保持角色策略不变，仅修正下线展示。Operator定位为日常任务运维人员；正式角色键为operator。

- **cron:read：**查看权限范围内任务列表、任务详情、统计与API文档。
- **cron:write：**创建、编辑任务；暂停/恢复；立即执行；核实并重新应用目标状态；调度异常任务重新调度。均须满足Scope、生命周期、参数/CSRF及并发等对应业务校验，权限存在不代表任意状态都能执行。
- **log:read：**查看可访问任务的执行记录及详情；没有人工删除日志的权限。
- **operation:read：**查看权限范围内任务配置变更记录，区别于登录/拒绝等访问审计。
- **不具有：**cron:retire、user:manage、audit:read。因此不能手动下线任务、管理用户/业务组/标签字典、审批注册或查看访问审计；编辑任务时选择标签与管理标签字典是不同动作。
- **个人自助：**维护自己的资料、修改自己的密码、查看/重置自己的API Token；这些是require\_login自助能力，不代表可以管理别人的账号或凭据。

**资源范围：**Operator不绕过Scope，可访问GLOBAL任务和本人所属业务组的任务；多组账号取所属组集合。GLOBAL是公开作用域，不是“只有管理员能操作”的同义词：在现行has\_scope与cron:write组合下，不能一概声称Operator只可操作本组任务。创建任务时强制落入自身所属组；编辑中有效变更归属时，也只能指定自身组，不可授予GLOBAL或组外范围。未变更归属的编辑按局部更新意图处理，不能把“可访问GLOBAL”与“可把任务发布成GLOBAL”混为一谈。

**生命周期：**暂停是可恢复的日常控制，Operator可以执行；手动下线是不可逆终点，仅具有cron:retire的业务管理员可以执行。已下线任务不能通过编辑或恢复复活；需要时新建。系统一次性任务自然结束不等于授予Operator手动下线权限。任务及执行日志的人工删除对所有角色均为关闭能力，不能描述成“管理员可以删除”。

**导航：**任务中心、执行记录、变更记录、个人资料、修改密码、API Token、API文档；不显示业务组、标签管理、用户管理、注册审批、访问审计。

**Token边界：**个人用户Token沿用有效角色权限；app/api/\_\_init\_\_.py的check\_api\_permission及app/api/views.py的下线端点同样要求cron:retire。全局access\_token是独立系统凭据，不能把持有该凭据的能力算作Operator角色权限；本轮没有做全API安全审计。

**合理性：**当前模型将高频日常维护交给Operator，将不可逆手动下线与身份/授权治理保留给业务管理员，职责边界清楚。若希望调整GLOBAL任务的写权限、或把立即执行/编辑/暂停进一步拆分成细粒度权限，应另做策略设计与确认，不能借按钮展示修正隐式改变。

依据：app/rbac/policy.py、scope.py、authorize.py；app/main/views.py的任务路由、\_apply\_scope\_from\_form；app/services/cron\_edit\_concurrency.py的有效scope变更校验；app/rbac/views.py自助路由；redesign/\_sidebar.html；RBAC架构设计方案§3与任务生命周期与无删除设计。本轮先执行test\_preflight（/private/tmp/cronpilot-operator-permissions-preflight-20261117）PASS，再执行 .venv-py311/bin/python -m unittest tests.test\_redesign\_sidebar tests.test\_rbac\_scope.TestScopePure tests.test\_rbac\_scope.TestScopeIntegration -q：33项通过（14.731秒），覆盖模板导航、HTTP入口与Scope集成，非真实浏览器验证。测试过程记录隔离fixture缺rbac\_registration\_requests表的待审批计数告警，未造成断言失败；不据此宣称审批功能已验证。未修改产品或测试代码。

## 1. 问题判断与准确性

**原判断基本准确，但应改为：“Operator在普通未下线任务的更多菜单和调度异常任务行中均可能看到可点击的下线入口；入口误用cron:write，后端Web下线路由仍要求cron:retire，本次核查未发现该展示问题造成授权绕过。”**

“可能”指任务/页面状态是否满足渲染分支；给定这些条件，当前模板会确定输出入口。问题不限于orphan行。建议作为常规优先级的权限体验缺陷及时修正；目前证据不支持按可越权执行的安全漏洞定级，也不支持把结论扩展为全系统不存在授权漏洞。

影响是误导用户进入无权完成的危险操作、徒劳填写下线原因与失败反馈，以及可能增加拒绝审计噪声。按钮可见本身没有赋予下线能力。

## 2. 定位、根因与证据

1. `app/templates/redesign/_dashboard_rows.html:87–95`：orphan条件与cron:write包围重新调度及确认下线两个按钮，没有独立cron:retire判断。
2. `app/templates/redesign/_dashboard_rows.html:101–115`：普通行更多菜单由cron:write及status != -1包围，下线项与分隔线直接输出。因此仅修orphan分支是不完整修复。
3. `app/rbac/policy.py`：Operator有cron:write、无cron:retire；业务Admin有两者；种子用户名admin被裁剪为无两者。禁止只按role == admin判断。
4. `app/rbac/context.py:make_has_perm`经get\_role\_permission\_set读取有效权限，后者复用effective\_permissions；应沿用既有has\_perm，不新增前端角色名单。
5. `app/main/views.py:1024–1047`：GET/POST均由require\_permission('cron:retire')包围，随后CSRF及authorize\_resource('cron:retire', cif)，之后才调用下线服务；权限装饰器不依赖Ajax Header决定是否拦截。资源Scope仍独立有效。
6. `app/main/views.py:351`附近partial分支和完整页复用同一行模板；修正共享源可覆盖两类渲染，仍须分别验收。
7. `tests/test_rbac_phase.py:TestCronListRetireButtonVisibility`类注释残留“所有角色展示”；Operator用例名称称拒绝提示，实际却assertIn可执行cpRetire入口，并仅检查没有旧表单链接。测试名称、旧交互假设与生产行为脱节，测试通过会固化缺陷。
8. `app/templates/redesign/task_detail.html`未发现下线入口；`cron_retire.html`是受保护路由页面；当前Redesign中cpRetire的两处DOM调用都在共享行模板，dashboard.html提供发送函数。保留函数定义不等于泄露能力。

根因是把“可操作任务”的粗粒度展示组误当成组内每个动作的权限，普通下线和异常清理复用了写权限；测试又以旧链接形态而非当前动作能力作为判定对象。以上为当前代码可证明的结构性根因，不推断具体历史提交或责任人。

## 3. 解决方案及合理性

**推荐：服务端模板按动作使用有效权限裁剪，隐藏无权下线入口。**当前界面未建立统一的禁用动作说明体系，新增禁用按钮与提示会扩大交互范围。隐藏方案改动小且与现有权限模板模式一致。若产品希望用户了解授权流程，可另行确认统一的禁用提示规范。

- 普通菜单：保留cron:write与未下线状态的既有外层条件，仅将“分隔线＋下线项”包在has\_perm('cron:retire')内，避免空分隔线。
- 调度异常行：保留重新调度的cron:write条件，给下线按钮增加独立cron:retire条件；并明确要求未下线状态。orphan代表调度注册异常，不是下线授权。
- 当前内置角色中cron:retire拥有者也拥有cron:write，最小嵌套修正足够；若将来引入“可下线但不可写”角色，必须重审外层容器，不能假定现状永久成立。
- 沿用现有确认弹窗、原因校验、Ajax、CSRF、Request ID和后端授权链；不以JS隐藏代替SSR条件，也不授予Operator下线权限来消除403。
- 替换错误的Operator可见性预期并重命名相关旧测试，使名称与当前交互一致；保留管理员正向断言和直接请求拒绝断言。

### Before / After 页面对比（任务中心局部，示意）

本次只涉及一个页面的两种任务行；以下为当前渲染结构的局部示意，不是实际截图或浏览器验收证据。不承接任何父Demo TO-BE。

#### BEFORE：Operator

普通运行任务｜执行记录 · 立即执行 · 更多［暂停 · 编辑 · 分隔线 · **下线**］

调度异常任务｜执行记录 · 重新调度 · **确认下线**

#### AFTER：Operator

普通运行任务｜执行记录 · 立即执行 · 更多［暂停 · 编辑］

调度异常任务｜执行记录 · 重新调度

业务Admin：符合状态及Scope前提时两类行继续保留下线入口；Viewer与种子admin：无可执行下线入口；已下线任务：所有角色均不显示再次下线动作。其他表格列、行内容和布局不变。

## 4. 范围与排除项

拟实施范围：共享行模板、相应权限展示回归、必要的隔离浏览器验收工具及交付/复盘文档。不改角色权限表、用户组Scope、业务下线语义、数据库、依赖、独立Token API或确认弹窗忙锁。新增忙锁应按独立问题评估，避免与本缺陷捆绑。

## 5. 原确认方案分批（计划留档，执行结果见§9）

1. 本轮：只读核实、现状回归、正式评估方案及双索引；等待明确确认。
2. 确认后：在隔离资源上先复现两分支Operator入口错误，补充分角色/状态测试；最小模板修正；读回验证条件嵌套。
3. 完成修复复盘、静态/工厂/真实浏览器验收及本地可复验交付，更新双格式与发布记录；仅在用户要求时commit。

## 6. 验收要求

- SSR与partial均覆盖普通运行/暂停、调度异常、已下线任务：Operator无任何cpRetire可触发DOM；重新调度与暂停/恢复/编辑仍按原能力可用。
- Viewer、种子admin无下线入口；业务Admin正向有入口。包含组内可见任务、组外不可见/直接访问拒绝，避免用种子admin替代业务Admin成功测试。
- 判定限定任务行及其菜单DOM，不能全HTML搜索cpRetire函数名；普通菜单展开与partial刷新后仍无下线项、无孤立分隔线。
- Operator直接GET/POST下线均403；POST携合法CSRF及有效任务ID，断言status、retire\_reason、retired\_at、任务变更记录与调度器移除未发生；允许拒绝审计。业务Admin组外拒绝，组内合法下线成功。
- 真实浏览器POST登录并操作Operator两分支/筛选刷新，业务Admin完整“原因填写→确认→响应/结果页”，Viewer/种子无入口，截图留证；隔离任务与账号自主准备。
- 实施后执行受影响单测、smoke\_routes、UI契约、ruff和文档门禁；产品模板改动后按仓库要求restart及登录主页自证。预防措施落在共享行模板的角色×状态×SSR/partial测试，移除cron:retire条件时必须失败。

## 7. 风险与边界

主要风险是只修一个分支、误删Operator其他写入口、分隔线残留、partial漏测、按角色硬编码误放种子admin，以及把共享JS函数存在误判为按钮可见。权限会话/用户组的既有刷新语义不在本次变更范围内。模板隐藏只改善展示，服务端仍承担最终授权。

## 8. 实施前评估的核验记录与限制（历史）

2026-11-17：已读上述实现与测试；未修改任何产品或测试代码，没有实施修复，因此本轮不宣称修复或修复复盘完成。

- `.venv-py311/bin/python scripts/test_preflight.py --output-dir /private/tmp/cronpilot-retire-visibility-preflight-20261117`：PASS，环境元数据核验。此命令在本轮定向测试之后补跑，不能冒称遵守了“运行前preflight”的时序；未来实施必须先执行。
- `.venv-py311/bin/python -m unittest tests.test_rbac_phase.TestCronListRetireButtonVisibility tests.test_rbac_phase.TestLifecycleNoDelete tests.test_request_trace_status.TestStatusTrace.test_current_permissions_scope_and_csrf_reject_before_side_effects -v`：8项通过，10.028秒。覆盖现状Operator按钮被输出、GET拒绝、工厂POST拒绝/调度无副作用及管理员合法下线；显示缺陷仍存在。测试使用内存SQLite，调度边界替身，不是浏览器或真实调度器验收。
- `sqlite3 datas/job_log.sqlite '.tables'`：主要业务/RBAC表存在；只是表存在检查，不冒称数据逐字节未变或完整数据库一致性验证。
- 本轮开始登录URL HTTP检查000（curl退出7，连接不可达），故没有停止/重启既有进程；文档可由绝对本地路径打开。浏览器行为验证NOT\_RUN，产品未变。

文档核验：check\_doc\_completeness.py --check通过（467 HTML登记，0断引用）；html\_docs\_to\_markdown.py --check通过；check\_doc\_links.py --check通过（3733引用，0断链）；tests.test\_check\_doc\_completeness四项通过；git diff --check通过；HTML/MD文件存在检查通过。尝试用内置浏览器打开本地HTML被URL安全策略拒绝（file协议不允许），未绕过；自动浏览器阅读NOT\_RUN，可由用户在本机直接打开。以上仅为文档与现状核查结果。

## 9. 实施、验收与七要素复盘（2026-11-17）

### 9.1 最终改动与设计对照

产品只修改redesign/\_dashboard\_rows.html：orphan下线按钮要求has\_perm('cron:retire')且status != -1；普通菜单分隔线与下线项要求has\_perm('cron:retire')。既有cron:write外层及其他操作原样保留。权限策略、路由/Scope校验、JS提交及响应字段未改。已逐条对照本设计§3与权限基线，内置角色中有下线能力者同时具备写能力，符合最小嵌套方案。

tests/test\_rbac\_phase.py只修正本问题的类注释、测试名及Operator否定预期；文件中原先的重定向解码/$.ajax断言改动来自本轮开始前工作区，已保留。新增tests/test\_retire\_button\_permissions.py和仅用于CUA的scripts/serve\_retire\_permission\_browser.py。没有commit，也没有混入其他工作区改动。

### 9.2 当前命令与结果

- 运行前preflight：`.venv-py311/bin/python scripts/test_preflight.py --output-dir /private/tmp/cronpilot-retire-fix-preflight-20261117` PASS。
- 修复前运行旧可见性类（修正后的预期）及新增专项：7项方法，13个失败断言；均为实际入口多输出的1 != 0，非环境异常。修复后相同7项全部通过（8.893秒）。证据：[before.txt](../qa/evidence/retire-permission-2026-11-17/before.txt)、[after.txt](../qa/evidence/retire-permission-2026-11-17/after.txt)。
- `.venv-py311/bin/python -m unittest tests.test_rbac_phase tests.test_retire_button_permissions tests.test_request_trace_status tests.test_redesign_sidebar -q`：84项通过（68.404秒）。新矩阵含4角色×3状态×2异常缓存状态×2渲染模式=48个subTest；subTest不冒称独立测试方法。覆盖普通/异常两入口、已下线且异常缓存残留、非空目标行、空分隔线和Operator其他操作保留。GET及合法CSRF POST拒绝直接观测生命周期字段、变更记录与scheduler.remove\_job无受保护副作用；拒绝审计允许产生。
- `.venv-py311/bin/python doc/qa/evidence/retire-permission-2026-11-17/calibrate_template_guards.py`：生产矩阵正控0失败；内存移除普通权限、异常权限、异常状态条件分别触发4/4/2个精确失败。仅替换Jinja内存loader，不修改产品文件；测试ERROR或非目标异常会非零，不能冒充目标负控通过。结果[calibration.json](../qa/evidence/retire-permission-2026-11-17/calibration.json)。
- `.venv-py311/bin/python scripts/smoke_routes.py --check`：当前43/43请求场景通过；不借历史86场景数声明本轮覆盖。ruff check app/、新增测试与fixture脚本Ruff、check\_ui\_contract、audit\_hardcoded\_colors均通过。见本轮evidence内smoke.txt、ruff.txt、ui.txt、colors.txt。
- 测试使用内存SQLite及受控调度边界；未连接开发数据库运行测试。测试后开发库.tables检查主业务/RBAC表仍存在，不将表存在扩展为逐字节数据完整性证明。回归日志含既有隔离fixture上下文告警，最终无测试失败。

### 9.3 真实浏览器与证据边界

CUA真实执行浏览器操作与POST登录，连接本轮拥有的127.0.0.1:51017内存服务；生产认证、CSRF、模板、JS、下线服务及数据库写入真实执行。Engine连接守卫拒绝非memory目标，禁止requests外呼与调度器启动；scheduler.remove\_job仅记录调用，因此不宣称真实JobStore移除或外部任务执行验收。

- Operator b3-operator：普通菜单展开仅暂停/编辑，无下线和分隔线；异常行仍有重新调度，无下线；点击调度异常筛选实际产生partial=1请求，DOM仍0下线；直接GET下线路由403。现有测试另覆盖POST403与无受保护副作用。
- Viewer b3-viewer：三条可见任务，0下线入口、0写按钮；种子admin：四条可见任务，0下线入口、0写按钮。使用不同真实账号登录，没有以业务admin代替种子裁剪验证。
- Scoped Admin b5b-admin：三条组内任务中普通/异常各1下线入口，组外任务不可见；普通菜单下线与异常行确认下线均实际点击弹窗、填写原因、确认、成功结果GET。两次POST均200且errcode=0，两任务DB.status=-1、原因匹配、retired\_at写入，2条业务变更记录、2次移除边界调用。空原因为前端提示，未额外发送POST；组外任务直接访问403。
- 结果截图显示异常缓存尚保留，但已下线异常任务无再次下线入口。缓存告警与原重新调度按钮的既有状态行为不在本次下线入口修正范围，未顺带变更。

冻结HTTP/DB观察：[browser-observed.json](../qa/evidence/retire-permission-2026-11-17/browser-observed.json)；汇总：[browser-summary.json](../qa/evidence/retire-permission-2026-11-17/browser-summary.json)；生产源指纹：[source-sha256.json](../qa/evidence/retire-permission-2026-11-17/source-sha256.json)。浏览器DOM证明与原JPEG保留在browser-live/；正式图采用已登记PNG衍生件，原始截图字节不覆盖。

### 9.4 七要素复盘

1. **Bug定位：**共享行模板的普通菜单与orphan按钮两处只使用cron:write，Operator可点击下线；后端cron:retire拒绝，未发现该入口导致授权绕过。
2. **根因：**实现按“可操作任务”组织容器，把写权限扩散到容器内的不可逆动作，异常清理分支复制了该授权粒度。测试沿旧表单链接形态检查，没有按动作授权逐项核对，变更为JS弹窗后仍保留旧假设。
3. **测试漏洞：**TestCronListRetireButtonVisibility的Operator用例名声称拒绝提示，实际assertIn cpRetire；只检查旧/cron\_retire?id链接不存在，对AJAX可触发DOM失去判别。未覆盖异常分支、partial和已下线缓存残留。
4. **修复：**两个入口各加有效下线能力判断；普通分隔线同条件；异常按钮同时校验非下线状态。不改Operator权限、不改后端拒绝链与提交机制。
5. **防护测试：**修正旧4角色展示契约；新增真实工厂48场景矩阵和直接GET/合法CSRF POST负向、管理员组内成功/组外拒绝；真实CUA补菜单展开、筛选局部刷新、弹窗填写确认及结果GET。
6. **同类排查：**搜索当前Redesign全部cpRetire调用，两处DOM入口均在共享行模板；dashboard仅定义共用发送函数，函数存在不构成入口授权。详情页无下线入口；独立下线页面仍受路由鉴权。没有扩改无关按钮、角色策略或API。
7. **预防方案：**新增tests/test\_retire\_button\_permissions.py以“目标行必须存在＋动作DOM数量”锁定角色/状态/全页与partial语义，不依赖链接形态或全页函数字符串；新增本轮evidence/calibrate\_template\_guards.py实际移除三个守卫，证明矩阵分别拒绝4/4/2场景。第三方运行本节两个命令即可复验，避免测试继续固化错误展示。新增的是可执行措施，非重复口头规范。

### 9.5 本地交付与复验步骤

已按要求执行Web-only restart --daemon；后台进程被环境回收且HTTP000，未当作交付成功。改用`CRONPILOT_SCHEDULER_ENABLED=false bash scripts/cronpilot.sh start`前台常驻会话保留服务。随后curl登录页200，CUA实际POST登录现有admin并到/cron\_list，main.cp-page-dashboard存在且种子下线DOM=0。未重置任何开发账号凭据。保持服务运行。

1. 打开`http://127.0.0.1:5001/rbac/login`；现有admin使用conf.ini当前login\_pwd登录，预期任务中心正常且无下线入口；种子不用于证明管理员下线成功。
2. 本HTML及同名MD的/docs/design/路径应返回200；截图与命令证据可从本页打开。
3. 角色行为复验使用隔离fixture；当前51017的两条目标已被本轮浏览器下线。需要重新走完整流程时，运行`.venv-py311/bin/python scripts/serve_retire_permission_browser.py --port 51018 --output-dir /private/tmp/retire-permission-new-empty`，目录须新/空，端口须空闲，不停止不明进程。
4. 新fixture登录Operator b3-operator / b3-isolated-browser：展开Permission normal菜单应只有暂停/编辑，Permission orphan只见重新调度；点击调度异常筛选后仍无下线。Viewer b3-viewer同密码；种子admin / retire-isolated-browser均无下线入口。
5. 业务管理员b5b-admin / b5b-isolated-browser：普通菜单及异常行均可下线，填写原因后确认；预期成功结果列表已下线且无重复下线入口。以上凭据仅用于本轮隔离fixture，不能用于开发/生产环境。

最终检查通过：check\_doc\_completeness（467 HTML、0断引用）、html\_docs\_to\_markdown --check、check\_doc\_links（3733引用、0断链）、check\_postmortem\_completeness、check\_doc\_image\_assets、索引结构4项单测、pending-sync及git diff --check。本HTML、同名MD与登录页HTTP均200；浏览器实际打开HTML成功；本轮产品/测试源SHA-256与浏览器验证时一致。证据汇总delivery-checks.json。本轮未跑全量单测、MySQL或真实JobStore，均不属于模板权限裁剪的本轮通过声明。

### 9.6 截图证据

![业务管理员普通菜单与异常行均保留下线](../assets/screenshots/e2069307c2bb5b1bf14e9ef48d51e20c730204f68c6066fec220f2ec70c18bb1.png)

业务管理员普通菜单与异常行均保留下线

![业务管理员普通任务下线弹窗；空原因提示后填写原因](../assets/screenshots/e33cf304169d674ffa34e5c2a6389e99df12519f9b23999f37ccf03b954750ab.png)

业务管理员普通任务下线弹窗；空原因提示后填写原因

![组管理员直接访问组外下线被拒绝](../assets/screenshots/7a4d7aa83135fef5e27247a833f6bbb707400dc161cf8c8cee021d0bbe843f91.png)

组管理员直接访问组外下线被拒绝

![普通任务下线成功的结果页面](../assets/screenshots/b8a470c7fdebc7324508c72bc2e89fefd4541a5fe45e2a9a8de6419823a3690a.png)

普通任务下线成功的结果页面

![Operator直接下线GET被拒绝](../assets/screenshots/7a4d7aa83135fef5e27247a833f6bbb707400dc161cf8c8cee021d0bbe843f91.png)

Operator直接下线GET被拒绝

![Operator普通菜单与异常行均无下线；编辑/暂停/重新调度保留](../assets/screenshots/a8ebe2e5b920362c6e80dd156b849e970116e79ab729ff463e3b06cbb883d509.png)

Operator普通菜单与异常行均无下线；编辑/暂停/重新调度保留

![Operator实际筛选刷新后仍无下线入口](../assets/screenshots/fa7825a784552df909501fc4239161d074de17e1bab855e2ff0e24c15ef62ec0.png)

Operator实际筛选刷新后仍无下线入口

![两个任务均已下线，入口清除；异常缓存残留不赋予再次下线](../assets/screenshots/0c9c0a205702eebea72e0c1fa8e4ee711e554cf1548a78d7a9d4bb8b25aef29b.png)

两个任务均已下线，入口清除；异常缓存残留不赋予再次下线

![种子admin无任务写入口](../assets/screenshots/305da93d19baf0963e341bd628625bc7643961cd7d329e63cdf70dcf6611bb1d.png)

种子admin无任务写入口

![Viewer无任务写入口](../assets/screenshots/cfa40fe73a16306386b7cc1b18b381afd3839190241811e6fcf2dad14062bbe2.png)

Viewer无任务写入口

[Markdown版](retire-button-permission-assessment-2026-11-17.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
