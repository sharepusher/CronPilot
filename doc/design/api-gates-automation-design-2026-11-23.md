# 接口文档与下线门禁自动化落地设计

> HTML 版：[api-gates-automation-design-2026-11-23.html](api-gates-automation-design-2026-11-23.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 接口文档与下线门禁自动化落地设计

rev.3 · 2026-11-30 · **rev.3及已确认依赖补充已实施；F1接线与3.11格、F2局部义务完成，四版本整体仍阻塞。**授权来自独立复评后的本轮“完成上述未完成工作”；原core阻塞及整体签收边界保持。第三、四批未启动。[本次方案与验收](#two-findings-minimal-repair) · [唯一执行状态](#two-findings-state)。

## 版本记录

**rev.3（2026-11-30）：**按[rev.2独立评审R1/R2及C1](../qa/api-gates-rev2-minimal-repair-independent-review-2026-11-30.html)明确3.8/3.9已知core阻塞、解耦M1/M2局部推进，保留四版本完整签收阻断；补两处依赖文件触发路径与反例；澄清A4为调用者异常后的退出恢复，不增加线程恢复通用框架。原设计交付时仅修订、未实施；随后本轮获确认的实现与补充见§六及10.10–10.14。

**rev.2（2026-11-30，历史）：**提出两项最小修复方案；四版本阶段前置与依赖触发接线的遗漏见独立评审。该版未获实施确认，前像与评审证据保留。

rev.1：首次明确脚本职责、可信证据、CI阻断、人工衔接、分批与验收。

## 交付契约矩阵

| 对象／调用方 | 认证与唯一性责任 | 非法／缺失行为及关联 | 验收与交付 |
| --- | --- | --- | --- |
| CLI JSON报告／开发者、PR CI | 无生产凭据；协调器生成run\_id，绑定base/head SHA、工作区指纹、规则版本 | 缺报告、空场景、未知状态拒绝；ID关联原始日志与规则 | 单测、进程级正负控；HTML/MD与CI artifact |
| 隔离HTTP契约／测试执行器 | 专用角色Token、内存资源；不导入manage，不连接开发资源 | 精确HTTP/业务码和副作用断言；记录脱敏请求及追踪标识 | 真实socket；文档渲染用浏览器，非HTTP代签 |
| 退役证据／发布与运维负责人 | 受信采集器或受保护人工审批；主体不可由PR文件自证 | 目标环境、版本、窗口、哈希不匹配拒绝；关联变更单 | 真实环境只读证据；人工停服、清理和关闭许可 |

## 一、问题与根因

源规范已定义DOC-01至DOC-06、RET-01至RET-07，但没有执行器和平台放行绑定。结构正确、语义正确、实际行为正确及批准有效是不同条件，单个lint不足以放行。

本轮读取依据：app/\_\_init\_\_.py 已声明 /api/openapi.json 与 /api/swagger；app/api/views.py 使用APIFlask注解及部分手工参数解析；app/api/doc\_catalog.py 另有面向权限的目录；app/api/schemas.py 为输入schema来源。现有 doc-completeness.yml 检查文档完整性；smoke-routes.yml 为路由冒烟；release-asset.yml 的 build-validate 负责资产验证。以上不能直接证明本规范已经实施。远端分支保护、审批人及监控系统未核实。

## 二、范围与数据约定

无产品前端可见变更。拟新增scripts/api\_gates/内部模块、下列CLI、tests/test\_api\_gates\_\*.py、tests/fixtures/api\_gates/、contracts/api/元数据及专用开发依赖文件；扩展现有CI与tests/README.md。业务字段、鉴权和数据库行为不得为通过门禁而修改。发现历史契约缺口先登记，修复另按设计确认。

沿用APIFlask生成的OpenAPI，不新建竞争性手写协议。第一批在隔离工厂中导出并记录实际OpenAPI版本；按该版本选择兼容校验依赖并锁定版本，禁止用通用JSON Schema校验器直接替代OpenAPI方言。补充信息采用 contracts/api/metadata.json，以method+path定位负责人、字段语义、示例场景和权限。生成契约与补充信息冲突必须失败，不以合并覆盖掩盖。

contracts/api/changes/<change-id>.json包含接口集合、分类、阶段、负责人、人工义务、证据引用；retirements/<change-id>.json包含资产ID、共享性、处置方式、窗口与阈值、回滚条件、保留理由。schema禁止未知字段，时间必须含时区。审批材料只是申请，approved:true不具备放行效力。

初始全量路由盘点包含未出现在OpenAPI中的接口及目录项；HEAD/OPTIONS自动方法单独注明。历史缺口按接口、规则ID和证据指纹列入有期限债务清单，经Reviewer批准；新增和受影响接口必须满足全部适用项。禁止静默全局白名单。无法判定影响范围时要求人工分类，不默认不适用。

## 三、脚本职责与规则映射

| 拟议脚本 | 输入与自动检查 | 输出／人工边界 |
| --- | --- | --- |
| export\_api\_contract.py | 隔离测试配置、目标源码；导出运行时路由与OpenAPI，核对目录覆盖、重复身份和引用（DOC-01） | contract.json、routes.json；安全权限的合理性人工确认。导出失败不可回退旧文件。 |
| check\_api\_documentation.py | contract+metadata；DOC-01/02/04：递归字段类型、required/null/default、释义占位词、命名、格式、约束、枚举说明、示例完整性及schema校验；引用仅限仓库内，阻断远程引用及路径穿越 | 字段JSON pointer定位；释义清晰、示例业务价值归DOC-03人工。请求字段snake\_case；HTTP header遵循其协议，旧字段豁免须精确登记。 |
| check\_api\_contract\_diff.py | 可信base与候选导出；DOC-05：删除路径/字段、类型、必填、枚举、约束、权限、默认值差异；分别判断请求收紧与响应变化，不凭兼容性猜测放行 | 差异列表及需审批项；API字段变更检查RELEASE\_NOTES标记⚠️ API Breaking Change；语义兼容性人工。 |
| verify\_api\_contract\_http.py | 隔离真实HTTP服务、场景清单；DOC-04/05、RET-05：正向/缺参/非法值/未认证/越权、旧路径约定响应、替代路径和持久化副作用 | 每场景预期/实际、完成集合；没有场景覆盖的操作失败。外部执行器替身边界明示，不声称真实调度或MySQL验收。 |
| check\_api\_retirement.py | 退役清单及base/head；RET-01/04/05/06/07：必要资产类别、未分类引用、共享资产拟删除、处置状态、残留配置/文档、备份恢复证据引用、遗留责任与期限 | 残留精确文件/行；历史引用需带理由的逐项批准。不能证明外部消费者不存在或授权删表。 |
| check\_api\_operational\_evidence.py | RET-02/03/04/06/07：校验可信证据的环境、部署SHA、窗口覆盖、采集健康、阈值、配置差异及恢复结果；DOC-06校验发布文档版本和URL报告 | 接收受信来源报告，不信任PR自填流量数字。初期采用运维签核的导出报告；采集平台未定，直连适配器不在首批实现。缺真实证据返回NOT\_RUN并阻断相应阶段。 |
| run\_api\_gates.py | 统一入口：--stage design/pr/release/close --base-ref --head-ref --change --output-dir；按阶段运行检查、聚合人工待办及证据 | 新/空目录；report.json及原始日志。退出0只表示当前阶段全部必需项完成；1不满足，2工具/配置错误。FAIL/NOT\_RUN/ERROR均阻断；N/A须可信批准。 |

每个报告含schema\_version、run\_id、stage、source/base/规则指纹、命令、工具版本、开始结束时间、规则ID、适用原因、预期/实际场景集合、状态、证据哈希。输出先写临时文件再完成标记；进程被杀、超时、缺完成标记均不可通过。秘密值不入报告；敏感扫描只作辅助。

## 四、CI接入与可信边界

1. 新增 .github/workflows/api-gates.yml：pull\_request及主分支push触发，不以paths跳过整个必需检查；准备任务判定变更范围，固定最终检查名“API gates / required”。无法读base或范围未知则失败。改app、datas、配置、依赖、契约、门禁代码均触发影响分析；无关文档可输出有依据的不适用。
2. 静态、HTTP、检查器校准分作业；最终聚合作业无论上游成功/失败/取消均核对结果，上游skip不能默认成功。采用只读令牌，fork无秘密；禁止pull\_request\_target执行候选代码。报告始终归档，路径/文件大小限制防止任意读取。
3. 现有doc-completeness与docs-sync继续负责双格式与索引；不重复启动全套业务冒烟。需要复用smoke-routes结果时核对同SHA、配置、依赖与必需场景，冒烟不能替代契约断言。
4. release-asset.yml：在build-validate生成资产前增加同一tag源码的release阶段检查；发布任务必须依赖其成功。修补已发布资产分支同样受检，不能通过repair\_published绕过。候选文档在隔离预览验证后放行资产；真实部署URL在部署后/关闭前验证，资产发布不等于生产部署完成。
5. 新增 api-retirement-readiness.yml，workflow\_dispatch仅从受保护默认分支启动，参数为不可变目标SHA、变更单和阶段。下载证据只允许配置的受信来源；运行前后核对哈希。该工作流给出停服/清理/关闭许可结果，不执行删表、停服或监控删除。
6. 仓库管理员单独配置必需状态检查、CODEOWNERS和陈旧批准失效；规则/检查器本身变更须指定维护者审查。发布/退役采用受保护environment要求非提交者审批。若平台套餐不支持，则采用受保护签核记录与发布负责人手工阻断，并明确不能宣称平台强制门禁已完成。

## 五、人工审批衔接

D0/R0：设计和影响清单经接口负责人确认后才实施。D1：机器报告附待审清单，Reviewer逐项确认DOC-03、权限、兼容性、例外和共享资源；PR原生批准绑定当前head，作者不能自批。D2/R1/R2：调用方、运维、数据负责人按适用项签核，发布负责人在受保护节点核对全部完成。R3：观察结束后再次签核；方案批准不能复用为关闭批准。

自动报告完成不等于人工批准。受信审批收集器仅在默认分支工作流运行，读取平台身份、PR review或受保护审批记录，校验审查人角色、时间、目标SHA、未撤回和未过期；不得执行候选代码。涉及多角色时逐角色完整，单一environment批准不足以代表所有领域。新提交、阈值/窗口/规则变化使相关批准失效。审批收集器的具体平台接口在实施批次先验证再编码；平台取证不可用时必须人工阻断，不伪造PASS。

## 六、分批与唯一执行状态

**当前两项修复状态：**rev.3获独立复评后用户“完成上述未完成工作”授权；10.10指标、10.11运行依赖及10.14标记解析补充均获2026-11-30用户“确认补充，继续完成”明确确认，按P05“本轮已确认”实施。F1安装/两事件接线及本地3.11格完成：仅core＋API两文件拥有环境安装/pip check成功，原8模块及API六模块144项PASS、无skip；最终完整unit发现/运行1625项、0失败/错误、48项原条件skip单列，恢复原完整方法集合，新增必需用例无skip。F2独立3.11局部义务完成，旧24skip的合格环境完整unit及真实日志正负控保持；最终API HTTP81场景PASS，同源JS6组/HTTP11场景/browser14场景按T04核对后复用。最终结果及七要素归10.15，前轮FAIL全部保留，不由富依赖或缩集合代签。3.8/3.9既有core确定阻塞，安装/unit NOT\_RUN；3.10缺解释器NOT\_RUN；远端Actions/GitHub NOT\_RUN，四版本整体仍未签收。当前已授权可执行工作完成；下一步须另行明确core兼容性方案/授权或真实解释器前置改变，再重开失效格，不自动推进其它路线。仅批准实现/README、原设计/MD/双索引和本批证据改变，其它差量保留；2026-12-01用户明确要求“将本次F1/F2修复及相关设计、独立评审、验收文档和证据一并提交”，并指定保留四版本未签收边界、先不要推送；本轮已获本批本地提交授权，提交结果以包含本页的Git记录为准，不推送、不发布、不连接GitHub。

原rev.1阶段状态记录（不作为本次授权）：用户确认后仅实施第一批；第一批验收完成（61项测试通过），记录见下，第二批工具已实现但整体未签收；第三、四批未启动。首批启用范围为全部接口盘点及严格新变更检查，历史债务需具名批准，不授权批量改产品接口。

1. 批次1：导出、清单schema、文档lint、差异、报告协议与校准；验收正负样本和隔离导出。
2. 批次2：逐接口场景和真实HTTP、退役静态扫描；验收权限正反、旧路径副作用、全路由覆盖及债务清单。
3. 批次3：PR聚合、可信人工审批与release接入；沙盒仓库实跑阻断与批准失效，平台配置证据齐全才启用必需检查。
4. 批次4：真实退役证据与关闭流程；先验证受保护人工导出链，再按另行确认的平台适配设计接入监控API。无真实退役时用演练证明执行器，明确不声称真实接口已下线。

## 七、验收用例与命令契约

以下均为实施后的拟议命令，本轮不运行不存在的脚本。校准测试使用临时目录和内存数据库，CI沙盒使用专用仓库，不接触开发/生产测试资源。

```
python -m unittest tests.test_api_gates_documentation tests.test_api_gates_diff tests.test_api_gates_retirement tests.test_api_gates_evidence tests.test_api_gates_runner -v
python scripts/run_api_gates.py --stage pr --base-ref BASE_SHA --head-ref HEAD_SHA --change CHANGE_JSON --output-dir NEW_EMPTY_DIR
```

| 用例 | 预期及证据 |
| --- | --- |
| A01 合规schema/字段/示例 | PASS；完整场景集合和日志，证明检查器能放行。 |
| A02 缺释义、占位词、错类型、缺条件必填、缺错误示例分别注入 | DOC-02/04失败，精确字段定位；非空但歧义的释义转人工待审。 |
| A03 删除字段、收紧请求、响应枚举变化、默认值变化 | DOC-05报告差异；缺发布标记或批准阻断。兼容新增字段作为正控。 |
| A04 未认证/越权/旧路径仍写数据 | 精确原因与无副作用不符即失败；不能接受任意403或404。 |
| A05 新路由未入契约、删除声明以逃避检查 | 运行时/基准清单差异检测并拒绝；扫描未知表达式转人工阻断。 |
| A06 共享告警整体删除、缺库表语义、缺恢复证明 | RET-04/06失败；明确保留及有效批准作为正控。 |
| A07 零流量但采集缺口、窗口不足、错误环境、伪造导出 | RET-03不通过；完整可信窗口数据且已批准才PASS。 |
| A08 报告缺失/旧SHA/空集合/中断/过期/未批准N/A | 聚合非零退出，原始原因保留；工具故障与业务失败区分。 |
| A09 自批、撤回批准、批准后新提交、缺运维或数据签字 | 人工门禁保持阻断；有效独立审批仅放行绑定阶段。 |
| A10 无关改动、fork、检查器自身修改、上游取消、tag资产修补 | 沙盒CI实跑固定状态；无关改动有依据放行，fork无秘密，取消失败，修补不绕过release检查。 |
| A11 关闭前仍有未处置资产，文档跳登录/错版本/泄露内部内容 | RET-07/DOC-06失败；浏览器角色正反与正文标记核验。 |
| A12 禁用关键检查分支 | 对应负控必须转为未检出并使校准测试失败；证明测试能识别守卫失效。 |

## 八、风险与回退

契约缺口可能阻断历史变更：先盘点并建立有期限精确债务。审批与源码互相循环：批准存于平台，文件仅记录申请。监控导出可能伪造：受保护采集和独立批准，不将上传JSON视为可信。脚本变更可削弱规则：维护者强制评审和负控校准。回退工具版本须保留失败证据及人工门禁，不关闭全部保护。生产数据删除始终需要独立授权。

## 第一批实现与验收记录（2026-11-23）

本批交付四个CLI：scripts/export\_api\_contract.py、check\_api\_manifest.py、check\_api\_documentation.py、check\_api\_contract\_diff.py；内部模块scripts/api\_gates/；contracts/api/schemas/下metadata、change、retirement、report四类严格schema；开发依赖requirements-api-gates.txt；三组tests/test\_api\_gates\_\*.py和独立正控fixture。实际命令见tests/README.md“接口门禁第一批”。此前全文中的统一阶段入口、HTTP、退役扫描及CI仍属后续计划，不能当作已实现命令执行。

实现边界：OpenAPI 3.0方言专用validator；拒绝远程、文件和递归引用，不自动联网；工厂使用临时CI配置及内存资源，禁止调度器与外发。仅校验自动可观察结构，释义合理性、条件表达式真实性及审批继续待人工。差异保守阻断新增和变化；纯释义变化不要求Breaking Change标记，但仍列人工义务。未批准历史债务，不自动建立产品豁免。报告绑定当前工作区源码及输入哈希；base/head以输入契约文件哈希区分，受信Git基准选择留第三批，不声称已有可信基准审批。

验收命令：`.venv-py311/bin/python -m unittest tests.test_api_gates_documentation tests.test_api_gates_diff tests.test_api_gates_runner tests.test_smoke_resource_isolation -v`；最终结果61项通过、0跳过（api-gates-b1-final-r6.log）；Ruff对app/与新增工具/测试均0违规。CLI四入口进程级复验：合规文档／不变契约／change清单退出0；真实工厂导出退出1，唯一覆盖缺口为GET /api/tags/suggest未在OpenAPI声明；导出文件本身OpenAPI结构校验0项错误。该FAIL证明检查器拦截真实缺口，不表示产品接口文档通过。本批未改app或开发配置，也未关闭缺口。开发库表清单前后相同。文档完整性、链接与4项索引回归通过；全仓HTML/MD检查发现非本轮文件agent-rule-five-findings-repair-design-2026-11-20.md不同步，未修改他人差量。本设计自身生成内容一致。第一批当时未启动文档HTTP预览，已核对HTML/MD本地文件存在。

义务矩阵：本轮为测试工具变更，执行组件正反与进程退出码、真实工厂隔离及共享隔离回归、Ruff app/和新增文件、HTML/MD同步与索引链接门禁。按project P18保留用户服务，无产品变更不重启。未执行真实HTTP、浏览器、MySQL、远端CI及发布；不以本批PASS代签。证据目录：[本批证据摘要](../qa/evidence/api-gates-b1-2026-11-23/summary.json)。

### 复盘：第一批检查器校准暴露的差异与边界误判

1. 定位：scripts/api\_gates/diff.py列表遍历与字段变更标记；exporter.py路由盘点；common.py初始仓库根拼接；测试临时路径含macOS符号链接。原始失败日志同批保留。
2. 根因：初始差异遍历将参数数组整体比较，丢失嵌套类型语义；祖先properties变化直接触发字段变更，未判断是否仅释义；路由过滤只考虑/api，忽略OpenAPI覆盖的metrics；根路径混用ROOT与ROOT.parent。临时目录未规范化触发既有安全拒绝。
3. 测试漏洞：首轮只有类型变化的差异结果，没有验证Breaking Change标记及纯释义反例；盘点缺少非/api文档路由正控；路径边界缺进程级正控。
4. 修复：递归遍历列表，仅在子层产生协议差异后标记字段变化；将契约中的非/api路由纳入盘点；统一ROOT；仅规范化本次创建的临时测试目录，保留产品输出路径的符号链接拒绝。
5. 防护验证：test\_type\_change\_marker、test\_field\_description\_only、test\_real\_factory\_and\_isolation、test\_export\_root\_is\_repository、test\_cli\_positive\_negative\_and\_error和test\_symlink\_output\_rejected；同时保留缺COMPLETE、篡改、源码变化、异常脱敏与关闭示例检查的变异校准。
6. 同类排查：已查全部内部模块ROOT拼接；差异同时覆盖继承参数、全局security及引用schema；响应enum、字段删除、默认值和约束均有用例；全部CLI经独立进程验证。产品缺文档接口仅记录不修改。
7. 预防方案：将上述正控与负控固定于tests/test\_api\_gates\_diff.py和tests/test\_api\_gates\_runner.py；按本节unittest命令可重现，避免只验证“有差异”而漏掉原因与放行边界。自动报告强制stage\_authorized=false并有schema否定用例。

## 第二批实现与验收（2026-11-24，整体未签收）

用户已授权第二批。实际实现：contracts/api/http-scenarios.json固定79个场景；schemas/http-scenarios.schema.json严格输入；scripts/verify\_api\_contract\_http.py及api\_gates/http\_contract.py、http\_resources.py提供真实socket执行；scripts/check\_api\_retirement.py及api\_gates/retirement.py执行静态下线检查。report协议增加batch2-component，始终stage\_authorized=false。现行操作入口为tests/README.md“接口门禁第二批”。不涉及产品Python/模板或CI改变。

唯一义务矩阵：HTTP-1=真实工厂及全部44个API/框架方法与路径（含HEAD/OPTIONS）；HTTP-2=Token认证正反、Viewer写权限拒绝、跨组防枚举与查询范围；HTTP-3=写操作预期持久化和拒绝路径零业务副作用；HTTP-4=Web Session接口及已移除入口GET/POST精确410；STATIC-1=全扫描文件集合、分类、共享资产和数据删除依据；CAL-1=正控、负控、守卫关闭及丢场景；REG-1=第一批及隔离资源回归；DOC-1=双格式/索引/链接；ENV-1=开发库表清单及无产品改动不重启。

真实HTTP验证：`.venv-py311/bin/python scripts/verify_api_contract_http.py --output-dir NEW_EMPTY_DIR`。最终79个场景全部执行，运行时44个方法/路径全部有场景；77通过、2失败，退出1。旧删除入口/cron\_del、/cron\_batch\_del各GET/POST返回410且无业务表变化。只有兼容/API旧路径GET及POST /api/cron/add的Viewer权限拒绝未满足403契约：实际200、errcode=1、“服务器内部错误”；没有业务表变化。不得将“没有越权写入”代替“权限错误协议正确”。该路径仍保留兼容，不声称它已下线。

根因依据：app/decorated.py的api\_deal\_return将权限层返回的(Response, 403)当成普通业务二元组，再把Response送入JSON序列化，TypeError被兜底包装成200。新路径POST /api/cron直接返回权限结果，未触发该包装。属于发现的既有产品缺陷，当前确认设计明确禁止为门禁通过修改业务接口，故仅记录并保留FAIL。

工具验证命令：`.venv-py311/bin/python -m unittest tests.test_api_gates_http tests.test_api_gates_retirement tests.test_api_gates_documentation tests.test_api_gates_diff tests.test_api_gates_runner tests.test_smoke_resource_isolation -v`：81项通过、0跳过。包含关闭副作用守卫、关闭共享资产检查的变异校准；CLI合规退役合成样本退出0，共享资产删除反例退出1。样本仅证明扫描器，不代表真实资产清理或审批。覆盖缺场景反例明确检出HEAD /api/test，退出1，原始报告单独归档。文档同步、索引完整性、链接、4项索引回归及pending\_sync全部通过；文档预览沿用本机5873静态服务，无需登录。Ruff app/及新增工具/测试通过。证据见[第二批摘要](../qa/evidence/api-gates-b2-2026-11-24/summary.json)及同目录原始日志。

边界：HTTP运行随机本机端口，服务及内存资源只在执行期间拥有并清理；Token和密码动态生成不入报告。认证/Scope/ORM/HTTP为生产路径，DNS与调度注册/状态为替身；不证明外部调度或真实MySQL。下线扫描自行导出当前路由，拒绝调用方伪造空清单；检查仓库可见引用、按行哈希分类，不证明外部消费者不存在。历史分类的reviewer字段仅是申请信息，真实性需后续审批；阶段授权始终false。扫描输入应含中文业务名、英文名、函数及路径，路径是自动强制项，业务别名完整性须人工确认。全文件扫描覆盖代码、文档、契约与示例，明确排除证据、运行时、秘密配置和二进制。

### 复盘：HTTP夹具主机名与合法输入校准

1. 定位：http\_resources.py沿用smoke工厂的SERVER\_NAME=localhost；初次HTTP无法通过登录准备，原始失败目录保留。
2. 根因：原工厂面向test\_client，本批实际监听127.0.0.1随机端口，沿用固定主机名与socket请求身份不一致；另有logs场景遗漏task\_name、创建场景用全通配符而未满足业务要求。
3. 测试漏洞：第一批仅做内存工厂导出，没有socket登录及完整合法业务输入。
4. 修复：仅在本次拥有服务内清除固定SERVER\_NAME；日志补任务名，创建使用合法\*/5，不修改产品校验器；不放宽失败状态。
5. 防护：79场景真实HTTP验证覆盖登录、日志、创建与下线；tests.test\_api\_gates\_http校准错误HTML、错误状态、错误原因、DB副作用与查询Scope。
6. 同类排查：全部场景角色、必填字段、认证方式和允许变更表逐项核对；框架接口和自动方法纳入运行时覆盖，不靠OpenAPI单独认定完整。
7. 预防：新增严格场景schema和显式运行时覆盖检查；重复ID、漏场景、非法状态／外部路径阻断。第三方可运行本节命令及HTTP入口重现，真实产品缺陷继续FAIL。

### 已确认的产品修复范围（2026-11-24实施）

问题/根因：上述兼容装饰器误包装Flask响应。方案：只让真实Response及以Response开头的HTTP元组保持原响应语义；普通业务三元组、字符串及合法二元组保持既有协议，不全面改写信封。范围：app/decorated.py和独立装饰器及两条旧路径回归，无前端可见变更。分批：先确认装饰器返回值测试矩阵，再最小实现，最后重跑完整HTTP及产品最低门禁。验收：Viewer GET/POST明确403“权限不足”且零业务副作用；Operator合法旧路径仍200并创建，跨组拒绝/普通Response/业务元组/异常兜底分别测试。风险：装饰器其他调用方返回值变化，实施前须搜索全部消费者并按项目API Breaking Change义务评审。2026-11-24用户已明确确认该补充范围。

## 复盘：旧接口装饰器误包装HTTP响应（执行中）

定位：app/decorated.py api\_deal\_return；仅生产调用方为app/api/views.py crons\_legacy。根因：按tuple长度区分业务返回，未先判断真实HTTP Response。测试漏洞：旧测试未保护Response身份、状态和响应头，第二批真实HTTP矩阵发现两个403变200。修复计划：在原有分支前透传Werkzeug Response及以其为首项的二/三元组。防护：tests/test\_api\_deal\_return.py已先复现失败，覆盖业务信封与异常兜底。全部消费者搜索完成，无其他生产装饰器调用方。预防措施：新增响应/业务协议分区回归，完整HTTP矩阵继续核验状态、原因和副作用。义务矩阵：新增单测→第一/二批及隔离回归→79场景HTTP→项目产品最低测试/黄金路径→重启及浏览器登录→文档/Ruff；结果待验证补齐，不提前声称通过。

## 十、两项审查缺陷的最小修复设计（rev.3，3.11局部完成；四版本整体未签收）

依据：[原缺陷F1/F2](../qa/post-release-bugbot-quality-review-2026-11-30.html#findings)及[rev.2独立评审R1/R2](../qa/api-gates-rev2-minimal-repair-independent-review-2026-11-30.html#findings)。本节为修订后的正式方案；状态只归§六。**无产品前端可见变更**，P07范围无需产品页面Demo。10.1–10.9保留已评审方案及原设计交付历史，计划本身不算PASS；当前实际实施结果按§六及10.10–10.14读取。原rev.2前像及评审定位保留，不改写其历史结论。

### 10.1 本次交付契约矩阵

| 对象/调用方与认证 | 责任、缺失/非法行为 | 日志/结果与验收边界 |
| --- | --- | --- |
| 现有unit CI四版本矩阵；无需生产凭据 | workflow安装core与现有API专用依赖后仍默认discovery；push.paths及pull\_request.paths各增加requirements-api-gates.txt一个精确路径。缺包/冲突/错误仍非零，不skip API测试或缩矩阵。 | 3.8/3.9因core精确pin为已知前置阻塞；可执行格实际验证，不阻塞独立F2局部推进；四格全部满足前不签整体。解释器/元数据/安装日志/pip check/方法skip单列，本地不代签远端。 |
| API验证器自有回环HTTP线程；动态生成Token和内存SQLite | 主线程只把smoke日志隔离标记显式传给自己的server线程，在该线程内设置并finally恢复。认证/Scope/CSRF、HTTP状态与数据副作用判定照旧。 | 内部请求及其业务日志零外泄；外部线程日志正常；保存真实socket状态、拥有哨兵、线程终态/dispatcher恢复。不是业务浏览器或真后端验收。 |
| 文档调用方 | 本页HTML/生成MD及原双索引说明rev.3实际实施及待确认补充边界，原位补复盘/真实结果。 | HTML/MD交付路径见回复；沿用file协议策略限制，不冒称打开成功。无产品认证或导航变化。 |

### 10.2 问题、根因与原防护盲区

**F1 / P1：**`.github/workflows/unit-tests.yml:53–62`只安装requirements-core.txt，却由run\_unittest\_gate默认发现tests/test\_api\_gates\_\*及其模块绑定回归。`scripts/api_gates/common.py`在validate\_manifest/validate\_openapi实际导入jsonschema/openapi\_spec\_validator，documentation.py例子校验使用openapi\_schema\_validator。requirements-api-gates.txt已锁三包，本机有扩展依赖所以通过，干净CI未声明就会ModuleNotFoundError。根因是新增默认测试消费者与CI安装清单未同步；盲区是只在已装包的开发环境验收，未验证干净job依赖闭包。上轮两现有测试在受控缺库条件真实ERROR；这是缺库校准，不是远端运行结果。

**F2 / P2：**`scripts/api_gates/http_resources.py:98–99`在\_make\_test\_app里创建Thread；`scripts/smoke_routes.py:159–177`的\_isolated\_logging基于\_SMOKE\_ACTIVE ContextVar拦截Logger.callHandlers。标记只在调用线程为True，新server线程未设置，因而业务request.completed仍分发到调用者root handlers；QuietHandler只静默Werkzeug访问日志。根因是拥有资源跨线程后遗漏上下文边界；盲区是原smoke回归验证主线程与无关线程，没有验证实际API服务线程。上轮拥有socket HTTP200及内存Capture日志证实泄漏，代理输出为审查转录，证据等级按源报告保留。

### 10.3 推荐最小方案与备选取舍

**F1：原job补装现有文件，补齐新增输入的最小触发接线。**unit安装改为`python -m pip install -r requirements-core.txt -r requirements-api-gates.txt`并增加`python -m pip check`。同一workflow的`on.push.paths`与`on.pull_request.paths`各新增`requirements-api-gates.txt`一个精确路径，其他事件/过滤、Python3.8–3.11矩阵、默认discovery及结果上传保持。现有配置回归须同时验证安装消费与两个事件匹配，防止只有依赖文件改动的PR/推送跳过unit。三项API pin不变，另按已确认10.10/10.11补metrics/gevent/gunicorn测试pin并同步用途说明/README；10.14的bs4补充亦获确认并实施。不建新workflow或通用平台，实施结果见10.12–10.13。

**已知四版本阻塞：**API三项直接pin声明支持3.8：jsonschema4.23.0 Requires-Python为>=3.8，另两包0.7.2/0.6.3为>=3.8.0,<4.0.0；但requirements-core.txt:26/28/29精确固定的apispec6.10.0、flask-marshmallow1.5.0、marshmallow4.3.0均要求>=3.10，webargs8.7.1另要求>=3.9。**因此3.8/3.9不是等待试装才知道的风险，而是当前确定不满足core元数据约束的前置阻塞**，证据见独立评审原METADATA及版本SHA。当前安装未运行，不将NOT\_RUN写成实际安装FAIL；3.10/3.11仅未命中上述约束，仍须真实解析/干净安装/pip check，不能预签PASS。保持core/API pin及四版本支持矩阵；既有core兼容性修复另行明确方案和授权，不顺手升级/降级、忽略Requires-Python或缩矩阵。M1可用格与M2局部验收按10.5独立推进，整体四版本签收保持阻断。API依赖仅进测试job，不进生产core/requirements.txt。

备选“独立3.11 API job并从core排除API模块”涉及发现集合、模块绑定子进程和required job承接，改动面大于补装已有兼容声明的依赖，故本次不选。直接skip缺库、只给3.11装包而其它版本仍发现这些模块均不接受。本次不引入解析器、通用依赖审计runner或新的审批节点。

**F2：只传递隔离布尔标记。**在service()进入\_make\_test\_app后、创建server线程前读取当前\_SMOKE\_ACTIVE；给现有Thread换一个局部target包装：在线程自己的context里set捕获值，try中仍调用同一个server.serve\_forever，finally用原token reset。借用现有内部标记即可，不改smoke全局dispatch、不另建公共helper。传递的只是本工具布尔标记，**不使用copy\_context复制整个Flask/app/request/Session或其它ContextVar**，不把调用方身份传播到服务线程。原make\_server绑定127.0.0.1随机端口、threaded=False、shutdown/join/server\_close、内存保护及ExitStack清理顺序保持。

API假设已核对：当前http\_resources.service完整实现、smoke.\_isolated\_logging及现有无关线程回归；本机threading.Thread.run源码只调用传入target，不设置该标记，ContextVar.set文档返回同context恢复所用Token，reset恢复set前值。因此set/reset必须都在线程target内，不能从主线程传Token给子线程恢复。此为设计阶段API假设核对记录；随后获确认的实际实现与安装见10.12–10.13。

备选全局关闭日志、替换调用者handlers或只增强QuietHandler会吞无关日志/漏业务logger；修改共享smoke接口或引入完整Context复制没有必要，均不选。未来若改成threaded=True，此方案不自动覆盖新请求线程，须重开受影响边界；本次不改变服务并发模式。

### 10.4 精确修改范围

| 路径 | 确认后允许的最小差量 |
| --- | --- |
| .github/workflows/unit-tests.yml | 原unit安装补requirements-api-gates及pip check；push.paths、pull\_request.paths各补该精确文件路径。除此窄接线外，事件/过滤/矩阵、默认发现与上传不变。 |
| requirements-api-gates.txt | 用途说明及已分别确认的10.10/10.11三项测试pin；原三个validator pin保持，10.14的bs4新增已确认并实施；不改core或生产依赖文件。 |
| scripts/api\_gates/http\_resources.py | 已有导入处增加现有smoke标记；service内局部target设置/恢复及原Thread target替换，不改服务/DB业务。 |
| tests/test\_api\_gates\_runner.py | 现有模块补配置回归：安装消费与两个事件的精确路径均须存在；仅requirements-api-gates.txt变更的路径匹配为正控，分别删任一事件路径须被检出。静态层不代替干净安装/Actions，不建新runner。 |
| tests/test\_api\_gates\_http.py | 原manifest测试保留；新增局部服务日志隔离测试类，真实回环正常/失败退出、拥有日志哨兵、外部线程正控与恢复断言。 |
| tests/README.md | 同步默认unit安装准备和本批日志专项入口/结果边界，不重排其它专题。 |
| 本设计HTML/生成MD、doc/index.html/md | 原位补§六状态、正式方案、真实验收和七要素，生成MD并同步原双索引，不新建平行状态页。 |

**明确不做：**app/、datas/、产品JS/CSS/模板、HTTP协议/角色/Scope/Session、生产日志handler、原runner/preflight指纹、CI矩阵及除上述两处精确输入接线外的过滤、信任基线、旧工具/历史证据/pin、发布资产/版本状态及其它文档漂移。core兼容性问题不并入本批，独立归属未获实施授权。旧Response剩余验收仍由原批记录，不因本次局部PASS签收；不重启用户服务、不连接开发/生产库或GitHub、不自动commit/push。无API字段及前端可见变化，本批不新增产品Breaking Change或Demo。

### 10.5 分批顺序

1. **D0（当前）：**按R1/R2及C1完成rev.3修订、生成MD、双索引和文档检查；等待本稿明确确认。只授权修订，不启动M1/M2。
2. **M1 / F1可执行格与接线：**获确认后先补复盘骨架，完成安装/两事件路径、说明及配置正反回归；在实际可用的3.10/3.11拥有干净环境完成A1/A2，不预签其中任何版本。3.8/3.9明确登记core已知阻塞，安装/完整unit均NOT\_RUN，不在同一已知输入上反复试装、不移动pin或删矩阵。F1可记录已完成的接线/可用格，不能关闭四版本完整签收。
3. **M2 / F2独立推进：**获rev.3范围确认且有合格依赖/预检/资源前置的拥有3.11环境后，即可按A3/A4先复现后最小修复；**不以M1四版本全部成功或3.8/3.9阻塞解决为进入条件**，也不要求M1代码先完成。先定向，再A5完整API HTTP及A6可执行格/A7/A8；共享同一最终候选的结果按T04复用。若M1尚未实施，F2用现有明确安装的两requirements环境验证，不假称workflow已修好；若M1后续改变真实依赖，则重跑失效格。F2局部完成可独立记录，但不得据此将F1或整个方案标成四版本验收完成。
4. **收尾及完整签收：**M1/M2各自独立记录实际已完成与阻塞；F2局部验证须A3/A4/A5、A6拥有3.11可执行格、A7/A8实际PASS，不能以其它层代签。四版本整体仍须A1/A6四格全部满足；3.8/3.9当前NOT\_RUN阻断，另行依赖工作未确认前不自动处理。相关前置将来经独立确认改变后，只重跑失效格；保留前轮来源与失败，不为收尾重复同源全量。补真实七要素复盘、§六状态、MD/索引/只读表清单；不自动提交或连接远端。

### 10.6 唯一验收义务矩阵（计划契约，实际结果见§六及10.12）

所有目录必须新建或为空、在文档树外；下列NEW\_EMPTY为执行时实际新目录占位，不是可重复覆写的固定路径。预检在拟运行的真实候选仓库根执行；干净解释器环境不得继承本机site-packages或PYTHONPATH。凭据由拥有fixture生成，不写日志。依赖安装只在授权允许的包源/离线wheelhouse进行，网络/安装需平台批准时照规则请求；原设计交付时不安装；随后获确认的实际安装与验收结果见10.10–10.14。

| 义务/触发与层级 | 命令/方法及精确完成条件 | 输入与失效条件 |
| --- | --- | --- |
| A1 / F1干净安装（保留四格） | 3.8/3.9：现core精确pin不满足Requires-Python，当前安装NOT\_RUN（已知前置阻塞，非真实安装FAIL），不反复试装。3.10/3.11：各拥有新venv执行python -m pip install -r requirements-core.txt -r requirements-api-gates.txt；python -m pip check，记录解释器与三包及闭包版本，实际均0才该格PASS。缺API接线的拥有环境负控须对应库ModuleNotFoundError，真实API合法正控不得空集/skip；环境错误不冒充目标检出。 | 两requirements、core已知约束、包源/传递解析/解释器。3.8/3.9仅另行确认的core方案改变后才重开；其余格缺前置NOT\_RUN。完整四格是总体签收条件，不是M2进入条件；本机元数据不代签安装。 |
| A2 / F1安装/触发接线与定向 | 在A1真正可执行的拥有环境先python scripts/test\_preflight.py --output-dir NEW\_EMPTY，再python -m unittest tests.test\_api\_gates\_documentation tests.test\_api\_gates\_diff tests.test\_api\_gates\_runner tests.test\_api\_gates\_http tests.test\_api\_gates\_retirement -v。配置正控同时检查两requirements安装消费、push及pull\_request各匹配requirements-api-gates.txt。反例：仅此文件变更必须匹配两个事件；分别删除push/PR精确路径的拥有副本均使同一配置断言失败。保留缺安装项反例及原合法/拒绝/错误报告断言，不执行远端触发。 | workflow及tests/fixtures/schemas/runtime；静态路径匹配仅配置层，不代替真实干净安装/远端Actions。3.8/3.9仍记录A1阻塞，不要求等它们通过再进入M2。 |
| A3 / F2真实socket正常及无关线程 | 拟新增ServiceLoggingIsolationTests.test\_real\_http\_suppresses\_only\_owned\_service\_thread：临时目录自有FileHandler/StreamHandler哨兵（不用开发日志），真实GET /api/cron/query以自建Operator Token返回200且errcode=0；确认业务路径被实际调用，再断言该线程request.completed与明确内部哨兵均未进入外部handler；并发独立线程经Event同步写哨兵必须恰好收到，退出后同handler仍可写。验证root和独立子logger、dispatcher对象/handler与level恢复，禁止全局静默。测试名是拟新增，不冒称现在可运行。 | http\_resources、smoke共享隔离、Request ID业务logger、真实工厂及fixture；任一改变重跑本格及上层，不用mock掉实际HTTP或业务logger。 |
| A4 / F2调用者异常退出与负控 | 拟新增test\_failure\_exit\_restores\_dispatch\_and\_joins\_owned\_thread：在主线程的service body抛精确RuntimeError，证明原异常传播；退出后server线程终止/socket关闭、全局dispatcher/handlers/levels恢复且外部哨兵可写。**此用例不是serve\_forever异常验证，也不直接观察服务线程Token恢复。**同线程finally reset由实现逐行核对；该专用线程不复用，不新增“仅移除reset必须失败”的人为门禁。目标失活负控仍仅在拥有副本撤去标记设置/恢复，走真实请求和同一零泄漏断言，必须目标日志导致FAIL；无关异常/启动失败/timeout/skip不能代签。若需要探索target异常，只用局部受控serve\_forever替身、包装外同线程捕获及context观察并独立标层，不建通用机制或加本批阻断条件。 | 主线程body异常、原资源退出/全局restore路径及真实日志失活负控；Token同线程finally是代码审查要求，不能由主线程正控冒称实测。校准FAIL单列，只清本run资源。 |
| A5 / F2同类及完整HTTP | python -m unittest tests.test\_api\_gates\_http tests.test\_smoke\_resource\_isolation tests.test\_ui\_test\_contract -v；然后python scripts/verify\_api\_contract\_http.py --output-dir NEW\_EMPTY。运行时场景集合完整，精确状态/业务原因及表变化全匹配；依当前声明数输出，不把历史79/已修复前77PASS复签。原known其它FAIL如实归属，不改协议/断言求绿。 | 完整场景JSON/HTTP判定/业务与工具源码；这是HTTP层，不代签真实JobStore/MySQL或浏览器。 |
| A6 / 最终完整unit（保留四格，独立记录） | 最终稳定候选在实际可执行的3.10/3.11拥有环境：python scripts/run\_test\_gates.py --gates unit --output-dir NEW\_EMPTY；每个版本一次完整候选，方法集合=起点实际集合+批准新增，原断言保留、无fail/error且源码稳定；skip按ID/原因单列，新增必需用例不skip。F2局部完成至少要求其拥有3.11格PASS。3.8/3.9当前因A1 core阻塞而NOT\_RUN，不能标PASS/删格；以后前置独立确认改变再执行对应格。 | 原runner/preflight指纹、tests/产品/fixtures、两requirements与实际依赖；输入变则重跑失效格，不缩指纹。四格均满足才总体签收，已知两格阻塞不阻止M2局部修复/实际可执行验证；M1定向不代签最终unit。 |
| A7 / 当前规定行为上层 | 最终3.11拥有环境，按requirements-test-browser.txt已有前置：python scripts/run\_test\_gates.py --gates js http browser --output-dir NEW\_EMPTY。各原必需矩阵完整PASS，真实浏览器由拥有服务自动登录/Viewer反向路径；缺浏览器前置NOT\_RUN，不能由A5代签。不重拍/提升视觉基线，不验证用户既有服务。 | 按tests/README当前完整签收入口保留，不引入新平台或层级替代；同一完整流程只记一次。 |
| A8 / 文档、保全与证据 | HTML/MD同步、双索引/链接/术语/pending、4项索引回归及git diff --check；Python改动对实际目标Ruff F，app/仍0违规。当前表清单仅按规则只读枚举，不作fixture。原历史/并行差量及信任pin保持；原生日志在文档外新目录，入库时完整归档逐SHA回读。 | 设计/README/索引及实际交付字节；文档层变动不为收尾重复全量。代码/测试/依赖变更仍按T04失效，不能把计划/NOT\_RUN写PASS。 |

上列是确认后本批范围的最低验收，不自动承接生产后端/安装/发布全矩阵。远端Actions受既有不连接GitHub边界保持NOT\_RUN；可以给出本地同命令证据，但不能声称远端required job、分支保护或实际Actions已通过。没有产品字节变化，不因“后端工具”名称触发产品服务restart/黄金路径；旧Response产品修复的既定义务继续独立存在。

### 10.7 风险、回退与验收失败处理

- 依赖风险：3.8/3.9被当前core精确pin要求>=3.10确定阻塞，不是新反例待碰。core归属另行确认，原pin/支持矩阵保持；API直接元数据也不代表3.10/3.11传递解析成功。按格登记实测/NOT\_RUN，M1与M2解耦但四版本整体不放行；后续若出现新反例，仅重开受影响决定，不顺手升级、忽略版本约束、网络失败记PASS或缩矩阵。回退安装/精确触发接线会恢复F1闭环缺口，不能继续签收。
- 线程风险：标记必须在服务target设置并同线程finally恢复。不得借copy\_context跨传Flask身份，必须证明独立线程不受抑制、原清理/错误传播未变。若移除局部包装回退，保留真实负控和日志，不全仓reset，不覆盖他人工作。
- 测试风险：配置字符串断言只能证明接线，日志零字节也可能是根本没请求。必须精确HTTP正控、业务执行观察、外部线程写日志正控及目标失活负控；无关异常独立失败。新增断言就近放现有测试，不维护第二套算法/通用校准框架。
- 结果风险：F1/F2关闭条件是本批义务实际满足；不能用本批PASS宣称API门禁第二批整体、旧Response或整个发布链都已完成。缺环境、源码漂移、清理失败分别保留NOT\_RUN/ERROR并阻断对应签收，不盲目重复启动。

### 10.8 同批复盘与可落地预防（原计划，实测见10.12–10.13）

| 七要素 | F1 | F2 |
| --- | --- | --- |
| 定位/根因 | 10.2的workflow安装与默认测试消费者脱节。 | 10.2的主线程smoke标记未传播到拥有server线程。 |
| 原测试漏洞 | 本机富依赖环境掩盖CI闭包缺项。 | 主线程日志隔离回归没有真实API服务线程。 |
| 实际最小修复 | 已按10.3及确认的10.10/10.11实施；两文件完整unit的bs4反例及已确认补充见10.14，最终本地3.11闭包完成见10.15，四版本未关闭。 | 已按10.3仅包装既有Thread target，独立3.11局部完成见10.12–10.13。 |
| 防护名称/断言/结果 | CI接线回归+四解释器干净安装/真实unit；结果待补，不复用本机PASS代签。 | 10.6拟新增两个测试及失活反例；内部零泄漏、外部线程恰好可写/恢复；结果待补。 |
| 同类排查边界 | 核对unit-tests.yml与默认API/绑定消费者，现有其它workflow不默认安装API包的无消费job不扩改；按实现后真实结果补结论。 | 核对本service、既有smoke与治理b2/browser独立子进程边界；不治理所有日志/线程，实施后补证据。 |
| 新增预防与复现 | 现有runner配置回归承载安装消费及两事件的精确路径正反检查，README说明依赖与已知core阻塞；A1/A2/A6按格可复核，不把阻塞串成F2前提。 | 现有HTTP测试承载真实线程正反回归；A4明确调用者异常/Token审查边界，未来并发模式变化先验证，不新增恢复框架。 |

rev.2文档交付历史：2026-11-30同步/索引/链接/术语/pending/4项索引回归及diff检查通过，原件与前像见独立评审归档；不将其签为rev.3或实施通过。原rev.3设计交付结果归10.9，当时实施安装、四版本unit及M1/M2未运行；后续实际实施见10.10–10.14。

### 10.9 独立评审响应与本轮设计修订复盘

对应[R1/P1、R2/P2](../qa/api-gates-rev2-minimal-repair-independent-review-2026-11-30.html#findings)及[C1覆盖说明](../qa/api-gates-rev2-minimal-repair-independent-review-2026-11-30.html#thread-review)。本轮用户只授权按评审修订，不含实现。R1已映射至§六、10.1、10.3、10.5、A1/A2/A6及风险；R2已映射至推荐方案、范围、明确不做、A2及预防；C1已映射至A4和日志预防边界。这里记录设计修订响应，**不是新的独立评审通过、实施确认或F1/F2关闭**；原rev.2评审和前像不改写。

**复盘：rev.2依赖前置与CI输入接线遗漏。**

1. **定位：**原rev.2 L67/84/90以四版本成功串联M2，L74/81冻结新增输入的触发接线，L93对调用者异常覆盖容易扩大解释；精确SHA/行号及独立证据见原评审，不将新行号倒签旧稿。
2. **根因：**兼容性判断先看新API三包，未在阶段门槛中消化完整core精确pin的已知约束；“触发保持”没有随新增job输入逐事件映射；未把异常发生线程与恢复观察层分开说明。
3. **原检查盲区：**计划靠将来四版本安装发现问题，但本地METADATA已足以识别前置不可能；安装消费的静态检查未要求push/PR路径正反；service body异常不能证明target异常或Token恢复。
4. **实际最小修订：**原位升rev.3，明记core已知阻塞及独立归属，解除M1四格成功对M2的进入依赖，保留整体四格阻断；设计要求两事件各补一个精确路径并就地回归；限定A4主线程异常/退出恢复与Token审查边界。只改HTML/生成MD/双索引，所有实现文件保持。
5. **防护检查及结果：**本轮对照独立评审映射和源稿，检查§六/合同/范围/批次/矩阵/风险/预防一致，核对core pin及已归档元数据、两个事件的当前源码；实现A1–A8未执行。一次性design-check.py的13项设计一致性断言PASS；文档实际结果见下段，这些仅验证设计文字/交付，不验证F1/F2实现。
6. **同类排查：**完整覆盖本稿当前修复节及§六/页眉/索引中rev.2串行前置、四版本必然成功、过滤一律不变和异常恢复的同类措辞；保留rev.1/rev.2历史说明与外部独立评审原件。不扩到其它功能/依赖/工作区历史内容。
7. **新增可复核预防：**本节增加两项就地设计复核要求：新增运行依赖先对照“直接包＋当前core精确pin”与批次进入条件；新增job输入同时对照安装命令及push/PR路径，列仅该输入变化的正控和删任一接线的反例。A2落实为以后现有配置测试的要求；本轮用仓库外一次性design-check.py记录逐项设计一致性/保全断言及输入SHA，不新增仓库门禁。复核入口为本页10.3/10.5/A1/A2/A4/A6与本轮证据归档中的design-check.py，可用同解释器在仓库根运行。

本轮设计修订证据：[前像、一次性检查源码及原输出](../qa/evidence/api-gates-rev3-design-revision-2026-11-30/revision-originals.tar.gz) · [逐成员SHA](../qa/evidence/api-gates-rev3-design-revision-2026-11-30/manifest.json)。历史独立评审及其原件保持不变。

2026-11-30 rev.3实际交付检查：design-check.py的13项设计一致性断言PASS；html\_docs\_to\_markdown.py --check、check\_doc\_completeness.py --check（497份HTML）、check\_doc\_links.py --check（3912引用、0断链）、check\_terminology.py --check、check\_pending\_sync.sh、tests.test\_check\_doc\_completeness（4项）及git diff --check均退出0；HTML/MD文件存在，起点仅四个授权文档改变，原实现/独立评审/历史原件保持。预检7ec67f41-9a0e-4886-9ba6-6677cf836413仅为源码/元数据PASS，不代签安装或业务。本文结果补记后重新核对最终同步/链接/diff。安装、M1/M2及实现门禁均NOT\_RUN；3.8/3.9已知core阻塞未解决，不是实际安装失败。浏览器file协议限制沿用，不重试或冒称可见验收。

### 10.10 执行中发现的API测试前置补充（已确认并实施）

2026-11-30用户对本节补充明确回复“确认补充，继续完成”。已仅向requirements-api-gates.txt加入生产已有prometheus\_client==0.20.0，保留原断言和core/矩阵。干净3.11两文件安装及pip check成功；API六模块86项通过，无跳过。初次63项中因缺metrics而失败的原日志完整保留。根因是专项清单只覆盖validator，遗漏真实工厂消费的指标能力；新增防护是干净两文件安装后的原/metrics精确正控，复现入口为tests.test\_api\_gates\_documentation。完整unit另发现的运行依赖缺口见下一节，不以本节局部PASS代签完整unit。

### 10.11 完整unit运行依赖闭包补充方案（已确认并实施）

**问题与定位：**最终候选在自有干净3.11环境首次完整unit运行1625项，0断言失败、4错误、24跳过。两个错误因gevent缺失（调度器回归和greenlet隔离），另两个因gunicorn缺失（访问日志处理器回归）。原日志保存在本次拥有目录unit-final/unit/command-0.log，run\_id为060d2401-d0e1-47bc-86ab-bd102dd1677c；不将缺依赖冒称产品缺陷或F2日志泄漏。

**根因及原测试漏洞：**默认unit发现范围包含生产调度/访问日志测试，但core＋API专项清单未覆盖这两个实际消费者；此前富依赖环境与86项API定向均不能证明完整默认发现的依赖闭包。生产requirements.txt已有gevent==23.9.1、gunicorn==22.0.0，本轮未改。

**推荐最小方案与范围：**仅向已被unit job消费的requirements-api-gates.txt补gevent==23.9.1、gunicorn==22.0.0两行现有生产pin，将文件用途说明及tests/README.md同步为unit/API测试前置。沿用既有安装命令、pip check及两个事件的精确路径接线。不新建第三份侧车或job，不安装整份生产requirements，不修改core、生产pin、四版本矩阵、产品代码、runner、原测试与skip策略。备选仅给本地环境额外安装无法修复CI消费缺口，故不采用。

**分批与验收：**确认后先更新上述两文件，在拥有干净3.11环境仅按core＋API安装并pip check；先执行上述4个原错误用例以及86项API回归，再对稳定输入重跑完整unit，要求0失败/错误、新增必需用例无skip、24个原skip逐项列原因。依赖变更使前轮来源失效的完整API HTTP及JS/HTTP/browser按T04重验；首轮FAIL永久保留。3.8/3.9已知core阻塞及缺3.10解释器继续NOT\_RUN，不以3.11成功关闭四版本签收。

**风险、回退与边界：**gevent为本机平台相关包，安装失败须记录ERROR，不能降pin或绕过解释器约束求绿；本地3.11不代签远端Linux或其它解释器。回退仅撤本次两行及说明，恢复未签收状态，不清他人差量。按project P05补充范围需明确确认，确认前不改这两项依赖。

**七要素防护计划：**定位/根因/盲区如上；实际修复已按用户明确确认补两行及用途说明，原4例与86项合计90项通过；新增可执行预防为README明确完整默认unit必须在仅由两个文件构成的干净环境验证，命令为python scripts/run\_test\_gates.py --gates unit --output-dir NEW\_EMPTY。同类排查覆盖完整首轮1625项报告中的全部4错误，均归上述两包，无其它导入错误或断言失败；不以静态扫描承诺未来依赖闭包。原4例、完整集合与pip check真实结果归10.13/10.15，保留分轮FAIL，不由计划预签PASS。

### 10.12 本轮实际修复、证据与七要素复盘（分轮历史，最终见10.15）

原件：[起点、授权、源码、安装与门禁原始输出](../qa/evidence/api-gates-f1-f2-implementation-2026-11-30/originals.tar.gz) · [逐成员SHA](../qa/evidence/api-gates-f1-f2-implementation-2026-11-30/manifest.json)。临时环境不入库；归档保留首轮错误、真正红灯及最终候选，不覆盖失败。

**复盘：F1默认unit安装/触发输入脱节。**

1. 定位：.github/workflows/unit-tests.yml原只装core，默认发现却包含API validator消费者；两事件路径未含API依赖文件。f1-before.log为新配置断言真实失败。
2. 根因：默认测试消费集合扩展而安装及触发输入未同步；本机富依赖环境掩盖缺项。
3. 测试漏洞：原验证无干净两文件闭包，也无仅API依赖变化的push/PR配置反例。
4. 实际最小修复：原job安装core＋API并pip check，两个事件各添一个精确路径；API文件补已确认的metrics pin。未改矩阵/runner/core/产品。
5. 防护及结果：test\_unit\_workflow\_installs\_and\_tracks\_api\_dependencies正控及分别删push路径、PR路径、安装项的反例PASS；缺validator负控触发真实ModuleNotFoundError。全新core-api-only环境仅两文件安装及86项API测试PASS、0跳过；完整unit首次缺gevent/gunicorn而FAIL；补充后90项通过，但两文件完整unit又因bs4缺失FAIL，见10.14，仍不称CI闭环完成。
6. 同类排查：覆盖本unit两个事件及默认API消费者；首轮完整1625项全部4错误归两项生产运行包，见10.11；其它无消费的workflow不扩大修改。
7. 新增预防：现有RunnerTests固定安装与两个事件的正反检查，tests/README.md新增干净依赖准备说明；可复现python -m unittest tests.test\_api\_gates\_runner -v。完整unit仍须干净环境实跑，配置断言不能代签。

**复盘：F2拥有HTTP线程丢失smoke隔离标记。**

1. 定位：scripts/api\_gates/http\_resources.py的Thread target原直接serve\_forever；f2-before-owned-socket.log两个用例均因内部标记及request.completed进入外部日志而FAIL。
2. 根因：ContextVar标记仅在调用线程激活，新建服务线程默认无标记，因此共享日志分派器把业务日志送到调用者handlers。
3. 测试漏洞：原smoke隔离测试仅主线程，未跨真实HTTP服务线程观测日志与无关线程正控。
4. 实际最小修复：仅捕获smoke布尔值，在原线程target内set并finally reset；原shutdown/join/socket清理不变，无copy\_context或身份传播。
5. 防护及结果：ServiceLoggingIsolationTests两项真实socket测试PASS，独立线程日志恰好可写、退出后恢复；31项共享回归PASS。拥有源码副本撤去包装后两项同样断言均目标FAIL，无启动/无关ERROR且资源清理成功。A4只实测调用者body异常传播及线程/socket/dispatcher退出恢复，不声称serve\_forever异常或直接实测Token reset；同线程finally逐行核对。
6. 同类排查：核对本service与smoke隔离共享边界、浏览器独立子进程隔离；未扩改产品日志架构或其它线程。完整API HTTP 81场景、JS6组/HTTP11场景/browser14场景PASS；此处为首轮完整unit依赖FAIL记录；后按10.11补充并在原合格工具环境完成独立A6，F2局部结果见10.13。
7. 新增预防：tests/test\_api\_gates\_http.py固定真实服务线程、外部handler、无关线程及调用者异常测试；复现python -m unittest tests.test\_api\_gates\_http.ServiceLoggingIsolationTests -v。失活脚本只在拥有副本执行，原脚本和清理证明归档。

执行前置错误亦保留：首版测试替换共享threading.Thread干扰第三方冷导入，随后仅替换本模块threading命名空间；sandbox socket权限失败不冒充产品红灯；Ruff首轮import分组问题修正后最终通过。app/与本批Python目标Ruff通过。开发资源不作测试fixture，不修改产品字节，不为工具验收重启用户服务；浏览器file协议安全限制沿用。A8当前文档检查实际通过：HTML/MD同步、完整性（498份HTML）、链接（3918引用、0断链）、术语、pending、4项索引回归、diff检查均退出0。保全审计仅批准10个已有路径变化，无范围外变更。HTML/MD均存在；本机file协议浏览器限制沿用，不冒称预览成功。后续实现补充依赖仍须重验受影响义务。

### 10.13 运行依赖补充及F2独立结果（bs4补充前历史）

10.11获明确确认后仅补生产已有gevent==23.9.1、gunicorn==22.0.0两行及用途说明/README。两个拥有环境pip check均PASS；仅core＋API环境原4个错误用例＋API六模块90项PASS、0跳过。其最终完整unit新出现bs4反例，8模块错误、1575项、48skip的FAIL完整保留，归10.14，不能签为F1依赖闭包完成。

F2按已确认解耦方案，在原已安装core＋API及requirements-test-browser.txt/requirements-doc-evidence.txt的拥有3.11工具环境完成最终完整unit：run\_id=7e8e3535-1ec3-41b2-b205-b8df53ae5de1，发现/运行1625项、0失败/错误、24项原skip，与首轮实际方法集合及skip ID/原因逐项相同。skip为11项默认实时HTTP（另在完整HTTP矩阵实际PASS）及13项缺jq的发布shell测试（仍SKIP，不冒称发布链通过）。原生逐ID输出在qualified-unit-skip-review.log及原result.json；新增必需API/日志用例无skip。此环境含经markdownify间接提供的bs4，不能代签F1的仅两文件准备。

最终API HTTP 81场景全部PASS，run\_id=d8deaac5-d186-4ead-8e45-69ba7bf4448c；JS6组、HTTP11场景、真实Chrome浏览器14场景全部PASS，run\_id=b372b589-2250-4a2f-a5b4-c6f70e0d8b6c。真实内存SQLite/动态Token/随机回环服务边界不变，调度与外发为替身，不代签MySQL/Redis/部署/外联。A3/A4另经verify\_runtime\_logger\_state.py对原两条真实HTTP路径观测dispatcher/handlers对象及levels/formatters精确恢复PASS；目标失活副本两个原零泄漏断言均目标FAIL、资源清理PASS。Token finally逐行审查仍不声称serve\_forever异常或Token恢复实测。

**复盘：默认unit运行依赖闭包缺项。**①定位：首轮unit-final四个错误和专项清单；②根因：默认发现扩至生产调度/访问日志，清单未随消费者同步；③盲区：富依赖与API定向掩盖完整发现；④最小修复：已确认两行现有生产pin及说明；⑤防护：90项、pip check通过，合格工具环境完整unit通过，但仅两文件全量仍因新bs4缺口失败，不能混签；⑥同类排查：完整两文件输出8模块错误及全部默认测试外部导入候选差见10.14，方法集合缺口如实保留；⑦新增预防：tests/README.md要求仅两文件干净环境完整unit，原命令及失败证据可复核，不再由富依赖或定向推定闭包完成。

技术准备失败亦保留：沙箱网络解析失败按平台批准重试；旧Python向pip报告macOS10.16，而sw\_vers及SYSTEM\_VERSION\_COMPAT=0实测均为13.7.8，误选gevent源码后Cython构建失败。仅给本次安装进程设置该系统兼容变量后安装原固定wheel成功，未忽略Requires-Python、改pin或新增仓库构建约束。源码指纹及API依赖额外SHA保持；Ruff app/及本批Python目标PASS（裸ruff不在PATH的准备错误另存，改用既有venv可执行文件）；开发库只读18表保持。图像/文档校准在专项环境28项PASS、无skip，不能改写两文件unit的可选skip；A8最终文档检查全部退出0：HTML/MD同步、498份HTML完整性、3918引用/0断链、术语、pending、4项索引回归、git diff --check；HTML/MD实际存在。开发库只读表清单仍为18张；只处理批准差量，旧评审/历史证据/产品/core/runner保持。浏览器file协议限制沿用，不冒称文档预览已打开。

### 10.14 默认发现的标记解析测试前置补充（已确认并实施）

**问题/反例：**仅core＋API文件的真实完整unit（run\_id=6f5d7791-9e1c-47c9-899f-8dba4b964f2c）发现/运行1575项、8个模块导入错误、48项skip，不能通过，也不能当成原1625项完整集合。8个错误均为bs4缺失：5个模块直接消费BeautifulSoup，另外3个经测试fixture引用传递失败。原4个gevent/gunicorn错误在90项定向已通过，不能由此推定默认发现整体闭包已完整。

**根因与盲区：**此前工具环境安装requirements-doc-evidence.txt，经markdownify间接带入beautifulsoup4；默认unit另有无条件HTML解析消费者。前两次只按暴露的API/运行消费者修补，未核对默认发现的全部外部导入。现已对所有tests/test\_\*.py做只读AST候选清单及已装发行版集合差，未装外部名只有bs4与PIL；逐处核实PIL为显式可选图像校准、已在专项环境28项实际PASS，bs4为无条件导入。静态清单仅界定准备范围，不能代签真实完整unit或动态导入。

**最小方案/范围：**仅向requirements-api-gates.txt补beautifulsoup4==4.15.0（本次工具环境实际已装、原标记解析回归所用版本），同步tests/README.md用途说明。其Requires-Python为>=3.7.0、MIT许可证已从安装发行版核实；保持core/生产依赖、前六项测试pin、四版本矩阵、CI两处触发路径、默认发现及原断言不变。不额外装整份文档侧车（其Pillow>=3.10会增加无关平台限制），不新增门禁/解析器，不以skip bs4消费者求绿。

**分批/验收：**确认后补一行及说明，在仅两文件拥有环境安装并pip check；先完整运行8个原导入失败模块及API六模块（不空集、不skip新增必需项），再在稳定候选完整unit确认恢复原1625项集合、0失败/错误并单列原/新增可选skip。API HTTP报告因声明文件SHA改变须更新；其它上层按实际源码/环境及T04判断复用，不重复同源真实浏览器。F2先在原合格工具环境独立完成完整unit，不等待F1清单补充；其通过也不代签F1。已知3.8/3.9 core阻塞、缺3.10及远端未运行继续保留。

**风险/回退：**新增直接测试依赖应保留其传递解析与实际安装证据；若有新反例仍FAIL，不强行缩集合。只撤本次单行及用途说明可回退，不动其它差量。按P05先取得本节明确确认再改依赖。

**七要素复盘骨架：**①定位为8个原导入错误、5处直接bs4消费者；②根因为默认发现与声明闭包脱节、文档侧车隐式掩盖；③盲区为仅定向/富依赖环境；④实际最小修复已获确认补一行及说明；⑤防护为8模块原断言及API六模块144项PASS，最终仅两文件完整unit真实结果见10.15；⑥同类排查为全部默认测试外部导入候选集合差，现仅bs4必需/PIL可选，清单及脚本归本批原件；⑦新增预防在README要求默认发现依赖准备同时核对完整测试导入消费者，保留本次只读audit\_unit\_import\_candidates.py源码/输出作可复查证据，正式CI仍由原默认完整unit验证，不把一次静态清单当新通用门禁。

### 10.15 标记解析补充后的最终交付与复盘

2026-11-30用户对10.14明确回复“确认补充，继续完成”。实际仅向requirements-api-gates.txt增加beautifulsoup4==4.15.0，并在tests/README.md说明无条件HTML解析消费者及完整依赖准备要求。原API三包、已确认metrics/gevent/gunicorn、core/生产pin、四版本矩阵、默认发现、runner和原断言均保持；未安装整份文档侧车到unit环境。

A1/A2/A6实际：从本批新建、始终只按core＋API两文件安装的拥有3.11环境完成安装与pip check；144项定向（原8个导入失败模块＋API六模块）全部PASS、无skip。最终完整unit的run\_id=27ffb2bb-b761-4bf1-973d-007ced259b2b，发现/运行1625项、0失败/错误，与此前合格环境完整方法集合逐项相等。skip共48项，新增必需API/线程/原bs4消费者用例无skip；原48skip条件不改。原因：11项：SKIP\_INTEGRATION=1; skipping integration tests；21项：Pillow and markdownify required; documentation CI installs dedicated requirements；13项：Publish shell requires jq, as provided by ubuntu-latest；1项：Pillow required for real image-difference controls；2项：Pillow required for real image-diff calibration。其中24项可选图像/文档校准在原合格环境完整unit及28项专项校准实际PASS，逐项集合覆盖已核对；unit本身的skip不改成方法通过。11个默认HTTP skip在同源完整HTTP11场景另行PASS；13个缺jq发布测试仍SKIP，不代签发布链。逐ID/原因见bs4-final/unit-skip-review.log及原result.json。

A5最终API HTTP报告已按新依赖声明SHA更新：81场景全部PASS，run\_id=346a44ed-bddc-4fb2-9777-b89fc9e5d452。A3/A4日志正负控及A7的JS6组/HTTP11场景/browser14场景复用前轮真实PASS：产品/测试/夹具/runner源码、实际工具环境freeze、角色/Scope/场景、浏览器入口及参数保持；仅依赖声明/README改变，工具环境原已装相同bs4==4.15.0，本轮没有安装或升级工具环境。静态source指纹与完整freeze逐字节比对见bs4-final/behavior-reuse-check.json、final-inputs.json和tool-packages.log；不重跑同源浏览器，也不把前轮API报告旧声明SHA当最终。F2专用线程Token finally仍按源码核对，A4不扩称serve\_forever异常或Token恢复实测。

**复盘：默认HTML测试的隐式依赖。**

1. 定位：原两文件完整unit的8模块导入错误、5个直接BeautifulSoup消费者，以及requirements-api-gates.txt；原1575项/8错误/48skip的FAIL保留。
2. 根因：默认发现已有无条件HTML解析消费者，但依赖未直接声明；此前requirements-doc-evidence.txt经markdownify间接带入bs4，掩盖清单缺口。
3. 测试漏洞：前两轮按暴露的API/运行消费者定向补包，没有先核对完整默认发现的外部导入；定向PASS及富依赖不能证明全量闭包。
4. 实际最小修复：获确认后仅补beautifulsoup4==4.15.0及README说明，无产品/原测试/skip策略改变。
5. 防护与真实结果：原8模块＋API六模块144项PASS；仅两文件pip check及完整1625项发现集合PASS，0失败/错误；skip单列并逐项核对可选校准的独立通过。原错误不能再由集合减少消失。
6. 同类排查：所有默认测试外部导入候选与已安装发行版集合差在安装前仅bs4必需/PIL可选，安装后只剩PIL可选；动态路径仍由真实完整unit验证，不把静态排查承诺成普遍完备。原四个gevent/gunicorn错误及API指标断言亦被完整集合保留。
7. 新增可复核预防：tests/README.md补“核对完整默认测试消费者，依赖增改后在仅两文件干净环境完整unit”的具体要求；保留audit\_unit\_import\_candidates.py及前后清单用于第三方复查，静态候选只辅助准备。正式复现依次为python -m pip install -r requirements-core.txt -r requirements-api-gates.txt、python -m pip check、python scripts/run\_test\_gates.py --gates unit --output-dir NEW\_EMPTY；原完整unit仍是实际边界，不新增通用解析器/门禁平台。

结论边界：本次已授权实现及本地3.11可执行义务完成；四版本整体未签收。3.8/3.9旧core约束、缺3.10解释器和远端Actions仍按§六阻断，生产兼容性/发布/真实后端不由本次局部结果代签。A8最终HTML/MD同步、498份HTML完整性、3918引用/0断链、术语、pending、4项索引回归、git diff --check全部退出0；起点保全审计无范围外改动，开发库只读18表保持，归档逐成员SHA回读一致；无产品字节变化，不为工具验收重启用户服务。

## 九、本轮文档验收（rev.1历史）

本轮义务：HTML→Markdown同步、双索引注册、链接与索引结构检查；仅文档差量，无业务测试和服务重启义务。2026-11-23：check\_doc\_completeness.py --check、check\_doc\_links.py --check、tests.test\_check\_doc\_completeness 均通过；HTML/MD已按生成器同步。设计批准不代表远端CI、平台审批或真实下线已验收。

源规范：[接口文档与接口下线门禁规范](../qa/api-documentation-and-retirement-gates.html)；测试边界：[测试质量与验收规范](../qa/测试质量与验收规范.html)。

[Markdown 版](api-gates-automation-design-2026-11-23.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
