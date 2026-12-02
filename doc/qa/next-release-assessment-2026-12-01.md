# CronPilot 下一版本发布评估（2026-12-01）

> HTML 版：[next-release-assessment-2026-12-01.html](next-release-assessment-2026-12-01.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# CronPilot 下一版本发布评估

rev.1 · 2026-12-01（Asia/Shanghai）· 本地提交核对与发布建议，非发布批准。评估源码：`a43154bbac0f4f06250284b5748b5f4f06e29fbc`；比较基线：`v4.2.0` → `dd4a9a2bcfc63cfa87686d006b97e00c77618bae`。本报告及双索引属于随后新增的纯文档提交。

**结论：建议下一完整功能版本使用 v4.3.0，目前不具备发布放行条件。**此次只核实本地提交、评估范围和记录阻塞，不调整依赖、产品行为、正式版本或发布资产，不推送、打标签或发布。原设计的唯一实施状态仍归各设计，本报告只记录评估时点的事实。

## 版本记录

rev.3（2026-12-01）：用户撤销视觉签收要求，历史制品不再用于资产合规签收。当前发布判定按[收口设计 §9.5](../design/v4.3.0-release-blocker-closure-design-2026-12-01.html#release-asset-recheck)。下节 rev.2 是变更前的评估记录。

rev.2（2026-12-01）：以本地 `37bd737` 和 GitHub 当前分支重评 v4.3.0。旧评估保留为历史快照，当前结论见下节。

rev.1（2026-12-01）：首次评估当前已提交候选，区分本地干净、局部修复完成、完整验收与生产部署；新建报告，不修订历史发行事实或实施设计。

## rev.2 当前评估

**v4.3.0 暂缓打标签。**本地候选的功能与安装包验证已有通过证据，具体覆盖和来源见[收口设计 §9.2–9.3](../design/v4.3.0-release-blocker-closure-design-2026-12-01.html#remaining)。Python 3.10 和 3.11 均通过 Linux 安装和单测门禁，保留字段统一拒绝已实施。已验提交的 0.87 MiB 安装包排除了历史证据。整理后的远端候选需按实际输入复核证据和制品来源。

- `git ls-remote --refs` 经 HTTPS 核实 GitHub `main` 为 `764a3ad`，查询未返回 `v4.3.0` 标签或 `visual-baselines` 分支。
- 对 `origin/main..HEAD` 执行 `git rev-list --objects` 和 `git cat-file --batch-check`，发现一个超限 Git blob（200339431 字节）。候选整理与原件保全仍按[原设计 §9.4.1](../design/v4.3.0-release-blocker-closure-design-2026-12-01.html#archive-separation)等待确认。
- `python scripts/check_version_consistency.py --check --tag v4.3.0` 退出 1，两个诊断分别为 manifest 的 readiness 非放行状态及阻塞项非空。原设计继续记录独立视觉签收及远端 CI，以及目标环境保留字段盘点。现场部署验收另按原设计执行。
- 放行后从已合入远端 main 的确切发布提交打 annotated tag。tag 工作流执行版本、制品和解包运行校验，上传安装包、SHA-256 校验文件和构建报告，通过 release 环境的审批及资产核验后发布。对外发行说明见[v4.3.0 Release Notes](../RELEASE_NOTES.html#v4-3-0)。

## rev.1 历史评估

## 1. 本地提交与基线

用户授权：“继续，确认本地提交所有未提交的代码和文档，并评估下一个 release 的建议版本号、发布范围和阻塞项。”首次及后续核对 `git status --porcelain=v1 --untracked-files=all` 均为空；`git ls-files --others --exclude-standard` 为空。现有代码和文档已经全部纳入本地 Git，最新提交为 `a43154b fix: repair API gate dependencies and service-thread log isolation`，无需为空工作区制造代码提交。忽略的配置、数据库、日志和虚拟环境不属于应提交源码。

`git log v4.2.0..HEAD --oneline` 共9个提交；`git diff --shortstat v4.2.0..HEAD` 为1513文件、376716行新增、3133行删除。此数含历史证据和生成文档，不等于产品改动量或生产安装包大小。末次 F1/F2 提交与独立复审已在本地历史中，不能继续沿用审查当时“未提交”的历史文字判断当前工作区。

本地[当日发布观察](evidence/release-runtime-template-fix-2026-11-04/github-assets-2026-11-05.json)记录 v4.2.0 于2026-11-05 09:59:46（Asia/Shanghai）发布，观察时资产为空。[路线图](../交付状态与路线图.html)及 Release Notes 仍写“待发布、最新4.1.1”，存在已知事实漂移；不能据此退回4.1.1作为差量基线。今天 GitHub API 查询返回 rate limit exceeded，网页抓取失败，故没有认证今天远端最新版本、资产或 Actions 状态，也不声称资产仍缺失。实际发版前须重新核对。

## 2. 建议版本号

**首选 v4.3.0：**当前完整差量新增 HTTP、浏览器与执行链路请求关联，并改变日志轮转运维方式，超出纯补丁发布。业务 JSON 与主要认证、Scope、签名及数据库含义延续原契约；可将其定位为有明确升级要求的功能版本。

这不是“完全无兼容风险”的判断：Unreleased 多处明确标注 API Breaking Change，涉及 `X-Request-Id`、缓存策略、`_cp_trace`/`_cp_form_new` 和结果 URL。版本定稿前必须逐项确认受支持调用者能接受新增诊断元数据和 URL 参数。若确认存在受支持客户端的不兼容、移除旧接口，或决定撤销 Python 3.8/3.9 的支持承诺，应重新评估 **v5.0.0** 并明确迁移方案，不能在4.3.0中静默缩减支持范围。

**v4.2.1 只适合独立筛选的修复分支：**仅包含发布资产自动上传修复、权限按钮或旧响应透传等明确补丁，排除请求关联与日志轮转演进，并对该分支独立验收。当前整个 main 不建议直接命名4.2.1；本轮未创建或筛选此分支。

## 3. 建议发布范围

- **请求关联：**HTTP入口/最终响应、显式表单和认证导航、手动运行/状态动作、调度与触发请求透传、结构化执行日志；清楚区分请求ID与执行编号。按现有已实施范围发布，不宣称合作方全链部署完成。
- **日志轮转：**WatchedFileHandler配合既有 Linux logrotate 资产；升级指南要求停止旧内部轮转worker、安装唯一外部轮转者，并核实权限、信号与保留策略。
- **已实现修复：**普通/异常任务行的下线权限展示；旧接口HTTP响应状态和头透传；F1的unit依赖安装/触发接线及F2的拥有服务线程日志隔离。实现进入范围不代表未完成的验收已获签收。
- **交付工程：**发布仓库上下文与不可覆盖的资产补传；测试发现/分层门禁、拥有资源隔离与诊断、文档及证据治理。对外说明压缩为用户/运维影响，内部编号与进度留在技术文档。

排除未确认或未实现的 N3 保留字段冲突修复、调度操作状态机、可选access.log字段增强、API门禁第三/四批及新一轮依赖升级。不把治理工具完成解释为接口已真实下线。上述范围是建议，不授权新增实现；N3为已知条件性风险，是否允许随版本保留必须有明确处置。

## 4. 阻塞与放行条件

| 事项 | 当前证据和边界 | 发布前动作 |
| --- | --- | --- |
| Python兼容矩阵：确定阻塞 | core中的apispec、flask-marshmallow、marshmallow精确pin要求Python≥3.10，与仍承诺的3.8/3.9冲突。最新设计：3.11两文件干净环境完成；3.10缺解释器NOT\_RUN，远端Actions NOT\_RUN。 | 另行确认兼容性方案，保持或明确变更支持承诺；对受支持版本实际干净安装、pip check、完整unit，并取得远端CI结果。不能删矩阵或用3.11代签。 |
| 候选完整验收：缺口 | F1/F2局部完成；旧Response修复段仍“执行中/结果待补”。最新API HTTP 81场景PASS不能替代产品最低、黄金路径、重启浏览器及角色正反义务；历史安装/根Dockerfile和S1–S4整体未签。 | 按tests/README和T04核对来源/依赖后，补齐适用缺口：cronpilot.sh test、verify\_golden\_path.sh、完整route smoke、相关角色浏览器、Docker full及compose、安装/生产依赖矩阵。仅操作拥有隔离资源，按当前入口执行，不复活旧清理流程。 |
| 可信视觉基线/远端检查：未验 | Linux12页仅候选；独立审批、可信ref提升及远端比较未完成。 | 按现行独立审批流程建立可信基线并实际比较，不能用候选自比；核实远端必需检查和分支策略。 |
| 版本与发行文档：本轮实测FAIL | check\_version\_consistency.py --check退出1：Unreleased有6个小节、24个实质列表项未归档。manifest仍是4.2.0/ready，不能认证当前main；README/路线图/发行记录存在状态漂移。 | 实际定稿时同步版本/manifest/双份Release Notes/版本总览/README/路线图及索引；归档Unreleased、清理对外内部编号/进度链接，重跑一致性。此处记录缺口，不提前伪造已发布状态。 |
| 当前制品与回退：发布窗口义务 | 旧4.2.0包不能代表现main；N2已明确并入下次实际发布，未完成配对升级/回退。 | 从最终提交构建并独立核验cronpilot-4.3.0.tar.gz、同名.sha256及.build.json；核对源码SHA、运行时原字节、白名单和模板；在专用资源中实测安装、升级和与前版配对回退。GitHub Source code为审计快照，不推荐生产部署。 |
| Request ID整体/B8与已知N3：待处置 | B8当前完整候选未关闭；N3保留键冲突仍未修复、方案待确认，不能列为已交付。 | 统一发布窗口验当前候选的完整运行层；对N3明确修复范围并按设计确认/验收，或明确受影响配置限制与风险接受，不能无记录忽略。 |
| 生产现场：部署放行阻塞 | 合作方、网关、DNS/TLS/SNI、采集及真实logrotate调度尚无现场证据；受控Linux实验已通过，不重复报为代码未修。 | 发布包就绪与生产上线分别签收；按合作指南逐实际目标核实T/E关联、鉴权反向、缓存与轮转连续性。缺现场结果不能宣称生产全链就绪。 |

## 5. 已完成局部证据如何使用

以[原设计唯一状态](../design/api-gates-automation-design-2026-11-23.html#two-findings-state)和[12月1日独立实施复审](api-gates-f1-f2-implementation-independent-bugbot-review-2026-12-01.html)为准：最终3.11两文件unit发现/运行1625项、0失败/错误、48skip；合格工具环境1625项、24skip；API HTTP81场景通过，JS6组/HTTP11场景/browser14场景在原批次按T04复用。skip不算实际方法PASS；13项缺jq的发布shell检查仍未验证。本报告只读取这些已有结论，没有重新执行或将其提升为当前发布全矩阵PASS。

发布义务清单须先按候选字节、runner、依赖、配置、角色和后端计算缺口；已有可靠同源结果可复用。此轮只新增评估文档，不为提交重启用户服务或重复完整unit；同样不能凭本次文档门禁签发产品。

## 6. 本轮义务与实际检查

唯一义务矩阵：G1本地提交/基线只读核对；G2现行版本门禁用于识别发布阻塞；G3纯文档HTML/MD同步、完整性、链接、pending与diff；G4提交前检查暂存范围与pre-commit条件；G5本地提交后核实状态。输入为起点Git树、当前源规则、README、路线图、依赖RFC及各现行设计；产品层验收本轮NOT\_RUN。适用P05“纯文档同步/事实对齐”边界，不新增行为设计。

本轮实际结果：html\_docs\_to\_markdown.py --check、check\_doc\_completeness.py --check（500份HTML）、check\_doc\_links.py --check（3930引用、0断链）、check\_terminology.py --check、check\_pending\_sync.sh及git diff --check均退出0。HTML/MD文件存在；开发SQLite仅只读查询，18表存在。生成MD的首次一次性调用因使用相对路径被脚本拒绝，改为绝对路径后生成成功，未改生成器。G1起点工作区空、基线与9提交已核对；G2退出1且上述两条Unreleased原因已保留。GitHub API限流及页面抓取失败，不作为远端状态证据。本地HTML浏览器打开被安全策略拒绝（file协议不允许），未绕过，故没有浏览器预览PASS；仅完成文件存在、生成同步和链接检查。G4/G5以最终暂存核查和包含本报告的本地Git记录为准；本段补记后重新生成MD并复核同步/完整性/链接/pending/diff。

## 7. 建议执行顺序

1. 先确定Python支持方案与4.3.0兼容性范围，同时明确N3处置；需要行为变化的工作遵守正式设计确认。
2. 冻结已批准候选，按当前入口补齐缺失层级/角色/后端/远端检查，保留FAIL、SKIP与NOT\_RUN边界。
3. 同步发行文档和版本状态，构建三项正式制品并完成安装、升级/回退；复验今天远端Release及资产事实。
4. 另获发布授权后才推送、打标签和发布；生产现场按实际部署目标另行验收。

本报告是创建型评估，没有修复产品或历史文档，不虚构修复复盘。历史记录只读保留；现存状态漂移列为发布准备项。没有删除仓库文件、清理他人工作或使用开发/生产资源测试。

[Markdown](next-release-assessment-2026-12-01.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
