# Request ID B1 评估与实施详设

> HTML 版：[request-id-b1-implementation-2026-11-05.html](request-id-b1-implementation-2026-11-05.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID B1 评估与实施详设

2026-11-06 · rev.3 · 用户明确授权评估并实施 B1；仅承接主设计 rev.10 和实施计划 B1。

## 版本记录

rev.3：补充后续状态引用；本页实现/验收正文保留该轮历史记录，当前批次与复审关闭情况统一见[计划§7](request-id-implementation-plan-2026-11-05.html#tracking)，不以旧正文中的“仍开放”代替现行登记。

rev.2：F1/P1最终响应修复已完成；当前出口以[修复设计与验收](request-id-b1-final-response-fix-2026-11-06.html)及主设计rev.11为准。下文rev.1实现与30项验收保留原始历史，F2/F3及部署风险仍未处理。

rev.1：实施前固定接收、上下文、日志、缓存与 OpenAPI 边界；实施完成；2026-11-06 验收结果见 §8。

## 交付契约矩阵

| 对象/调用方 | 认证边界与唯一性 | 缺失/非法 | 响应/日志 | 验收/交付 |
| --- | --- | --- | --- | --- |
| 动态 HTTP；现有 Web/API 调用方 | 不改变认证；合法 X-Request-Id 或 \_cp\_trace 承接；入口缺失时 UUID4 | 生成新的片段根，不改变业务状态/JSON；不承诺自动贯通 | 同 ID 响应头及 request.completed；private,no-store | 隔离测试、真实登录及 Header/File 验证；本页 HTML/MD |
| 已匹配静态/文档/探针 endpoint | 沿用原认证 | 不生成 | 不新增 ID/缓存头/摘要；隔离外层上下文 | 资源与未匹配 404/405 对照 |

## 1. 问题与根因

B0 已验证旧 hook 接受任意字符串且没有恢复 token、响应关联及完成摘要。依赖调用方自行写日志无法稳定关联异常路径。原业务 JSON 格式、权限、CSRF 和业务 request\_id 字段均不是本批重构对象。

## 2. 专业评估与决策

1. 集中接收合理：避免每个 view 生成；但缺失 ID 只能得到片段根，B1 不能声称业务全链已贯通。
2. UUID4 无中心依赖，适合相关性标识；规范 36 字符、大小写归一、拒绝 nil 是本协议选择，不代表所有 UUID 标准只接受 v4。相关 ID 不构成认证或幂等承诺。
3. 安全枚举为 invalid\_multiple、invalid\_length、invalid\_format、invalid\_nil、invalid\_conflict，按此优先级判定；合法采用 reason=null；任一载体非法即新根，绝不透传原恶意文本。WSGI 已合并的重复 Header 可凭逗号发现；代理丢弃的重复项无法在应用恢复，部署验证留到 B8。
4. Flask g 属于 app context，嵌套请求可能共享；状态必须放 request.environ，绑定实际 request 对象，保存 ContextVar token 和 g 原值、反向恢复并保证 teardown 幂等。
5. 资源按匹配 endpoint 豁免。缺失静态文件若已匹配 static endpoint 则豁免；无匹配 endpoint 的 404/405 默认追踪。
6. 动态 no-store 可防止缓存响应复用旧 ID，存在缓存命中率成本；本批仅增加 private/no-store，保留更严格指令，不新增 Vary ID。
7. 摘要是头部完成时刻，不是流式响应完整传输耗时；仅承诺形成 Flask 响应时尝试一条 INFO，INFO 关闭和日志基础设施故障不能保证落盘。
8. 新增规范 request\_id、request\_id\_source、execution\_trace\_id；保留旧 trace\_id 等。execution\_trace\_id 的真实执行接入留 B7，本批不得通过猜测旧值伪造 E。
9. 日志格式/轮转失败必须与业务响应隔离；限频 stderr 输出固定诊断，不递归使用故障 logger。
10. OpenAPI 只补现有业务 operation 的可选 Header 与响应 Header，不添加 body 字段，不新增路由，不重写业务错误结构。

## 3. 具体方案与实现依据

新增 app/request\_tracking.py，注册最早的 before\_request、最后执行的 after\_request 和 teardown\_request。创建请求作用域时隔离 HTTP/执行/指标上下文；结束恢复进入前值，资源同样隔离。after\_request 在临时 HTTP 上下文写摘要，避免同步执行残留污染 HTTP 字段。app/logging\_config.py 扩展两个格式和安全文件 Handler；app/\_\_init\_\_.py 替换原 hook。

已读实际 API：本地 Flask app.py process\_response 逆注册顺序及 do\_teardown\_request；APIFlask app.py spec\_processor/\_get\_spec 使用 dict 事件处理器；现有 app/metrics.py 两个 ContextVar；app/crons.py 旧 trace 写入不在本批变更。没有 scheduler 或 DB API 行为假设。

## 4. 范围

只改公共接收、响应头、上下文、日志和 OpenAPI 元数据；无数据库调整、无页面可见改动。B2 URL/Q1、B3～B6 浏览器发送方、B7 调度与外部发送、B8 代理合作方均未实施。

## 5. 分批与回退

本 B1 内依次实施解析/作用域、工厂/日志/OpenAPI、隔离回归与本地证据。整体回退新增模块和两处接入，无数据库回滚。B0 历史源码指纹保持原样，B1 单独记录差异。

## 6. 验收

有效/缺失/非法/重复/双源；401/403/CSRF/422/404/405/500；嵌套、双 teardown、线程与 greenlet 复用；JSON/纯文本、INFO 关闭、formatter/handler 故障；原业务状态与 JSON 键不变；OpenAPI 既有 operation 数不变。实施完成在下节记录实际命令及结果。

## 7. 风险

不保证跨进程自动传播、客户端代理对重复 Header 的保真、日志磁盘可用性或完整分布式 trace；ID 不是密钥。避免将 ID 用作 Prometheus label。动态缓存成本已明确；流式响应尾部异常无法由头部摘要反映。

## 8. 验收记录与复盘

**以下为B1首次实施/验收的历史记录；后续F1/P1已修，其他复审事项仍开放；B2～B8未实施。**无数据库表/字段、业务 JSON、认证策略、前端发送方变更。数据模型零调整；接口 body/query 业务字段零调整，新增的仅为追踪传输和响应元数据。合法 T 不重新生成；缺失/非法为片段根，完整链路未验收。

### 8.1 实际变更与接口调整

app/request\_tracking.py 集中处理；app/\_\_init\_\_.py 替换旧 hook；app/logging\_config.py 增加规范关联字段、安全文件 handler 及纯文本空值“-”。现有全部动态路由共用响应 Header/cache 策略；资源按 endpoint 豁免。现有 OpenAPI 的 13 个 operation 保持，11 个业务 operation 增加可选 X-Request-Id 参数与各既有响应的 Header 说明。无需逐 view 改参数，无新增接口、数据表或 JSON 字段。请求 Header 可选的原因是兼容旧调用方；\_cp\_trace 是浏览器导航不能设置 Header 时的传输位置，B1 只接收，不启用浏览器发送。

### 8.2 实测记录

- `TEST_DATABASE_URL=sqlite:///:memory: CRONPILOT_SCHEDULER_ENABLED=false .venv-py311/bin/python -m unittest tests.test_request_tracking tests.test_request_tracking_integration tests.test_logging_format tests.test_import_smoke -q`：30 项通过。真实工厂用 Engine.connect 内存守卫，并禁止调度启动/HTTP 出站；401 配置明确 Token 验证，未修改开发模式原有策略；CSRF 用 Operator 验证，Viewer 拒绝先发生权限校验。
- `.venv-py311/bin/python doc/qa/evidence/request-id-b1-2026-11-05/probe_http_compatibility.py`：94 条 B0/B1 观察逐条对比通过；状态码、JSON 键/业务结果元数据、Location/JSON url、Vary、Content-Type 保持。仅计划中的 Header/缓存/OpenAPI 参数改变；不等同于所有响应字节完全相同。
- `TEST_DATABASE_URL=sqlite:///:memory: CRONPILOT_SCHEDULER_ENABLED=false .venv-py311/bin/python scripts/smoke_routes.py --check`：86/86 通过。
- `.venv-py311/bin/ruff check app/ tests/test_request_tracking.py tests/test_request_tracking_integration.py`：All checks passed。`sqlite3 datas/job_log.sqlite '.tables'`：原开发库 18 表仍在，测试未连接该库。
- 按规范 restart 后 GET /rbac/login=200；CUA 完成含原 CSRF 的真实 POST 登录，任务中心可见，截图 [local-login.png](../assets/screenshots/23e46bbf78c6175a09f9a99c5225cc0c729c74f0f348d014f2469880212f6900.png)。因旧进程停止受沙箱限制，已按批准重启；后台进程不持续后改用持久前台会话。当前 Web-only 服务保持运行，未启调度器。
- `.venv-py311/bin/python doc/qa/evidence/request-id-b1-2026-11-05/verify_local_http.py`：GET 登录200、含 CSRF 的 POST 登录302、任务中心200；200/404/422 响应与文件摘要相等，非法输入不落摘要，static/docs 无 ID；4 条目标摘要逐条验证。首次验收脚本漏提 CSRF，导致原业务拒绝；补齐表单令牌后通过，没有改变应用防护。

文档门禁：check\_doc\_completeness.py --check（422页登记通过）、check\_doc\_links.py --check（3223引用，0 broken）、html\_docs\_to\_markdown.py --check 均通过；tests.test\_check\_doc\_completeness 4项通过；check\_pending\_sync.sh 通过。check\_postmortem\_completeness.py --check 退出0，存在53项历史 Release Notes 引用警告；对照 HEAD 与当前均53项，本轮新增0，不将历史警告伪称为零。

证据：[隔离 HTTP](../qa/evidence/request-id-b1-2026-11-05/http-after-b1.json)、[本地 HTTP 与文件日志](../qa/evidence/request-id-b1-2026-11-05/local-http.json)、[B1 源码指纹](../qa/evidence/request-id-b1-2026-11-05/source-facts.json)。B0 快照不覆盖；其“源码不变”检查在 B1 有意变更后不再作为本批通过条件。

### 8.3 修复复盘（七项）

1. **Bug 定位：**原 app/\_\_init\_\_.py hook 接受任意 X-Request-Id 且仅 set 不 reset，缺少响应和错误路径统一关联。
2. **根因：**将关联值注入视为一次赋值，没有把 HTTP 生命周期、嵌套作用域及不可信输入纳入协议。自查还发现首版 B1 只校验 state owner、没有还原共享 environ 上的父状态；单纯恢复 ContextVar 不足以让外层 teardown 找回句柄，已补齐。
3. **测试漏洞：**原日志测试只验证字段和 timestamp，没有断言真实工厂、错误响应、上下文复用、重复载体和故障 handler。首轮嵌套测试使用不同 environ，不能覆盖同一字典复用，最终新增独立用例。
4. **修复：**统一解析/响应/完成摘要；保存 token 反向恢复；g 别名恢复；资源隔离；内部子请求复用同一 WSGI environ 时恢复父状态句柄；安全日志失败兜底。新增规范字段保留旧字段兼容。
5. **防护测试：**新增 tests/test\_request\_tracking.py 与 tests/test\_request\_tracking\_integration.py；覆盖阴性输入、嵌套/双 teardown/共享同一 environ、线程/greenlet、真实鉴权/CSRF、两种日志格式和磁盘/formatter 异常。
6. **同类排查：**核对所有现有 ContextVar 定义及 set 点；crons.py、single\_task、execution\_context\_executor 的执行边界没有被本批静默迁移，B7 保留明确验收责任；资源不继承外层执行字段。
7. **预防方案：**新增可被 unittest discover 自动执行的实际工厂内存守卫测试；未来删除全局接入、移到认证之后、擅改错误信封或把资源 prefix 当豁免均有对应断言。独立兼容脚本逐条对照冻结 B0，阻止通过重写旧基线掩盖回归；命令见 §8.2。

### 8.4 用户复验

地址 http://127.0.0.1:5001/rbac/login；使用现有 admin 及 conf.ini 的 login\_pwd，本批不改凭据。登录后访问任务中心，在 Network 查看响应 X-Request-Id 和 Cache-Control；也可执行上面的 verify\_local\_http.py，其输出应为 PASS local，落盘的 local-http.json 应具有相同 Header/日志 ID。文档地址为 http://127.0.0.1:5001/docs/design/request-id-b1-implementation-2026-11-05.html 及同名 .md。

## 参考依据

[RFC 9562](https://www.rfc-editor.org/rfc/rfc9562.html)；[Flask request context](https://flask.palletsprojects.com/en/stable/reqcontext/)（在线最新版仅作原则依据，实际调用按已读安装版本核实）；[实施计划](request-id-implementation-plan-2026-11-05.html)；[主设计 rev.10](P0-A-lite-Request-ID协议设计-2026-10.html)。

[Markdown 版](request-id-b1-implementation-2026-11-05.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
