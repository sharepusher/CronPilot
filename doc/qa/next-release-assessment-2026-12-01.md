# CronPilot 下一版本发布评估

> HTML 版：[next-release-assessment-2026-12-01.html](next-release-assessment-2026-12-01.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# CronPilot 下一版本发布评估

rev.11 · 2026-12-10

## 已验收的后续版本变更

- Task API scope updates now keep group and tag links consistent with the saved scope. Repeating an unchanged request leaves the task untouched.
- Manual retirement blocks new trigger requests. One-time tasks retain their execution result before they are marked ended.
- The top bar and time-zone picker use English city names. The selected zone controls page times and Dashboard calendar dates. The default is Shanghai (Asia/Shanghai).
- The time-zone picker uses shared console button styles, including visible keyboard focus.
- Task change records show effective defaults, including a five-second default timeout, and distinguish inherited values from explicit settings.
- New tasks are saved and scheduled in UTC. Machine API cron fields and one-time inputs without an offset use UTC. One-time task details returned by the machine API include a UTC timestamp such as `2026-12-05T01:00:00Z`.
- This change adds nullable configuration columns for UTC schedule provenance and personal display preferences. Existing task definitions and execution history require no data migration.

## 已通过的验收

- **v4.3.0 基线 `e9e25f5`。**标签源码两次本地构建一致，独立制品检查通过。Python 3.10/3.11 干净安装与 183 项解包黄金路径属于同一发布线的早期验收。[基线制品记录](../design/v4.3.0-release-blocker-closure-design-2026-12-01.html#local-release-package)
- **第一项独立 API 补丁 `596397d`。**基于 `e9e25f5` 独立提交。SQLite 和 MySQL 的新版 POST、旧版 POST/GET 共六组真实 HTTP 均通过，覆盖组关联、标签、重复提交和失败回滚。单测 1619 项通过，通用 API HTTP 93 项、黄金路径 183 项和 HTTP/Chrome 回归 77 项通过。补丁与验收证据分别位于 `.artifacts/v430-api-scope.patch` 和 `.artifacts/v430-api-scope-evidence.json`。
- **时区工作区合入第一项前的验收。**恢复与下线专项在 SQLite 和 MySQL 上均通过三批真实 HTTP，验证了下线后拒绝新执行、已获准的请求可以完成、一次性任务结果落库后结束。单测 1627 项通过，路由冒烟 45 项、通用 API HTTP 93 项、黄金路径 183 项和 HTTP/Chrome 回归 77 项通过。原单测跳过的 11 项真实 Web 集成已单独补跑并全部通过。时区弹窗按钮的静态门禁和 Chrome 专项均已通过。[第二项验收记录](../design/release-scope-and-schedule-repair-design-2026-12-07.html#lifecycle-fix-review)。Web 结果位于 `.artifacts/rev7-skip-closure-20261208/web-first.json`。
- **时区工作区本地合入后。**SQLite 与 MySQL 的新旧 API 六组真实 HTTP 全部通过，验证了旧组关联清理、标签归属、重复提交零写入、失败回滚以及仅改范围时下一次执行时点保持原值。两库各三批调度 HTTP 均通过，覆盖执行许可、下线与恢复竞争、一次性任务结果落库后结束。定向单测 48 项全部通过。结果位于 `.artifacts/timezone-api-scope-integration-20261208/`。
- **远端 CI。**维护者确认 GitHub `main` 指向 `a97a4e6`，该提交的 Ruff 和行为门禁（JavaScript、真实 HTTP、Chromium）均通过。此前 HTTP 门禁因测试引用未安装的 `bs4` 失败，现已改用标准库解析器。[修复与本地验收记录](../design/release-scope-and-schedule-repair-design-2026-12-07.html#behavior-ruff-fix-review)

13 项发布脚本仿真留到实际自动发布时由 CI 运行。

## 未解决的功能问题

截至 `a97a4e6`，本轮验收范围内没有已知功能阻塞。`v4.3.0` 原标签仍对应修复前的基线，其中 API 旧组关联残留问题已在当前 `main` 修复。[复现与独立补丁验收](../design/v4.3-api-scope-patch-2026-12-07.html)

Visual Regression 仍因 `CP_VISUAL_BASELINE_REF` 缺失或无效而未执行截图比对。视觉基线本轮不调整，截图比对仍待验证。

## 版本决定 v4.4.0

维护者确认按 v4.4.0 准备，部署对外仅开放查询接口。对外兼容说明聚焦 `GET /api/cron/detail`。新建或改期的一次性任务返回带 `Z` 的 UTC 时间字符串，周期字段按 UTC 日历解释。机器写入的 UTC 输入规则记入内部调用方升级说明。[兼容性与升级](../RELEASE_NOTES.html#v4-4-0)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
