# Request ID B5a 立即执行链评估与实施设计

> HTML 版：[request-id-b5a-run-now-2026-11-10.html](request-id-b5a-run-now-2026-11-10.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID B5a 立即执行链评估与实施设计

2026-11-11 · rev.2 · 用户本轮明确要求评估并实施既有[主计划](request-id-implementation-plan-2026-11-05.html)B5a。本稿在实现前固定专业判断与窄范围；当前结果见文末。

## 版本记录

rev.2（2026-11-11）：完成B5a两个发送者、内存factory与真实浏览器验收，补齐证据负控、复盘及B5b下一步；执行内部与出站仍未验收；门禁复验经过见§7.1。

rev.1：复核两个真实发送者、接口及cron\_do边界，保持列表Toast/详情实际导航；不新增后端JSON、接口参数、表列或业务重试身份。

## 交付契约矩阵

| 对象/调用方/传输 | 认证边界 | 唯一性、缺失/非法 | 响应日志/验收/交付 |
| --- | --- | --- | --- |
| dashboard cpRunNow：jQuery POST /cron\_run\_now，id仍body | 原cron:write＋scope＋CSRF；确认取消零HTTP。 | 确认接受后浏览器begin一次T，独立于页面GET；Header传T。无CSPRNG则原请求降级，由B1生成HTTP片段，不自动重发。 | B1响应Header/完成事件同T；提示后结束，不使用r.url、不制造结果GET。实际浏览器及生产脚本测试。 |
| task\_detail cpRunNow：原生XHR POST /cron\_run\_now?id=… | 原查询id、X-CSRFToken、按钮禁用不变。 | 确认后新T；open后/send前设置一次X-Request-Id。闭包ctx持有T，延时导航不能读取全局/页面种子。 | 成功且原r.url存在时CpTrace.url附T→实际日志详情GET T；错误/无URL不新增导航。 |
| 服务端POST /cron\_run\_now与GET /job\_log\_detail | 原权限/任务状态/URL/并发抑制/日志scope不变。 | 沿B1采用有效T；错误ID按B1替换。旧客户端仍可不传诊断Header。 | 接口JSON的errcode/errmsg/url及状态码完全保持；URL载体由详情发送者在真实导航时构造。无需服务端额外包装。 |
| 文档及证据 | 正式HTML/生成MD、双索引、隔离角色截图。 | 原B0～B4证据及独立B4审查保持。 | 本页§7实际命令、HTTP/文件事件、负控与本地URL；不能以模板字串或模拟执行宣称真实业务执行成功。 |

## 1. 问题、根因与评估

两个发送者目前均未携动作ID。页面GET已有ID不等于按钮操作应继承该ID：同页重复执行、不同任务和并行操作须各自拥有新上下文。以动作确认后的闭包传递T合理，较全局ajaxSetup生成器或Session当前ID更能隔离并发，不需新增操作表、持久化字段或重试协议。

**准确性修正：**列表只Toast，详情成功且r.url存在才延时导航；不能把两者写成同一条结果链。cron\_run\_now实际同步调用cron\_do并用返回日志ID决定接口成功；该日志可能记录触发失败，errcode=0不等于业务目标成功。B5a不改变原提示语/同步调用/失败语义，也不声称request\_id可以去重。原生XHR没有设置X-Requested-With，本批保留该差异。

已读取dashboard cpRunNow、task\_detail cpRunNow、main.views.cron\_run\_now/job\_log\_detail、crons.cron\_do的调用/上下文部分及single\_task。dashboard 486行，函数在block js顶层，其确认处理是局部闭包；作用域与源指纹在本批before-structure.json记录，不在其他监听器内插入函数。

## 2. 方案与行业依据

复用B3的begin/headers/url，不增加通用按钮框架。列表从$.post改为等价$.ajax POST，显式headers支持局部T，同时保留全局CSRF beforeSend及原body。[jQuery官方Ajax合同](https://api.jquery.com/jQuery.ajax/)支持该headers配置。详情在open之后、send之前设置Header，符合[原生XHR合同](https://developer.mozilla.org/en-US/docs/Web/API/XMLHttpRequest/setRequestHeader)；同一Header只设一次，避免值被追加而使B1判非法。每次确认后ctx为不可变快照，延时只捕获该ctx。

CpTrace白名单仅增加/cron\_run\_now与/job\_log\_detail；保留同源、控制字符、外部、签名等既有拒绝。页面导航的GET沿B1采用T；响应JSON url无需修改，因为只有声明的详情调用者实际导航时需要附参。列表继续忽略同一url。这比让所有服务端结果URL一并变更更小且足够。

## 3. 具体链路与接口/数据模型

```
页面GET [P：独立页面载入，不复用为按钮ID]
列表确认→begin T→POST /cron_run_now [Header T, body id+csrf_token]
  →原接口返回 [Header/完成事件 T, JSON url原值]→Toast，结束
详情确认→begin U→XHR POST /cron_run_now?id=… [Header U, 原CSRF]
  →原JSON成功且url存在→延时闭包构造url?…&_cp_trace=U
  →GET /job_log_detail [Header/完成事件 U]→结束
再次明确点击确认→新V，不复用T/U；取消不生成ID或发HTTP。
```

接口不新增入参，不变更JSON字段、值和状态码；数据库/模型/配置/依赖零变更。新增传输只有浏览器请求Header和详情实际GET的保留query。JobLog.trace\_id仍为原执行ID E，不改为T；cron\_do内部执行scope、定时根和外部传输归B7。B5a的真实证据范围是浏览器→Web endpoint→结果GET及文件HTTP日志，不覆盖实际触发HTTP。

## 4. Before / After 与范围

| 页面 | BEFORE | AFTER |
| --- | --- | --- |
| 列表 | 原确认正文/确认取消按钮；POST id在body；成功Toast，留在原页。 | 控件、布局、文案、Toast及URL完全相同；仅POST增加动作Header T；不会增加结果GET。 |
| 详情 | 原确认；原生XHR query id；成功有url才延时打开日志详情。 | 可见行为完全相同；Header T和该次实际结果GET带T；并行闭包不串ID。 |

无可见UI变化；网络对比内嵌，不另造Demo。B5b的状态核实、下线、重新调度、B6其他按钮、B7执行内部与B8部署不在本批。

## 5. 分批与验收

1. B5a-1固定本稿及源指纹；只扩两个URL白名单与两个发送者。
2. B5a-2执行真实模板函数的Node测试：取消、成功、失败/解析/网络错误、无结果URL、旧闭包/并行、CSPRNG降级；保留原按钮行为，不顺便修无URL时按钮锁定等原有策略。
3. B5a-3内存实际factory/角色/CSRF/scope/任务状态用例；真实浏览器执行两处确认与导航，再做文件日志/HTTP核对、精确原因负控、86路由、ruff/UI/文档门禁。
4. 重启5001 Web-only、实际POST登录与HTML/Markdown可达性后登记结果；不在开发库触发用户任务。

浏览器使用内存库及真实路由/auth/scope/CSRF，仅cron\_do边界替身生成带独立E的样例JobLog；严禁调度启动、触发外呼和开发库写样例。证据必须标明该执行替身，不能冒称实际执行、出站或B7验收。生产函数脚本测试验证真实发送设置而非匹配字串。

## 6. 风险与回退

最大风险为误继承页面ID、在每个send重生、XHR重复Header、列表误导航以及详情延时读取新ctx。无CSPRNG显式降级为B1新HTTP片段；不阻断业务、不自动重试、不伪称完整浏览器关联。回退撤两处发送者与白名单新增项，无DB回滚。保留原列表按钮恢复与详情成功无url时按钮维持禁用的行为；此处不扩大到按钮状态重构。

## 7. 实施、验收与复盘

**B5a已实施并验收，B5整体仍未完成。**两处发送者及公共URL白名单为本批应用代码范围；后端接口、JSON和数据库均未调整。验收于2026-11-11收尾，证据目录沿用开工日期2026-11-10。

### 7.1 实际验收

- `bash scripts/cronpilot.sh test`：1289项，1264通过、25跳过（486.592秒）。完整输出见本批证据full-suite.txt，不把跳过计作通过。
- `.venv-py311/bin/python -m unittest tests.test_request_trace_run_now -v`：5项通过；兼容模块cron\_run\_now/cron\_ops\_integration共18项，11通过、7项本地HTTP条件跳过。内存factory覆盖真实鉴权、scope、CSRF、任务状态与响应契约。
- 四个Node入口：request\_trace / modal / profile / run\_now分别10/4/1/5组通过；运行生产脚本及实际模板函数，覆盖原生XHR顺序、取消、异常、闭包与降级。
- `.venv-py311/bin/python scripts/smoke_routes.py --check`：86/86通过；`bash scripts/verify_golden_path.sh`：GOLDEN\_PATH: OK。
- CUA真实浏览器内存环境14条HTTP观察：列表取消POST计数0→0，连续两次确认各新ID且无结果GET；详情第三次独立ID经原生XHR进入实际日志详情GET，响应Header、导航及文件完成事件一致。Operator范围外详情403；Viewer列表无执行按钮。截图及原始JSONL见证据browser/与PNG。
- `.venv-py311/bin/python scripts/verify_request_id_run_now_browser.py --output-dir doc/qa/evidence/request-id-b5a-2026-11-10/browser`：PASS。`.venv-py311/bin/python doc/qa/evidence/request-id-b5a-2026-11-10/verify_negative_controls.py`：正控PASS，6个原因精确负控拒绝（取消发包、重复动作ID、Header缺失、结果GET缺失、完成事件缺失、JSON URL变化）。

整仓交付门禁：ruff、UI契约、颜色、文档完整性/链接/双格式、索引4项测试、pending-sync及diff检查通过；主计划更新后归档守卫18项通过。术语首次扫描曾命中另一审计产生的discovery.json第591/599行机器测试方法名；本报告原样转述这些标识也被扫描命中。现改为只引用来源路径/行号，原输出保留为initial-terminology.txt，不修改其他审计证据或扩大豁免；2026-11-11最终重新运行`scripts/check_terminology.py --check`退出0。此结果只认证当时工作树，未宣称本批修复其他审计。复盘完整性门禁退出0但有53项既有警告，未在本批扩大处理。预防新增：机器测试标识的原始输出保留在对应原始证据中，正式结论以路径/行号定位；每次补写验收报告后重跑术语及双格式门禁，避免报告自身复制被禁用字串。

**证据边界：**浏览器与factory在cron\_do调用边界写入明确标记的合成503日志，未执行任务或外呼；接口成功仅表示返回日志ID。执行ID E与请求ID T不同，不代表B7已完成。网络/解析错误及成功无URL分支由生产函数Node测试覆盖，不能冒称浏览器真实故障注入。原有成功无URL时按钮保持禁用的策略保留。开发SQLite测试后18表完整。

### 7.2 七项复盘

1. **Bug定位：**列表和详情立即执行未传动作Header，详情结果导航未衔接该动作。
2. **根因：**此前仅完成公共底座与表单接入，按钮发送者尚未逐点接入；仅以端点相同推断列表与详情导航会误判实际链路。
3. **测试漏洞：**原测试检查$.post字串和body参数，不能验证Header、独立动作及实际结果GET。
4. **修复：**确认后begin；列表使用局部Ajax headers，详情原生XHR设置Header并捕获导航快照；白名单只增加两个实际目标。
5. **防护测试：**新增5项factory、5组真实函数Node、真实浏览器HTTP/文件事件核对和6个精确原因负控。
6. **同类排查：**已区分列表Toast、详情导航及状态按钮check/apply等调用者；状态、下线、重新调度未混入本批，转B5b独立核实。
7. **预防方案：**新增`tests/js/test_request_trace_run_now.cjs`执行生产函数，防止仅靠字串自洽；新增`scripts/verify_request_id_run_now_browser.py`强制按发送者核对实际GET和文件事件。第三方可用上列Node与负控命令复验，负控不修改冻结原始证据。

### 7.3 本地复验与下一步

本地Web-only服务地址：`http://127.0.0.1:5001/rbac/login`。使用现有admin及conf.ini的login\_pwd登录；不在文档保存密码。先确认登录页200，POST登录后进入任务列表。Operator可在授权任务点击“立即执行”并取消，预期不发POST；要验证真正确认与结果链，请使用本批内存fixture，禁止为演示触发开发库任务。HTML/Markdown方案均须200。自证与门禁见本批local-delivery.json、delivery-gates.json。

**B5b下一步实施方案：**先逐一读取cron-status.js的update\_status、check→apply、业务token，以及dashboard下线/重新调度发送者；绘制入口→条件分支→实际刷新/导航链，明确每次用户动作产生一次T，内部check/apply只承接该T。保留已有业务token的并发/幂等语义，不把诊断T替代它；取消与新动作边界按实际交互定义。形成正式HTML设计（含7要素及Before/After网络与页面行为），完成Review后逐发送者实施；验收需覆盖check无变更、需apply、token过期、权限/CSRF失败、取消、新动作及实际结果载入。B5b当前未实施，不以本批三次动作证据外推其覆盖。

[Markdown版](request-id-b5a-run-now-2026-11-10.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
