# Request ID B4b 认证导航链实施设计

> HTML 版：[request-id-b4b-auth-chain-2026-11-09.html](request-id-b4b-auth-chain-2026-11-09.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID B4b 认证导航链实施设计

2026-11-10 · rev.3 · 本批已实施并验收；实际命令、证据与范围见§8。承接[B4a](request-id-b4a-form-rollout-2026-11-09.html)与[主计划§7](request-id-implementation-plan-2026-11-05.html#tracking)；本轮按已交付设计执行前置修复与认证推广；不扩展B5～B8、业务幂等或权限策略。

## 版本记录

rev.3（2026-11-10）：记录B4b-0修复、认证链实施、真实浏览器/文件日志、七项复盘及本地复验；保留B4a当时失败证据。文件名延续11月9日设计创建日期。

rev.2：实施前源码复核修正个人资料成功实际重载的假设；完成位用于login/profile两个明确结果GET。补充四项前置失败修复：缺上下文保留原业务结果、next解码断言、现行文档明确事件术语与冻结字段逐字节指纹限定处理。

rev.1：基于当前认证路由与模板逐项核实入口/承接责任，区分页面所属旧链与未来表单新链，给出分批实施与验收，不修改业务身份、幂等及自动重试。

## 交付契约矩阵

| 对象/传输 | 调用方/认证边界 | 唯一性与非法行为 | 响应/日志及验收 |
| --- | --- | --- | --- |
| 认证 GET/原生 POST/Ajax | 登录、注册为公开入口；个人资料、改密、补全沿原会话守卫；退出仍 POST+CSRF。 | 无有效载体时入口生成一次 T；显式承接时不得重生；沿用B1非法ID替换规则。 | 当前响应头和完成日志始终当前HTTP T；使用真实factory、无JS原生分支及角色浏览器验证。 |
| 同源 Location/JSON url/next | 只有明确结果/守卫调用点包装；next先做现有安全校验，不获得权限。 | 外层承接T；next整体编码、清除其旧顶层诊断值，再在真实导航时附当前T。 | 保持原状态码、errcode、业务参数与fragment；验证多参数、嵌套URL和恶意外跳。 |
| 完成结果页→未来新表单 | 退出/改密/注册成功到登录页；不依赖Session保存ID。 | 建议为登录/资料结果交接增加 \_cp\_form\_new=1；仅login/profile GET识别唯一且精确的1；其他值/重复不切换。 | 页面头/日志仍T，登录form action与种子为新U；失败回显保留U。不记录或传输密码、Token。 |
| 交付物 | HTML/自动生成Markdown、实际HTTP与脱敏日志、截图。 | 不改变B0～B4a历史证据，不以源码文件存在声称已验收。 | 本页实施结果另记文末；保留真实命令、实际结果和本地URL，登记主计划。 |

## 1. 问题、根因与专业判断

B1已能为单个HTTP采用/返回ID，B2提供安全URL工具，B3/B4a仅启用部分管理表单。认证页面仍未接入统一上下文，单靠HTTP中间件无法贯通浏览器的POST和跳转。直接把所有表单绑定当前页面T也不准确：普通失败登录页需要继续T，而退出/改密完成后的登录页虽是旧T的结果页，其登录表单已是未来新操作U。二者路由与载体相同，不能靠中文msg、用户名或是否登录猜测。

建议采用显式、局部、可测试的交接语义；无需操作表、数据库字段、全局Session当前ID或重放原POST。request\_id仍只是诊断关联标识，不参与认证、授权、CSRF、去重及重试控制。本批不讨论跨人工重试的业务操作身份。

## 1.1 行业依据与适用边界

[W3C Trace Context](https://www.w3.org/TR/trace-context/)将上下文传播与请求关联格式标准化；本方案借鉴传递已有上下文的原则，但X-Request-Id UUID协议不是traceparent/spans实现，不能声称符合完整分布式追踪标准。结果HTTP T与未来表单U分开，是本产品按动作范围定义的规则，不是W3C规定的浏览器协议。

[MDN原生submit说明](https://developer.mozilla.org/en-US/docs/Web/API/HTMLFormElement/submit)明确直接form.submit()不触发submit事件，因此只在全局提交监听中加Header会遗漏注册和动态退出；服务端action query与动态form显式绑定才覆盖实际调用。[OWASP重定向安全指南](https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html)要求对目的地验证，本批保留next安全校验先行，诊断附参不能成为授权依据。

合理性结论：复用既有中间件/URL工具、仅增加一个完成位及必要种子，复杂度与原生浏览器限制相称。准确性修正：资料页实际重载、原生提交绕过事件、独立退出不能继承当前编辑种子；不新增操作表、认证字段、自动重试或权限策略。安全上此标记和ID均可由客户端构造，只用于诊断，不能提供防重放或身份真实性。

## 2. 已核实的源码事实

- app/rbac/views.py：login(322–389)处理限流、注册状态与认证，成功后轮换CSRF，可能转强制改密；logout(394–398)清Session；register(403–437)成功转登录；forgot\_password(441–443)只有GET提示页。
- change\_password(449–475)成功清Session，Ajax与原生成功分别给url/Location；edit\_profile(481–539)成功Ajax的url为空，但公共common-redesign实际执行当前页重载，原生直接渲染form\_ok；complete\_profile(545–575)成功导航首页。enforce\_password\_reset(288–317)对失效会话、强制改密和补全给出不同JSON/Location结果。
- app/rbac/decorators.py的require\_login/require\_permission/require\_user\_management\_actor均有显式认证跳转；授权检查不移除。safe\_redirect.py已有clean\_next\_url/login\_redirect\_url，后者当前只编码、不启用传播。
- login/register/complete\_profile独立模板不继承\_base；register使用原生form.submit()；complete\_profile还有独立退出form；change\_password有动态创建退出form并form.submit()；\_topbar还有公共退出form。改密/个人资料使用公共Ajax。
- app/request\_tracking\_urls.py目前只保留\_cp\_trace一个诊断键；新增交接键必须同步定义、清理、Q1隔离与测试，不能仅模板拼字符串。已读取上述实现后制定方案；不提出未经核实的scheduler或ORM新调用。

## 3. 全部入口、上下游与归属

| 接口/发送者 | 入口还是承接 | 具体变更与链路 |
| --- | --- | --- |
| GET/POST /rbac/login | 直接打开为入口；被守卫或失败重定向为承接。 | GET T→form T→POST T→限流/认证失败Location T→GET T；成功Location next T→目标GET T。登录结果不重发被拦截的业务POST。目标业务页面如有新动作表单，按其所有者规则独立建种子，不把整个Session当一条链。 |
| POST /rbac/logout | 用户点击退出是一项独立操作U，不继承当前编辑T。 | 公共\_topbar、补全页退出form、改密页动态form分别独立种子U（动态退出点击时由浏览器CSPRNG生成；不可用时降级为无诊断载体，由新HTTP入口兜底）；POST U→登录结果GET U + \_cp\_form\_new=1→未来登录form V。CSRF照常校验；不把隐藏退出form与主form共享种子。 |
| GET/POST /rbac/register | 主动切换注册为新入口T。 | GET T→原生POST T；字段失败回显T；提交成功→登录结果GET T + 完成标记→登录form U。申请待审/拒绝的登录失败分支仍继续当前登录链，不凭reg\_username自行换种子。 |
| GET /rbac/forgot\_password | 用户主动打开为新入口；没有POST。 | 加载公共模块只为已明确的表单/链接提供能力；不虚构找回请求或自动重置，不因静态资源加载生成业务ID。 |
| GET/POST /rbac/password | 个人设置直接访问新入口；登录或守卫强制改密时承接当前T。 | GET/POST/失败回显同T；成功→登录结果GET T + 完成标记→新登录form U。退出按钮始终独立U。已发请求ctx快照不受退出form轮换影响。 |
| GET/POST /rbac/profile | 主动打开入口T；失败POST承接。 | Ajax成功保持原重载：显式返回profile结果URL（T与完成位），结果GET头/日志T、新form U；原生成功回显通过request内完成标志准备U，失败继续T。不全局把errcode=0当所有表单的结束条件。 |
| GET/POST /rbac/complete\_profile | 守卫跳转承接T，直接打开缺载体时入口T。 | 错误/修正POST同T；成功原JSONurl/Location与首页结果GET同T。无需补全的现有转首页分支保持原业务条件。主form与退出form独立。 |
| 既有认证守卫 | 被保护请求T→登录/改密/补全T。 | 三种装饰器、enforce\_password\_reset中失效/强制/补全分支显式包装现有Location或JSONurl。保留既有403/500/CSRF拒绝和授权路径，不全局改写redirect。 |

## 4. 具体技术与数据合同

### 4.1 ID产生位置与算法

根HTTP继续由B1使用UUIDv4生成T；已有合法Header或导航载体的下游不再生成。未来独立form用服务端UUIDv4（渲染请求内按form键缓存一次）或B3浏览器CSPRNG生成U，二者不覆盖当前g/HTTP日志T。同页主form采用其继续链种子，退出form独立缓存U；重复运行contextprocessor不增加额外种子。浏览器安全随机不可用时沿用B4a明确降级，不复用旧ID冒充新动作。

### 4.2 为什么建议增加一个导航位

`_cp_form_new=1`只表达“此登录结果页上的下一登录form须新建上下文”。它不是另一个ID，无数据库/Session落点，不用于身份判断。仅退出、改密、注册成功到登录页，以及资料成功重载的显式构造器写入；失败登录不写入；只在login/profile GET渲染时消费。没有它，跨302且无Session持久化时，结果GET无法从相同的路由/T分辨来源。用msg判定易受文案变更影响；用Session标记会串多个标签页；前端单独生成不覆盖禁用JS。一个局部导航位是此合同下的最小增量；本轮依用户实施要求落地，不扩展到其他导航。

登录form action只带新U，不复制完成标记；隐藏next只保留经验证的业务目的地。完成标记重复、非法值不执行切换，不影响登录能否成功。伪造合法标记最多产生一次诊断分片，不能获得任何权限。浏览器恢复仍由B3/B4a处理，刷新完成结果页可能获得新form U，不能声称U跨任意刷新稳定。

### 4.3 参数、接口和日志调整清单

| 对象 | 调整 | 必要性/边界 |
| --- | --- | --- |
| 现有POST body | username/password/next、csrf\_token、资料字段等全部保持；不新增必填request\_id。 | Header用于Ajax；原生POST由action query承接；form.submit()不依赖submit事件才可正确传输。 |
| Location与JSON url | 仅表中显式继续/结果分支带\_cp\_trace；完成结果login/profile URL另带唯一完成位。 | 返回JSON结构与状态码不改，值有诊断参数变化，发布记录标⚠️ API Breaking Change；旧客户端忽略参数照常使用。 |
| request\_tracking\_urls / safe\_redirect | 集中声明完成位；增加剥离两种顶层诊断键的窄工具；清理next中的旧诊断值。7处B2业务映射同步排除新键。 | 不扫描嵌套业务URL、不改变其内部同名参数；保留重复业务参数顺序与安全检查先行。 |
| request\_trace\_forms / request-trace.js | 登记本批表单与目标白名单，分别提供继续form与独立退出种子；独立认证模板显式加载模块；公共退出调用点绑定原生action。 | 禁止全局给所有链接/GET查询附T；不跨原点、不写Cookie或localStorage。 |
| 日志 | 沿用B1完成事件、Header与file log的request\_id；未来form U在其实际请求发生时才记为HTTP U，不伪造一次HTTP完成。 | 不新增认证日志表；既有登录失败/成功、退出与审计业务记录保持；禁止在证据或完成事件增加密码、Cookie、Token、完整表单/完整URL。 |
| 数据模型/配置/依赖 | 零新增表、列、配置、依赖；已有Session认证字段维持原样。 | 不存在字段删除/迁移或数据库后端差异；实现只操作诊断上下文及URL载体。 |

## 4.4 前置失败的精确修复与防护

- cron\_add成功路径只在存在HTTP上下文时包装结果URL；缺g.request\_id时仍返回原成功URL，绝不在事务已提交后因诊断缺失转业务失败。以原最小app真实创建和操作日志测试防护。
- test\_rbac\_phase的next断言改为解析query后的完整目标值，补多参数/fragment断言；不撤销B2整体编码，不测试URL字符串的偶然格式。
- 现行HTML中JS/WSGI语义明确写事件处理器或头部交接，并重新生成MD；测试函数命名用handoff，避免把业务触发模型误写为旧词。
- 仅三份B0/覆盖冻结文件允许预登记SHA256匹配后的精确历史字段/短语掩码：两个精确历史schema字段及一条关系短语（逐字内容与指纹以scripts/check\_terminology.py的冻结登记为准）。字节不同、路径不同不掩码；同一行其他文本仍检查。以路径/指纹/额外违规负例保护，不扩大全行TECHNICAL\_LINE豁免，不改历史证据。

## 5. 分批实施步骤

1. **B4b-0前置：**先独立闭环B4a交付记录中的4项整仓门禁失败：最小factory创建兼容、编码next断言与术语诊断准确性；保留原失败证据，不以豁免整段文本放宽门禁。完成后再运行认证推广，避免把旧失败混入新结果。
2. **B4b-1：**Review完成位及ID责任；固定认证分支基线/大文件AST作用域。先加工具及factory用例：login GET/POST错误/成功、完整next、公开入口及守卫承接。正式开启前不得仅接半条链声称完成。
3. **B4b-2：**接入独立login/register/complete\_profile与改密/个人资料模板，以及三个退出发送者。补齐无JS/form.submit、原成功重载、取消/恢复与多form并行。然后显式接全部认证守卫分支并核对未遗漏helper调用方。
4. **B4b-3：**运行隔离认证/CSRF/版本安全矩阵、真实角色与正式非TESTING补全门禁验证；保留实际状态码/Location/脱敏文件日志与截图。再重启Web-only本地服务、POST登录确认、文档/索引/版本说明同步。整批验收后才把主计划B4登记为完成。

## 6. 验收矩阵与停止条件

| 场景 | 必须证明 |
| --- | --- |
| 受保护GET→登录失败→修正→成功→完整next | 根仅一次T，下游零生成，业务参数/fragment完整；next拒绝外域、协议相对和控制字符等歧义路径；重复业务query值保留，重复诊断ID沿B1处理，POST不自动重放。 |
| 退出/改密/注册成功 | 当前结果GET头/日志T，未来form U≠T；下一POST U；普通失败页form仍T。完成位缺失/重复/非法、直接伪造均不改变认证结果或权限。 |
| 同页两form/旧事件处理器/缓存恢复 | 主form与退出ID独立；旧finish不污染新form；原生form.submit()及禁用JS的action query正确；CSPRNG不可用降级边界明确。 |
| 个人资料成功重载/原生成功与失败 | 成功重载的GET仍T，新form U；原生成功同理；错误继续T。不改变原刷新模式与提示。 |
| 安全与会话 | CSRF缺失/错误拒绝；旧Cookie版本键缺失、版本不符拒绝；一次bump幂等；强制改密与补全两优先级不变；TESTING之外真实补全门禁另验；受限角色正反路径与安全默认拒绝。 |
| 证据与回归 | 保留原B0～B4a；针对新设计建立正控与精确原因负控，86路由、Ajax门禁、ruff、文档门禁通过；每一项只标实际验证范围。 |

tests/test\_request\_trace\_auth.py与认证浏览器证据已落库，实际命令和结果见§8。现有安全回归入口为 `.venv-py311/bin/python -m unittest tests.test_user_reactivation.TestDisabledSessionRevocation tests.test_user_reactivation.TestAuthVersionOneTimeBump tests.test_safe_redirect tests.test_ajax_form_guard -v`；执行时另核实版本键缺失等设计分支被直接覆盖。新增诊断位若进入签名/业务过滤或扩大next授权则停止交付并修正。

## 7. 风险、回退与本页验证

最大风险是把认证结果完成当成失败重试、公共退出复用编辑种子、绕过原生submit与放宽next。逐调用点接入并保留旧业务守卫；回退撤本批表单/结果URL接入及完成位读取/写入，保留B1～B4a。不重置用户、密码或Session版本，不回滚业务数据。本设计不增加可见控件、文案或布局；Before：原表单字段与确认内容；After：相同字段与内容，变化仅为诊断action/头/URL与不可见种子。

本轮实施按用户明确要求推进，结果与未验证边界见下节。B4a当时的范围与实际命令见其§7；主计划§7维护当前状态，不改历史结果。

## 8. 实施结果、复盘与本地复验

**当前结论：**B4b-0原四项失败定向关闭，B4b认证链实现及专项/浏览器验证通过。最终全量运行1284项，1259通过、25跳过，零失败/错误；最终术语门禁13项另行复验通过（含全量执行期间补充的原字节CRLF防护）。B5～B8没有实施。

### 8.1 实际实现与接口差异

auth\_result\_url仅被明确认证跳转调用，login\_redirect\_url负责安全编码并承接当前HTTP T。request\_trace\_forms登记五种认证/自助主form：login/register/change\_password/edit\_profile/complete\_profile；forgot\_password只有GET提示页，无POST。独立模板显式加载request-trace；公共\_topbar与补全页退出form按键惰性缓存独立种子；改密页动态退出在创建原生form后显式bind再submit。重复contextprocessor不重复生成种子，主form与退出独立。

login/register/password/complete\_profile原状态码、认证、授权、CSRF、限流、审计与业务body保留。显式结果Location/JSON url增加\_cp\_trace，login/profile完成结果另带\_cp\_form\_new=1；资料Ajax的url由空值改为显式profile结果URL，以保持原有重载并使结果GET T与新form U可区分。原生资料成功响应仍T，request内完成标志准备U，不保存到Session。next及七处Q1映射剥离两种顶层诊断键，嵌套业务URL不递归修改。

兼容前置修复：cron\_add缺诊断上下文时仍返回原成功URL，避免事务已提交却误报失败；旧next测试改为解码后断言；现行说明用准确的事件/WSGI交接术语。三份冻结文件字节未改，门禁仅在原UTF-8 SHA匹配时掩去精确登记短语，保留CRLF原字节读取，路径/指纹不符和相邻其他违规仍拒绝。无表、列、依赖、配置、Session认证字段或权限变化。新增完成位为保留诊断键；若自定义调用方曾把该键当业务参数，须改名，标准业务字段未变。

### 8.2 可复现命令与实际输出

| 命令/范围 | 实际结果 | 证据 |
| --- | --- | --- |
| .venv-py311/bin/python -m unittest tests.test\_check\_terminology tests.test\_operation\_log tests.test\_rbac\_phase.TestR3Permissions -v | 32项通过，关闭原四项失败的三类根因；原失败输出保留在B4a。 | [前置回归](../qa/evidence/request-id-b4b-2026-11-09/prerequisite-tests.txt) |
| .venv-py311/bin/python -m unittest tests.test\_request\_trace\_auth tests.test\_request\_trace\_forms tests.test\_request\_trace\_b4a tests.test\_request\_tracking\_urls\_integration tests.test\_user\_reactivation.TestDisabledSessionRevocation tests.test\_user\_reactivation.TestAuthVersionOneTimeBump tests.test\_safe\_redirect tests.test\_ajax\_form\_guard -v | 47项通过，含9项新认证测试；真实内存服务覆盖注册待审、改密成功/错误、注销、资料成功重载、非TESTING补全及旧Cookie缺键/版本不符。 | [认证/兼容回归](../qa/evidence/request-id-b4b-2026-11-09/focused-tests.txt) |
| node tests/js/test\_request\_trace.cjs；node tests/js/test\_request\_trace\_modal.cjs；node tests/js/test\_request\_trace\_profile.cjs | 10＋4组生产JS逻辑通过；另有资料页生产脚本取消用例1组通过。完成位导航保留、结果清理、旧发送快照、无CSPRNG降级。 | [上下文测试](../qa/evidence/request-id-b4b-2026-11-09/js-trace.txt)；[模态测试](../qa/evidence/request-id-b4b-2026-11-09/js-modal.txt)；[资料取消](../qa/evidence/request-id-b4b-2026-11-09/js-profile.txt) |
| .venv-py311/bin/python scripts/verify\_request\_id\_auth\_browser.py --output-dir doc/qa/evidence/request-id-b4b-2026-11-09/browser | PASS：23条真实浏览器HTTP、8条上下文；响应、载体、实际结果GET、完成事件方法/端点/状态相符。 | [浏览器验收](../qa/evidence/request-id-b4b-2026-11-09/browser-verification.json) |
| .venv-py311/bin/python doc/qa/evidence/request-id-b4b-2026-11-09/verify\_negative\_controls.py | 5项精确原因负控PASS：响应、载体、文件事件、未来form、补全数据事实；不以任意异常算通过。 | [负控结果](../qa/evidence/request-id-b4b-2026-11-09/negative-controls.json) |
| .venv-py311/bin/python scripts/smoke\_routes.py --check；bash scripts/verify\_golden\_path.sh | 86/86路由与宿主隔离黄金路径PASS。 | [路由](../qa/evidence/request-id-b4b-2026-11-09/routes.txt)；[黄金路径](../qa/evidence/request-id-b4b-2026-11-09/golden-summary.txt) |
| bash scripts/cronpilot.sh test | 1284项，OK（skipped=25），无失败/错误；首轮新测试的两项错误假设已核实修正，原记录保留，不把首轮结果算通过。 | [最终全量输出摘要](../qa/evidence/request-id-b4b-2026-11-09/full-final-summary.txt)；完整原始输出保留于/private/tmp/cronpilot-b4b-full-final.log。 |
| .venv-py311/bin/python -m unittest tests.test\_check\_terminology -v；scripts/verify\_request\_id\_evidence.py | 冻结证据精确指纹、CRLF及相邻违规防护；B0归档正控和3种负控通过。仅证明归档守卫，不等于生产链验收。 | [术语门禁回归](../qa/evidence/request-id-b4b-2026-11-09/terminology-tests.txt)；[归档守卫18项](../qa/evidence/request-id-b4b-2026-11-09/evidence-guard-tests.txt) |

最终ruff、UI契约、颜色、路由装饰器、术语、文档完整性/链接/HTML↔Markdown/双索引/pending-sync及git diff --check结果见[交付门禁输出](../qa/evidence/request-id-b4b-2026-11-09/delivery-gates.json)。以上源代码/证据指纹记录于[本轮源指纹](../qa/evidence/request-id-b4b-2026-11-09/source-sha256.json)；未重写旧证据。

### 8.3 浏览器证据与边界

50998为独立内存数据库服务，TESTING=False，真实认证、CSRF、权限和资料补全门禁；调度与外呼均禁止，pool\_recycle=-1避免内存库超时丢表。已完成受保护profile GET→登录错误→修正→profile、资料保存原页重载、公共退出、下一登录、缺花名强制补全→保存→首页、强制改密页的动态退出，以及Viewer /cron\_add=403。资料字段实际写入，未改开发库样例或凭据。

浏览器没有执行改密成功或注册新密码：这两类写入由内存factory真实服务测试覆盖，不能宣称浏览器改密/注册提交完成；原生无JS载体由factory覆盖，真实原生form.submit由两个退出发送者和普通登录实际浏览器覆盖。BFCache仍属合成生命周期测试，不是全浏览器缓存兼容认证。

截图：[资料保存结果](../assets/screenshots/641540c9a48f51ce914ce16f81bae282f2684068d6596e6879391d04dcb7e669.png)、[正式补全门禁](../assets/screenshots/b724b3ea6d232dbd590b128083e8d693f25e5f2987e25a43a0ab2f4b94135420.png)、[补全后首页](../assets/screenshots/b89d6962a50365e2e8a8e2ec47aaa1b44915a3435ab896d38e19c1a9a98a909f.png)、[强制页退出后登录](../assets/screenshots/bd0fe7fc3539c726ee3054e79e7adc9ee9b8cb9b73e81a7c8fee05ccde5031eb.png)、[Viewer拒绝](../assets/screenshots/7a4d7aa83135fef5e27247a833f6bbb707400dc161cf8c8cee021d0bbe843f91.png)。HTTP观察与JSON文件日志不保存密码、CSRF、Cookie、表单全文或私人数据。

### 8.4 修复七项复盘

1. **定位：**创建任务事务成功后取不存在的诊断属性，响应变失败；next测试未适配整体编码；术语门禁误将冻结schema/通用异步事件记为业务模型；认证链上下文未贯通。
2. **根因：**将诊断视为应用工厂必有属性、用URL字符串格式代替目的地语义；既有试点验收未覆盖最小app与冻结元数据；设计未追踪资料Ajax到公共脚本的最终重载分支。
3. **测试漏洞：**已有factory总是注册追踪，遗漏缺上下文；新认证测试最初选取页面第一个form而误读退出form，并误以为原改密必然bump认证版本。源码核实后限定主form选择器，直接验证密码更新、Session清理和原认证策略；不为测试修改安全语义。
4. **修复：**缺诊断不影响已成功业务结果；next解码断言；现行术语修订与冻结指纹精准掩码；认证显式继续与完成位；主/退出独立种子；资料保持实际重载，取消编辑时结束其拥有的form上下文。密码成功当前仅清本会话并按原服务处理Token，未新增“撤销所有会话”的能力。
5. **防护测试：**新tests/test\_request\_trace\_auth.py直接验证真实认证分支、原生/Ajax、成功/失败、缺版本键和优先级；tests/test\_check\_terminology.py精确验证路径/原始UTF-8字节/相邻违规及CRLF；真实HTTP/文件事件与5项原因负控。
6. **同类排查：**读取login、注册、密码、资料、补全、三种认证装饰器、enforce\_password\_reset及三个退出发送者；核对七处Q1调用。保留原403、500、CSRF与scope；B5/B6业务按钮未借本批启用。
7. **预防方案：**新增scripts/verify\_request\_id\_auth\_browser.py逐链比对实际HTTP与文件事件，并以本批verify\_negative\_controls.py证明错误证据不能通过；主form测试必须按拥有者选择，禁止取页面首个form；冻结字段新登记必须同时通过字节/路径/相邻文本否定测试。落点与执行命令见本节表格，可由第三方复现。

### 8.5 本地交付与下一步

5001已Web-only restart，登录GET200，浏览器实际POST登录后任务中心正常。[本地HTTP自证](../qa/evidence/request-id-b4b-2026-11-09/local-delivery.json)为登录GET200→POST302→主页200，同一T且退出种子独立；本页HTML/Markdown均200。使用现有admin账号，密码取本机conf.ini的login\_pwd；未在开发库创建演示账号，服务保持运行。

1. 无需登录打开本页§8，检查最终验收结果与证据，不把旧失败摘要当当前结果。
2. 在5001登录页用已有账号登录；开发者工具应看到form action、POST和Location/结果响应头关联一致；不在开发库执行改密/注册验收样例。
3. 在仓库运行上表浏览器证据verify命令，应PASS；再运行负控应5项具体原因拒绝。
4. 用现有受限角色访问个人资料应正常，访问其无权限写任务入口应403。关键路径已在隔离浏览器执行并截图。

下一既定批次为B5a：dashboard与task\_detail立即执行的jQuery/原生XHR发送者，分别保持列表Toast与详情结果导航。须先核实实际调用及父设计链路、固定根生成/承接/结束规则，再按正式设计确认推进；本轮不实施B5。不增加自动重试或操作表。全量通过后补齐资料取消的一行诊断结束逻辑，追加运行生产模板JS、认证/Ajax门禁与86路由；浏览器在最后重启后验证编辑→取消返回查看模式（未修改或保存资料），见[取消自证](../qa/evidence/request-id-b4b-2026-11-09/profile-cancel-browser.json)和[收尾回归](../qa/evidence/request-id-b4b-2026-11-09/final-template-tests.txt)。该次浏览器未读取DOM的ID变化，ID轮换由生产模板脚本及CpTrace逻辑测试证明。23条隔离核心链证据产生在取消补充之前，其源指纹保留于[核心链源指纹](../qa/evidence/request-id-b4b-2026-11-09/browser-source-sha256.json)，最终源指纹另列；不冒称所有验证发生在同一源码时点。本轮无commit。

[Markdown版](request-id-b4b-auth-chain-2026-11-09.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
