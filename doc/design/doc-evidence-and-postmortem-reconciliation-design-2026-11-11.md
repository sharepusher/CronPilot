# 图片原件保全与复盘引用补齐设计

> HTML 版：[doc-evidence-and-postmortem-reconciliation-design-2026-11-11.html](doc-evidence-and-postmortem-reconciliation-design-2026-11-11.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 图片原件保全与复盘引用补齐设计

rev.1.1 · 2026-11-11 · 用户已明确确认rev.1，按D1–D4实施；D1–D4本地专项验收完成；既有版本发布阻断见末节。未commit、未发布，不改变历史计划/待验状态。

授权依据：用户明确确认“rev.1设计，按D1–D4实施”，并要求保全全部原始证据、不放宽门禁、不把历史计划或待验内容写成已完成/已发布。以下D0审查与逐项评估保留原时点，当前结果以本页§9为准。确认稿原字节保存于[approved-rev1快照](../qa/evidence/doc-debt-implementation-2026-11-11/approved-rev1.html.txt)。

## 版本记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| rev.1.1 | 2026-11-11 | 记录rev.1明确确认后的D1–D4实施、已有PNG复用来源映射、逐项结果、正反校准、CI接入及七要素复盘。rev.1原方案仍为授权基准。 |
| rev.1 | 2026-11-11 | 逐项梳理I01–I32/P01–P53；确认32个伪PNG实为JPEG；设计原件归档+等像素展示衍生图、保留计划状态的直接引用、分批/回滚/负控与验收。 |

## 交付契约矩阵

| 对象/调用方 | 身份、边界、唯一性 | 缺失/非法/失败 | 证据与验收 |
| --- | --- | --- | --- |
| 历史图片；读者/审计者 | 32次采集路径，27份唯一JPEG字节；图像内容相同不抹除来源身份；原图不作为当前运行证明。 | 真实格式必须与角色一致；来源/敏感审查不明则阻断该批，不删图、不用重拍替代。 | 原件归档每个旧路径完整保留；双SHA与RGB像素关联；规范PNG完整解码；文档图像/下载链接可达。 |
| 复盘引用；维护者/发布读者 | 53篇保持原日期/状态；本地tag包含文档不是已发布/已验收证明。 | 不存在/注释中的假引用、计划冒充交付、只出现文件名字串均不得满足语义验收。 | Release Notes独立追溯附录，53条有意义直接链接；HTML/MD同步；旧门禁不改，另加实际链接/状态保留核验。 |
| 迁移工具；执行者/CI | 只处理确认清单；只读预检、临时staging、拥有的journal；不启动应用/调度器，不连接DB/外网。 | 任何源SHA变化、容量不足、引用异常、碰撞或中断均非零；可恢复，不跨文件宣称操作系统级原子提交。 | 全量预检后才写；资产/归档先于链接，旧路径最后迁出；故障注入/重入；历史JSON、旧清单和非范围资产指纹不变。 |
| 设计交付；用户Review | /docs匿名读取；不涉及API/产品UI/认证变更，不需要产品页面Before/After。 | 本页状态始终待确认；检查未通过不改为完成。 | HTML+生成Markdown+双索引；本地浏览器和HTTP检查；本轮只读门禁仍报告32/53。 |

[问题与根因](#problem)[32项图片](#images)[53项复盘](#postmortems)[方案](#solution)[分批](#batches)[验收](#acceptance)[风险](#risks)[确认范围](#review)

## 1. 问题、代码依据与行为根因

当前实跑图片检查退出1、32条legacy错误；复盘检查退出0但53条引用告警。不是32个产品故障或53个未修复Bug。逐文件解码进一步发现：32个.png文件全部为JPEG（JFIF），不是合法PNG；目录修正后仍会被PNG签名/解码门禁拒绝，因此“只改哈希文件名”不成立。6个拒绝页路径共享一个字节内容，共27份唯一原件；初步口头计数26已纠正，以冻结清单为准。26个路径有HTML普通链接，另6个没有直接HTML链接；普通链接不属于现有图片门禁的render引用集合。

代码已读取：scripts/check\_doc\_image\_assets.py::check/collect\_references（PNG结构、所有旧目录PNG、真实img与Markdown图片）；scripts/check\_postmortem\_completeness.py::check\_release\_notes\_references（文件名/主干字串出现即不告警，缺引用仅warning）；scripts/check\_qa\_image\_migration.py::check（旧清单要求原字节SHA直接等于规范PNG，不适用于本次JPEG→PNG衍生关系）；scripts/migrate\_doc\_images.py::main（只接受PNG签名、先逐HTML写回、重建既有审查元数据、最后unlink旧文件）。不直接运行旧迁移器，它无法表达本次保全契约，且会把全仓资产纳入写入。

行为根因：截图接口返回JPEG字节，采集者按预设.png名保存；证据目录自行追加图片，没有走已有内容审查/内容寻址入口；文字链接检查通过被误当图片合规。复盘方面，新增复盘只进双索引，缺少与发布说明的配对闭环；脚本把每篇复盘都要求引用，而源规范仅明确用户可感知修复必须引用，长期仅报warning，没有逐项处置。这里保留现行较强要求，对全部53篇补有意义引用，不新增豁免、不降低退出级别或减少扫描范围。

源事实：[图片只读清单](../qa/evidence/doc-debt-design-2026-11-11/inventory.json)（全SHA/格式/尺寸/像素哈希/原引用）、[复盘只读清单](../qa/evidence/doc-debt-design-2026-11-11/postmortem-inventory.json)（全SHA/类别/评估/路径提交/本地tag）、[图片原始输出](../qa/evidence/doc-debt-design-2026-11-11/images-before.log)、[复盘原始输出](../qa/evidence/doc-debt-design-2026-11-11/postmortems-before.log)。未把复盘中历史测试数复制为本轮通过数。

## 2. 图片逐项评估（I01–I32）

四张联系表覆盖全部32项，另对原生JSON、用户列表、补全表单、执行详情作原尺寸重点检查。初审未发现明显完整Token、Cookie或已输入密码；未验证任何凭据的有效性。画面含测试账号、example.invalid邮箱、诊断ID、公开默认口令提示，不将这些自动等同真实秘密。联系表只用于初审；实施前必须对27份唯一原图逐张原尺寸复核并记录审查人/日期/结论及JFIF元数据，不提前写成已完成发布审查。本设计不新增引用旧PNG的img标签，避免增加违规。

| ID | 原件定位 | 准确性/必要性/证据限制 | 现有HTML普通链接 | 批准后修复 |
| --- | --- | --- | --- | --- |
| I01 | `doc/qa/evidence/request-id-b1-2026-11-05/local-login.png` 原SHA 79795ae1c6642df6…；真实JPEG | B1正常登录后任务中心；文件名虽称login，实际是登录后的主页；只证明当时可达。 | [request-id-b1-implementation-2026-11-05.html](../design/request-id-b1-implementation-2026-11-05.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I02 | `doc/qa/evidence/request-id-b1-p1-fix-2026-11-06/local-login.png` 原SHA 4e12ad4f30b719c8…；真实JPEG | B1最终响应补修后的主页；与I01近似但字节不同，不按外观去重。 | [request-id-b1-final-response-fix-2026-11-06.html](../design/request-id-b1-final-response-fix-2026-11-06.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I03 | `doc/qa/evidence/request-id-b2-2026-11-06/local-login.png` 原SHA 6b05d663b0eb5639…；真实JPEG | B2带查询条件返回任务中心；保存原搜索/分页上下文的可见证据。 | [request-id-b2-url-q1-2026-11-06.html](../design/request-id-b2-url-q1-2026-11-06.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I04 | `doc/qa/evidence/request-id-b2-2026-11-06/operator-allow.png` 原SHA 4771a29179b5b0e5…；真实JPEG | Operator新建任务表单；证明页面允许进入，不等于提交成功。 | [request-id-b2-url-q1-2026-11-06.html](../design/request-id-b2-url-q1-2026-11-06.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I05 | `doc/qa/evidence/request-id-b2-2026-11-06/operator-deny.png` 原SHA 723e5bce4d173391…；真实JPEG | Operator管理入口拒绝页；须与本批请求/角色记录一起解释。 | [request-id-b2-url-q1-2026-11-06.html](../design/request-id-b2-url-q1-2026-11-06.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。共享图像内容，保留独立来源。 |
| I06 | `doc/qa/evidence/request-id-b2-2026-11-06/operator-return.png` 原SHA ddabbab7b529dacb…；真实JPEG | Operator登录后的返回页；验证next回跳上下文。 | [request-id-b2-url-q1-2026-11-06.html](../design/request-id-b2-url-q1-2026-11-06.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I07 | `doc/qa/evidence/request-id-b2-2026-11-06/viewer-allow.png` 原SHA 74601c838be9cfc9…；真实JPEG | Viewer允许读取任务中心；不能据此扩大写权限。 | [request-id-b2-url-q1-2026-11-06.html](../design/request-id-b2-url-q1-2026-11-06.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I08 | `doc/qa/evidence/request-id-b2-2026-11-06/viewer-deny.png` 原SHA 723e5bce4d173391…；真实JPEG | Viewer写入口拒绝；与I05字节相同但独立来源条目保留。 | [request-id-b2-url-q1-2026-11-06.html](../design/request-id-b2-url-q1-2026-11-06.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。共享图像内容，保留独立来源。 |
| I09 | `doc/qa/evidence/request-id-b3-2026-11-06/chain-result.png` 原SHA de42967ecc767fde…；真实JPEG | B3新增结果任务列表；需与browser-validation.json和请求观察关联。 | [request-id-b3-browser-pilot-2026-11-06.html](../design/request-id-b3-browser-pilot-2026-11-06.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I10 | `doc/qa/evidence/request-id-b3-2026-11-06/lifecycle.png` 原SHA cd85878dab628bf0…；真实JPEG | 合成lifecycle测试页；明确不是生产浏览器BFCache全链路实证。 | [request-id-b3-browser-pilot-2026-11-06.html](../design/request-id-b3-browser-pilot-2026-11-06.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I11 | `doc/qa/evidence/request-id-b3-2026-11-06/local-login.png` 原SHA 1a3e8791f5f102f0…；真实JPEG | B3本地主页自证；未发现HTML直接链接，仍有历史证据价值，新增台账入口保留。 | 无HTML直接链接；不得按无引用删除 | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I12 | `doc/qa/evidence/request-id-b3-2026-11-06/native-result.png` 原SHA 6d9e1a6bd730ae71…；真实JPEG | 原生JSON响应；含诊断ID及结果URL，诊断ID不当作凭据；不改响应图内容。 | [request-id-b3-browser-pilot-2026-11-06.html](../design/request-id-b3-browser-pilot-2026-11-06.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I13 | `doc/qa/evidence/request-id-b3-2026-11-06/validation-error.png` 原SHA 09ed2ecfa17bac66…；真实JPEG | 字段校验错误表单；保留错误输入与同链上下文；不能视为成功提交。 | [request-id-b3-browser-pilot-2026-11-06.html](../design/request-id-b3-browser-pilot-2026-11-06.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I14 | `doc/qa/evidence/request-id-b3-2026-11-06/viewer-allow.png` 原SHA 03550aafe85f8900…；真实JPEG | Viewer读取新增任务列表；与I07为不同内容，不按角色名合并。 | [request-id-b3-browser-pilot-2026-11-06.html](../design/request-id-b3-browser-pilot-2026-11-06.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I15 | `doc/qa/evidence/request-id-b3-2026-11-06/viewer-deny.png` 原SHA 723e5bce4d173391…；真实JPEG | Viewer写入口拒绝；沿用共享字节，保留B3这次来源。 | [request-id-b3-browser-pilot-2026-11-06.html](../design/request-id-b3-browser-pilot-2026-11-06.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。共享图像内容，保留独立来源。 |
| I16 | `doc/qa/evidence/request-id-b4a-2026-11-09/email-confirmation.png` 原SHA 0cac3c75454c306a…；真实JPEG | 邮箱清空确认对话框；保留对话框及背景上下文，不裁剪。 | [request-id-b4a-form-rollout-2026-11-09.html](../design/request-id-b4a-form-rollout-2026-11-09.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I17 | `doc/qa/evidence/request-id-b4a-2026-11-09/group-created.png` 原SHA b8e9d15389812440…；真实JPEG | 业务组创建结果；保存独立组管理证据。 | [request-id-b4a-form-rollout-2026-11-09.html](../design/request-id-b4a-form-rollout-2026-11-09.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I18 | `doc/qa/evidence/request-id-b4a-2026-11-09/reactivation-dialog.png` 原SHA 096d82237ad0b97c…；真实JPEG | 同名用户恢复确认对话框；只证明确认前可见，不自动代表已恢复。 | [request-id-b4a-form-rollout-2026-11-09.html](../design/request-id-b4a-form-rollout-2026-11-09.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I19 | `doc/qa/evidence/request-id-b4a-2026-11-09/task-retired.png` 原SHA d21b09612425aa91…；真实JPEG | 任务下线后的列表结果；关联原始状态/请求观察。 | [request-id-b4a-form-rollout-2026-11-09.html](../design/request-id-b4a-form-rollout-2026-11-09.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I20 | `doc/qa/evidence/request-id-b4a-2026-11-09/task-updated.png` 原SHA 1dae0eb27470ca50…；真实JPEG | 任务更新后的列表；未发现HTML直接链接，新增台账入口，不删图。 | 无HTML直接链接；不得按无引用删除 | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I21 | `doc/qa/evidence/request-id-b4a-2026-11-09/user-created.png` 原SHA c09dea98853beb3c…；真实JPEG | 用户创建结果；展示example.invalid测试邮箱和公开默认密码提示，不能据此认定真实凭据泄露；实施前逐字段复审。 | [request-id-b4a-form-rollout-2026-11-09.html](../design/request-id-b4a-form-rollout-2026-11-09.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I22 | `doc/qa/evidence/request-id-b4a-2026-11-09/viewer-edit-denied.png` 原SHA 723e5bce4d173391…；真实JPEG | Viewer编辑拒绝；保持此角色/入口的来源关系，不能用相同像素替代鉴权日志。 | [request-id-b4a-form-rollout-2026-11-09.html](../design/request-id-b4a-form-rollout-2026-11-09.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。共享图像内容，保留独立来源。 |
| I23 | `doc/qa/evidence/request-id-b4b-2026-11-09/forced-exit-login.png` 原SHA 89f977f62f438f2b…；真实JPEG | 强制退出后登录页；画面未显示已输入密码；仅证明结果页可见。 | [request-id-b4b-auth-chain-2026-11-09.html](../design/request-id-b4b-auth-chain-2026-11-09.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I24 | `doc/qa/evidence/request-id-b4b-2026-11-09/profile-completed.png` 原SHA c65ed88c8c6fa60f…；真实JPEG | 个人信息补全后的任务中心；与强制补全页一起保留。 | [request-id-b4b-auth-chain-2026-11-09.html](../design/request-id-b4b-auth-chain-2026-11-09.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I25 | `doc/qa/evidence/request-id-b4b-2026-11-09/profile-gate.png` 原SHA f538f049755d2ae7…；真实JPEG | 强制补全表单；example.invalid测试邮箱；保持当时fixture身份。 | [request-id-b4b-auth-chain-2026-11-09.html](../design/request-id-b4b-auth-chain-2026-11-09.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I26 | `doc/qa/evidence/request-id-b4b-2026-11-09/profile-saved.png` 原SHA a0444f67055c900f…；真实JPEG | 资料保存结果；测试邮箱及测试昵称；不改为当前账号数据。 | [request-id-b4b-auth-chain-2026-11-09.html](../design/request-id-b4b-auth-chain-2026-11-09.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I27 | `doc/qa/evidence/request-id-b4b-2026-11-09/viewer-denied.png` 原SHA 723e5bce4d173391…；真实JPEG | Viewer拒绝页；保留认证批次原始来源。 | [request-id-b4b-auth-chain-2026-11-09.html](../design/request-id-b4b-auth-chain-2026-11-09.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。共享图像内容，保留独立来源。 |
| I28 | `doc/qa/evidence/request-id-b5a-2026-11-10/detail-result.png` 原SHA 14c320cb524e52d4…；真实JPEG | 手动执行详情结果；画面为HTTP503与未确认发送，是场景结果而非待删除失败截图；测试URL不替换。 | 无HTML直接链接；不得按无引用删除 | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I29 | `doc/qa/evidence/request-id-b5a-2026-11-10/list-result.png` 原SHA f8863dca41aca62e…；真实JPEG | 任务列表手动执行反馈；未发现HTML直接链接，保留结果toast和任务上下文。 | 无HTML直接链接；不得按无引用删除 | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I30 | `doc/qa/evidence/request-id-b5a-2026-11-10/scope-denied.png` 原SHA 723e5bce4d173391…；真实JPEG | Scope拒绝页；保留本批角色/请求来源，即使与其他拒绝页字节相同。 | 无HTML直接链接；不得按无引用删除 | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。共享图像内容，保留独立来源。 |
| I31 | `doc/qa/evidence/request-id-b5a-2026-11-10/viewer-list.png` 原SHA 8021624fc07dcca8…；真实JPEG | Viewer只读列表；未发现HTML直接链接，补可发现台账。 | 无HTML直接链接；不得按无引用删除 | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |
| I32 | `doc/qa/evidence/request-id-p2-fix-2026-11-06/current-status.png` 原SHA 6925c84af4fefac4…；真实JPEG | 当时交付状态文档截图；是历史状态快照，不能重拍成当前状态或据此宣布后续批次完成。 | [request-id-p2-guard-status-fix-2026-11-06.html](../design/request-id-p2-guard-status-fix-2026-11-06.html) | 原字节归档 + 解码像素等价PNG；原件与衍生件双SHA。 |

## 3. 复盘逐项评估（P01–P53）

逐篇读取源HTML并结合生成Markdown的定位/修复/测试/状态；不是按文件名猜功能或日期猜版本。按主题分组：安全与数据12篇；测试与验收11篇；设计与文档9篇；观测与生命周期12篇；编辑与审批9篇。既有文档在本地tag中的可达性只记录来源定位，不用于宣称GitHub Release已发布。尤其P02仍有计划状态；P32有MySQL待验限定；P34/P38只修设计；P41有前后状态冲突；P44为U1时点；P49未实跑远端Actions；P51只含用户编辑。

| ID | 源复盘/主题 | 合理性、准确性与状态限制 | 修复位置/文案决策 | 来源定位限制 |
| --- | --- | --- | --- | --- |
| P01 | [DNS失败默认拒绝及配置死键补线](../postmortem/2026-08-SEC6-SSRF-dns-fail-open.html) 安全与数据 | 历史安全修复，含后续配置补线；不把旧逃生开关描述为当前放行建议。 | 独立追溯附录 / 安全与数据；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 3b8efb3；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P02 | [认证fixture失败与后续修复计划](../postmortem/2026-09-B1认证夹具复盘与修复计划.html) 测试与验收 | 文首Review未通过/计划待执行，末尾仅15项定向实施；必须以历史计划引用，禁止改写为全量完成。 | 独立追溯附录 / 测试与验收；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 c4a92ea；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P03 | [MySQL任务引用列BIGINT迁移](../postmortem/2026-09-MySQL任务ID关联列类型修复.html) 安全与数据 | 与主键迁移主题相关；源码宣称专项通过，不外推真实MySQL全场景验收。 | 独立追溯附录 / 安全与数据；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 bed58fd；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P04 | [URL解析对象被ORM静态门禁误判](../postmortem/2026-09-ORM-legacy-urlsplit误报修复.html) 测试与验收 | 历史AST语义误报修复；不是允许绕过ORM规则，保留合法/非法对照。 | 独立追溯附录 / 测试与验收；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 7e5234a；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P05 | [Session及模型装配fixture契约](../postmortem/2026-09-P1测试夹具认证契约漂移.html) 测试与验收 | 只修测试用户、版本和模型加载；不描述为生产鉴权策略变更。 | 独立追溯附录 / 测试与验收；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 c4a92ea；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P06 | [含fragment的触发URL签名与记录一致性](../postmortem/2026-09-P2触发URL签名与记录不一致.html) 安全与数据 | 保留重复参数、fragment排除和脱敏边界；关联URL构造修复。 | 独立追溯附录 / 安全与数据；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 c4a92ea；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P07 | [PinnedIPAdapter区分HTTP与HTTPS参数](../postmortem/2026-09-PinnedIPAdapter-HTTP协议参数错误.html) 安全与数据 | 协议参数修复；不得改写为放宽TLS证书校验或依赖升级。 | 独立追溯附录 / 安全与数据；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 4d8f2ac；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P08 | [子设计页面对比偏离父Demo](../postmortem/2026-09-R3-C设计偏离原方案DemoUI.html) 设计与文档 | 只记录设计交付纠偏，明确父Demo节号；不声称新UI已发布。 | 独立追溯附录 / 设计与文档；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 eeb1a7e；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P09 | [执行详情消费HTTP语义标签](../postmortem/2026-09-RunInspector-http状态标签未消费修复.html) 观测与生命周期 | Presenter有值而模板未消费；对应页面展示修复，不改API结果。 | 独立追溯附录 / 观测与生命周期；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 7e5234a；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P10 | [执行详情raw事件内容暴露与角色边界](../postmortem/2026-09-RunInspector-raw-detail与时间线顺序.html) 安全与数据 | 移除raw detail并调整诊断顺序；三角色摘要边界须保留。 | 独立追溯附录 / 安全与数据；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 eeb1a7e；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P11 | [内外网DNS与固定IP请求边界](../postmortem/2026-09-SSRF内外网区域校验修复.html) 安全与数据 | 历史方案已调整，不能重新引入应用侧域名白名单或自动重定向。 | 独立追溯附录 / 安全与数据；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 bed58fd；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P12 | [方案与页面对比分离](../postmortem/2026-09-UX设计方案与页面对比拆分.html) 设计与文档 | 设计源组织问题；仅引用规范治理事实，不声称产品能力发布。 | 独立追溯附录 / 设计与文档；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 e073224；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P13 | [旧Session缺版本键fail-open及一次性迁移](../postmortem/2026-09-auth-version-session-failopen.html) 安全与数据 | 缺键拒绝、版本错配和bump幂等三个独立语义；不得合写成一般停用测试。 | 独立追溯附录 / 安全与数据；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 af34ac0；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P14 | [相对时间测试依赖真实时钟](../postmortem/2026-09-dashboard-relative-time-test-determinism.html) 测试与验收 | 时间注入用于确定性，生产默认时间语义不变。 | 独立追溯附录 / 测试与验收；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 e073224；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P15 | [执行详情URL展示脱敏](../postmortem/2026-09-execution-detail-url-redaction.html) 安全与数据 | 只读展示与角色矩阵修复；不描述为删除或清洗历史业务数据。 | 独立追溯附录 / 安全与数据；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 e073224；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P16 | [回归门禁与无应用上下文日志](../postmortem/2026-09-regression-gate-cleanup.html) 测试与验收 | 混合静态门禁/基础设施日志修复；不称业务安全策略升级。 | 独立追溯附录 / 测试与验收；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 e073224；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P17 | [任务详情秒字段展示丢失](../postmortem/2026-09-task-detail-seconds-display.html) 观测与生命周期 | 只改表达式展示，不改变调度频率。 | 独立追溯附录 / 观测与生命周期；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 e073224；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P18 | [触发模型术语与技术标识符边界](../postmortem/2026-09-trigger-terminology-cleanup.html) 测试与验收 | 保留历史发布文案/兼容值语义；只引用历史治理，不按现用词覆盖证据。 | 独立追溯附录 / 测试与验收；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 1ab3602；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P19 | [下次执行展示与APScheduler同源](../postmortem/2026-09-下次执行相对时间误显示.html) 观测与生命周期 | 修正next/overdue/有效表达式的计算口径，不宣称修改注册频率。 | 独立追溯附录 / 观测与生命周期；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 a564bfb；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P20 | [关注面板误纳入下线任务](../postmortem/2026-09-任务中心下线异常任务Bug修复复盘.html) 观测与生命周期 | 仅过滤面板，历史健康和执行记录继续保留。 | 独立追溯附录 / 观测与生命周期；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 4877419；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P21 | [链路日志异常、签名落库、序列化与旧文案兼容](../postmortem/2026-09-任务链路日志Bug修复复盘.html) 安全与数据 | 源文档标题为三个Bug，但正文含第4项及后续设计复盘；引用摘要必须覆盖新增项，不能按标题漏评。 | 独立追溯附录 / 安全与数据；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 4ffcec8；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P22 | [停用用户同名恢复保留身份与日志](../postmortem/2026-09-停用用户同名恢复.html) 安全与数据 | 同一用户覆盖启用而非删建；认证版本迁移由独立复盘解释。 | 独立追溯附录 / 安全与数据；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 af34ac0；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P23 | [未达失败阈值误标健康](../postmortem/2026-09-健康度未满阈值误标健康.html) 观测与生命周期 | 包含新写入、历史显示兜底与启动校正；不只补badge说明。 | 独立追溯附录 / 观测与生命周期；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 e073224；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P24 | [任何主体均不可停用种子admin](../postmortem/2026-09-全局管理员可停用种子账号.html) 安全与数据 | 服务双入口、视图和UI都涉及；不把scope bypass当豁免。 | 独立追溯附录 / 安全与数据；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 af34ac0；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P25 | [传输状态新值与未知值兜底](../postmortem/2026-09-执行侧观测R1状态兜底修复.html) 观测与生命周期 | 覆盖未知状态显示；不推断请求已发送。 | 独立追溯附录 / 观测与生命周期；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 d6509c5；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P26 | [网络异常矩阵的保守传输语义](../postmortem/2026-09-执行侧观测R2异常矩阵修复.html) 观测与生命周期 | 宽泛ConnectionError/SSLError不证明未建立连接；有无response须区分。 | 独立追溯附录 / 观测与生命周期；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 700ec94；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P27 | [已发起与已收到响应的独立判定](../postmortem/2026-09-执行侧观测sent状态判定修复.html) 观测与生命周期 | 保留历史sent兼容；先响应后已发起的展示优先级。 | 独立追溯附录 / 观测与生命周期；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 bed58fd；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P28 | [失败前后传输状态误导](../postmortem/2026-09-执行侧观测传输状态误导修复.html) 观测与生命周期 | 是先前修复记录；其中异常分类已被P26进一步细化，不能将早期映射当最终权威。 | 独立追溯附录 / 观测与生命周期；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 7e5234a；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P29 | [外层fatal异常丢失执行阶段](../postmortem/2026-09-执行侧观测外层fatal阶段映射修复.html) 观测与生命周期 | 按记录/请求/响应边界保守映射；不靠默认状态假定未发送。 | 独立追溯附录 / 观测与生命周期；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 7e5234a；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P30 | [执行失败阶段与HTTP响应分类](../postmortem/2026-09-执行失败分类与HTTP响应语义.html) 观测与生命周期 | 包含持久化字段与历史回填；与后续P25–P29组合引用，保留各自范围。 | 独立追溯附录 / 观测与生命周期；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 46d44b8；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P31 | [pending/running展示与进行中筛选](../postmortem/2026-09-执行记录pending误标未知.html) 观测与生命周期 | 徽章、筛选解析和查询白名单同时涉及，不只补静态文案。 | 独立追溯附录 / 观测与生命周期；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 eeb1a7e；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P32 | [进程内ID生成器退役与数据库自增](../postmortem/2026-09-数据库自增ID生成器下线.html) 安全与数据 | 源状态已实施但待MySQL复验；本地tag包含文档不等于验收已补，保留该限定。 | 独立追溯附录 / 安全与数据；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 0e1cc41；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P33 | [索引标签损坏与条目丢失](../postmortem/2026-09-文档索引结构损坏与登记丢失.html) 设计与文档 | 索引结构/双索引登记事故；引用工程治理附录，不混进功能变更。 | 独立追溯附录 / 设计与文档；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 8395303；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P34 | [统一错误处理设计的兼容与事务语义修订](../postmortem/2026-09-统一错误处理P0设计契约修订.html) 设计与文档 | 源明确未改应用实现，后续测试是计划；禁止借引用宣布新状态机已实现。 | 独立追溯附录 / 设计与文档；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 453110d；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P35 | [统一错误处理方案交付契约失误](../postmortem/2026-09-统一错误处理方案文档交付失误深度复盘.html) 设计与文档 | 仅设计与交付流程复盘，关闭条件不能按文件存在自动判完成。 | 独立追溯附录 / 设计与文档；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 453110d；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P36 | [设计附属Demo未入库](../postmortem/2026-09-设计Demo未入库丢失.html) 设计与文档 | 补文档与防丢纪律；不删除现有源来避门禁。 | 独立追溯附录 / 设计与文档；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 e073224；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P37 | [评估落点与已交付状态漂移](../postmortem/2026-09-评估交付格式与测试状态漂移.html) 设计与文档 | 源保留当时测试失败和待修复状态；不能用当前绿测改写历史。 | 独立追溯附录 / 设计与文档；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 c4a92ea；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P38 | [误解用户指定的Demo节号](../postmortem/2026-09-误把Demo-C当成-B.html) 设计与文档 | 源只新建设计并暂停另一设计，确认前未改app；引用为设计纠偏。 | 独立追溯附录 / 设计与文档；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 eeb1a7e；包含该提交的本地tag：v4.1.0, v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P39 | [七状态浏览器验收与锁成本文案](../postmortem/2026-10-RBAC七状态浏览器验收与锁成本校准.html) 测试与验收 | 未改生产锁释放或页面终态；验证工具和成本表述修复。 | 独立追溯附录 / 测试与验收；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 c727146；包含该提交的本地tag：v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P40 | [原始签名快照回显与MySQL验收库保护](../postmortem/2026-10-RBAC两项P1快照回显与验收库隔离.html) 编辑与审批 | 产品确认链与脚本隔离两问题并列，不能只写资料修改功能。 | 独立追溯附录 / 编辑与审批；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 0e31f8f；包含该提交的本地tag：v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P41 | [组DOM比较与审计整条版本契约](../postmortem/2026-10-RBAC两项P2组选择与审计契约回退.html) 编辑与审批 | 原文§6.1说R5后续已修，末段仍称待修，存在历史状态冲突；引用标注本篇P2范围，R5以P46为后续依据，不重写历史原文。 | 独立追溯附录 / 编辑与审批；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 0e31f8f；包含该提交的本地tag：v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P42 | [批量审批ID规范化与首写前拒绝](../postmortem/2026-10-RBAC批量审批请求ID规范化缺失.html) 编辑与审批 | 重复ID、非法token两类负例；无证据时不凭日期分配到4.1.1已发布修复。 | 独立追溯附录 / 编辑与审批；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 e2ec4a1；包含该提交的本地tag：v4.1.1, v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P43 | [用户编辑无变更留页与原生确认回退](../postmortem/2026-10-RBAC用户编辑U3前端回退与审计展示.html) 编辑与审批 | 审计初版reader后由P41收紧；引用按前后顺序，不保留partial作为当前能力。 | 独立追溯附录 / 编辑与审批；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 c727146；包含该提交的本地tag：v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P44 | [用户编辑意图快照与空意图短路](../postmortem/2026-10-RBAC用户编辑写前意图缺失.html) 编辑与审批 | 源只确认U1，U2在当时待确认；后续事务以P45为准，不能把U1称并发保护。 | 独立追溯附录 / 编辑与审批；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 c727146；包含该提交的本地tag：v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P45 | [用户编辑写边界并发与成功审计同事务](../postmortem/2026-10-RBAC用户编辑并发覆盖与审计分裂.html) 编辑与审批 | 真实授权、三方比较及失败回显不污染ORM；后续SQLite保护另见P51。 | 独立追溯附录 / 编辑与审批；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 c727146；包含该提交的本地tag：v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P46 | [可编辑范围投影与范围外组保留](../postmortem/2026-10-RBAC用户编辑范围外组误删.html) 编辑与审批 | 源注明尚未commit；引用说明历史实施状态，不伪造发布状态或删除外组。 | 独立追溯附录 / 编辑与审批；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 0e31f8f；包含该提交的本地tag：v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P47 | [锁释放须在请求清理前观察](../postmortem/2026-10-RBAC锁释放验收观察边界.html) 测试与验收 | 只修验收工具；必须保留持锁/释放负控，不能称生产锁协议修改。 | 独立追溯附录 / 测试与验收；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 c727146；包含该提交的本地tag：v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P48 | [任务原样保存的零有效副作用](../postmortem/2026-10-任务编辑无变更保存副作用.html) 编辑与审批 | 涵盖Web/API/直接服务及浏览器待提交标签，不能仅按请求成功计验收。 | 独立追溯附录 / 编辑与审批；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 0e31f8f；包含该提交的本地tag：v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P49 | [发布工作流权限、来源和上传后验证](../postmortem/2026-10-发布工作流安全加固复盘.html) 测试与验收 | 本地静态/脚本验证与远端Actions运行分开，源明确未伪造远端执行。 | 独立追溯附录 / 测试与验收；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 061f73f；包含该提交的本地tag：v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P50 | [把历史发布阻断误当当前风险](../postmortem/2026-10-发布治理评估时态误判.html) 设计与文档 | 文档时态修正；必须核对本地tag与版本门禁，不能反向恢复旧阻断结论。 | 独立追溯附录 / 设计与文档；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 061f73f；包含该提交的本地tag：v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P51 | [SQLite用户编辑保存边界原子保护](../postmortem/2026-11-SQLite用户编辑保存边界原子保护.html) 编辑与审批 | 仅用户编辑，源明确未发布、任务子项未纳入；不外推全仓并发安全。 | 独立追溯附录 / 编辑与审批；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 c727146；包含该提交的本地tag：v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P52 | [任务编辑基线工具仍期待旧副作用](../postmortem/2026-11-任务编辑基线工具语义漂移.html) 测试与验收 | 旧脚本按字节归档，新增当前契约runner；不删除旧证据或将旧日志改绿。 | 独立追溯附录 / 测试与验收；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 0e31f8f；包含该提交的本地tag：v4.2.0。仅定位依据，不证明实际发布/当前验收。 |
| P53 | [术语门禁区分业务文案与冻结诊断](../postmortem/2026-11-术语门禁分类与历史证据边界.html) 测试与验收 | 例外须精确到对象和字段；本设计不修改此门禁及冻结JSON。 | 独立追溯附录 / 测试与验收；有意义的直接HTML链接，保留状态限定。 | 文档最近路径提交 0e31f8f；包含该提交的本地tag：v4.2.0。仅定位依据，不证明实际发布/当前验收。 |

## 4. 修复方案与明确范围

### 4.1 原件保全与展示衍生件分别建模

推荐：在doc/qa/evidence/request-id-image-preservation-2026-11-11/originals.tar中保存32个原始路径成员和原始字节，真实内容为JPEG；每个成员原SHA与冻结清单一致。归档不解包执行、不包含脚本、软链、绝对路径或越界成员。名称中.png只作为历史事实保留在归档成员名中；清单明确真实MIME，绝不把它标成PNG。归档作为明确的历史原件载体，附直接下载及成员台账，不伪装成图片或藏入忽略目录；正常clone应可验证全部原件。

由原JPEG完整解码后生成PNG展示衍生件，不裁剪、不重拍、不改文字/颜色/尺寸，不再编码为有损JPEG；衍生PNG与原JPEG解码后的RGB逐字节相等。JPEG原始字节与PNG字节必然不同，必须分别记录original\_sha256、derived\_sha256和decoded\_rgb\_sha256，禁止谎称“迁移前后文件SHA相同”。相同原件共享一个PNG，但32次来源路径/批次/角色及归档成员都保留；是否不同原件恰好产生相同PNG以实际结果为准，不把预估27写死为最终资产数。

manifest只合并新增规范PNG，既有211条资产逐条保持审查日期、来源、引用及字节；新条目记录真实当前审查日期、来源文档、原路径集合、原件归档与双SHA的衍生关系。referenced\_by沿用现有“img渲染引用”的语义，普通a链接另记linked\_by，不能把两者混在一起导致门禁失配。未链接的I11/I20/I28–I31通过新迁移台账提供可发现入口，历史作者漏挂链接不是删图理由。跨文档引用改HTML href/src并生成MD，禁止全局字符串替换历史JSON/原始日志。

旧路径最终迁出活跃doc树是目录整改，不销毁证据：先归档全部32个原件并逐项回读验SHA，再写PNG/映射，再验证引用，最后迁出旧路径。每次旧路径处理前，在doc/\_pending\_sync/已合并补丁记录.md登记原路径、归档成员、原SHA、目标PNG及理由。禁止用软链、改后缀藏文件、gitignore、移出扫描范围或只保留SHA代替原件。若发现敏感内容或来源不明，暂停该批并保持现场，不能沿用旧方案的删图例外；另补安全保管/脱敏设计交用户确认。

备选方案评估：仅按原SHA重命名为.png，32项均被现有PNG校验函数以invalid PNG signature拒绝，见[只读运行证据](../qa/evidence/doc-debt-design-2026-11-11/format-probe.json)；只转PNG却不保留原JPEG会丢失原件字节，不符合用户保全要求；改现有门禁接纳JPEG需扩展既有资产格式契约，本轮不选；把旧文件改后缀留在旁路目录只是绕过legacy扫描，也不采用。推荐的公开原件归档必须由新增补充校验逐成员核验、提供可恢复入口并进入CI，不能只靠“打包后旧扫描看不见”。

### 4.2 53篇全部直接引用，不伪造版本或完成状态

在RELEASE\_NOTES.md新增独立“Historical corrective-review references”追溯附录，按上述五主题分组；对应doc/RELEASE\_NOTES.html同步，并生成其MD。附录明确：本次只是2026-11-11引用补登，不代表新功能、新发布、重新验证或所有源计划已完成。每条使用专业英文的有意义主题标签和实际HTML链接，必要的限制紧随条目，全部53篇一一对应。产品已有变更摘要保持原文，附录是补充来源导航，历史版本内容/日期/tag保持不变；不把53条笼统塞进4.2.0的What changed，不用注释或隐藏文本凑文件名字串。

现有检查器逐字节不改，验收要求53条告警消失而不是只看退出0。另以结构化实链检查核对这些引用在根MD和HTML/生成MD中都真实可点击、目标存在，不处于code/comment；缺任一条则补充校验非零。P02/P32/P34/P38/P41/P44/P46/P47/P49/P51等状态限制按本节逐项表保留；不通过本轮引用补齐宣告历史业务修复已重新验收。

### 4.3 有界工具与新增防护（确认后才编写）

拟新增scripts/reconcile\_request\_id\_images.py：只接受本次冻结清单，默认dry-run；先校验源SHA、文件头/解码、引用、目录/磁盘和现有manifest，再在自有临时目录stage归档/PNG/文档。应用时记录journal，严格核对每个目标旧SHA；不覆盖并发修改。先发布资产和原件归档，再发布文档/manifest，全部通过后迁出旧路径；中断允许暂时重复原件并使门禁保持失败，绝不产生“通过但丢证据”。重入仅在journal和清单匹配时继续，冲突则停止。跨文件没有天然原子性，故需恢复测试和可重入协议，不使用空泛“原子迁移”承诺。

拟新增scripts/check\_doc\_debt\_reconciliation.py及tests/test\_doc\_debt\_reconciliation.py，对本次85项做补充校验：全部原件归档成员、原SHA/真实格式/长度、PNG真实解码/尺寸/像素哈希、旧→新映射一一覆盖、旧路径/旧实链零残留、全部53篇可点击引用/限制清单，以及旧清单/原日志指纹保持。新校验不替换既有图片/链接/复盘门禁；.github/workflows/doc-completeness.yml只新增补充执行步骤，原步骤与原失败语义保持。既有2026-11-03 PNG等字节迁移清单与checker继续原样运行，不能改它的预期去适配本次JPEG衍生。补充校验需Pillow时声明为文档治理专用依赖，CI显式准备；缺少时ERROR非零，不以skip计通过，不改变产品依赖pin。

### 4.4 排除项

不改app、数据库、调度、产品UI、业务授权/API；不发布/移动tag/改Git历史；不批量修53篇正文、不删除原始日志/JSON/截图/复盘、不把历史失败改绿；不直接运行旧全仓迁移器；不追加目录白名单、关闭图片检查或把复盘缺引用排除；不自动推进测试治理B3–B5。新增脚本/测试/CI与规范预防说明均在确认后才实施。

## 5. 分批、依赖与停止条件

| 批次 | 动作 | 完成与停止条件 |
| --- | --- | --- |
| D0（本轮） | 只读核对85项、冻结源指纹、设计/双格式/索引/可达验证。 | 待用户确认；32/53仍存在是预期，禁止标为已修。 |
| D1（确认后） | 27唯一原件原尺寸内容/元数据复审；编写有界dry-run与原件/衍生件校验、失败恢复测试；暂存试迁移。 | 敏感/来源不明/源指纹变化停止；不写活跃文档，不自动扩大清单。 |
| D2 | 32原件归档保全、PNG衍生、映射和HTML/MD链接、旧路径迁出；旧对象不缺失。 | 原件32/32回读、像素等价、旧门禁与新校验均通过；中断不得清理现场。 |
| D3 | 按逐项表补53篇直接引用，专业英文附录及双格式同步。 | 53/53可点击，计划/待验限制保留，现行复盘告警零；没有更改任何历史修复/发布事实。 |
| D4 | 增量CI防护、同类排查、七要素复盘、浏览器验收、终验与交付记录。 | 源码/门禁指纹和证据闭包；不替历史产品重验背书；用户要求后再commit。 |

## 6. 验收、负控与复盘安排

**历史说明：**下段“本轮已做”及原设计验收命令是D0确认前记录，32/53是当时基线，未运行/未归档是当时事实；现已执行的D1–D4以§9及其原始日志为准。

**本轮已做：**只读重跑两门禁仍为32错误/53告警；全部32文件完整解码为JPEG并提取原SHA/尺寸/像素SHA；逐篇读取53份源HTML，记录路径提交及本地tag；未生成PNG衍生件或原件归档，未迁移或改引用。设计文档的双格式/索引/链接/浏览器终验记录将在本节末补记。

**确认后验收必须全部满足：**32条路径在archive中逐一可恢复原字节（包括6个相同字节但来源不同的条目）；无额外/遗漏/歧义/越界成员；每个PNG与对应原JPEG完整解码像素一致；PNG真实结构、manifest/MIME/来源和引用一致；全部85项都有终态PASS且不靠skip，原始输出/53源复盘/既有资产/旧迁移清单指纹保持；普通下载链接和img自然尺寸分别验证。

```
# 确认后实施验收：现有命令，当前并未声称已通过
.venv-py311/bin/python scripts/check_doc_image_assets.py --check
.venv-py311/bin/python scripts/check_qa_image_migration.py
.venv-py311/bin/python scripts/check_postmortem_completeness.py --check
.venv-py311/bin/python scripts/check_doc_completeness.py --check
.venv-py311/bin/python scripts/check_doc_links.py --check
.venv-py311/bin/python scripts/html_docs_to_markdown.py --check
.venv-py311/bin/python -m unittest tests.test_doc_image_assets tests.test_qa_image_migration tests.test_check_doc_completeness tests.test_release_asset tests.test_version_consistency -v
.venv-py311/bin/ruff check app/
git diff --check
# planned：下列入口需确认后新增，目前不存在，不可当成已执行
.venv-py311/bin/python scripts/check_doc_debt_reconciliation.py --check
.venv-py311/bin/python -m unittest tests.test_doc_debt_reconciliation -v
```

补充负控至少覆盖：原件缺1/换字节/多1/重复成员/路径越界；错MIME、尺寸/RGB像素改变、原件SHA冒充衍生SHA；7类中断点（归档、资产、manifest、HTML、MD、旧路径迁出中途、最终汇总）与重入；缺1映射、修改既有审查元数据；href/Markdown旧链接、未链接原件被遗漏；53篇少1/注释假引用/断链/重复掩盖缺项；计划条目误标shipped或把远端未验写为通过；故意破坏旧门禁禁止项必须仍失败。负控预期失败与真实环境错误分开。

浏览器：实施后逐一打开32个规范目标链接并核对自然尺寸/内容；至少核查普通href跳转、6份无直接引用证据的台账入口、共享图的不同来源、JPEG原件归档下载可用，以及53篇附录可跳转。保留每张历史图原画面，不重拍作为迁移替代；新增验证截图也按规范PNG真实编码与审查入库。发布包按当前构建器/独立校验器做受影响回归，证明原件archive和规范PNG均未误入安装包；不拿未提交工作树冒充tag构建，不需为纯文档治理重启调度服务。

实施同批在本设计新增七要素复盘：定位（采集格式/引用闭环）、行为根因、测试漏洞、实际修复、防护正反控、同类排查（其他格式与a/img、计划状态）、预防方案及路径。预防需可重现：本次原件/衍生件与53篇实链补充门禁进入CI；截图采集流程核对真实编码；新增复盘在独立追溯附录登记，与是否功能发布分开。本轮未执行修复，不编造“已修复”的复盘结论。

## 7. 风险、兼容性与恢复

- 原件归档公开前需完成27份原尺寸复审；联系表初审不能替代。敏感命中则保持证据并停批，不利用打包隐藏秘密，也不套用旧方案删图许可。
- JPEG→PNG增加体积且字节SHA改变；原件archive保证取证，像素比较保证展示，二者不能互相替代。记录解码器版本，跨平台像素差异视为待查，不放宽为肉眼近似。
- 外部旧图片深链会变化；完整旧路径→archive member→新PNG映射与说明保留。普通文档链接全部迁移，不伪造兼容软链，也不将诊断日志中的旧名字批量替换。
- 新增追溯附录可能变长；按五主题有意义分组，用明确的“历史补登、非发布声明”降低误解；不能只为字符串匹配凑53个文件名。已发布条目不覆盖修改。
- 工作树有其他未提交业务变更；应用前逐目标比SHA，任何冲突停止，禁止reset/checkout覆盖。已确认批次之外不动。
- 恢复不等于销毁新证据：按journal恢复本轮覆盖的文档/manifest字节，原件archive与PNG保留在本轮拥有的暂存空间，核验32原件后才能恢复旧路径。中断现场不自动清理；不回滚他人工作，不重写tag。

## 8. 供确认的具体决策（历史确认范围，现已获明确授权）

请确认本rev.1后按D1→D4实施：①原JPEG全部原字节归档保全，另建像素等价PNG展示资产及完整双SHA/来源映射；②53篇全部在独立历史追溯附录真实引用，保留各篇计划/待验限定，不猜发布版本；③现有门禁一字不改，新增原件保全/实际链接/状态限制的补充校验与CI；④同批复盘和验证。确认不包含删除证据、放宽门禁、改产品实现或执行发布。若要求补充，补齐后仍等待再次明确确认。

**本轮设计自证：**双格式同步、440份HTML登记、全仓文档引用零断链、4项索引测试、术语、pending-sync与git diff --check通过；HTML/MD本地HTTP均200，CUA实际打开并确认待确认状态及两张逐项表。保护指纹检查显示原图、53篇复盘及MD、既有211规范资产/manifest、旧证据和产品/工具/CI均未变化。图片门禁仍退出1且32条错误集合不变，复盘门禁仍退出0且53条告警不变。这是设计阶段结果，不是修复已通过。原始命令输出见[设计终验记录](../qa/evidence/doc-debt-design-2026-11-11/design-validation.json)；原图格式负控见format-probe.json。文档无需登录，打开本页#images/#postmortems应分别看到32/53项，#review列明确认范围；原服务保持运行，未重启调度器。

## 9. D1–D4实施、复盘与当前验收（rev.1.1）

**完成范围：**仅本设计授权的原件保全、展示迁移、53篇引用与防护验证；不是测试治理B3–B5整体交付，也不是历史功能重新验收。

| 批次 | 实际结果 | 原始证据 |
| --- | --- | --- |
| D1 | 27份唯一原图完成原尺寸/元数据复核，32个来源逐项登记。未发现明显完整凭据；未检验凭据有效性。 | [内容审查](../qa/evidence/doc-debt-implementation-2026-11-11/content-review.json) |
| D2 | 32/32原始成员字节可恢复；27/27规范展示内容，26新增、1复用；32项像素/原路径映射通过；原211条资产审查与引用原样保留。旧活跃路径迁出前已登记补丁记录。 | [逐项台账](../qa/request-id-image-preservation-2026-11-11.html) · [完整原件归档](../qa/evidence/request-id-image-preservation-2026-11-11/originals.tar) · [双SHA映射](../qa/evidence/request-id-image-preservation-2026-11-11/mapping.json) |
| D3 | 53/53真实引用；独立历史附录，原发布说明文字不变；53篇源HTML/MD原字节不变。计划、待验、未发布及仅设计/工具的限定未改为完成。 | [实际追溯附录](../RELEASE_NOTES.html#historical-corrective-review-references) · [逐项引用与限定](../qa/evidence/doc-debt-implementation-2026-11-11/citation-policy.json) |
| D4 | 补充校验、20项正反/恢复测试、CI配置、浏览器85个目标与原件下载、独立包边界验证、保护指纹和七要素复盘。 | [85项逐项结果](../qa/evidence/doc-debt-implementation-2026-11-11/item-results.json) · [保护边界](../qa/evidence/doc-debt-implementation-2026-11-11/scope-and-preservation.json) |

### 9.1 七要素复盘

| 要素 | 定位、因果与落地 |
| --- | --- |
| Bug定位 | I01–I32采集原件实际为JPEG却标为.png，未进入规范资产链；P01–P53缺发布说明直接引用。另有工具准备阶段的重复资产假设与包快照目录遗漏。 |
| 行为根因 | 采集按目标后缀命名而未验证返回编码；新增证据按批次旁路落盘，链接可达被误当资产合规。复盘只登记索引，warning退出0缺少引用闭环；初始工具夹具没有模拟既有同像素PNG与README的规则目录依赖。 |
| 测试漏洞 | 原门禁没有覆盖原件→衍生件关系；只有文件名字串出现就能消掉引用告警，不能证明实链/状态准确。CLI入口在末轮Review补齐冻结清单哈希核对，修改清单时应在暂存前拒绝；命令级反例已补入。初版MIME测试还期待特定异常，但检查器已通过哈希拒绝；已改为同步新哈希/路径/manifest后再测像素与格式，避免无关条件掩盖目标分支。 |
| 修复 | 全部32份原件按原路径成员保存在公开originals.tar，逐个原SHA回读；27种规范PNG中26种新增、1种复用既有资产。复用通过manifest顶层preservation\_aliases保存6个来源，旧211条资产完全不改。53篇进入独立追溯附录，10条原因特异历史限定及两条总声明保留。旧门禁源码不改。 |
| 防护测试 | 20个新方法覆盖缺件/多件/重复/越界/软链/字节变化、格式/尺寸/像素变化、假引用、限制丢失、源文档改写、未审/空间不足/并发修改与7类中断重入；52项相关回归通过且零跳过。真实CLI缺Pillow返回1，不得以skip或PASS替代。 |
| 同类排查 | 全仓图片/链接/索引和旧PNG迁移门禁同时运行；旧211条元数据和字节、53篇源HTML/MD、历史失败输出与旧清单均校验不变。包夹具第一次遗漏.cursor/rules被独立校验器拒绝后补齐真实来源，未放宽allowlist或断链检查。未重拍历史画面、未改变历史业务状态。 |
| 预防方案与落地 | 新增scripts/check\_doc\_debt\_reconciliation.py：冻结清单、原件成员、像素映射、可见实链及历史限定；新增tests/test\_doc\_debt\_reconciliation.py；doc-completeness CI在保留原步骤基础上安装专用工具依赖并运行新检查/校准。AGENTS快速命令、QA规范与依赖RFC同步；可用下列命令第三方复现，不依赖“加强Review”口号。 |

### 9.2 实际验证与严格边界

```
.venv-py311/bin/python scripts/check_doc_debt_reconciliation.py --check
# PASS:32 original occurrences preserved;32 pixel-equivalent mappings;53 historical references
.venv-py311/bin/python scripts/check_doc_image_assets.py --check
# documentation image asset check passed
.venv-py311/bin/python scripts/check_postmortem_completeness.py --check
# All postmortem documentation checks passed; zero warnings
.venv-py311/bin/python -m unittest tests.test_doc_debt_reconciliation tests.test_doc_image_assets tests.test_qa_image_migration tests.test_check_doc_completeness tests.test_release_asset tests.test_version_consistency -v
# Ran 52 tests in 5.724s; OK; no skips
.venv-py311/bin/python -S scripts/check_doc_debt_reconciliation.py --check
# Expected negative control: exit1; required_image_dependency_missing
```

相关日志：[52项回归](../qa/evidence/doc-debt-implementation-2026-11-11/targeted-final.log)、[20项校准](../qa/evidence/doc-debt-implementation-2026-11-11/controls-final.log)、[真实缺依赖负控](../qa/evidence/doc-debt-implementation-2026-11-11/dependency-negative-control.json)。首轮夹具失败日志first-controls.log保留，未改绿；暂存遇已存在规范PNG时曾明确停止，调整为保留旧元数据的来源别名并新增复用回归后才应用。迁移计划/备份/journal保留在本任务自有暂存目录/private/tmp/cronpilot-doc-debt-stage-v2-20261111；已有目标后续发生合法编辑时旧plan拒绝覆盖，不能拿它重写D3/D4文档。

**真实浏览器：**32个规范图片链接逐一打开且1280×720解码正确；53篇实链逐一打开，URL和h1与原HTML匹配；原件归档实际下载，下载SHA与仓库归档一致。见[图片](../qa/evidence/doc-debt-implementation-2026-11-11/browser-images.json)、[复盘](../qa/evidence/doc-debt-implementation-2026-11-11/browser-postmortems.json)与[标题/下载对照](../qa/evidence/doc-debt-implementation-2026-11-11/browser-identity-and-download.json)。这不是重做历史登录、业务动作或BFCache验收。

**发布边界：**用当前输入建立专用临时Git提交（不是本仓库commit/tag），运行现有构建器两次，归档SHA相同，独立校验器通过，本轮32项相关的规范PNG/原JPEG/原件archive哈希均未命中安装包成员。见[构建与排除结果](../qa/evidence/doc-debt-implementation-2026-11-11/package-probe.json)；首次环境与夹具断链失败保留在package-prerequisite-failures.txt及自有临时目录。没有重跑安装/启动/真实后端，也没有声称远端Actions已执行。

### 9.3 可执行复验与交付自证

本页与同名Markdown、图片台账及追溯附录均由http://127.0.0.1:5001/docs/提供，无需登录。打开台账I11/I20/I28–I31应可找到原先未挂直接链接的证据，打开任一图片应清晰加载；下载originals.tar后按mapping.json原路径成员回读，原SHA应一致。进入历史追溯附录应能找到53篇记录，并保留“historical plan”“pending”“design revision only”等限定。CLI先使用Python 3.11安装requirements-doc-evidence.txt，再运行本节命令，现有图片与复盘检查均应无错误/告警。

本轮未编辑产品app，未将开发库作为fixture；18张开发库表保留。交付复验观察到3个范围外app文件变化，原样保留，不覆盖、不作功能验收；早期scope-and-preservation.json的app零差异是当时测量，当前差异见delivery-environment.json。原本纯文档无需重启，但交付复验发现5001已停止，启动又因空间不足失败；对本任务旧隔离副本的209份逐字节相同规范PNG做存储去重后，原路径/字节均保留。后台未持续存活，已改持久前台Web-only会话恢复5001，调度器关闭；登录GET200、正常浏览器POST登录进入任务中心。未commit、未发布。CI步骤已接入，本地同命令通过；未把配置存在写成远端CI已运行。历史B1/B2报告中的32/53仍是当时事实，现状以本页为准。

本轮浏览器自证图（独立于历史32项；原JPEG保留，PNG解码像素一致）：![本轮原件保全台账浏览器验证](../assets/screenshots/9861b878baf03044faa8b21211427e112b53eb12e1249b9a9b66f018ebf875d9.png)

**发布门禁边界：**额外运行的check\_version\_consistency.py --check仍退出1：既有Unreleased包含2个小节与13条未发布列表项。用本轮开始前保存的Release Notes运行同一未修改脚本，输出和退出码与当前完全相同，见[基线对照](../qa/evidence/doc-debt-implementation-2026-11-11/version-baseline-comparison.json)。本轮85项已修复，但不能宣称整仓发布就绪；不把Unreleased内容移入已发布节、不改tag或门禁来换绿。新版本发布归并不属于本设计授权。

交付环境与范围外变更：[当前环境记录](../qa/evidence/doc-debt-implementation-2026-11-11/delivery-environment.json) · [209个旧隔离副本路径与内容保全对照](../qa/evidence/doc-debt-implementation-2026-11-11/owned-fixture-storage-dedup.json)。本轮恢复服务只核对文档和普通登录，不据此认证并行JS/模板功能。原始32项JPEG归档与53篇复盘仍通过冻结校验。

**最终自证：**85项逐项PASS；52项相关回归通过、零跳过，含20项新校准方法；32图和53篇复盘的真实浏览器检查及原件下载SHA均通过。图片、旧PNG迁移、复盘完整性、保全补充、双格式、索引、链接、术语、OPT、Ruff、pending-sync及git diff --check共12项检查退出0。版本一致性仍退出1，且与起点输出相同，见上段；因此不声称所有发布门禁全绿。各退出码与源码指纹见[最终门禁原始记录](../qa/evidence/doc-debt-implementation-2026-11-11/final-gates.json)。CI YAML已解析，原有7个步骤逐字保留，增加依赖准备与保全验证后为9步，见[配置核验](../qa/evidence/doc-debt-implementation-2026-11-11/ci-configuration.log)。远端Actions未执行；本轮未编辑app；保留3个范围外变化，恢复后的Web-only服务继续运行，详下方环境记录。

[Markdown版](doc-evidence-and-postmortem-reconciliation-design-2026-11-11.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
