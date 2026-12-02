# Request ID B5b 状态与生命周期按钮评估及实施

> HTML 版：[request-id-b5b-status-actions-2026-11-11.html](request-id-b5b-status-actions-2026-11-11.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID B5b 状态与生命周期按钮评估及实施

2026-11-11 · rev.2 · 承接主计划B5b，用户明确要求评估并实施；先固定本稿后执行。无前端可见布局、文案或控件变更。[Before/After行为对照](#page-compare) · [实际验收](#validation)。

## 版本记录

rev.2：两个状态入口及人工延续、下线/重新调度已实施并验收；新增实跑命令、边界、七项复盘和环境恢复记录。

rev.1：代码核对后的技术方案；实施前记录。主计划与B5a冻结证据不改写。

## 交付契约矩阵

| 调用者/传输 | 认证及唯一性责任 | 错误/结果/验收 |
| --- | --- | --- |
| CpStatus.perform，列表/详情→POST /update\_status | 原cron:write、当前scope与CSRF；确认后新T，页面GET P不复用；busy拒绝在生成前。 | 原id/status/csrf\_token；失败返回已有retry\_token时只展示人工重试；不自动重发。 |
| CpStatus.reconcile→GET /cron\_status\_check→POST /cron\_status\_apply；已有人工retry按钮 | reconcile明确点击新T；内部check/apply及当前按钮人工重试沿用闭包T。retry\_token保持服务端actor/task/revision/target/config签名，不被T替代。 | check失败/目标变化不发apply；apply失败/网络结果不明保留原提示与人工按钮；普通4xx不额外发check。实际HTTP及文件事件核对。 |
| dashboard cpRetire→POST /cron\_retire | 原cron:retire/scope/CSRF；弹窗第一次有效确认生成T，前端校验失败不发包；同弹窗修正/手工再提交持T，重开新T。 | 原id/reason/csrf\_token；响应已有B4 form\_result\_url因有效Header而携T，是现有opt-in分支，不新增JSON字段。调用者继续忽略r.url，重新载入原列表。 |
| dashboard cpReschedule→POST /cron\_reschedule | 原cron:write/scope/CSRF；确认后新T。 | 保留原id/csrf\_token、按钮恢复、提示和600ms延时。 |
| 成功后的列表/详情实际GET | 闭包冻结动作起始URL，CpTrace.url仅承认已登记同源目标；缺CSPRNG保留旧请求/原reload，由B1生成片段。 | 用location.replace带T重新载入原路径/query/hash，不增加历史项；Header、服务端完成事件及GET同T。浏览器导航后清理诊断载体，不删除业务筛选。 |
| 交付 | 本HTML/同名MD、双索引；仅本批拥有的内存服务和证据目录。 | Node真实生产函数、factory权限/CSRF/token/副作用、CUA浏览器与精确负控；执行器替身不能冒称真实JobStore/外部执行。 |

## 1. 问题与根因

公共接收层已接入，状态与生命周期按钮仍未携动作Header；成功reload只重载原URL，无法带新动作ID。现有状态模块有三个真实分支：普通明确目标POST；显式reconcile的check→apply；失败人工按钮的直接apply或先check再apply。若每次send生成ID会切断一个操作内部链；若复用页面ID又混淆多次独立动作。

## 2. 专业评估与准确性修正

采用局部不可变上下文足够，不需表列、后端参数或通用重试引擎。trace性质ID只用于关联；签名retry\_token保护业务基线，继续由原服务校验，不与T合并。本批只沿用现有人工重试行为，不讨论将T升级为幂等键。check读取当前DB目标及签名，不等于观察到调度器已应用成功；必须继续走apply和既有服务判断。服务端状态三条路由实际共用update\_status函数，不能按3个独立业务入口生成3个ID。

已读cron-status.js完整IIFE、dashboard cpRetire/cpReschedule闭包、task\_detail调用点、main.views三条状态路由与retire/reschedule、cron\_status\_apply保存/签名/核实分支及cron\_service相关实现。dashboard大文件插入点为block js顶层函数，状态模块send/reconcile为IIFE私有函数，不能把上下文置全局。现有后端事务/调度顺序策略不在本次改写范围。

依据[jQuery官方合同](https://api.jquery.com/jQuery.ajax/)使用每次请求局部headers和原data；不覆盖全局CSRF beforeSend。[reload合同](https://developer.mozilla.org/en-US/docs/Web/API/Location/reload)只重载当前URL；改用[replace合同](https://developer.mozilla.org/en-US/docs/Web/API/Location/replace)载入带诊断参数的原地址且不新增历史项。此处URL是发起动作时快照，延时处理不读取后来动作或全局ID。

## 3. 最小技术方案及接口清单

```
perform确认 → T → POST update_status → [失败仅显示人工按钮]
  人工retry → [有token:apply；无token:check→目标匹配才apply]，全部沿T
reconcile点击 → U → GET check → 目标匹配 → POST apply → 实际页面GET U
retire有效确认 → V → POST retire → 失败同弹窗人工修正/重提V → 成功页面GET V
reschedule确认 → W → POST reschedule → 成功页面GET W
独立新动作 → 新ID；确认取消 → 零HTTP；不会自动retry。
```

| 接口 | 新增/保留 |
| --- | --- |
| POST /update\_status | 仅新增X-Request-Id；保留id/status/csrf\_token及JSON/status。 |
| GET /cron\_status\_check | Header承接T；保留query id及result.target/retry\_token。 |
| POST /cron\_status\_apply | Header承接T；保留id/status/csrf\_token/retry\_token及JSON/status。 |
| POST /cron\_retire | Header T；保留业务body。有效Header激活已有form\_result\_url诊断URL分支，JSON结构不变；旧无Header客户端行为保留。 |
| POST /cron\_reschedule | Header T；保留id/csrf\_token及JSON/status。 |
| GET /、/cron\_list、/task\_detail | 既有保留\_cp\_trace载体带T，保留业务query与fragment；结果后清理诊断参数。 |

修改仅cron-status.js、dashboard.html和request-trace.js白名单（update\_status/check/apply/reschedule/task\_detail；retire和列表已登记）。数据库、模型、配置、依赖、服务端业务实现及日志格式不变。请求完成事件复用B1。B6其他按钮、B7执行上下文/外呼和B8部署不包含。

## 4. Before / After行为对照

无用户可见页面改动；原有按钮、菜单、确认对话框、必填提示、人工重试提示及目标状态展示不变。

| 场景 | BEFORE | AFTER |
| --- | --- | --- |
| 暂停/恢复 | 原确认→请求→提示→原页刷新。 | 同交互，确认后Header T；刷新GET沿T，筛选不丢。 |
| 核实/人工重试 | 无确认的明确核实按钮；check→apply条件分支；失败仅人工再点。 | 同控件、相同条件；整条链沿同一闭包T；新核实动作新U。 |
| 下线 | 必填原因弹窗，校验/失败留窗，成功提示/刷新。 | 原显示不变；有效确认后T，失败重提同T，取消重开新U。 |
| 重新调度 | 原确认/提示/按钮恢复/刷新。 | 同交互，POST和实际GET沿T。 |

## 5. 分批与验收

1. 写入本稿与双索引，冻结源指纹，运行只读preflight；先添加可复现Header/导航缺失的生产函数反例。
2. 状态模块新增私有action快照并显式传递send/retry/check；局部Ajax headers；成功结果GET快照。独立验证普通、reconcile、manual token/no-token、目标变化、4xx/5xx和并行。
3. 下线/重新调度逐发送者接入，验证取消/前端校验零HTTP、失败保持、旧闭包和结果原query；保留现有按钮防重与CSRF链。
4. memory-only真实工厂覆盖签名篡改、过期版本、授权/CSRF与DB结果；只替换调度应用/登记/移除边界，禁止启动调度器或触发外呼。
5. CUA真实角色登录、状态确认、核实→应用、下线/重新调度、实际GET/文件事件；自定义证据检查器正负校准含关闭目标检查的变异对照，无关异常须ERROR。截图识别编码后命名，正式文档引用前登记图片清单。
6. 专项与受影响回归、86路由、ruff/UI/文档门禁；产品改动后重启本地Web-only并POST登录、文档HTML/MD可达，保留服务；只写实跑范围，不借B5a历史全量冒称本批全量。

拟新增tests/js/test\_request\_trace\_status.cjs、tests/test\_request\_trace\_status.py及scripts/verify\_request\_id\_status\_browser.py。证据目录qa/evidence/request-id-b5b-2026-11-11；命令与结果实施后回写。

## 6. 风险与回退

主要风险是check/apply重生ID、人工按钮丢闭包、已有签名被诊断参数替换、延时刷新串ID或丢筛选；用真实函数和实际GET证据防护。无CSPRNG只降级诊断关联，业务继续；不自动重发。冻结URL意味着动作进行中若用户另外改筛选，成功将返回动作发起页，此边界在测试固定；无新增可见确认。回退仅撤三处前端接入，无数据回滚。

## 7. 实施、验收与复盘

**B5b功能已实施并验收。**三处产品文件接入动作Header、显式上下文与原页结果GET；服务端、数据模型及签名契约未改。B5a与B5b均已验收，B6～B8未实施。

### 7.1 命令、输出与验收层级

- `node tests/js/test_request_trace_status.cjs`：9组生产函数测试通过。实现前相同测试因缺Header失败（js-before.txt），实现后通过；其余公共、模态、资料与立即执行Node入口分别10/4/1/5组通过，数量不混计Python测试方法。
- `.venv-py311/bin/python -m unittest tests.test_request_trace_status -v`：5项通过，真实工厂/认证/CSRF/签名/业务服务和内存DB；仅调度应用/登记/移除为替身。覆盖签名篡改、主体/目标不符、版本过期、不变目标、scope和无权限零受保护副作用；详细factory-tests.txt。
- `.venv-py311/bin/python -m unittest tests.test_request_trace_status tests.test_cron_run_now tests.test_rbac_phase -q`：80项通过，见focused-tests.txt。旧静态发送形式断言替换为等价Ajax设置断言，同时保留body/可见性检查；未删除测试。
- `SKIP_INTEGRATION=1 .venv-py311/bin/python -m unittest discover -s tests -p 'test_*.py' -v`：1337项，1313通过、24跳过，522.196秒；完整full-suite.txt保留跳过名称/原因。跳过的实时HTTP不冒称通过；本批必需链路以独立真实浏览器服务验证。
- `.venv-py311/bin/python scripts/smoke_routes.py --check`：86/86路由无500。路由冒烟只证明此层渲染/响应边界，不替代操作成功与权限验证。
- 真实CUA浏览器：Operator恢复失败后手工重试→结果GET、核实check→apply→结果GET、普通暂停→结果GET、重新调度→列表GET；Scoped Admin下线→列表GET，共5条独立动作链、26条HTTP观察。取消计数0→0，空下线原因POST计数0→0；check/apply和retry原ID，5动作ID相互独立。每条结果页响应200、角色/main作用域匹配，id/筛选保持，响应Header与文件完成事件同T；下线目标DB=-1。
- `.venv-py311/bin/python scripts/verify_request_id_status_browser.py --output-dir doc/qa/evidence/request-id-b5b-2026-11-11/browser`：PASS；`.venv-py311/bin/python doc/qa/evidence/request-id-b5b-2026-11-11/verify_negative_controls.py`：正控PASS、9项精确原因负控拒绝；关闭Header检查的变异被检测，无关JSON解析错误判ERROR而非目标负控通过。

完整源指纹、层级/资源边界见本批run-summary.json、source-sha256.json及preflight/run-manifest.json。证据目录：`doc/qa/evidence/request-id-b5b-2026-11-11/`。preflight本身只读且不认证资源或测试PASS；内存资源由连接前守卫另行验证。网络错误、无token先check、目标变化、过期token前端分支及CSPRNG缺失由Node/工厂验证，未冒称均做浏览器故障注入。截图中的调度成功仅为已标记替身结果，真实JobStore/触发HTTP归其他批次，本批未重跑黄金路径或代理部署。

### 7.2 七项修复复盘

1. **Bug定位：**cron-status.js的send/reconcile/retry闭包及dashboard的cpRetire/cpReschedule未携动作Header，成功reload切断动作→结果GET。
2. **根因：**公共底座和部分表单已接入，但按钮模块仍沿旧局部transport；若按端点逐个生成会把同一条件分支拆开，若只加Header会遗漏不能附Header的页面GET。
3. **测试漏洞：**既有测试主要断言$.post字串、权限/业务body，未实际执行条件链、旧延时闭包或结果GET。单层工厂不能证明真实浏览器导航。
4. **修复：**私有action不可变快照，显式传入send/check/retry；局部Ajax Header；下线首次有效提交捕获ctx；成功replace带T原URL。保留业务签名和纯人工重试，不增加服务端生成点。
5. **防护测试：**新增9组生产JS、5项工厂、5条浏览器动作链及文件事件核对；检查器有9负控、关闭目标检查变异和无关异常校准；原静态测试继续保护旧业务参数/权限。
6. **同类排查：**确认列表和详情共享CpStatus，覆盖正常/明确核实/有token/无token人工延续；B5a立即执行Node回归通过。发现既有orphan行下线按钮仅以cron:write包围，Operator会看到按钮但POST仍被cron:retire拒绝（工厂403覆盖），无授权绕过。本批未改可见性策略；此遗留UI不一致需独立页面设计与角色验证，不能宣称所有按钮权限展示完全无缺陷。
7. **预防方案：**`tests/js/test_request_trace_status.cjs`直接运行生产IIFE与模板函数，锁定动作边界/延时旧闭包；`scripts/verify_request_id_status_browser.py`按实际caller分支强制结果GET与文件事件、DB状态匹配，不能只按端点数量认证。第三方运行上述Node、factory与负控命令可复验。

### 7.3 环境事故、恢复与独立复盘

首个socket启动在sandbox被拒，按流程升级后启动；随后磁盘写满导致夹具证据写失败和浏览器500，该轮为ERROR，不计成功。同次补丁写入曾将tests/test\_rbac\_phase.py截断；原因是空间耗尽叠加已有临时快照硬链接共享inode，原有功能测试不覆盖编辑器文件写入的完整性。已从与本批preflight SHA完全匹配的副本恢复原内容与共享快照，再以临时文件+原子替换仅改工作树断言，原始摘要一致，详disk-recovery.json；随后80项和最终1337项测试通过。该恢复未重置或覆盖其他未提交改动。故障轮未混入干净browser/证据。预防落地：preflight源码指纹用于恢复身份核对；新增收尾前置保护：后续批量更新前执行`.venv-py311/bin/python -c "import shutil; assert shutil.disk_usage('.').free >= 64*1024*1024"`，不足64MiB则在写入前拒绝；本批已实跑通过（free\_bytes=6087495680），恢复及最后文档更新采用同目录临时文件写完/fsync后原子替换。在交付前再次检查关键文件非空/语法、完整测试及git diff；余量恢复后才重建干净fixture。此措施落地于本节收尾流程，不能误称编辑工具本身已具备原子写保护。

### 7.4 本地交付与复验步骤

本地Web-only服务保留运行，登录入口`http://127.0.0.1:5001/rbac/login`；使用现有admin及conf.ini的login\_pwd，未重置任何已有凭据。已实际浏览器POST登录并看到admin任务中心；种子admin无写权限是既有策略，不用它证明状态/下线成功。自动HTTP自证与文档200见local-delivery.json，最终门禁见delivery-gates.json。后台命令曾退出后进程被环境回收，已以前台常驻会话恢复，不将短暂curl200当持久在线证据。

1. 打开本HTML或同名Markdown，预期200；本HTML已在浏览器实际打开。
2. 登录现有admin进入任务中心，预期主页正常；不要在开发库为演示触发任务变更。
3. 重现业务链用新空证据目录启动内存fixture：`.venv-py311/bin/python scripts/verify_request_id_status_browser.py --serve --port 51002 --output-dir /private/tmp/b5b-new-empty`；若51002仍由本批fixture占用，选择未占用本机端口，不停止不明进程。
4. Operator b3-operator（密码见隔离fixture设置）恢复任务→首次合成应用失败→手点重试，预期无自动重发、同T的POST/apply/GET；点击核实后check/apply/GET同新U。Scoped Admin b5b-admin可下线隔离任务，Viewer b3-viewer无写按钮；不能把这些合成账号用于开发或生产。
5. 运行本页证据验证器及精确负控，预期PASS；冻结browser/是本轮历史证据复验，不冒充再次驱动浏览器。

### 7.5 最终门禁与剩余边界

ruff、UI契约、颜色、文档完整性/链接/双格式、术语、pending-sync与diff通过；主计划/索引守卫22项通过。复盘完整性当前退出0、无警告；历史图片/复盘保全检查通过（32原件/32像素映射/53历史引用）。图片资产全仓门禁退出1，最终该次输出列26项，均位于并行test-governance-b3-2026-11-11的behavior-first和candidate-local目录；本批开始时image-gate-before.txt为PASS，后来外部新增PNG造成集合变化。本批4张截图按真实JPEG保留、另生成登记PNG衍生件，无本批图片错误；不迁移/删除他人证据，不宣称整仓所有门禁全绿。准确错误集合见delivery-gates.json，合入前须由对应图片产出范围完成归档并重跑。

本次只补诊断链路，不承诺由T防重。已读CpModal确认处理，仅调用页面onConfirm；下线弹窗原无跨请求忙锁，本批没有把Request ID当作幂等锁，也未引入自动重试。该既有交互风险与orphan权限展示应按各自设计治理，不能以本批追踪验收替代。

### 7.6 截图证据

![Operator：失败后只有人工重试入口；真实应用边界为替身，旧页面目标展示尚未刷新。](../assets/screenshots/364928dbc83c9cdba01883df50d453cadcf1e19cc11b892ff6e9bb5cf834d970.png)

Operator：失败后只有人工重试入口；真实应用边界为替身，旧页面目标展示尚未刷新。

![Scoped Admin：实际下线结果列表保留B5b筛选，目标任务显示已下线。](../assets/screenshots/0d647f7e5dc49e5c0557f7d5350cba107ee597259430bcfeb3e487232a92d965.png)

Scoped Admin：实际下线结果列表保留B5b筛选，目标任务显示已下线。

[Markdown版](request-id-b5b-status-actions-2026-11-11.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
