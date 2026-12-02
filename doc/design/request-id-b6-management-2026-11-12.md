# Request ID B6 管理、审批、标签与查询实施设计

> HTML 版：[request-id-b6-management-2026-11-12.html](request-id-b6-management-2026-11-12.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID B6 管理、审批、标签与查询实施设计

2026-11-12 · rev.2 · 承接主计划B6a/B6b/B6c，用户明确要求评估并实施；本稿先于实现落库。无前端可见布局、文案或业务交互变更。[Before/After行为](#page-compare) · [实跑记录](#validation)

## 版本记录

rev.2：B6a→B6b→B6c逐批实施并完成专项浏览器验收；补齐整仓回归冲突修复、实际命令、资源/凭据边界及七项复盘。

rev.1：逐发送者/原生表单/批量内部循环/真实查询分层，固定最小协议及分批验收；当前未预写完成。

## 前置交付契约矩阵与接口全清单

| 批次 | 方法/路径 | 产生/承接/结束与接口调整 |
| --- | --- | --- |
| B6a | POST /rbac/users/reset\_password、POST /rbac/users/reset\_token | 用户列表确认后动态原生form；query T，body业务id/CSRF保留；原\_users\_form\_response重定向/JSON url承T。 |
| B6a | GET/POST /rbac/users/set\_active | 列表弹窗有效确认新T；独立GET表单采用B1种子；错误回渲染/修正留T，成功列表GET同T。 |
| B6a | POST /rbac/api\_token/reset | 原确认后动态form；query T与现有结果URL包装。浏览器仅确认/取消，实际凭据轮换工厂验证。 |
| B6a | GET /rbac/groups；GET/POST /rbac/groups/add、GET/POST /rbac/groups/edit | 没有组删除/重置写接口；表单已B4a接入，复验而不虚构新变更。 |
| B6b | POST /rbac/registration\_review/approve、POST /rbac/registration\_review/reject | 动态原生form确认新T；原helper结果GET同T。审批申请数字id不是HTTP request\_id。 |
| B6b | POST /rbac/registration\_review/batch\_approve、POST /rbac/registration\_review/batch\_reject | 一次Header T；原循环内部采用当前HTTP上下文，不制造N个HTTP/ID；全成功才实际导航，同T。部分/全失败不自动重发。 |
| B6b | GET /rbac/registration\_review | 普通列表独立GET新根；结果面板明确刷新为该批次核对延续，采用面板所属T；不存全局当前ID。 |
| B6c | GET /rbac/tags/tasks | 查看按钮新T；仅一次查询，展示弹窗不伪造后续GET；dataset编辑单独新U。 |
| B6c | POST /rbac/tags/create、POST /rbac/tags/update | 每个新弹窗首个有效提交新T；失败修正同T；成功实际原列表GET同T。保留X-Requested-With。 |
| B6c | POST /rbac/tags/delete | 确认后force=false→need\_confirm→人工二次确认force=true同T；取消不继续，重开新U；保留原CSRF/force/业务scope。 |
| B6c | GET /cron\_list或/、/rbac/users、/rbac/audit-logs、/operation\_log\_list、/job\_log\_list、/job\_log\_all\_list | 每次真实doFetch新浏览器T，以局部Header发送；现有partial及业务query不改，history.replaceState非HTTP，不增加结果GET。 |
| 边界 | 独立链接、原生GET搜索/分页 | 未携延续参数时B1是入口生成点，当前机制已满足新根；不为追求全部浏览器生成而改写每条链接。 |
| 边界 | 旧410拒绝接口 /cron\_del、/cron\_batch\_del、/job\_log\_delete、/job\_batch\_delete、GET /api/tags/suggest、表单add/edit | 原410仍410；tag suggest及独立表单已B3/B4覆盖，不重复新建ID；只回归原能力。 |

认证边界始终使用现有require\_login/user:manage/当前主体与scope、CSRF；诊断T不能赋权。响应Header/文件完成事件复用B1，原生form使用URL载体、Ajax/fetch使用Header，结果导航显式携T；无CSPRNG降级原业务，由服务端生成HTTP片段，不能声称完整浏览器关联。交付为本HTML、生成MD、双索引及每子批次真实浏览器/HTTP/文件证据；不将组件、工厂、浏览器或历史回放混称。

## 1. 问题与根因

此前覆盖公共底座、独立表单与任务按钮，动态管理表单、批量审批、标签双POST和列表partial仍是未接入发送者。不能把每个接口都当独立操作，也不能以页GET的ID统一所有后续点击。真正单位是明确动作拥有的闭包/表单/结果面板；内部同步调用无需二次生成。

## 2. 深入评估与准确性修正

1. 总体方向合理，但须按实际transport接入，不引入全局ajax拦截、Session当前ID、操作表或业务幂等表。
2. 动态form没有可任意设置的HTTP Header，应在action query携T；原生form.submit和jQuery submit触发全局守卫的差异保留，不能仅测Ajax。
3. \_users\_form\_response已调用form\_result\_url，扩展显式FORM\_ENDPOINTS即可覆盖结果URL；不重写鉴权或响应状态。
4. 批量内部逐申请循环属于一个HTTP请求。申请id是业务数字标识；异常事件trace\_id仍为原错误标识，不合并为T。
5. 全成功才导航；部分失败/网络未知保留原结果面板，不得统一跳转伪装成功。面板明确刷新承接它所属T，另一次批量新U。
6. 标签查看是独立查询；编辑由dataset展示，不需要伪造预检HTTP。删除force两POST是同一次确认链。
7. 独立异步搜索/分页每次真正发包新T；history替换地址非HTTP，不能拿它充当结果请求。原生GET/链接已有B1入口生成，不必强行重写。
8. groups没有本批新增写接口；原表单复验即可。旧拒绝路由不为追踪而重新开放。
9. Request ID只作诊断，保留原重试/去重/业务签名语义；本轮不讨论幂等键身份升级，不增加自动重试。
10. 权限、凭据及测试证据必须分开：实际凭据重置和批准权限副作用在隔离工厂测试；浏览器对凭据重置只验证可见确认及取消，不代用户更改凭据。审批浏览器以拒绝路径验证真实提交，不扩大真实账号访问权限。

已读取users/api\_token/groups/users\_set\_active、registration\_review、tags及五处查询模板的实际脚本、rbac.views响应helper/管理/审批/标签路由、request\_trace\_forms/URL helper；未凭印象写第三方API细节。依据[Fetch官方使用文档](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch)传局部headers，依据[jQuery submit合同](https://api.jquery.com/submit/)保留原提交方式；不改公共提交守卫。

## 3. 数据模型、接口及具体实现

产生算法复用已实施CpTrace.begin：优先crypto.randomUUID；缺该方法时用crypto.getRandomValues生成16字节并设UUIDv4版本/variant位；均不可用时返回null，不用Math.random或页面旧ID兜底。上下文对象不可变。由各发送者在确认/有效提交/真正查询时调用一次；原生独立GET的缺失ID由B1入口uuid4生成。没有新建第二套生成算法。

数据库/模型/迁移/配置/依赖零变更。新增只有保留诊断Header/query，无新增业务body字段。request-trace.js白名单按上表增加显式目标；FORM\_ENDPOINTS增加set\_active、reset\_password/reset\_token、api\_token\_reset及单项审批；users\_set\_active独立表单沿B4 seed/action协议。结果URL/Location值携\_cp\_trace，须在Release Notes标注兼容影响；批量与标签JSON结构保持，实际导航由浏览器附参。日志结构不改，完成事件自动沿B1当前T。

users动态form确认后直接构造带T action；下线用户弹窗首次有效提交拥有ctx、关闭清理。批量submitBatchReview在busy拒绝后新T，完成/面板刷新显式持有快照，内部服务不生成HTTP T。标签每个弹窗ctx独立，doDeleteTag递归显式传ctx，二次确认取消不会force。doFetch每次局部begin+headers，不用全局当前ID，不改变业务buildUrl及DOM更新。现有异步响应乱序展示策略不在本批改写，不将T当取消令牌。

## 4. Before / After（无可见UI变更）

| 页面/操作 | BEFORE | AFTER |
| --- | --- | --- |
| 用户/Token/停用表单 | 原确认或原因弹窗→原生POST→原结果。 | 相同控件/文案/提交方式；action与实际结果同T，取消无HTTP。 |
| 单项/批量审批 | 原审批/拒绝确认；部分失败留面板。 | 显示行为不变，单项form或批量Header及真实结果同T；部分失败不新增导航。 |
| 标签查看/创建/编辑/双确认删除 | 原弹窗、关联任务展示与force二次确认。 | 布局/状态/提示不变；查看独立T、编辑新U、删除两POST同V、实际reload同V。 |
| 列表/日志/审计查询 | 输入/分页→partial fetch→替换原DOM与地址。 | 显示不变，每次真正请求独立Header T；不新增GET，不串页面根。 |

## 5. 分批与验收契约

1. B6a：生产动态form/结果URL、独立停用表单、组回归；组件/工厂/浏览器用户管理正常与403、取消，完成后再进入B6b。
2. B6b：单项/批量审批；真实签名/当前权限/范围沿原服务，逐项循环同T。全成功/部分失败/全失败/网络未知与面板核对、取消，由工厂/Node覆盖；浏览器实际单项和批量拒绝。完成后进入B6c。
3. B6c：标签查看/创建/编辑/关联删除双确认/取消；dashboard/users/审计/变更/全局及单任务执行日志真实fetch。原生GET分页/筛选独立入口和旧410复验。
4. 所有测试默认memory SQLite、连接前身份守卫、禁止调度器启动和外呼。运行前test\_preflight只读；每子批保存真实层级、源SHA与结果，不借B5历史计数冒称当前全量。
5. 新增生产对象Node测试、真实factory、内存HTTP fixture（CUA驱动）及原因精确证据校验/负控/关闭目标检查变异/无关异常校准。截图先识别真实编码，引用前登记canonical资产，不改历史原件。
6. 完成后按风险全量Python、86路由、ruff/JS/UI/文档及图片门禁；重启5001 Web-only、GET登录200→浏览器POST登录→主页正常，方案双URL可达；保留服务，不自动commit。

## 6. 风险与回退

风险为原生表单T只加到DOM却未入实际action、批量内部误生成ID、部分失败误导航、标签二次确认丢快照、查询误继承页根、失败后新动作残留及密码/Token落证据。逐transport实际验证；凭据不写日志/清单，截图仅隔离用户且不截图凭据页值。回退按a/b/c撤显式发送者及注册，保留B1/B2兼容接收；无DB回滚。保留现有范围外数据与所有历史证据，不顺带修角色/表单UI策略。

## 7. 实施、验收与复盘

**B6a/B6b/B6c功能接入已实施并验收。**不扩展数据模型、不增加业务参数或自动重试。B7执行/出站与B8部署未实施。凭据动作实际副作用在工厂验证，不冒称完成浏览器凭据变更。

### 7.1 子批次事实与专业结论

| 子批次 | 本轮实际验证 | 准确性边界 |
| --- | --- | --- |
| B6a | 动态停用原生POST→302→实际列表GET同T，DB停用；空原因、取消零提交。业务组页面复验。真实工厂完成密码/他人Token/自身Token重置及结果GET；原生函数Node验证body不混诊断参数。 | 浏览器密码/Token确认后取消，没有执行最终凭据变更；独立停用表单种子/错误修正/权限/CSRF在工厂验证。不是新增组写接口。 |
| B6b | 真实单项拒绝POST/302/GET；批量拒绝2项的POST/GET，内部两次生产服务调用同T，三申请DB均rejected；工厂还覆盖真正批准、部分失败真值和无成功导航。 | 浏览器批准最终提交未执行；内部循环不计为多个HTTP。结果面板异常/未知/刷新由生产函数Node验证。 |
| B6c | 浏览器查看、创建、dataset编辑、关联标签force=false/true两POST同T及实际GET；取消后重开、DB删除/改名核对。六真实查询路径分别200且有独立Header T。 | 任务列表真实url\_for发到/，与/cron\_list为同一路由入口，验证器仅归一这两个已核实别名；history替换地址不是额外HTTP。 |

合计13个明确动作（含6次查询），53条HTTP观察：a=1动作/9观察，b=2/9，c=10/35。观察包含登录/页面入口，不把全部观察充当动作或独立覆盖。Scoped Admin为正向主体；Operator管理页面403，Viewer可读执行日志但审批403；工厂覆盖非管理角色的POST拒绝。

### 7.2 可执行命令及结果

- `.venv-py311/bin/python -m unittest tests.test_request_trace_management -v`：最终7项新工厂测试；加入可选模板上下文缺失用例。a阶段3项、b阶段4项、c初步6项是阶段快照，不重复累计。
- `.venv-py311/bin/python -m unittest tests.test_request_trace_management tests.test_request_trace_b4a tests.test_rbac_phase.TestForcedPasswordReset -v`：27项通过，focused-final.txt。
- `node tests/js/test_request_trace_management.cjs`：7组生产函数/事件处理器通过。其余公共/模态/资料/立即执行/状态入口10/4/1/5/9组通过；层级为组件/生产函数，未冒称浏览器。
- `SKIP_INTEGRATION=1 .venv-py311/bin/python -m unittest discover -s tests -p 'test_*.py' -v`：最终1364项，1340通过、24跳过，525.078秒。full-suite-final.txt记录跳过名称/条件；跳过实时HTTP不计通过，本批真实HTTP与浏览器在独立fixture验证。
- `.venv-py311/bin/python scripts/smoke_routes.py --check`：86/86通过，无500；不将此当业务成功或权限验收。
- `.venv-py311/bin/python scripts/verify_request_id_management_browser.py --phase a --output-dir doc/qa/evidence/request-id-b6-2026-11-12/a-browser`：PASS；phase b/b-browser及phase c/c-browser分别PASS。冻结JSONL复验不是再次自动驱动浏览器。
- `.venv-py311/bin/python doc/qa/evidence/request-id-b6-2026-11-12/verify_negative_controls.py`：a/b/c正控PASS、13项精确原因负控拒绝；关闭Header检查的变异被检出，无关JSON解析异常判ERROR，未冒充目标负控通过。

证据目录`doc/qa/evidence/request-id-b6-2026-11-12/`；运行边界、源码SHA与资源约束见run-summary.json、source-sha256.json及preflight/run-manifest.json。preflight只读，不自动认证资源或执行测试。全部新业务测试memory-only并在连接前拒绝非内存目标；无调度器启动/外呼。截图保留真实JPEG原件，canonical PNG是像素等价展示衍生件，非重建业务基线。

### 7.3 首轮回归失败与七项复盘

1. **Bug定位：**users/api\_token动态form、registration\_review单项/批量、tags动作与五个doFetch脚本原未携上下文；新停用模板首次接入时直接调用可选cp\_trace\_action，在最小应用会UndefinedError。首轮整仓1362项中2失败/1错误/24跳过，原输出保留。
2. **根因：**只接公共底座与原表单，动态发送者仍各行其是；此次移植seed/action时没有同时移植其他表单已有的可选helper降级；历史B4断言把“尚未接入”当永久规则，与已授权B6注册冲突。
3. **测试漏洞：**只验证HTTP响应/Header不能证明原生action、二次确认或实际导航；普通factory总有helper，消灭了缺helper分支。首轮另外命中并行测试治理JSON中的机器方法标识；未改他人证据或扩大豁免，后续门禁复验已无该项。
4. **修复：**逐caller显式ctx与结果载体，不改业务body；模板用is defined保留原生action降级；B4测试仍断言无显式载体不激活，并增加已登记reset\_token承接/未登记tags.create仍不激活的正反对照。
5. **防护测试：**7项工厂、7组生产JS和a/b/c真实浏览器＋文件事件；d\_missing\_optional\_template\_context实际移除生产processor，验证无种子仍可渲染；13负控及变异/异常校准保护证据判定器。
6. **同类排查：**已对照login/register/profile/change\_password等已有is defined分支；组表单、no\_change/already\_applied及B5按钮原测试回归通过；四旧拒绝路由保持拒绝，未重开删除接口。无全局current ID、Session持久ID、Ajax全局生成器或B7越批实现。
7. **预防方案：**`tests/test_request_trace_management.py`固定helper缺失否定路径和真实服务副作用；`tests/js/test_request_trace_management.cjs`运行实际事件处理器/条件分支；`scripts/verify_request_id_management_browser.py`按真实路径/阶段核对原生carrier、二次确认、内部循环与文件事件，避免仅按端点数量自证。上列命令可由第三方复验。

测试构建中还纠正三项判定问题：宽form选择器误选logout（改为真实js-ajax-form并断言action路径）；410旧路径先错误使用不存在的名字（读取实际装饰器后改为/cron\_del，404不当作410通过）；Node DOM边界漏解析name属性（补解析实际生成元素属性）。保留阶段失败输出，未放宽业务预期；预防是对应路径/元素身份精确断言，而非复制生产算法。

### 7.4 本地交付、复验与风险

Web-only服务已重启并保持运行：`http://127.0.0.1:5001/rbac/login`。使用现有admin与conf.ini的login\_pwd，未重置现有账号密码或Token；浏览器POST登录已看到admin任务中心。自动自证login\_get=200、login\_post=302、home=200、新native sender存在、HTML/Markdown均200，详local-delivery.json。种子admin不代表本批写操作权限，业务写路径使用隔离Scoped Admin验证。

1. 打开本HTML或同名MD，预期200，版本rev.2及实际验收可见。
2. 运行Node、factory与负控命令，预期PASS；不要在开发库为演示执行停用/凭据重置/审批/标签删除。
3. 真实页面复验使用新空目录与空闲端口启动`.venv-py311/bin/python scripts/verify_request_id_management_browser.py --serve --port 51006 --output-dir /private/tmp/b6-new-empty`。账号b5b-admin及其隔离密码见fixture；Operator/Viewer同样为合成账号，不能拿去生产。
4. 依次验证动态停用、单项/批量拒绝、标签查看/创建/编辑/双确认及六种查询；抓取Header/query与文件完成事件核对。审批批准及凭据最终变更按隔离工厂覆盖边界，不宣称浏览器已经执行。

现有查询响应乱序展示与其他交互策略未重构；T不是幂等键或取消令牌。生产代理、真实触发HTTP、执行线程传播、合作端回传仍归B7/B8。最终整仓门禁详delivery-gates.json，不借历史图片警告推断当前结果。

最终门禁实际输出：ruff、UI契约、颜色、文档完整性/链接/HTML↔MD、术语、图片资产、历史原件保全、复盘完整性、pending-sync及diff均退出0；主计划/索引守卫22项通过。图片资产当前通过，不能沿用B5历史未归档警告作为本轮结论。完成验收后核对本批51003/51004/51005无残留监听，未停止不明进程；5001保留供复验。详delivery-gates.json、gates/及cleanup.json。

### 7.5 截图证据

![隔离Scoped Admin：原生停用提交后的实际用户列表，目标已停用。](../assets/screenshots/c69943887869628399e3938b22ec542636f04bcfb9d2ebd72ab0194c0854c6cf.png)

隔离Scoped Admin：原生停用提交后的实际用户列表，目标已停用。

![隔离Scoped Admin：单项和批量拒绝后的实际三项申请状态。](../assets/screenshots/fc6707d0629c8a642edc575ffca0c5bf6b48968c96af332f06f069021e89ef6b.png)

隔离Scoped Admin：单项和批量拒绝后的实际三项申请状态。

![隔离Scoped Admin：标签改名保留、关联标签双确认删除后的实际列表。](../assets/screenshots/4a36ddc3dc24b72c59457d18bb28024e4aaeea60978e12683deef7614b7e998f.png)

隔离Scoped Admin：标签改名保留、关联标签双确认删除后的实际列表。

[Markdown版](request-id-b6-management-2026-11-12.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
