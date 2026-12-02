# Request ID B4a 独立管理表单推广评估与实施

> HTML 版：[request-id-b4a-form-rollout-2026-11-09.html](request-id-b4a-form-rollout-2026-11-09.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID B4a 独立管理表单推广评估与实施

2026-11-09 · rev.2 · 下一步依[既有B4计划](request-id-implementation-plan-2026-11-05.html)先执行可独立验收的B4a；用户本轮要求分析下一步并实施。本稿在代码前固定范围，不将B4b～B8一并视为已完成。当前状态统一见[计划§7](request-id-implementation-plan-2026-11-05.html#tracking)。

**2026-11-10后续关闭说明：**本页保留11月9日当时的专项通过及四项全量失败；这些失败已在[B4b§8](request-id-b4b-auth-chain-2026-11-09.html#validation)修复并复验。当前全量运行1284项（1259通过、25跳过），当前批次状态以主计划§7为准，不把本页历史失败当现时未关闭项。

## 版本记录

rev.2（2026-11-09）：六表单实际浏览器验收、日志/结果GET证据、专项回归与全量失败边界回写；B4b另立设计待Review。rev.1：开工前固定范围、七要素与接口合同。

## 交付契约矩阵

| 对象/传输 | 调用方/认证边界 | 唯一性/非法行为 | 响应、日志与浏览器交付 |
| --- | --- | --- | --- |
| 六入口GET/POST、Ajax和原生 | 任务编辑/下线、用户与组新增/编辑；原登录、RBAC、Scope、CSRF保持。 | GET无载体生成T；显式POST承接；非法ID沿B1替换；终态后未来独立form U≠T。 | 响应头、显式结果URL/GET、文件完成日志同T；真实角色与内存库验证。 |
| 确认继续/取消及留页无变化 | 各form所有者管理上下文，非Session全局。 | 继续同T；取消/完成准备U；旧快照不得覆盖U。无CSPRNG明确降级。 | 本地无变化零POST、确认取消后新ID、脱敏HTTP与截图；原生回显/终态由factory覆盖。 |
| 文档/URL | 本稿HTML与生成Markdown，主计划唯一状态登记。 | 无业务body、表/列变更；B4b/B5～B8未实施。 | §7列实际命令、证据、当地复验步骤及全量门禁失败，禁止扩大验收结论。 |

## 1. 专业评估、问题与根因

复用B3而非每个页面重写生成器合理。B4必须拆开表单推广与认证导航：前者主要是载体和完成边界，后者涉及旧结果页与新登录操作不同种子，不能机械复用页面ID。本轮选择下一既定子批次B4a，六个入口、四个模板；无新增业务身份/表/列。

1. B3只启用新增任务，其他表单的GET/POST目前会分配不同片段；编辑错误原生回显必须采用本次HTTP T，不能回显时再生成。
2. no\_change/already\_applied及本地无变化属于完成；下一独立编辑须新种子。confirm\_required/confirm\_reactivation则继续原T，不能在Ajax complete统一清理。
3. 新动作可与已发出的旧联想短暂重叠；旧快照必须不可变，旧finish不得轮换或修改新绑定。这需要显式complete(form,ctx)，仅复制capture/finish不够。
4. 原生POST无变化已有outcome参数可区分结果载入；GET日志仍旧T，新的编辑form种子U可在该现有结果参数分支生成，无需增加新的query协议。
5. 编辑的重新加载是放弃旧编辑并建立新基线；不能因action现在带T而让重载继续旧动作。只清诊断参数，保留id等业务参数。

## 2. 方案与接口合同

| 部位 | 方案/必要性 | 保持的语义 |
| --- | --- | --- |
| request\_trace\_forms.py | 登记main.cron\_add/edit/retire、rbac.users\_add/edit、groups\_add/edit；GET及错误POST回显采用g.request\_id。提供cp\_trace\_action(target)包装模板已有action，保留id与其他业务参数。 | 认证、Scope及CSRF先按原规则处理；不修改表单业务body及签名快照。只有编辑GET的现有outcome=no\_change/already\_applied准备未来独立form种子U，当前HTTP仍T。 |
| 显式form\_result\_url(target) | 仅本批登记端点构造结果URL时携当前T；供main明确结果分支、RBAC表单响应辅助及原生结果redirect使用。 | 不全局改写Location/JSON字符串；B5/B6共享helper的其他入口保持原样，不替代安全next授权。 |
| CpTrace.complete(form,ctx) | 拥有者在完成或取消后准备新独立form上下文；旧state仍由旧发送快照持有，其finish只修改旧计数，不能覆盖新state。ctx不匹配时忽略。 | 无额外业务请求、无自动重试；不修改CSRF、edit\_snapshot或业务字段。缺安全随机则明确降级，不以旧ID冒充新动作。 |
| 公共Ajax/本地preflight | 原结果事件完成后，no\_change/already\_applied调用complete；本地无变化直接complete。字段失败/确认继续保留；公共complete事件处理器仅结束本次发送持有。 | 保留原确认、Toast、按钮恢复、无导航分支；不把无变化改成保存，不改变原事件顺序。 |
| CpModal可选onCancel | 仅用户表单调用方接入取消完成；取消按钮/遮罩/Escape事件处理器一次；onConfirm传入的close不触发onCancel。 | 内容/布局/按钮文案不变，未提供事件处理器的其他模态不受影响，不引入Bootstrap。 |

## 3. 全部接口与链路范围

| 入口 | 链路/直接变更 | 验收分支 |
| --- | --- | --- |
| GET/POST /cron\_edit | GET form T→标签fetch T→POST T→原有结果url/原生redirect T；已有outcome完成页新form U。 | 本地no-op零HTTP、服务no\_change/already\_applied、字段错误、更新、冲突、显式重载新根。 |
| GET/POST /rbac/users/add、/rbac/users/edit | form T→确认/POST T→/rbac/users结果T；原生错误回显T；不改变可信T0及scope投影。 | 校验、同名确认继续/取消、邮箱清空确认、无变化、已应用、组越界与角色拒绝。 |
| GET/POST /rbac/groups/add、/rbac/groups/edit | form T→POST T→/rbac/groups结果T；GET/POST现有业务ID载体保持。 | 重名/空值失败、成功、按组管理员创建拒绝/范围限制。 |
| GET/POST /cron\_retire | 仅独立下线表单T→POST T→列表结果T；列表弹窗调用方归B5，不在本批修改。 | 原因失败、成功、已下线展示、反向scope；不增加确认查询/自动重试。 |

只有诊断query影响action、Location和原JSON url值；无API字段/必填入参/数据库变更，按发布规范标⚠️ API Breaking Change。JS白名单只扩展本批目标，资源/外部/其他操作保持拒绝附T。无前端可见控件、文案或布局变更；沿用B3/主协议网络Before/After，不改变确认画面。

## 4. 分批与源码依据

B4a-1完成显式完成/旧快照与可选取消事件处理器；B4a-2逐项接六入口/四模板及明确结果分支；B4a-3内存factory、编辑范围/安全回归及真实角色浏览器验证，再写复盘与文档。已读main/rbac views相应分支、request\_trace\_forms、common/request-trace、cron-edit-noop、CpModal实际关闭机制和四模板；大文件AST/闭包插入作用域记录before-structure.json。鉴权、业务写入、模型与权限策略不变。

## 5. 验收

```
node tests/js/test_request_trace.cjs
.venv-py311/bin/python -m unittest tests.test_request_trace_b4a -v
.venv-py311/bin/python -m unittest tests.test_request_trace_forms tests.test_request_tracking_urls tests.test_request_tracking_urls_integration tests.test_safe_redirect tests.test_ajax_form_guard tests.test_user_edit_scope_projection tests.test_user_edit_change_set -q
.venv-py311/bin/python scripts/smoke_routes.py --check
.venv-py311/bin/ruff check app/
```

以上为实施前计划，实际结果见§7。每入口证明action/种子/发送/响应一致；原生回显同T；终态下一动作不同U；确认继续同T；旧事件处理器不能改新载体；本地无变化零业务请求。编辑回归验证DB/关系/认证版本等原有效副作用保持。浏览器使用内存隔离环境与真实业务角色，密码/权限/用户数据不在开发库造样。真实group/task流程与用户确认正反路径截图；不得只报单测。

## 6. 风险与后续B4b评估

公共helper被B6其他动作复用，因此必须有端点scope限制；旧状态finish污染新ctx、取消误当确认最易回归。回退先撤本批调用方/种子，再撤新增完成/取消接入，保留B1/B2与B3；无数据库回滚。无安全随机时保留原业务请求但报告诊断缺口，不自动阻断/重发业务。

**B4b未实施：**退出/改密的GET登录提示页仍属旧T，但新登录form应U；普通登录失败GET则必须继续T。仅凭endpoint或“带\_cp\_trace”无法区分这两者。后续须明确可验证的完成交接标记与无JS种子规则，不能靠中文msg猜测，也不能引入Session全局当前ID。forgot\_password当前无POST表单，不应虚构提交接口。此评估指出下一子批次的设计缺口，不在B4a偷加新query/身份/安全策略。

## 7. 实施、结果与复盘

**验收结论：B4a六入口功能专项通过；整仓合入门禁尚未通过。**当前范围为四个模板、六个独立表单的诊断载体推广；B4b认证链和B5列表按钮等未实施。下一设计见[B4b认证链实施设计](request-id-b4b-auth-chain-2026-11-09.html)，不得把B4a等同整个B4完成。

### 7.1 实际命令与结果

- `.venv-py311/bin/python -m unittest tests.test_request_trace_b4a tests.test_request_trace_forms tests.test_request_tracking tests.test_request_tracking_integration tests.test_request_tracking_final_response tests.test_request_tracking_urls tests.test_request_tracking_urls_integration tests.test_safe_redirect tests.test_ajax_form_guard tests.test_user_edit_scope_projection tests.test_user_edit_change_set -v`：132项通过，含B4a直接用例9项，详[原始输出](../qa/evidence/request-id-b4a-2026-11-09/unit-tests.txt)。
- `node tests/js/test_request_trace.cjs`：10组通过；`node tests/js/test_request_trace_modal.cjs`：4组通过。覆盖旧finish/stale取消、CSPRNG缺失降级与实际CpModal取消/确认。见[上下文结果](../qa/evidence/request-id-b4a-2026-11-09/js-trace.txt)、[弹窗结果](../qa/evidence/request-id-b4a-2026-11-09/js-modal.txt)。
- `.venv-py311/bin/python scripts/verify_request_id_browser.py --batch b4a --output-dir doc/qa/evidence/request-id-b4a-2026-11-09/browser`：PASS，6入口、29条HTTP观察；逐链校验Header/query/响应ID、实际结果GET与文件完成事件的方法/端点/状态计数。见[验收JSON](../qa/evidence/request-id-b4a-2026-11-09/browser-verification.json)。
- `.venv-py311/bin/python doc/qa/evidence/request-id-b4a-2026-11-09/verify_negative_controls.py`：5项精确原因负控通过，分别破坏响应、发送载体、结果GET、完成日志、取消用户事实，不能以任意异常算通过。见[结果](../qa/evidence/request-id-b4a-2026-11-09/negative-controls.json)。
- `.venv-py311/bin/python scripts/smoke_routes.py --check`：86/86；`bash scripts/verify_golden_path.sh`：宿主隔离数据库黄金路径PASS（首次沙盒SKIP未算通过）。ruff app与新增测试/工具、UI契约、颜色和路由装饰器门禁通过；开发库18张表保持。
- `bash scripts/cronpilot.sh test`：运行1274项，4失败、25跳过，**不能宣称全量通过或可直接合入**。失败为术语扫描（多处跨批次文档/测试，包括本稿原先泛称已改为明确事件处理器）、test\_operation\_log的两项任务创建（最小app无g.request\_id，cron\_add引用该属性来自B3）、test\_rbac\_phase的旧明文next断言（现已整体编码）。本轮不扩展修复既有B2/B3/全仓门禁，需下轮先闭环；详[原始失败与定位](../qa/evidence/request-id-b4a-2026-11-09/full-suite-failures.txt)。专项结果不覆盖这四项。

文档完整性/链接、HTML↔Markdown、双索引结构4项、pending-sync与git diff --check通过，详[本轮门禁输出](../qa/evidence/request-id-b4a-2026-11-09/delivery-gates.json)。术语扫描仍有53处跨批次命中；B4a/B4b当前文档命中0，不能借此豁免全仓扫描。

### 7.2 实际浏览器与数据结果

使用127.0.0.1:50997内存隔离服务、真实认证/RBAC/CSRF与真实写入；调度注册为惰性替身、外呼禁止。非种子业务管理员创建/修改业务组、创建Viewer、清空目标邮箱确认、任务下线原因错误→修正成功均完成。Operator修改任务描述成功、无变化预检零POST、访问下线403；Viewer登录后任务列表200、编辑任务/新增用户/新增组均403。没有在开发库创建这些样例。

用户无变化POST计数0→0；下次清空邮箱成功POST ID不同于原编辑GET。任务无变化计数0→0；后续元数据更新用新ID，任务仍暂停，随后管理员下线为-1。停用用户同名覆盖启用只验证弹窗与取消，未确认重置凭据，原用户保持停用；取消后的新增操作用新ID。确认继续复用同一ID由factory/JS直接用例覆盖，不能声称真实浏览器完成了重新启用或改密。

截图：[组创建](../assets/screenshots/652c8e6b5441b2da6b076df83156564485957f81d804af73f3b0de8f0b0f2a47.png)、[用户创建](../assets/screenshots/ef26b30bdf8561aca099518721e39cb6ff0fd483d0674f1b33b47bf45642eb88.png)、[同名确认取消前](../assets/screenshots/41bae202f924bc1611fd8236262e08c2f482a701e0ddd8c141f476504b3b2bcf.png)、[邮箱确认](../assets/screenshots/389c5399ec066864d9e68ffbb2c39728dbb2751baf61da3b01c1fc743b5bf32f.png)、[已下线](../assets/screenshots/f1c58cf075cb78d7a11d2aab37b914e91b00675c24a4ba149a7471e1a0128dfb.png)、[Viewer403](../assets/screenshots/7a4d7aa83135fef5e27247a833f6bbb707400dc161cf8c8cee021d0bbe843f91.png)。完整脱敏观察与文件事件位于本批evidence/browser；不包含密码、Session Cookie或表单全文。浏览器没有覆盖每个并发冲突/原生终态分支；这些由factory回归覆盖，缓存生命周期属于合成测试，不宣称完整浏览器BFCache实测。

### 7.3 修复复盘（七项）

1. **Bug定位：**其余管理表单GET/POST/结果页诊断链分片，且本地无变化/取消后若继续旧上下文，会把下一操作合到旧链。
2. **根因：**B3仅推广新增任务；扩展时若按HTTP完成统一释放，无法区分确认继续与业务终态；按共享可变form查ID也会让旧发送处理器污染新动作。
3. **测试漏洞：**旧试点只验证新增任务正常成功/错误链，未直接覆盖编辑no-op、模态取消、同页上下文替换与旧finish。
4. **修复：**六入口显式推广，局部结果helper；按结果语义完成；immutable旧快照与form所有者分离；CpModal可选onCancel幂等；原生outcome结果页保留HTTP T但准备未来U。
5. **防护测试：**9项factory直接覆盖六GET/原生错误与终态/真实编辑与下线/CSRF角色拒绝；JS上下文10组与模态4组；真实浏览器29观察加5项证据负控。
6. **同类排查：**共享users响应helper的B6调用方、B5列表下线旧POST保持原URL；检查task/user/group/retire及所有模态关闭入口；B4b登录结果页歧义另立设计，不偷加新协议。
7. **预防方案：**新增可复现的端点级测试tests/test\_request\_trace\_b4a.py、实际模态测试tests/js/test\_request\_trace\_modal.cjs和scripts/verify\_request\_id\_b4a\_evidence.py；上列命令直接证明终态与继续差异，证据负控证明不能仅凭页面成功或端点计数验收。后续推广每个发送者必须先指定继续/完成所有者，再复验旧处理器不污染新form。

### 7.4 本地可执行验收与边界

已Web-only重启5001，GET /rbac/login=200；浏览器实际POST登录后任务中心正常，组新增页面正常。账号admin，密码来源为本机conf.ini的login\_pwd；种子管理员仅用于本地登录/只读页面证明，不替代以上非种子写入验收。服务保持运行，未开启调度触发。[本地HTTP自证](../qa/evidence/request-id-b4a-2026-11-09/local-delivery.json)：POST登录302、组表单GET200、form种子=action载体=响应头；本稿/B4b的HTML与Markdown均200。浏览器已打开两份HTML并核实当前状态。

1. 打开本页，确认§7有132项/6入口/29HTTP及4项全量失败边界。
2. 用现有业务管理员登录后打开/rbac/groups/add；页面仍原布局，查看form的data-cp-trace-id与action中唯一\_cp\_trace应一致。不要在开发库提交验收样例。
3. 打开隔离浏览器证据JSON并执行上述verify命令，应PASS；执行负控应5项按具体原因拒绝。
4. 打开B4b设计，确认认证入口/承接矩阵、完成位必要性与分批安全矩阵齐全；当前认证行为没有接入B4b。

本地文档路径为 /docs/design/request-id-b4a-form-rollout-2026-11-09.html（同名.md可访问）。本轮无commit；整仓门禁四项失败关闭前不作为合入完成交付。

[Markdown版](request-id-b4a-form-rollout-2026-11-09.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
