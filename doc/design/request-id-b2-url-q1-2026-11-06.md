# Request ID B2：URL、Q1与next评估及实施

> HTML 版：[request-id-b2-url-q1-2026-11-06.html](request-id-b2-url-q1-2026-11-06.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID B2：URL、Q1与next评估及实施

2026-11-06 · rev.1 · 用户本轮明确要求评估并实施已落库的B2方案；本稿在代码变更前固定细节，承接[实施计划B2](request-id-implementation-plan-2026-11-05.html)及[主协议§7.3](P0-A-lite-Request-ID协议设计-2026-10.html#url-contract)。本轮授权只限B2，无数据库迁移。当前批次状态统一见[计划§7](request-id-implementation-plan-2026-11-05.html#tracking)。

## 1. 评估结论、问题与根因

原B2分层合理：B1已能接收导航ID，必须先隔离业务参数，才能在B3以后安全接入浏览器；URL构造需要统一组件，但不需要增加表或第二套请求身份。准确性有四个必须澄清的边界。

1. **next确有缺陷：**三个认证装饰器直接拼接request.full\_path，目标多参数被拆到登录外层；失败/限流/待审核分支各自quote维护编码。需统一完整值编码，不能靠替换&字符串修补。
2. **多值保留有两层：**工具返回MultiDict并保留重复值及顺序；旧业务显式to\_dict仍沿用首值策略。本轮不借追踪改造改变分页/表单业务规则，不能虚称旧页面因此支持全部重复筛选值。
3. **解析不等于安全验证：**urllib解析器会容忍或移除部分歧义字符，必须先拒绝原始反斜线、控制字符/空白、协议相对和userinfo，再比对scheme、host与有效端口；不凭字符串前缀判断同源。已有safe\_next\_url未覆盖这些边界，需要本批定向加固。
4. **签名URL无法通用识别：**必须由明确调用者声明signed=True并原字节保留；禁止声称工具能自动认出所有签名。未知路由、资源及外部目标不附ID；回退原URL只表示未接入，不能计追踪成功。

依据：[Python 3.11 URL解析安全与编码文档](https://docs.python.org/3.11/library/urllib.parse.html#url-parsing-security)强调解析非验证、多值使用键值对；[OWASP重定向指南](https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html)要求验证目的地并保持访问控制。此处采用成熟标准库和现有Flask路由登记，不新增追踪平台、依赖或任意URL代理。

## 2. 技术方案与接口合同

| 拟新增/修改 | 入参、返回与必要性 | 安全/兼容要求 |
| --- | --- | --- |
| app/request\_tracking\_urls.py::business\_args()/business\_values() | 无入参；返回现有请求映射的MultiDict副本，仅移除顶层\_cp\_trace。values保留Werkzeug当前方法/args优先行为。 | 不改request.args/form/values；不触碰request\_id、next内部文本、CSRF、签名字段。旧调用方按原规则显式to\_dict。 |
| strip\_trace\_url(url) | 仅解码query键并删除顶层保留键；其他键值对和fragment保留，不重新编码业务值；没有保留键时原字节返回。 | 不递归解码业务next；不是安全验证器，不供任意签名URL重写。 |
| trace\_url(url, request\_id, \*, method='GET', signed=False) | 显式传同链UUID；采用现有B1格式并规范小写，不生成UUID。解析相对URL；验证同源后经现有url\_map确认业务端点及方法。 | 明确调用才执行；排除EXEMPT\_ENDPOINTS、未知路由、签名目标/外部/歧义URL；只替换顶层所有\_cp\_trace为一个。非法输入保留原URL并写不含URL的原因日志；此工具不是业务redirect授权器。 |
| app/rbac/safe\_redirect.py::login\_redirect\_url(next\_url, \*\*params) | 先安全验证本地返回目标，再移除顶层\_cp\_trace；使用urlencode将整个next作为一个参数值，业务提示参数分别编码。 | 不附新ID；三装饰器和登录pending/locked/failed分支使用；成功仍redirect安全目标，不启动B4认证链透传。 |
| safe\_next\_url | 保留接口/default；拒绝scheme/netloc、协议相对、反斜线、控制字符及解析异常；路径的单次解码用于歧义拒绝，不改返回字节。 | 正常本地相对地址继续可用；拒绝危险目标回默认，不扩大外部跳转策略，不替代登录后角色权限检查。 |

## 3. 全部直接变更入口与链路

| 接口/函数 | 修改位置/作用 | B2不激活的部分 |
| --- | --- | --- |
| GET /cron\_list、/job\_log\_list、/job\_log\_all\_list、/operation\_log\_list | 四个request.args.to\_dict入口改为business\_args().to\_dict，防止分页/筛选字典携带诊断参数。 | 不批量重写模板链接、不修复其他重复筛选语义。 |
| POST /cron\_add、/cron\_edit；兼容GET/POST /api/cron/add | 三个request.values.to\_dict入口改为business\_values().to\_dict，防止保留字段进入保存/签名映射。 | 业务模型、业务ID、CSRF/API scope与JSON信封均不变。 |
| require\_permission、require\_login、require\_user\_management\_actor | 未登录访问目标 → 302 /rbac/login?next=完整编码目标 → GET登录页 → POST登录 → 安全目标。 | 三个装饰器共享构造器；本轮不把T追加到登录与结果导航，不承诺认证链根一次。 |
| GET/POST /rbac/login | GET展示和POST成功使用清理后安全next；待审核/锁定/错误重新登录URL统一编码。 | 失败计数、审核语义、强制改密与补资料流程原样；业务表单与浏览器组件在B4。 |

无接口新增必填参数、无业务字段增删。新增工具为Python内部接口；HTTP仅next编码修正和\_cp\_trace保留键隔离。旧客户端不传ID仍兼容；签名HTTP出站及业务申请request\_id不变。无控件、布局、文案/模板变更，沿用父协议网络Before/After，非页面视觉变更。

## 4. 实施分批与源码依据

B2-a先写公共工具及纯函数/Flask上下文测试；B2-b接七个映射及三个装饰器/登录分支，内存库集成和路由回归；B2-c浏览器自动登录验证多参数返回目标、安全拒绝、原筛选及错误流程，保存截图与命令，复盘及双索引同步。已读request\_tracking.py、三个views、decorators.py、safe\_redirect.py、Werkzeug映射与URL工具文档；修改大文件前以AST记录函数行区间及SHA，证据before-structure.json；不在未知作用域插入。

## 5. 验收计划

```
.venv-py311/bin/python -m unittest tests.test_request_tracking_urls tests.test_request_tracking_urls_integration tests.test_safe_redirect tests.test_request_tracking tests.test_request_tracking_integration tests.test_request_tracking_final_response -v
.venv-py311/bin/python scripts/smoke_routes.py --check
.venv-py311/bin/ruff check app/
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
```

测试文件将在本批落库；上述为计划而非通过证据。重点：相同T幂等、多值/空值/fragment/嵌套next、默认端口/不同端口、协议相对/反斜线/控制字符/userinfo/异常端口、未知与资源路由、signed=True原字节、非法UUID不生成、原request映射不变及request\_id保留；真实三个装饰器next不拆，登录成功与pending/locked/failed各分支，权限403与CSRF拒绝不变。所有自动化DB必须内存，禁外网和scheduler启动；角色浏览器验收使用专用内存库、真实密码认证/CSRF/权限，不改开发用户；正式本地仅既有账号正常登录和只读业务页面。

## 6. 风险、取舍与回退

导航URL编码允许规范化，签名URL不允许，因此调用者须明确signed边界；同源以请求已建立的origin为准，不新增ProxyFix/信任任意代理Header。工具不改变Host信任部署策略。safe\_next拒绝歧义URL可能让旧恶意/畸形书签返回默认；正常业务参数保持。B2未接浏览器工具，不能宣称全链路完成。回退时公共工具与调用方一起撤销；next安全编码修复应单独保留，不与追踪开关混为一谈。无数据库回滚、不开始B3～B8。

## 7. 实施结果与复盘

B2已实施并完成本批验收，尚未commit；本批不启动B3～B8。以下是本轮实际执行结果。

### 7.1 修改与兼容边界

新增独立request\_tracking\_urls.py，不把URL职责塞进B1 WSGI生命周期；新增两个B2测试模块。七个整包映射在既有函数作用域替换为副本过滤，三个装饰器及登录成功/失败分支统一next构造。原有JSON信封、数据库、RBAC/scope/CSRF规则和业务request\_id均未改；无必填HTTP入参。next辅助增加clean\_next\_url，在安全验证后清理旧顶层导航载体，B2不将当前T追加到登录/结果页。登录前后T可能不同是本批尚未接B4的明确边界。

仅显式调用trace\_url才构造传输URL；需要声明signed=True，不能自动识别任意签名。未知、豁免、外部及危险目标保持原URL；DEBUG诊断事件request.navigation\_not\_attached仅写有限reason，无原URL/用户信息，日志异常使用已有有界兜底，不中断业务。移除工具只解码键，保持其他参数字节；追加工具对有效UTF-8键值规范编码，非法UTF-8不改写。业务过滤返回MultiDict副本，旧to\_dict首值规则保持，不能将其描述为全面修复旧重复筛选行为。

### 7.2 实际验收

- §5的六模块命令通过：64项测试，其中18项本批新增测试、11项既有safe\_redirect测试及35项B1协议/集成/最终响应测试。七个Q1入口（含兼容API的GET/POST）均运行到真实过滤函数，捕获副本与原始参数后在业务副作用之前停止；该测试证明接入和字段隔离，不冒充七个完整业务写事务验收。
- 路由冒烟86/86；Ruff app/及两个新测试通过；rbac/views路由完整性通过。测试后开发库18表保留，原B0归档17文件SHA保持；没有刷新旧冻结指纹掩盖预期漂移。
- 覆盖多值/空值、保留键重复/编码、fragment/嵌套next、字节保持、非法UTF-8、普通相对路径、同源scheme/host/有效端口、挂载前缀、方法/未知/资源路由、签名不改、非法UUID不生成和日志失败隔离。拒绝测试含原始三斜线、反斜线、控制字符和单次解码路径歧义。
- 真实factory登录成功、待审核、限流、密码错误、CSRF拒绝以及危险next均验证；三个真实认证装饰器不拆目标参数，尾部业务问号保持；Viewer反向403与响应ID保持。

[64项输出](../qa/evidence/request-id-b2-2026-11-06/unit-tests.txt) · [86路由输出](../qa/evidence/request-id-b2-2026-11-06/route-smoke.txt) · [修改前AST作用域及SHA](../qa/evidence/request-id-b2-2026-11-06/before-structure.json) · [代码SHA与交付汇总](../qa/evidence/request-id-b2-2026-11-06/delivery-summary.json)。

### 7.3 浏览器与本地复验

专用127.0.0.1:50993内存库通过真实Operator/Viewer密码登录，未mock认证/权限，禁止调度与外呼。Operator多参数目标`/cron_list?task_name=a%26b&page=2&tag=x&tag=&_cp_trace=T`先进入完整编码的next，登录后保留`task_name=a%26b&page=2&tag=x&tag=`；新建页200、用户管理403。Viewer列表查询200、写入口403。截图：[Operator返回](../assets/screenshots/82fe4a5c62843c52c169e6eda12494cf52917ab178ebc3f010c0a6388c6a2fd8.png)、[Operator允许](../assets/screenshots/6749de1dcbe1ca77d1e4056408f978b4d6f1dcff05db44e7ec1b2c2e3bde74dd.png)、[Operator拒绝](../assets/screenshots/7a4d7aa83135fef5e27247a833f6bbb707400dc161cf8c8cee021d0bbe843f91.png)、[Viewer允许](../assets/screenshots/101ac0444930ab67440aaedbeb6140fe26cf98b9f4638233c8c3177b1864280f.png)、[Viewer拒绝](../assets/screenshots/7a4d7aa83135fef5e27247a833f6bbb707400dc161cf8c8cee021d0bbe843f91.png)。临时服务已关闭；可用同目录serve\_browser\_fixture.py重建，测试密码仅供该内存环境，B2\_FIXTURE\_PASSWORD可覆盖。

正式本地Web-only服务已重启并常驻，调度器禁用；登录页GET 200，浏览器实际POST现有admin登录后到`/cron_list?task_name=b2-local-check&page=2`，[自证截图](../assets/screenshots/8fc399918d0cfac915dc21b66dcd6b334e24f9c3ed4c37312a502976db345a49.png)。本机daemon子进程未持续存活，改为前台常驻会话保持服务；未改启动脚本或用此结果声称生产部署已验收。

复验：打开`http://127.0.0.1:5001/rbac/login?next=%2Fcron_list%3Ftask_name%3Db2-local-check%26page%3D2`，用现有admin和conf.ini中的login\_pwd正常登录；预期进入任务中心，地址同时保留task\_name与page，搜索框显示b2-local-check。报告及同名Markdown无需登录即可读取。该步骤只验证B2返回目标完整性，不声称B4同链认证传播。

### 7.4 七项修复复盘

1. **Bug定位：**三个装饰器拼next导致参数拆分，rstrip('?')还会删除查询值的末尾问号；七个整包映射混入\_cp\_trace；safe\_next未拒绝解析前歧义。新用例暴露首版遗漏原始///前缀，已补拒绝。
2. **根因：**把完整URL当作已编码参数片段、以剥离字符代替识别空query；将诊断传输字段混用业务映射；将解析后的scheme/netloc检查当成完整安全验证，未考虑浏览器与解析器的归一化差异。
3. **测试漏洞：**原safe\_redirect只覆盖典型外部scheme/双斜线，未覆盖三斜线、编码路径/控制字符；认证返回测试未验证带重复键、空值、嵌套值与末尾问号的完整参数。
4. **修复：**先验证再用urlencode编码整个next；仅无query时选request.path；共享MultiDict副本过滤；验证原始URL后再检查路径/同源/路由，显式跳过签名；诊断失败有界隔离。
5. **防护测试：**tests/test\_request\_tracking\_urls.py固定URL安全和next因果反例；tests/test\_request\_tracking\_urls\_integration.py以实际路由覆盖七过滤入口、认证分支/CSRF/403，全部内存隔离；浏览器真实角色正反路径留证。
6. **同类排查：**审查三个decorator、登录六处next读取/构造和main/api全部to\_dict；七入口之外的定向字段读取不读取\_cp\_trace，无需机械替换。分页服务原语义保留；其他认证导航无完整next拼接者暂不启用传播；主协议重复的旧当前状态改指计划登记，保留并行P3修正文档。
7. **预防方案：**新增18项可重复运行的测试直达正式工具及实际调用点，命令见§5；特别固定三种装饰器、尾部问号、原始三斜线、日志故障、业务request\_id和映射不可变。新链路只允许显式调用统一工具，并在对应B3～B8用例证明signed边界及根生成次数，不能靠本批工具存在宣布全覆盖。

### 7.5 文档交付门禁

2026-11-06实际验证：428份HTML全部登记，3275条文档引用零断链；索引结构单测4项、pending\_sync、Ruff及git diff --check通过；HTML/Markdown同步通过。计划§8的文档防漂移检查及三种因果反例通过，保留并行rev.5/P3修正，当前计划为rev.6。HTML/Markdown本地访问及浏览器可见性另行在交付汇总登记。

[Markdown版](request-id-b2-url-q1-2026-11-06.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
