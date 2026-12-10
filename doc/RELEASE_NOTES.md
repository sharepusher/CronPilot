# Release Notes · CronPilot

> HTML 版：[RELEASE_NOTES.html](RELEASE_NOTES.html) · [文档索引](index.html) · [索引 Markdown](index.md)

# CronPilot Release Notes

4.4.0 UTC scheduling · time-zone display
 | 
v4.0.0 2026-09-04 · V1 UI decommission · security hardening · performance · ghost-job cleanup

[← 文档索引](index.html) ·
[Markdown 版（仓库根）](../RELEASE_NOTES.md) ·
[Markdown 版（doc）](RELEASE_NOTES.md)

## [Unreleased]

No unreleased changes.

## [4.4.0] — UTC Scheduling and Time-Zone Display

### What changed

- Task schedules are stored and executed in UTC. The top-bar selector defaults to Shanghai and controls page timestamps and the Dashboard’s Today window.
- Task change records show effective defaults. For example, a timeout change from the inherited value to an explicit value displays as 5 seconds (default) → 10 seconds.
- Task scope changes keep group and tag associations consistent. Repeating an unchanged API request leaves the task untouched.
- Manual retirement blocks requests that have yet to receive execution permission. A normal one-time task records its result before it is marked ended.

### Why

- Keep execution independent of display settings, make daily counts follow the date shown in the console, and prevent retired tasks from receiving new execution permission.

### Validation

- Focused SQLite and MySQL HTTP scenarios passed for scope changes and task retirement. On commit `a97a4e6`, GitHub Actions passed Ruff and the behavior checks for JavaScript, HTTP and Chromium.

### Compatibility & Risk

- ⚠️ API Breaking Change: In `GET /api/cron/detail`, the `run_date` string for new or rescheduled one-time tasks uses an ISO 8601 UTC timestamp such as `2026-12-11T01:00:00Z`. Parse it as a timestamp with a UTC offset. For new or rescheduled periodic tasks, interpret schedule fields in UTC when displaying or comparing them. The endpoint retains its existing fields.
- Internal task writers must send periodic rules in UTC. For one-time requests, send an explicit offset such as `2026-12-11T09:00:00+08:00` or the equivalent `2026-12-11T01:00:00Z`. Inputs without an offset are interpreted as UTC.
- Use Python 3.10 or 3.11 and the normal startup schema initialization. No data backfill or migration of old task definitions is required for this release. Before upgrading, retain the previous installation and back up the database. For rollback, restore the matching installation, configuration, and database backup.

### Release assets

- For production deployment, use `cronpilot-4.4.0.tar.gz` and verify it against `cronpilot-4.4.0.tar.gz.sha256`. The companion `cronpilot-4.4.0.tar.gz.build.json` records the exact source and build inputs.
- GitHub automatic Source code archives are complete audit snapshots and are not recommended for production deployment.

## [4.3.0] — Request Correlation and Runtime Compatibility

### What changed

- Added HTTP, browser action and scheduled-execution request correlation. Validated X-Request-Id values are propagated explicitly through supported form, authentication, status and manual-run paths; execution identifiers and signatures retain their business meaning.
- File logs use watched-file handlers with external Linux logrotate. Application and access log paths are preserved; deployments must install the supplied rules and hourly runner and stop old internal-rotation workers before switching.
- Corrected retirement-control visibility and preserved real HTTP response status and headers in the legacy task endpoint. Role definitions, server authorization and business response envelopes remain unchanged.
- Task configuration now rejects system-owned cronpilot\_trace\_id and cronpilot\_sign keys in URL query parameters and POST JSON top-level objects at all supported save entries, including unchanged submissions and merged edit candidates. The progress endpoint still requires the execution identifier received by the caller.
- Runtime selection and installation support Python 3.10 and 3.11. Existing production dependency pins are preserved; explicit unsupported interpreter choices fail before application installation or configuration changes.
- Improved isolated acceptance, test discovery, API validation dependencies, service-thread logging isolation, source-bound evidence and safe release-asset recovery. Historical evidence remains separate from production installation packages.

### Why

- Make request diagnostics consistent, reject ambiguous task configuration before saving, and align the supported interpreter policy with the locked runtime dependencies. Keep verification and installation isolated from deployment data.

### Validation

- Clean Linux installations, dependency checks, production imports and the unit-test gate passed on Python 3.10 and 3.11. Local acceptance passed 183 startup, restart and access checks, 11 Web HTTP checks, 14 Chromium checks and 93 API HTTP scenarios. SQLite, MySQL and Redis checks passed, including the MySQL disconnect lock calibration. The standalone Ubuntu installation check also passed.

### Compatibility & Risk

- Python 3.8 and 3.9 are no longer supported. Create a new Python 3.10 or 3.11 environment in a separate directory; retain the old code, environment and database backups for rollback. Do not reuse or delete the old virtual environment during migration. Ubuntu 22.04+ is the automatic installation path; RHEL-family systems require a preinstalled supported interpreter. Old SCL/python39 automatic installation is discontinued.
- API Breaking Change: reserved task-configuration keys are rejected even when an existing task is submitted unchanged or only unrelated fields are edited. Remove system-owned query keys and POST top-level keys before saving. Nested business fields are unchanged. Inventory and correct conflicting historical configurations before upgrading each deployment; this release does not automatically clean data or add execution-time conflict handling.
- API Breaking Change: tracked dynamic responses include a validated X-Request-Id and private/no-store caching. Supported result URLs and redirects may contain reserved \_cp\_trace and \_cp\_form\_new diagnostic parameters. Clients must accept these metadata changes; authentication, CSRF, Scope and business JSON fields retain their existing contracts.
- External logrotate requires host-specific permissions, signal delivery, schedule and log-collection verification. Stop all old internal-rotation workers; handle their timestamped archives with a separate retention policy. Controlled Linux results do not certify production scheduling or partner/gateway behavior.
- Back up business and execution-log databases before deploying to an existing installation. Use the normal startup migration in the new environment. Keep the prior installation and backups available for recovery.

### Release assets

- For production deployment, download cronpilot-4.3.0.tar.gz and verify it against cronpilot-4.3.0.tar.gz.sha256. The companion cronpilot-4.3.0.tar.gz.build.json records the exact source commit and build inputs.
- GitHub automatic Source code archives are complete audit snapshots and are not recommended for production deployment.

## [4.2.0] — 2026-11-05 · Editing Integrity and Reliable Status Changes

Published on 2026-11-05. The archived publication observation records the initial asset-upload failure; current remote asset availability must be checked separately.

### What changed

- GitHub release publishing now supplies explicit repository context and offers an opt-in recovery action that builds an existing tag and adds missing installation assets without replacing published files or changing release metadata. See the [release automation post-mortem](design/release-publish-repository-context-2026-11-04.html).
- Public installation packages now preserve runtime files byte-for-byte, including Jinja templates; documentation-only link rewriting and valid current-document query links are covered by archive-level regression tests.

- Task edits detect stale-form conflicts, preserve unrelated concurrent changes, and avoid database, relationship, log, and scheduler writes for unchanged submissions. Changes that do not affect scheduling leave the scheduler job intact.
- Task status pages submit explicit pause/resume targets. Scheduling conflicts and uncertain application results use the existing error fields; successful synchronous scheduler calls need no additional JobStore confirmation query. A success-log failure no longer reverses a completed status change.
- ⚠️ API Breaking Change: `/api/cron/status` adds the optional `X-Cron-Status-Retry` response/request header for signed retries following a confirmed database commit. Existing JSON fields and ordinary requests remain compatible. Repeating an ordinary same-target request does not verify scheduler state.
- Task status responses preserve committed retry context without reloading expired ORM objects. Task API timeout validation accepts schema-deserialized integers while rejecting invalid types and values before task writes.
- Scoped user edits preserve memberships outside the signed editable scope. Profile-only edits leave roles, group associations, tokens, and authentication versions unchanged. Signed original values survive validation and confirmation retries; invalid snapshots require a reload.
- User edits recheck current authorization and changed fields at the write boundary, record effective changes and email-clear reasons in the business transaction, and render audit details only when the entire versioned event is valid. SQLite protects comparisons through the write transaction; MySQL retains its existing transaction strategy.
- RBAC account changes capture stable values before commit for cache invalidation, independent audit parameters, and responses. Successful changes no longer depend on refreshing expired user objects. Requests started after a committed permission reduction use the new authorization state; already authorized concurrent operations may finish.
- Verification tools use isolated fixtures, refuse occupied MySQL schemas, and check lock release before request cleanup. Terminology checks distinguish exact technical identifiers and frozen diagnostic fields; the task-edit baseline tool checks the current editing contracts.
- Documentation screenshots use content-addressed paths with preserved-byte migration mappings. Public installation packages exclude historical screenshots and test evidence.
- Manual release instructions isolate strict Bash options in a subshell, so a failed prerequisite does not close the caller's terminal. See the [release finalization and operational post-mortem](design/v4.2.0-release-finalization-2026-11-04.html).

### Why

- Preserve editing intent, prevent stale forms from overwriting unrelated changes, and make scheduling outcomes explicit when database and scheduler work cannot be confirmed together.
- Keep post-commit cache and response handling independent of ORM refresh queries, and make release verification reproducible without touching deployment data.

### Validation

- Full unittest regression: 1,172 tests run, 0 failures, 12 skipped (563.365 seconds). Release-package focused tests: 11/11 passed. Route smoke: 86/86 passed. The extracted package passed clean core-dependency installation, double restart, POST login, and the SQLite golden path. An isolated Operator passed 13 HTTP checks covering populated/empty GET and AJAX logs and pagination; browser login, filtering, page changes, and empty results also passed without screenshots. All 279 non-documentation files matched their Git blobs, and all 40 packaged templates parsed. Deterministic double-build, independent archive validation, Ruff, documentation, version, terminology, and image-governance checks passed. MySQL, Docker, and Python 3.8–3.10 were not rerun in this finalization; earlier evidence retains its original scope.

### Compatibility & Risk

- Back up the business and execution-log databases, then run the standard startup migration before serving requests. The migration adds `cron_infos.edit_revision`; existing task-edit pages must be reloaded. Old user-edit pages also require a refresh because their signed baseline now includes editable scope.
- Existing administrator roles, permission definitions, API JSON fields, and stored audit JSON remain unchanged. Unsupported or malformed audit details use a generic display fallback. Permission reductions do not cancel operations that already passed authorization.
- Database commit and scheduler application remain separate boundaries. An uncertain result is reported for inspection or a signed retry; it is not evidence that the previous state was restored. Independent post-commit audit failures are logged and cannot roll back a committed account change.
- External links to historical screenshot paths may need updating. MySQL verification requires a fresh dedicated schema for each run and preserves it for inspection.

### Release assets

After publication, download `cronpilot-4.2.0.tar.gz` and verify it with `cronpilot-4.2.0.tar.gz.sha256`. This is the supported production deployment package; its companion `cronpilot-4.2.0.tar.gz.build.json` identifies the exact source commit and build inputs.

GitHub automatic “Source code” archives are complete audit snapshots and are **not recommended for production deployment**. The candidate package and checksums must be rebuilt from the final committed candidate before publication.

## [4.1.1] — 2026-10-27 · RBAC Scope Boundary Hardening

本节是发布摘要；实现细节、历史发现与验证证据保留在关联的设计、复盘和 QA 文档中。正式版本仍以仓库根 [`RELEASE_NOTES.md`](../RELEASE_NOTES.md) 为准。

### What changed

- 注册审批按关联表精确匹配业务组：普通申请采用交集，管理员申请采用非空完整子集；授权过滤在分页前执行，列表与待审批计数共用条件，消除组 1/10 误匹配和分页统计偏差。详见[查询边界验收与复盘](design/RBAC注册审批申请业务组关联表R2-2实施方案-2026-10.html#r2d)。
- 注册审批 R2-2 已完成：批准前核对父 CSV、关联集合与当前资源组；scoped 列表改用角色互斥 ID 分支和管理员集合聚合。专项、全量、路由、黄金路径、浏览器角色矩阵和交付门禁均通过；校准后的 SQLite 10k/30k、MySQL 10k/30k 与并发 5 绝对性能门槛均通过；100k 保留为非阻断压力诊断。
- 注册审批 F-02 已通过 R2-4 关闭：组 1、组 10、多组、全局管理员及旧 Cookie 降权五类浏览器路径均精确断言页面行、total、标题与导航 badge；脱敏 PNG/JSON 和自清理 fixture 已落库。
- 任务触发网络边界改为单次 DNS 解析、校验结果原样 pin、混合回答 fail-closed，并硬拒绝环回、链路本地、保留、组播、未指定及危险映射地址；RFC1918/IPv6 ULA 仍由部署 DNS 控制可达性。
- 所有首跳 HTTP 3xx 均按 `fail / redirect_blocked` 记录，不跟随 `Location`，事件中仅保留脱敏摘要。
- 完成数据库自增 ID 写入切换；MySQL 任务关联列统一为 `BIGINT`，关键迁移 DDL 失败时拒绝启动。
- 收敛执行观测、Run Inspector、生命周期日志、账户身份连续性、种子管理员保护、任务中心统计及文档质量门禁。
- 将历史文档图片收敛为经审查的内容寻址资产库，移除 Base64 副本及 5 张含凭据且不具备持续证据价值的截图，并新增排除历史证据图片的可重现公开安装包；详见[图片治理复盘](postmortem/2026-10-历史截图凭据脱敏与迁移原子性复盘.html)。
- 对齐 `pytz` 与 `croniter==6.0.0` 的依赖约束，修复全新环境安装失败，并补齐精简发布包的运行时文档与链接闭包；详见[发布包隔离安装复盘](postmortem/2026-10-发布包隔离安装闭环修复.html)。

### Why

- 在真实出站请求边界消除 DNS TOCTOU 与重定向结果歧义。
- 统一 SQLite/MySQL 的主外键宽度和所有权语义，并让失败执行可诊断但不泄露凭据。
- 保持 RBAC、用户身份和历史审计连续性，同时将发布说明从内部进度板收敛为面向发布的专业摘要。

### Validation

- 完整 unittest：**839 项已运行，838 passed，1 intentionally skipped**；唯一跳过项用于显式展示 SQLite ID 复用与孤儿关联风险。
- 运行中服务集成测试：任务操作与 CSRF 共 **11 passed，0 skipped**。
- `ruff check app/` 通过；扩展扫描发现的 34 个 I001 均位于测试代码，仅属于可选 import 排序债务，不是当前发布门禁。
- HTML→Markdown 同步、文档完整性、链接可达性、OPT 一致性、pending-sync 与空白检查通过。
- 图片与发布资产门禁通过：71 个唯一已审查资产，旧路径/Base64 引用为 0，基线双构建 SHA-256 一致，公开包历史截图字节为 0。
- 严格预发布快照已通过双构建一致性、全新环境安装与解压包黄金路径；最终文件数、字节数和 SHA-256 将从删图后发布候选版记录，并由最终 tag workflow 重复验证。
- RBAC S0–S5 最终 Review 为 **A-（9.3/10）**；R2-4 的 207 项相关回归、86 条路由及五角色真实浏览器矩阵通过，临时用户/申请/关联行残留为 0/0/0。

### Compatibility & Risk

- 真实 MySQL 8 迁移演练已验证关键 ID 列升级、主键自增语义和高位 ID 写入。
- 既有任务 URL 不自动改写；返回 3xx 的任务由“可能误报成功”变为明确失败。
- 既有数据 ID 不重编号；新 ID 由数据库生成，MySQL 任务关联列迁移为 `BIGINT`。
- `auth_version` 加固会使缺少版本键的旧 Web Session 重新登录；本候选版本不删除 API 响应字段。

### Release assets

Download `cronpilot-4.1.1.tar.gz` and verify it with `cronpilot-4.1.1.tar.gz.sha256`. This is the supported production deployment package; its companion `cronpilot-4.1.1.tar.gz.build.json` records reproducible build inputs.

GitHub-generated `Source code` archives are complete repository snapshots for development and audit and are **not recommended for production deployment**.

详细证据：[代码全面 Review 与未提交变更评估](qa/2026-10-10-代码全面Review与未提交变更评估.html) · [任务触发安全与测试契约漂移复盘](postmortem/2026-10-10-任务触发安全与测试契约漂移复盘.html)

关键设计：[DNS 安全设计](design/任务触发URL-DNS二次解析安全修复设计-2026-10.html) · [3xx 与 Pinning 设计](design/任务触发URL-3xx失败语义与Pinning修复设计-2026-10.html) · [数据库自增 ID 设计](design/OPT-P0-21-数据库自增ID迁移设计-2026-09-20.html)

## [4.1.0] — 2026-10-14 · Security, Data Integrity, and Release Packaging

Released the v4.1 baseline for task-trigger DNS/redirect hardening, database-generated IDs, execution observability, lifecycle protection, and reproducible lightweight packaging. v4.1.1 adds the RBAC Scope boundary controls described above.

### Release assets

Download `cronpilot-4.1.0.tar.gz` and verify it with `cronpilot-4.1.0.tar.gz.sha256`. This is the supported production deployment package; its companion `cronpilot-4.1.0.tar.gz.build.json` records reproducible build inputs.

GitHub-generated `Source code` archives are complete repository snapshots for development and audit and are **not recommended for production deployment**.

## [2.7.1] — 2026-08-03

### Documentation reorganization & CI automation

- **Subdirectory structure:** Reorganized 40+ `doc/` files into 7 semantic subdirectories (`arch/`, `deps/`, `design/`, `ops/`, `plan/`, `product/`, `qa/`). All internal cross-references updated across 80+ HTML/MD files.
- **Orphan cleanup:** Removed 8 legacy/orphan files (unused images, stale deployment docs, `supervisors.conf`).
- **Index rewrite:** `doc/index.html` rebuilt with version timeline and quick-entry navigation.
- **Broken link fixes:** Corrected 17 stale `doc/` paths in `README.md`, `INSTALL.md`, and `.cursor/rules/*.mdc`.
- **OPT numbering fixes:** Corrected OPT-P2-12→15 and OPT-P2-13→16 references; updated Prometheus RFC (OPT-P2-05) status.
- **RELEASE\_NOTES consistency:** Merged `[Unreleased]` into v2.7.0, corrected test count, translated Chinese headers, completed 15-version summary table.

### New CI scripts (doc-completeness.yml)

| Script | Check |
| --- | --- |
| `check_doc_completeness.py` | `doc/index.html` registration for all HTML files |
| `check_doc_links.py` | Full-repo `doc/` reference reachability (583 refs) |
| `check_opt_consistency.py` | OPT numbering consistency + design doc status alignment |
| `check_version_consistency.py` | Enhanced: `[Unreleased]` residual + version table completeness |

### Process improvement

- **Post-mortem rule strengthened:** Trigger expanded to **all fixes** (including self-discovered). Added mandatory pre-delivery self-check.

**Tests:** 334 pass · **CI gates:** all 5 documentation checks pass

## [2.7.0] — 2026-08-03

### Admin scope differentiation (OPT-P2-15)

- **Seed admin vs. manager admin:** The built-in `admin` user (seed) now has global read-only scope. Non-seed admins ("manager admins") are scoped to explicitly assigned groups.
- **Virtual `__ALL__` group:** Manager admins can be assigned `__ALL__` to bypass group scoping.
- **User management scope:** Manager admins can only view/manage users within their group intersection. Seed admin is hidden from manager admin user lists.
- **Group management:** Only bypass-scope admins (seed or `__ALL__`) can create new resource groups.

### Audit log scope filtering (OPT-P2-16)

- **`actor_group_ids` column:** New column on `rbac_audit_logs` storing actor's group IDs in comma-wrapped format (`,1,3,`). `ensure_business_tables` handles idempotent DDL.
- **Scoped query:** Manager admins see only audit records with intersecting group IDs. Historical records without `actor_group_ids` are invisible to scoped admins.
- **Bypass users:** Seed admin and `__ALL__` manager admins retain full audit log visibility.

### Documentation quality audit and fixes

- README: added missing v2.2.0–v2.5.0 to version table; expanded CI workflows, directory structure, config keys.
- Delivery roadmap: added v2.3.0/v2.4.0 version rows; fixed OPT-P1-06 status; added OPT-P2-14/15/16 entries.
- Numbering conflict resolution: OPT-P2-12/ADMIN-SCOPE → **OPT-P2-15**; OPT-P2-13/AUDIT-SCOPE → **OPT-P2-16**.

### Version consistency CI

- `scripts/check_version_consistency.py`: verifies git tags ↔ README/roadmap/RELEASE\_NOTES consistency. `--check` mode for CI.
- `.github/workflows/version-consistency.yml`: CI workflow on version-related file changes.

### Time-column index enforcement (OPT-P2-17)

- **Model-level `index=True`:** All `create_time` / `update_time` / `created_at` / `updated_at` columns across 7 tables now carry `index=True`.
- **Runtime index backfill:** `_ensure_time_column_indexes()` idempotently creates `ix_<table>_<column>` indexes on startup.
- **Tables covered:** `rbac_audit_logs`, `rbac_users`, `resource_groups`, `cron_infos` (×2), `job_log`, `job_health`, plus pre-existing `operation_log`.

### User management & audit log search

- User management: username fuzzy search on the user list page.
- Audit log: multi-dimensional search (username, action, status, time range).
- API token auto-issuance: `ensure_existing_users_have_token()` for pre-S6 users.

### Documentation reorganization

- **Subdirectory structure:** `doc/` reorganized into 7 subdirectories (`arch/`, `design/`, `plan/`, `deps/`, `ops/`, `product/`, `qa/`). 80 files moved, 85 cross-references updated.
- **Orphan cleanup:** Removed 11 orphaned/legacy files.
- **`index.html` full refresh:** Updated to v2.7.0, added 4 missing design documents, all subdirectory links verified.
- **`check_doc_completeness.py`:** New CI script ensuring all `doc/*.html` files are registered in `doc/index.html`.

### Engineering norms

- Time-column index norm: new models missing `index=True` on time columns are review blockers.
- Query performance assessment: mandatory for all new query/search features during design phase.
- UI style consistency: prohibits inline styles for layout; standard toolbar dimensions.
- API path guard: `tests/test_api_path_guard.py` ensures all `/api/` paths in templates map to real routes.

### Tests

334 tests pass, covering admin scope differentiation, audit log scope filtering, time-column indexes, API path guard, and all prior features.

## [2.6.0] — 2026-07-31

### Release scope (all commits after v2.5.0)

- Includes all commits in `v2.5.0..v2.6.0`: `8f683ce` and `8979424`.
- Covers: frontend color consolidation, API access\_token hardening, S6 user-level token UX completion, and query-only API documentation redesign.

### Frontend color consolidation and maintainability

191 hardcoded hex colors across 21 files (57 distinct values) consolidated into CSS Custom Properties (`var(--cp-*)`). Visual output is pixel-identical.

- **`app/static/css/console-theme.css` (new):** 60 semantic CSS variables covering text, background, border, accent, success/danger/warning palettes, execution status, role badges, topbar, etc. `--cp-*` prefix avoids collisions with simpleboot.
- **20 Jinja2 templates consolidated:** `admin_base.html` (15), `cron_list.html` (68), `cron_add/edit.html` (29), and 16 additional templates.
- **Vue component consolidation:** `CronFormValidator.vue` — 10 hardcoded colors replaced with CSS variables; built assets updated.
- **Semantic class extraction:** Role badges (`.topbar-role-*`) and execution status labels (`.label-timeout/running/pending/danger`) moved to `console-theme.css`.
- **Dead file cleanup:** Removed zero-reference `_admin_nav.html`.

### Audit tooling and CI gate

- **`scripts/audit_hardcoded_colors.py` (new):** Full scan for hardcoded colors. `--check` (CI mode), `--mapping` (value→token map), `--csv` (export).
- **`.github/workflows/color-audit.yml` (new):** CI gate blocking PRs with hardcoded colors.
- **`tests/test_form_name_guard.py` (new):** 3 guard tests preventing accidental form `name` attribute changes.

### API access\_token hardening (minimal Scope mitigation)

- New opt-in setting `api_access_token_required` (default `0`, no behavior change). When set to `1`, production startup fails fast if `api_access_token` is empty.
- Failed API token checks write an audit trail (`rbac_audit_logs`, `action='api:deny'`).
- See [RBAC review report](design/RBAC与群组权限管理评审报告.html).

### RBAC / API Token UX completion (S6)

- Added standalone token page `GET /rbac/api_token`, placed before "API Docs" in top nav.
- Added self-service reset `POST /rbac/api_token/reset` (`require_login` + CSRF) with 30-day expiry refresh.
- Admin-side reset in user list unchanged.
- `tests/test_api_scope_s6.py` covers issuance, expiry, scope isolation, cache invalidation, and auto-reset on password/group mutation.

### API documentation redesign: query-only + permission-aware

- Rebuilt `/api_doc` as a native console-style page; removed embedded Swagger interaction.
- Switched from HTTP-method filtering to query-semantic + permission-aware filtering; auto-hides incomplete entries.
- Exposed read APIs: `GET /api/cron/query`, `GET /api/cron/logs`, `GET /api/cron/detail`, `GET /api/cron/log/detail`.
- Query APIs include `total`/`has_more`; logs API supports `status`/`http_status`/time-range filters and `content_preview`.
- Catalog cached in-process by permission set; refreshes on service restart.

### Deployment docs

- Non-Docker deployment guide added frontend development environment section (Node.js/nvm). README added corresponding section.

322 tests pass (covering color audit gate, RBAC/S6, query-only API docs, and scope query endpoints).

## [2.5.0] — 2026-07-29

### 单任务超时配置 — Phase B2（OPT-P1-01）

- **`CronInfos.timeout_sec` 字段（可空 INT）：**NULL 表示使用系统默认 5 s；有效范围 1–120 s。`ensure_business_tables` 幂等 DDL 补列，存量数据库安全升级。
- **表单 UI：**新增/编辑任务表单新增"超时（秒）"输入框（留空使用默认 5 s，最大 120 s）。
- **校验门禁（`cron_validator.py`）：**非空时校验 1≤timeout\_sec≤120，非整数/越界均返回 `timeout_sec` 字段错误。
- **执行路径（`cron_do`）：**使用 `cif.timeout_sec or _DEFAULT_TIMEOUT_SEC` 动态读取 per-task 超时，默认值从 120 s 调整为 5 s。
- **API schema（`CronUpsertIn`）：**新增可选 `timeout_sec` 整数字段（1–120），通过 APIFlask 文档自动暴露。
- **详情页：**`job_log_detail.html` 新增"超时限制 Xs"展示，与耗时字段并排显示。
- **14 条新单元测试（`tests/test_b2_timeout_config.py`）：**合法值、边界值、非法值（0/-1/121/非整数/浮点）、NULL 传播、service 写入，274 条测试全部通过。

### 执行状态机 — Phase B1（OPT-P1-01）

- **4 终态 `job_log.status`（方案 B，单次写）：**`success | fail | timeout | error`。执行路径全程不写中间态 DB 记录，HTTP 完成后一次性落终态，保持与原方案相同的 DB 写放大系数（1 COMMIT/execution）。
- **`started_at` / `finished_at` 时间戳字段：**`started_at` 在 HTTP 派发前赋值（本地变量），随终态记录一同落库。`finished_at` = 终态落库时刻。`timeout_sec` 字段记录本次执行所用超时阈值。
- **`timeout` 状态区分：**`requests.Timeout`/`ConnectTimeout`/`ReadTimeout` 异常映射 `timeout`，其余映射 `error`；`fail_reason` 字段保留失败归因标签。
- **`ensure_business_tables` 补丁：**幂等 DDL 添加 `started_at`、`finished_at`、`timeout_sec`；存量数据库安全升级。
- **`job_log_outcome.py`：**新增 `STATUS_PENDING`、`STATUS_RUNNING`（供旧数据 badge 展示）、`STATUS_TIMEOUT` 常量；`is_timeout_exception()` 区分超时与连接异常。
- **Badge 渲染：**`_job_log_result_cell.html` 与 `job_log_detail.html` 通过 `job_log_status_badge_class` Jinja filter 渲染 `<span class="label label-*">`；详情页展示 `started_at`/`finished_at`。新增 `.label-timeout`（紫）、`.label-running`（蓝）、`.label-pending`（灰）全局样式。
- **高并发设计选型：**方案 B 单次终态写，DB 写次数不变，适合 90%+ 快响应业务场景。`pending`/`running` 常量及样式保留，便于历史记录展示或未来按需启用中间态。
- **38 条新单元测试**（`tests/test_b1_execution_status.py`）：状态常量、`evaluate_http_response`、超时路由、`should_alert`、badge 映射、模型列存在性。
- **260 条测试全部通过**，无回归。

### Frontend modernization: real-time form validator (OPT-P2-14 · F3-a)

- **`CronFormValidator` Vue 3 组件：**挂载在 `cron_add.html` 和 `cron_edit.html` 表单的 `<div id="cron-form-validator">`。通过原生 DOM `input`/`change` 事件监听现有表单字段，实时更新插入在调度字段与 URL 字段之间的预览区。
- **人性化调度预览：**将 `cron_schedule_display.py` 的 `humanize_schedule()` 逻辑移植至 JavaScript；以绿色 pill 显示可读描述（"每天 09:30"、"每 5 分钟"、"每周一 08:00" 等）及组合表达式（`dow day hour:minute[:second]`）。全客户端，无后端请求。
- **范围校验：**对 `minute`（0–59）、`hour`（0–23）、`day`（1–31）、`second`（0–59）及 `*/n` 步进语法做即时合法性检查，非法时以红色 strip 提示。不替代 `cron_validator.py` 的服务端校验。
- **URL 格式检查：**实时校验 `req_url`，若不以 `http://` 或 `https://` 开头则显示行内错误。
- **JSON Body 检查：**`req_method=POST` 时校验 `req_body` 是否为合法 JSON 对象，否则显示行内错误。
- **CSS 提取：**`cron-form-validator.css`（< 1 KB）提交至 `app/static/dist/`，通过 `<link>` 引入两个表单页；JS bundle（`cron-form-validator.js`，68 KB）为自包含 IIFE。
- **零布局变化：**挂载 `<div>` 插入在 `#cron_div` 和 URL 行之间；现有字段、标签、提交行为完全不变。组件为纯追加。
- **三 bundle 构建：**`npm run build` 依次运行三个 Vite config（`cron-status-cell.js`、`cron-filter-bar.js`、`cron-form-validator.js`）。CI 门禁已更新（含 `cron-form-validator.css`）。
- **222 单元测试全绿**，无回归。

### Frontend modernization: reactive filter bar + toast abstraction (OPT-P2-14 · F2)

- **CronFilterBar Vue 3 component (F2-a):** 任务列表筛选栏（原 `<form method="GET">`）改为 Vue 3 组件，挂载在 `<div id="cron-filter-bar">`。点击异常/状态 chip 或切换业务组，仅 fetch `GET /?partial=1&…` 更新 `<tbody>` 与分页，通过 `history.replaceState` 更新 URL，无整页刷新。搜索输入防抖 150 ms。
- **零视觉变化：**Vue 组件模板与原服务端渲染的 form 使用完全相同的 HTML 结构和 CSS class（chip 样式、布局、按钮文案逐一对照）。
- **后端 partial 端点：**`cron_list()` 在 `?partial=1` 时返回 `jsonify({'rows': …, 'pagination': …})`；行 HTML 提取为 `_cron_list_rows.html`，分页提取为 `_cron_pagination.html`；全页与局部路径共享同一查询/筛选逻辑。
- **CronStatusCell 重挂载：**`cron-status-cell.js` 暴露 `window.CronStatusCell.mountAll()`（跳过已标记 `.cron-ops-mounted` 的元素）；FilterBar 每次 tbody 更新后调用，确保操作按钮在筛选结果上仍可用。
- **`useCronToast` composable (F2-b · B1):** 将 `artConfirm` / `artAlert` 从 `CronStatusCell.vue` 提取为 `src/composables/useCronToast.js`；内部仍封装 `Wind.use('artDialog', …)` + 原生降级，零视觉变化，但 Vue 组件不再直接依赖全局 `Wind` 变量。
- **双 bundle 构建：**`npm run build` 依次运行两个 Vite config，输出 `cron-status-cell.js`（68 KB）和 `cron-filter-bar.js`（70 KB）两个自包含 IIFE，均提交至 `app/static/dist/`。CI 门禁已更新。

## [2.4.0] — 2026-07-27 · 前端现代化（Vite + Vue 3）+ 管理端 UX 优化

### Internal: dead static asset cleanup (F0-a)

- Removed `app/static/vue.js` (280 KB): a Vue 2.x library committed but never referenced by any template or Python file; its presence previously created a misleading impression that Vue was already integrated.
- Removed additional unused static files confirmed to have zero template or CSS references: `images/mini_code.png`, `js/qrcode.min.js`, `js/artDialog/skins/blue.css` and the entire `blue/` skin directory (artDialog loads only the `default` skin), the entire `js/simpleboot/font-awesome/4.2.0/` directory (superseded by 4.4.0), and the entire `js/simpleboot/themes/bluesky/` directory (only the `flat` theme is in use).
- No behavior change. All 219 existing tests pass.
- F0-b (IE 8/9 `html5shiv` shim in `admin_base.html`) removed: confirmed no active IE 8/9 users; eliminates an external CDN dependency (`oss.maxcdn.com`) from the base template.

### Frontend modernization: Vite + Vue 3 component pilot (OPT-P2-14 · F1)

- **Vite build chain introduced (`frontend/`):** A minimal `frontend/` directory contains `package.json` (Node ≥ 18, Vite 6 + `@vitejs/plugin-vue` 5 + Vue 3.5), `vite.config.js` (IIFE lib mode, output to `app/static/dist/`), and the `CronStatusCell` Single File Component. `frontend/node_modules/` is gitignored; `app/static/dist/` is committed so deployment requires no Node.js.
- **`CronStatusCell` Vue 3 component (F1-b):** The cron list "Status & Operations" column is now rendered by a Vue 3 component mounted via `data-*` attributes on `<div id="cron-ops-{id}">`. The component provides: reactive status badge (enabled / paused / retired), "运行记录" link, "立即执行" button (CSRF-protected POST, `csrfFetch`), a "更多" dropdown with "启动/暂停", "编辑", and "下线" actions — all gated by `data-can-write` / `data-can-retire` props rendered server-side. No page reload for status toggle (badge updates in place).
- **Two-column layout preserved:** Status badge (`cron-life-cell`, Jinja-rendered with `id="status-badge-N"`) and operations (`cron-ops-cell`, Vue-mounted) remain two independent `<td>` columns, matching the original layout.
- **Defense-in-depth:** `data-update-url`, `data-run-url`, `data-edit-url` only emitted when user has `cron:write`; `data-retire-url` only when user has `cron:retire`.
- **Bug fix — URL double-append:** `onRunNow` / `onToggle` previously appended `?id=N` to a URL already containing `?id=N` from Jinja `url_for`, producing `endpoint?id=1?id=1` and a "任务不存在" error. Fixed by using `props.runUrl` / `props.updateUrl` directly. Guard test `test_run_url_already_contains_id_param` added.
- **UX fix — run-now no longer forces page navigation:** After a successful "立即执行", the result log detail now opens in `open_iframe_dialog` (same as the "运行记录" button), keeping the user on the task list. Fallback: inline link if unavailable.
- **Terminology fix:** `job_log_detail.html` label changed from "回调: <url>" to "触发 URL: <url>", and "由回调方…写入" to "由业务方上报".
- **Test coverage:** Added `test_vue_mount_point_data_attrs_present` asserting all 10 `data-*` props and the Vue bundle script tag are server-rendered in the cron list HTML. Existing permission tests updated to check `data-can-write` / `data-can-retire` attributes instead of jQuery-rendered button text. New integration test `test_cron_ops_integration.py` covers URL format, CSRF header validation, and RBAC permission enforcement via real HTTP session.
- **CI gate (F1-c):** New `.github/workflows/frontend-build.yml` runs `npm ci && npm run build` on changes to `frontend/**` or `app/static/dist/**`, then fails if the committed dist file diverges from the freshly-built output.
- **Process guard:** `.cursor/rules/cronpilot-format-guard.mdc` extended with explicit HTML visible-structure constraints (table headers, colspan, button text, CSS class additions) to prevent out-of-scope AI edits.

### UX: password visibility toggle on all password fields

- **Login page** and **change-password page** now show a Font Awesome eye icon absolutely-positioned inside each password input field.
- Default state: `fa-eye-slash` + `type="password"` (password hidden). Click to toggle to `fa-eye` + `type="text"` (password visible).
- **jQuery 1.8 compatibility:** uses native DOM `inp.type = …` instead of jQuery `.attr('type', …)` which silently fails in all major browsers.
- No new dependencies; uses Font Awesome 4.4.0 already loaded by the admin base template.

## [2.3.0] — 2026-07-24 · API 契约规范化（OpenAPI 3.0 + Swagger UI）

### API contract standardization (OPT-P1-CONTRACT)

- **OpenAPI 3.0 + Swagger UI:** API 层自动生成 OpenAPI 3.0 规范，通过 `/api/openapi.json` 提供；交互式 Swagger UI 可通过 `/api/swagger` 访问（也嵌入已有的 API 文档管理面板 tab）。
- **Schema-based request validation:** `POST /api/cron`、`POST /api/cron/status`、`POST /api/cron/retire` 和 `POST /api/cron/add_log` 现在通过 marshmallow schemas 在业务逻辑前校验必填字段。缺少或无效字段返回 HTTP 422 及字段级错误映射：`{"errcode": 1, "errmsg": "参数校验失败", "data": {"fields": {...}}}`。
- **Centralized access\_token auth:** Token 验证（`conf.ini` 中 `api_access_token`）现在集中在 Blueprint `before_request` 钩子中，而不是分散在各视图函数里。同时接受 `Authorization: Bearer <token>` 头和旧版 `access_token` 查询/表单参数。
- **Backward-compatible legacy path:** `GET /api/cron/add`（旧版双方法路由）继续正常工作。
- **新依赖：**`apiflask==2.4.0` 及其传递依赖（marshmallow、webargs、flask-httpauth、flask-marshmallow、apispec）。无数据库 schema 变更。

### API 文档面板 UI 改进

- 页面标题对齐、Swagger UI 内嵌精简（隐藏冗余 Servers/标题块）、无参数操作自动隐藏 "No parameters" 节。

## [2.2.0] — 2026-07-24 · 可观测性（结构化日志 + Prometheus 指标）+ Bug 修复

### Bug fixes

- **CSRF token missing from AJAX form submissions (B-1):** `common.js` `js-ajax-form` 处理器调用 `$.ajaxSubmit()` 时未在 `beforeSubmit` 回调中注入 `csrf_token`，导致所有 AJAX 表单提交被拒绝。修复：在 `beforeSubmit` 内从 `<meta name="csrf-token">` 注入。新增全链路集成测试 `tests/test_csrf_integration.py`。
- **Timestamp `%f` literal in JSON logs (B-2):** `_CronPilotJsonFormatter` 使用 `time.strftime()` 处理 `%f`（微秒），但该扩展仅 `datetime.strftime()` 支持，导致日志时间戳中出现字面量 `%f`。修复：覆写 `formatTime()`。
- **Logout CSRF:** `/rbac/logout` 接受无验证的 GET，允许跨域请求静默退出用户。修复：添加 `@csrf_protect`，顶栏和强制重置退出 UI 改为内联 `<form method="post">`。

### Structured JSON logging

- 两个日志文件均发出单行 JSON，包含 `timestamp`、`level`、`trace_id`、`cron_id`、`duration_ms` 等结构化字段。
- HTTP 追踪 ID（`X-Request-Id` 或自动生成 UUID4）在请求期间的所有日志中传播。
- 新依赖：`python-json-logger==2.0.7`。

### Prometheus metrics

- `/metrics` 端点（可配置 Bearer token 保护）暴露 `cronpilot_jobs_total`、`cronpilot_job_duration_seconds`、`cronpilot_active_jobs` 等指标，供 Prometheus 抓取。

## [2.1.1] — 2026-07-21 · Security hardening (cluster lock, SECRET\_KEY, CSRF)

加固集群互斥锁、生产会话签名与管理端写操作 CSRF。**调度回调与 `/api/*` 契约不变**。支持的 Python 仍为 **3.8–3.11**。

### Security & reliability

- **集群互斥：**非单机模式下，任务执行锁改为原子 Redis `SET NX EX`，且仅持有者 token 可释放（避免双节点同跑，以及 TTL 过期后误删后继锁）。
- **会话签名：**生产（`FLASK_CONFIG=production`）拒绝缺失 / 默认 / 过短的 `SECRET_KEY`。请设置
  `export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"`，
  或通过 `scripts/run_production.sh` 首次写入 `datas/.flask_secret_key`。多节点须共用同一密钥。
- **管理端 CSRF：**写操作须 `POST` + Session Token（页面 meta / 表单字段）；对话框启停与立即执行已改为 POST。无 token 或仍用 GET 变更状态会失败。请硬刷新后再操作。

### Upgrade notes

1. 若生产直接启动 Gunicorn（不经 `run_production.sh`），升级前须在环境 / systemd 中配置强 `SECRET_KEY`，否则将 fail-fast。
2. 升级后**重启** CronPilot，并对管理端**硬刷新**（CSRF token 嵌入页面）。
3. 单机试用（`is_single=1`）的 Redis 锁路径行为不变。
4. 启停 / 立即执行勿再用 GET 书签；相关路由仅为 POST。

## [2.1.0] — 2026-07-20 · Runtime stack (Flask 2.3 + SQLAlchemy 2.0)

本版本升级 CronPilot 的应用与 ORM 运行时。**任务调度行为、管理端与 HTTP 回调 / 进度回传 API 保持兼容**（按文档安装与升级路径即可）。支持的 Python 仍为 **3.8–3.11**。

### What's new

- **Web 栈：**Flask **2.3.3**、Werkzeug **2.3.8**、Jinja2 **3.1.6** 及同线依赖。
- **数据库层：**SQLAlchemy **2.0.36**、Flask-SQLAlchemy **3.1.1**；模型与列表查询已按 2.x 方式调整。
- **调度持久化：**移除 `records`；JobStore 巡检与下线更新改走 SQLAlchemy / 应用 ORM。双库布局不变。
- **Schema 工具：**业务表与补列仍通过 `scripts/ensure_business_tables`（SQLite / MySQL）；日常升级**不要求** Alembic `migrations/` 树。
- **质量门禁：**加强 ORM 用法与框架版本 pin 的自动检查。

### Upgrade

1. 更新虚拟环境：`pip install -r requirements.txt`
2. 执行 `bash scripts/ensure_business_tables.sh`
3. **重启** CronPilot 进程

本版本**不含**破坏性删表或强制数据迁移。Flask 3.x 与默认 Python 3.12+ 不在本版本范围。

## [2.0.0] — 2026-07-17 · 任务中心、触发 GET/POST、账户生命周期

任务中心布局与健康筛选、触发请求支持 POST JSON Body、强制首次改密与用户启停缘由等。升级须跑 `ensure_business_tables` 并**重启**。

### Schema（SQLite / MySQL）

| 对象 | 变更 | 说明 |
| --- | --- | --- |
| `job_health` | 新表 | 连续失败 / 最近结果等健康快照 |
| `cron_infos` | `last_operator_*` / `req_method` / `req_body` | 最近发布人；GET/POST 与 JSON Body |
| `rbac_users` | `must_reset_password` / `status_reason` | 强制改密；启停缘由 |
| 配置 | `health_failing_threshold` | 默认 3 |

### 触发请求与任务中心

- 任务可配置 GET/POST；POST 发送 JSON Body 并注入签名字段。
- 任务中心五列布局、健康快筛、列表「立即执行」、执行结果筛选。
- 新建用户强制首次改密；启停须填缘由；会话无闲置超时自动登出。

本版未包含：独立执行详情页、Metric/异常榜 UI、API 按组隔离、可配置会话超时。

## [1.2.0] — 2026-07-15 · 顶栏身份、种子权限、启停用语

- 全局顶栏展示用户名、角色与退出；种子 `admin` 为「系统管理员」。
- 种子账号不可写任务；任务写操作需其它 admin 用户。
- 界面统一「启动 / 暂停」；下线入口按权限拦截。

## [1.1.0] — 2026-07-14 · 业务组隔离、自助改密、编辑页精简

- 业务组可见性隔离；非 admin 任务须绑定所属组；admin 不受限。
- 自助「修改密码」；成功后需重新登录。
- 任务编辑页精简（作用域仅添加时设置）。

升级：`ensure_business_tables` + **重启**。

## [1.0.0] — 2026-07-14 · 多用户权限、任务生命周期、操作审计

- 三角色权限始终启用；用户名+密码登录；空库种子 `admin`。
- 任务下线替代删除；操作记录与权限审计分权。
- 每次执行必有 `job_log.log_id`；友好 404 页。

`login_pwd` 仅用于空表种子；有用户后改 conf 不会改登录密码。

## [0.2.0] — 2026-06-10 · 执行可观测、依赖与部署加固

- 执行 `status` / `fail_reason` / `http_status`；可配置 HTTP 失败判定。
- 统一导航与执行记录详情体验。
- SQLAlchemy 1.4.52、gevent 23、gunicorn 22、APScheduler 3.10；Docker Python 3.10；HTTP/PyMySQL 安全升级；`flask db` 替代 Flask-Script。

**回调协议不变。**

## [0.1.1] — 2026-06-01 · 文档、部署与多版本 Python

- 同端口 `/docs/`；HTML + Markdown 双格式。
- `cronpilot.sh` 自动匹配 Python 3.8–3.11。
- Linux 安装 / 生产启动脚本；CI 与 Docker 安装验收。

## [0.1.0] — 2026-05-29 · 首发

HTTP 定时回调调度、Web/API 管理、基础安全与质量、技术文档与 Apache-2.0。

| 参数 / 接口 | 说明 |
| --- | --- |
| `cronpilot_log_id` | 每次触发的执行 UUID |
| `cronpilot_sign` | 回调签名（MD5） |
| `POST /api/cron/add_log` | 进度回传 |

- ORM / 参数化访问、密码哈希、SSRF 防护、统一 JSON、校验与服务层。

## Version index

| Version | Highlights |
| --- | --- |
| **4.4.0** | UTC task scheduling, personal time zones, local Dashboard dates, and task lifecycle and scope fixes |
| **4.3.0** | Request correlation, external log rotation, reserved task fields, Python 3.10–3.11 and isolated verification |
| **4.2.0** | Editing integrity, explicit status outcomes, stable post-commit handling, and isolated verification |
| **4.1.1** | RBAC Scope boundary hardening, database-current authorization, normalized registration-request group associations, stale-session revocation, and browser-backed verification |
| **4.1.0** | Task-trigger DNS/3xx hardening, database-generated IDs, execution observability, lifecycle protection, and reproducible packaging |
| **4.0.0** | V1 UI decommission, 7 P0 security fixes, timestamp BIGINT UTC, AJAX partial refresh (5 pages), overdue detection, orphan reconciliation, ghost job cleanup, inline form errors, Heroicons, Ruff lint |
| **3.0.0** | Console Mode UI, dual-mode switch (Classic/Console), dark theme, responsive layout, keyboard shortcuts |
| **2.9.0** | Task group affiliation (single-group), tag system (group-isolated), unified error pages, `code` field removal, API breaking change |
| **2.8.0** | User registration & approval, forgot password hint, concurrent prevention, anti-double-click |
| **2.7.1** | Documentation reorganization (7 subdirs), 3 new CI scripts, broken link/OPT fixes, post-mortem rule strengthening |
| **2.7.0** | Admin scope differentiation, audit log scope filtering, search, time-column indexing, doc reorganization |
| **2.6.0** | Color system consolidation, API access\_token hardening, S6 user-level token, query-only API docs |
| **2.5.0** | Execution state machine (B1) + per-task timeout (B2) + frontend form validator (F3-a) |
| **2.4.0** | Frontend modernization (Vite + Vue 3), reactive filter bar, password visibility toggle |
| **2.3.0** | API contract standardization (OpenAPI 3.0 + Swagger UI) |
| **2.2.0** | Structured JSON logging, Prometheus metrics, CSRF / timestamp bug fixes |
| **2.1.1** | Cluster mutex atomicity, production SECRET\_KEY, admin CSRF |
| **2.1.0** | Flask 2.3 + SQLAlchemy 2.0 runtime upgrade |
| **2.0.0** | Task center, GET/POST trigger, account lifecycle |
| **1.2.0** | Topbar identity, seed admin permissions, start/pause wording |
| **1.1.0** | Resource group isolation, self-service password change |
| **1.0.0** | Multi-user RBAC, task lifecycle, operation audit |
| **0.2.0** | Execution observability, dependency & deployment hardening |
| **0.1.1** | `/docs/` documentation portal, multi-version Python, CI |
| **0.1.0** | Initial release |

## Historical corrective-review references

Documentation-only reconciliation preserves all 32 original JPEG captures in an auditable archive and provides pixel-equivalent PNG views. [Preservation implementation, validation and corrective review](design/doc-evidence-and-postmortem-reconciliation-design-2026-11-11.html#implementation). Product APIs and historical release states are unchanged.

Retrospective links added on 2026-11-11; no new release or fresh execution is asserted. Historical plans and pending validation retain their original status.

### Security and data integrity

- [DNS failure handling and configuration reachability](postmortem/2026-08-SEC6-SSRF-dns-fail-open.html).
- [MySQL task-reference column width alignment](postmortem/2026-09-MySQL任务ID关联列类型修复.html).
- [Fragment-safe request signing and recorded request URLs](postmortem/2026-09-P2触发URL签名与记录不一致.html).
- [Protocol-specific parameters for pinned HTTP and HTTPS connections](postmortem/2026-09-PinnedIPAdapter-HTTP协议参数错误.html).
- [Role-specific execution summaries without raw event detail](postmortem/2026-09-RunInspector-raw-detail与时间线顺序.html).
- [DNS network-zone validation and pinned execution](postmortem/2026-09-SSRF内外网区域校验修复.html).
- [Legacy sessions without an authentication version and one-time migration](postmortem/2026-09-auth-version-session-failopen.html).
- [Role-aware redaction of execution-detail URLs](postmortem/2026-09-execution-detail-url-redaction.html).
- [Lifecycle-log exception handling, stored signatures, serialization and historical text](postmortem/2026-09-任务链路日志Bug修复复盘.html). The source includes a fourth correction and later design-review notes beyond its original title.
- [Disabled-account reactivation with preserved identity](postmortem/2026-09-停用用户同名恢复.html).
- [Seed-administrator disable protection across write paths](postmortem/2026-09-全局管理员可停用种子账号.html).
- [Database-generated identifiers and legacy-generator retirement](postmortem/2026-09-数据库自增ID生成器下线.html). Database ID transition record: MySQL revalidation was pending in that source.

### Observability and lifecycle

- [HTTP status labels consumed by the execution-detail template](postmortem/2026-09-RunInspector-http状态标签未消费修复.html).
- [Seconds in task schedule displays](postmortem/2026-09-task-detail-seconds-display.html).
- [Consistent next-run and overdue calculations](postmortem/2026-09-下次执行相对时间误显示.html).
- [Retired tasks excluded from the attention panel](postmortem/2026-09-任务中心下线异常任务Bug修复复盘.html).
- [Health presentation below the consecutive-failure threshold](postmortem/2026-09-健康度未满阈值误标健康.html).
- [Fallback presentation for known and future transport states](postmortem/2026-09-执行侧观测R1状态兜底修复.html).
- [Conservative network-exception and response classification](postmortem/2026-09-执行侧观测R2异常矩阵修复.html).
- [Distinguishing request initiation from response receipt](postmortem/2026-09-执行侧观测sent状态判定修复.html).
- [Transport-state presentation and its later exception-matrix refinement](postmortem/2026-09-执行侧观测传输状态误导修复.html). Read the later exception-matrix record for subsequent classification refinements.
- [Execution-stage mapping at the outer fatal-error boundary](postmortem/2026-09-执行侧观测外层fatal阶段映射修复.html).
- [Failure stages, transport states and HTTP-response semantics](postmortem/2026-09-执行失败分类与HTTP响应语义.html).
- [Pending and running results with matching in-progress filters](postmortem/2026-09-执行记录pending误标未知.html).

### Editing and approval

- [Signed edit-snapshot replay and isolated MySQL verification targets](postmortem/2026-10-RBAC两项P1快照回显与验收库隔离.html).
- [Group selection comparison and complete versioned audit validation](postmortem/2026-10-RBAC两项P2组选择与审计契约回退.html). Group and audit review: later scope correction is recorded separately; conflicting historical status text is preserved.
- [Batch approval identifiers validated before the first write](postmortem/2026-10-RBAC批量审批请求ID规范化缺失.html).
- [User-edit outcomes, native confirmation recovery and audit presentation](postmortem/2026-10-RBAC用户编辑U3前端回退与审计展示.html). The initial audit reader was subsequently tightened by the complete-version validation review.
- [Signed user-edit intent and no-change short-circuiting](postmortem/2026-10-RBAC用户编辑写前意图缺失.html). User-edit intent record: intent handling only; later transactional protection is a separate record.
- [Current-authorization writes, concurrent edits and transactional success auditing](postmortem/2026-10-RBAC用户编辑并发覆盖与审计分裂.html).
- [Editable-scope projection and preservation of out-of-scope memberships](postmortem/2026-10-RBAC用户编辑范围外组误删.html). Scope-projection record: the source described uncommitted work, not a published release.
- [Unchanged task edits without effective write-side effects](postmortem/2026-10-任务编辑无变更保存副作用.html).
- [SQLite atomic protection for the user-edit save boundary](postmortem/2026-11-SQLite用户编辑保存边界原子保护.html). SQLite protection record: user editing only; task subitems and release publication are not certified.

### Testing and verification

- [Authentication fixture review and historical repair plan](postmortem/2026-09-B1认证夹具复盘与修复计划.html). Authentication fixture record: historical plan; only the documented partial progress is asserted.
- [URL parser objects and the ORM static-analysis boundary](postmortem/2026-09-ORM-legacy-urlsplit误报修复.html).
- [Authentication and model-registration fixture contracts](postmortem/2026-09-P1测试夹具认证契约漂移.html).
- [Deterministic relative-time tests with an injected clock](postmortem/2026-09-dashboard-relative-time-test-determinism.html).
- [Regression-gate integration and context-independent infrastructure logging](postmortem/2026-09-regression-gate-cleanup.html).
- [Trigger terminology, technical identifiers and historical compatibility](postmortem/2026-09-trigger-terminology-cleanup.html).
- [Seven-outcome browser evidence and lock-cost descriptions](postmortem/2026-10-RBAC七状态浏览器验收与锁成本校准.html).
- [Lock-release observation before request-context cleanup](postmortem/2026-10-RBAC锁释放验收观察边界.html). Lock-observation record: verification-tool changes only; its uncommitted source status is historical.
- [Release automation permissions, source binding and uploaded-asset verification](postmortem/2026-10-发布工作流安全加固复盘.html). Release-automation record: local checks do not certify a remote workflow execution.
- [Task-edit baseline tools aligned with the current editing contract](postmortem/2026-11-任务编辑基线工具语义漂移.html).
- [Terminology checks with exact historical-evidence boundaries](postmortem/2026-11-术语门禁分类与历史证据边界.html).

### Design and documentation

- [Parent-demo alignment in a child design](postmortem/2026-09-R3-C设计偏离原方案DemoUI.html).
- [Keeping a design and its page comparison together](postmortem/2026-09-UX设计方案与页面对比拆分.html).
- [Documentation-index structure and registration integrity](postmortem/2026-09-文档索引结构损坏与登记丢失.html).
- [Compatibility and transaction semantics in an error-handling design](postmortem/2026-09-统一错误处理P0设计契约修订.html). Error-handling contract record: design revision only; planned implementation is not certified.
- [Design-delivery structure, terminology and review access](postmortem/2026-09-统一错误处理方案文档交付失误深度复盘.html).
- [Preserving referenced design demos in the repository](postmortem/2026-09-设计Demo未入库丢失.html).
- [Assessment delivery and historically incorrect completion labels](postmortem/2026-09-评估交付格式与测试状态漂移.html).
- [Identifying the intended section of a parent demo](postmortem/2026-09-误把Demo-C当成-B.html). Demo-section correction record: design alignment only; no implementation claim.
- [Historical release blockers distinguished from current release state](postmortem/2026-10-发布治理评估时态误判.html). This record concerns assessment wording; it is not a new product release blocker.

CronPilot · Release Notes · [Markdown](RELEASE_NOTES.md) · [索引](index.html)

---

[← 文档索引（HTML）](index.html) · [← 文档索引（Markdown）](index.md)
