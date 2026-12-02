# Request ID B1 最终响应 P1 修复设计与验收

> HTML 版：[request-id-b1-final-response-fix-2026-11-06.html](request-id-b1-final-response-fix-2026-11-06.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID B1 最终响应 P1 修复设计与验收

2026-11-06 · rev.2 · 用户已明确要求深入评估并实施此前复审 F1/P1 解决方案；本页在实现前落库，仅细化该授权方案。F2/F3、生产轮转风险及B2～B8不由本轮授权展开。

## 版本记录

rev.2：补充后续状态引用；本页实现/验收正文保留该轮历史记录，当前批次与复审关闭情况统一见[计划§7](request-id-implementation-plan-2026-11-05.html#tracking)，不以旧正文中的“仍开放”代替现行登记。

rev.1：按实际Flask/WSGI生命周期评估备选方案，锁定实现、验证与边界；已实施；实测结果和七项复盘见§8。

## 交付契约矩阵

| 对象/调用方 | 认证与唯一性责任 | 异常行为 | 响应/日志及验收 |
| --- | --- | --- | --- |
| 已有动态Web/API | 保留原Header/query解析及认证，入口T只生成/采用一次 | Session保存、after\_request或完成信号失败形成500时仍关联同T | 实际WSGI响应头同T；恰好一次摘要取最后接受的状态；内存工厂故障矩阵 |
| 资源/探针 | 仍按匹配endpoint豁免 | 不新增T、缓存指令或摘要 | 多值Header及静态响应回归 |
| 流式/WSGI边界 | 只观察当前Flask应用交付头部，不代替外层代理 | 未接受头部或未正常返回WSGI iterable时不伪造完成 | 原样返回iterable，不消费、不包装、不替换close/write；流式关闭与异常测试 |
| 交付 | 无表/字段、业务JSON、接口入参新增 | 修复前后证据分目录保留 | HTML/MD双索引、本地重启登录与Header/文件核对 |

## 1. 问题与根因

当前after\_request在Session保存及request\_finished之前把completed设为True并写摘要；Session失败形成新的500后，hook提前返回，导致响应无ID且摘要错误记录200。根因是把after\_request逆注册顺序等同于整个响应生命周期结束，没有追踪finalize\_request的异常重入。原测试500只在view抛出，未覆盖后置阶段。

## 2. 专业评估与备选方案

| 候选 | 评估 |
| --- | --- |
| 删completed，继续after\_request发摘要 | 不采纳：重入时产生200和500两条互相矛盾的完成事件，仍无法观察后置信号。 |
| 仅用request\_finished信号 | 不采纳：不能假设自己的订阅者永远最后执行；其他订阅者随后改状态/抛异常仍会失真。 |
| teardown记录截留的Response对象 | 不优先：teardown不直接接收最终响应，流式上下文可延迟到iterator关闭；还需额外区分哪些响应真正交付。 |
| 覆写APIFlask finalize\_request | 可行但侵入框架子类及工厂，普通Flask测试应用也需适配；比现有公共注册函数增加耦合。 |
| 轻量包装app.wsgi\_app | 采纳：WSGI是稳定边界；在start\_response中统一修改实际交付的头、观察被接受的状态；原WSGI应用正常返回后发一条摘要。无新依赖或框架子类，不触碰响应体。 |

## 3. 实现合同与API假设验证

已读本地Flask 2.3.3 app.py的process\_response、finalize\_request、wsgi\_app及Werkzeug Response.\_\_call\_\_：保存Session与完成信号先于Response调用start\_response，Flask最终返回原iterable并清理上下文。已读Werkzeug parse\_cache\_control\_header及ResponseCacheControl实现，确认可解析合并的Cache-Control字段并保留其他指令。

1. 保留before\_request和teardown的ID协议与token恢复；入口开始即记录单调时钟。将method/endpoint存入请求state，摘要不依赖已经退出的Flask request/g。
2. 移除after\_request中的Header/摘要及completed早退。register\_request\_tracking包装已有wsgi\_app；每次调用拥有独立的捕获变量，不用全局完成标记。
3. start\_response接收status、header列表、exc\_info；已追踪请求统一设置一个X-Request-Id，并合并所有Cache-Control再加private/no-store、移除public。保留重复Set-Cookie及其他Header，透传原exc\_info，原样返回下层write callable。
4. 只有下层start\_response正常接受后才记捕获结果；同次调用若按WSGI规则重试头部，后一次被接受结果覆盖前一次。原应用正常返回后只发一条摘要；计算耗时取最后一次头部被接受的时点，不等待消费响应体。
5. 此时HTTP上下文可能已恢复，发摘要时临时建立捕获T及空执行字段作用域，finally恢复进入前值；故障logger仍不得改变业务返回。
6. 原样返回原iterable，不遍历或包装，不改变流式块、close调用和资源释放。没有头部被接受、原应用直接抛出或返回后的body错误不伪造最终网络结果。

## 4. 范围与兼容性

只修改app/request\_tracking.py及必要测试，更新文档/Release Notes。响应Header/cache协议、JSON格式、权限和请求ID规则不变；修正摘要时点和http\_duration\_ms口径为“追踪入口至应用头部被下一WSGI层接受”。事件名保留request.completed，明确它不是正文发送成功事件。无前端可见改动，无Before/After页面要求。

## 5. 分批与回退

先建立故障回归并确认旧实现失败；再移动出口逻辑；最后运行原测试、实际工厂、94条元数据兼容及路由冒烟，重启本地Web-only服务并验证。若需回退只恢复本批源码和测试；原B1/复审证据保留，数据库无需回滚。

## 6. 验收

Session保存一次失败/持续失败、完成信号改状态/一次或持续抛异常、after\_request失败；均按实际状态同T且1条摘要。还覆盖HEAD/OPTIONS/204/304、重定向、多Set-Cookie、多Cache-Control、资源豁免、日志失败、无start\_response、事件处理器拒绝、exc\_info重试/write返回、流式不预消费与关闭、嵌套上下文、临时摘要上下文恢复。实际工厂保证内存数据库、禁调度及外呼，不把小Flask夹具代替真实工厂。

## 7. 风险与边界

包装只观察其内侧应用，不能保证外侧代理/WSGI中间件不改写响应；不是网络发送确认。流式正文出错不更改已接受头部摘要。同步日志仍有IO成本，生产多进程轮转风险仍未修复。若将来引入在iterator首次迭代才调用start\_response的自定义WSGI实现，须另行设计；本仓库Flask Response当前在返回iterable前调用。

## 8. 实施结果、验证与七项复盘

**F1/P1 已修复并通过验收，尚未 commit。**本轮只修该项；F2否定门禁、F3状态矩阵和生产轮转风险仍开放，不能据此宣布所有B1复审事项关闭。

### 8.1 实施结果

本批应用增量只有app/request\_tracking.py；新增tests/test\_request\_tracking\_final\_response.py，扩展现有真实工厂集成测试。移除after\_request出口和提前completed标记；before\_request增加受控method/endpoint快照，WSGI出口统一输出Header并观察最终接受状态，返回后临时重建日志上下文、发一条摘要、恢复外层上下文。未修改app/\_\_init\_\_.py、logging\_config.py、业务view、权限、DB或JSON协议。

| 修复前复审场景 | 修复后响应 | 响应ID | 摘要 |
| --- | --- | --- | --- |
| 普通 | 200 | 同T | 恰好1条，200 |
| Session保存首次失败 | 500 | 同T | 恰好1条，500 |
| 完成信号将状态改503 | 503 | 同T | 恰好1条，503 |

两类持续失败和实际APIFlask工厂也通过；工厂原有500响应为HTML错误页，测试断言保留“系统繁忙”且不泄露异常原文。没有为追踪修复改成新的JSON信封。

### 8.2 可重放验收

```
TEST_DATABASE_URL=sqlite:///:memory: CRONPILOT_SCHEDULER_ENABLED=false .venv-py311/bin/python -m unittest tests.test_request_tracking_final_response tests.test_request_tracking tests.test_request_tracking_integration tests.test_logging_format tests.test_import_smoke -q
.venv-py311/bin/python doc/qa/evidence/request-id-b1-p1-fix-2026-11-06/probe_lifecycle.py
.venv-py311/bin/python doc/qa/evidence/request-id-b1-p1-fix-2026-11-06/probe_http_compatibility.py
TEST_DATABASE_URL=sqlite:///:memory: CRONPILOT_SCHEDULER_ENABLED=false .venv-py311/bin/python scripts/smoke_routes.py --check
.venv-py311/bin/ruff check app/ tests/test_request_tracking_final_response.py tests/test_request_tracking_integration.py
.venv-py311/bin/python doc/qa/evidence/request-id-b1-p1-fix-2026-11-06/verify_local_http.py
```

- 先红后绿：旧实现运行新增15项，10项失败；修复后相关47项全部通过。源码和输出见[修复前](../qa/evidence/request-id-b1-p1-fix-2026-11-06/red-tests.txt)、[修复后](../qa/evidence/request-id-b1-p1-fix-2026-11-06/green-tests.txt)。
- 原3个生命周期复审场景均改为正确状态/同T/单摘要，见[结构化结果](../qa/evidence/request-id-b1-p1-fix-2026-11-06/lifecycle-after-p1.json)。另覆盖持续异常、WSGI拒绝、exc\_info替换、write/iterable原样、流式未预消费及close、正文后续失败、HTTP无正文状态、多Cookie/缓存指令和外层上下文恢复。
- 94条隔离HTTP元数据与B0比较通过；86/86路由冒烟通过；Ruff通过；开发库18表保留。内存工厂守卫禁止真实DB、调度启动和外部HTTP。
- 本地Web-only重启后登录GET200；含CSRF正常POST登录302、任务中心200。CUA真实浏览器登录通过，[截图](../assets/screenshots/ce72d798a710f5d427f410ac07c460df08f297fe55cc4e259049e519e53fa896.png)。200/404/422响应ID与4条对应文件摘要一致；static/docs无新增ID，非法原值未入摘要。[本地HTTP/文件结果](../qa/evidence/request-id-b1-p1-fix-2026-11-06/local-http-after-p1.json)。

本批证据与旧B0/B1/复审分目录保存；旧复审probe\_lifecycle.py断言的是故障存在，修复后不应继续作为成功门禁。使用本批同名脚本断言正确行为，不覆盖旧故障结果。[源码变化与验收汇总](../qa/evidence/request-id-b1-p1-fix-2026-11-06/after-source-and-results.json)。

### 8.3 七项复盘

1. **Bug定位：**原after\_request提前完成且用completed跳过错误重入，造成最终500无ID/摘要200。
2. **根因：**按hook注册顺序推断整个响应生命周期结束，没有沿finalize\_request异常重入检查Session/信号后置阶段；工程行为是以主路径API顺序替代失败路径验证。
3. **测试漏洞：**旧500只在view抛出，无法覆盖响应收尾；首版新增工厂夹具还误把全局500当JSON，经阅读app/main/errors.py纠正为HTML断言，没有改变业务实现来迎合测试。
4. **修复：**移至WSGI头部边界，Header与摘要去重分离；每次调用捕获最后接受状态，仅正常返回后发一次；快照日志字段，finally恢复上下文；保留原响应体与关闭语义。
5. **防护测试：**新tests/test\_request\_tracking\_final\_response.py及工厂2个新增故障测试；原实现15项10失败，现47项全绿，真实覆盖后置异常。
6. **同类排查：**核对当前唯一HTTP摘要生产点、其余after\_request/teardown/完成信号注册、APIFlask全局500、缓存及Cookie、同步/流式与嵌套上下文；无其他HTTP完成写点需迁移。F2/F3与多进程日志风险未混入本批修复。
7. **预防方案：**将后置Session/信号失败和WSGI协议透传测试加入可被unittest discover自动运行的测试文件，路径/命令见§8.2；保留红绿证据并新增真实工厂失败路径，今后仅“view异常变500”不能代表最终响应关联验收。测试明确区分头部摘要与正文/网络成功，防止重新扩大事件语义。

### 8.4 本地复验及限制

当前服务保持http://127.0.0.1:5001，调度器关闭。登录地址/rbac/login；现有admin及conf.ini的login\_pwd，不改凭据。正常登录后查看动态响应X-Request-Id和private,no-store；运行§8.2最后一条本地脚本，应输出PASS local并在本批JSON中看到响应与文件相同ID。故障500用内存测试验证，没有向现有开发业务任务注入故障，也没有新增调试路由。

文档门禁：check\_doc\_completeness.py --check通过（424 HTML全登记）；check\_doc\_links.py --check通过（3240引用，0 broken）；tests.test\_check\_doc\_completeness 4项通过；git diff --check通过。html\_docs\_to\_markdown.py --check及check\_pending\_sync.sh均通过；HTML和Markdown均HTTP 200，浏览器已打开确认修复评估、验收和复盘可见。

## 参考

[PEP 3333 start\_response](https://peps.python.org/pep-3333/#the-start-response-callable) · [Flask生命周期](https://flask.palletsprojects.com/en/stable/lifecycle/)（实际行为按已读安装版本核实） · [F1复审及修复前证据](../qa/request-id-b1-completed-work-review-2026-11-06.html#f1)

[Markdown 版](request-id-b1-final-response-fix-2026-11-06.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
