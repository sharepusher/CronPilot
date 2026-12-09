# CronPilot 任务调度时区设计与 Demo 评估

> HTML 版：[task-scheduling-timezone-design-review-2026-12-04.html](task-scheduling-timezone-design-review-2026-12-04.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# CronPilot 任务调度时区设计与 Demo 评估

评估 v1.5 · 2026-12-04 · 评估用户确定的统一 UTC 方案，并对照原设计 rev.1 与 Demo。代码基线为本地 HEAD `264ae7d`。

[设计 HTML](task-scheduling-timezone-design-2026-12-04.html) · [设计 Markdown](task-scheduling-timezone-design-2026-12-04.md) · [Demo HTML](task-scheduling-timezone-Demo.html) · [Demo Markdown](task-scheduling-timezone-Demo.md)

### 版本记录

v1.5 · 修正 Web 输入。用户按设置任务时的界面时区选日期和钟点，服务端确定 UTC 时点或规则，浏览器预览沿用用户所选的本地时间。

v1.4 · 补充专业性、准确性与合理性评估，验证固定 UTC 调度、跨日显示、一次性时间和 JobStore 持久化实例。

v1.3 · 按用户确认收敛升级范围。调度方案面向新建的 UTC 任务，历史数据及旧任务的迁移、兼容和补跑不纳入本次设计或验收。

v1.2 · 按用户明确的产品口径，统一使用 UTC 保存和执行任务调度，个人时区仅用于展示。地区调度案例保留为存量兼容证据。

v1.1 · 补充业内做法、CronPilot 推荐的夏令时规则和调度条目缺失的具体原因。

v1.0 · 交叉核对文档、实现、APScheduler 3.10.4 的行为和 Chrome 演示状态。

[总体判断](#verdict) · [首期推荐](#recommendation) · [任务示例](#examples) · [调度与 API](#contract) · [恢复与一致性](#recovery) · [预览与 Demo](#preview) · [修订与验收](#acceptance) · [评估证据](#evidence)

## 总体判断

**统一 UTC 是 CronPilot 本轮专业且合理的方案，可以作为下一版设计基线。**用户按设置任务时的界面时区选时间。系统在确认时换算，一次性任务保存唯一 UTC 时点，周期任务保存经确认的 UTC 规则。后续的个人时区切换只影响显示。本次验收从新建 UTC 任务开始。原 rev.1 的站点地区默认和逐任务地区规则应在设计修订稿中移除，Demo 应按新的表单和展示语义重新对照。

- **专业性高。**明确区分绝对时点、周期规则、时长和显示偏好。相同任务可跨部署复现，计划时间、开始时间与日志时间可以直接关联。数据库复用已有合适精度，API 的时间点表示应明确附带 UTC 标记或在原有字段契约中标注 UTC。
- **语义准确，需收拢运行链路。**只把时间戳存成 UTC 无法保证 cron 也是 UTC。应让创建、编辑、预览、注册、对账和恢复共享 UTC 解释。现有一次性过期判断依赖进程本地字符串，部分预估把带时区的时点降为本地无时区值，现有 API 时间序列化也可能采用站点显示配置。依据 `cron_validator.py::validate_cron_form`、`cron_schedule_display.py::next_fire_datetime`、`datas/utils/times.py::hms_to_str`。
- **范围合理，有明确产品取舍。**适合固定 UTC 的任务和跨区域运维。要求随地区夏令时保持当地钟点的业务规则超出本轮范围。填写周期规则时由系统处理跨日、星期和偏移换算。显示确认结果时，使用用户熟悉的本地日期和钟点。

## 首期推荐

### 调度和落库统一使用 UTC

- **周期任务。**用户按界面时区填写周期规则。服务端先换算并校验整个规则，再保存 UTC 规则。预览用输入时区回显下一次触发，注册和重建直接使用已保存的 UTC 规则。上海用户选每天 `09:00`，系统内部保存每天 `01:00 UTC`。
- **一次性任务和运行记录。**一次性输入用所选日期在输入时区的规则确定唯一时点，校验、保存和运行统一用 UTC。所选钟点不存在或有两个解释时，表单要求用户选一个能确定的时间。创建、修改、计划触发和实际执行等绝对时刻统一保存为 UTC 或沿用已有等价时间戳单位。持续时长独立使用时长单位。
- **显示偏好。**设置任务时，个人时区用于解释本次输入及回显。已保存任务的创建时间、执行日志及下次执行可按新的个人时区显示，原始时点、UTC 规则、JobStore 内容和版本保持原值。明确改期时，以本次编辑开始时绑定的输入时区换算。无变化或只改资料时沿用已保存规则。沿用既有业务日界政策，个人显示偏好不驱动统计条件。
- **升级范围。**以新建 UTC 任务为起点。上线方案无需为历史记录或旧任务建立迁移、时间重解释、兼容、回填或补跑流程。

地区周期策略用于解释原 rev.1 的设计取舍。通用背景参见 [AWS 调度类型与夏令时](https://docs.aws.amazon.com/scheduler/latest/UserGuide/schedule-types.html)与 [Google Cloud Scheduler 时区](https://docs.cloud.google.com/scheduler/docs/configuring/cron-job-schedules)。

## 任务示例与产品边界

1. **每天对账。**用户在上海表单上选「每天 `09:00`」，后台保存每天 `01:00 UTC`。同一次执行在上海显示 `09:00`，在东京显示 `10:00`。切换显示时区，再提交无变化的编辑表单，UTC 规则、已登记时点和任务版本都应保持原值。可用两个账号的页面和同一条 JobStore 记录交叉验收。
2. **每周任务跨天。**上海用户在表单选「每周一 `02:00`」，预览仍显示上海周一 `02:00`。以 `2026-12-07` 为例，内部对应 `2026-12-06 周日 18:00 UTC`。跨日和移位后的星期由服务端处理。
3. **一次性任务。**用户在上海表单选 `2026-12-05 09:00`，系统保存 `2026-12-05T01:00:00Z`。上海显示 `12 月 5 日 09:00`，东京显示 `12 月 5 日 10:00`。若 API 确认接受带偏移输入，`2026-12-05T09:00:00+08:00` 应规范化为同一个时点。过期判断直接比较时点，按接口声明的精度处理临界秒。新字段可采用带 `Z` 的 RFC 3339 UTC 表示。[RFC 3339 时间格式](https://www.rfc-editor.org/rfc/rfc3339.html#section-5.6)。
4. **日志和统计。**计划在 `01:00:00 UTC` 触发，实际 `01:00:04 UTC` 开始，延迟就是四秒。延迟、耗时和超时使用明确的时长单位。现行 Dashboard 的「今日」使用服务端日界，个人显示偏好仅格式化记录。例如 `12 月 4 日 16:30 UTC` 在上海已显示为 `12 月 5 日 00:30`。统计日界应在统计契约及界面标签中说明。依据 `app/repositories/cron_repository.py` 对 `local_today_start_hms` 的调用。
5. **调度条目缺失。**任务定义已提交、JobStore 写入失败时，用户可能看到任务但实际没有登记。若当天 `01:00 UTC` 已过，人工确认任务有效且条目缺失后，从次日 `01:00 UTC` 开始恢复。已暂停任务重建后保持暂停。正常重启且条目在库时，按原下一时点与已有迟到宽限处理。一次性任务已过期或消费状态不明时暂停恢复决策，避免重复发送请求。

### 正常重启与触发器缺失分别处理

任务定义在 `cron_infos`，下次执行计划由持久化 `apscheduler_jobs` 保存，分别经业务 ORM 和 JobStore 写入。正常重启读回已保存的计划。源码可确认的缺失路径是 `create_cron` 先提交任务定义，再注册触发器。若中间进程退出或注册失败，就可能只留下任务定义。配置示例还把两表对应的连接指向不同数据库，运营上若只恢复其中一边，也可能得到同样的结果。这些是故障场景，本次没有检查线上发生频率。

首期复用当前 `cron_check` 检测及人工恢复入口。正常重启沿用已有计划和既有补跑政策。只有确认条目缺失且任务的规则及时区可核实时，人工确认后才从下一个未来时刻重建，保留原暂停状态。数据库读取失败时明确提示原因，待恢复读取后核实。一次性任务已过期或执行状态无法核实时交由人工判断。`config.py::SCHEDULER_JOBSTORES`、`app/services/cron_service.py::create_cron / reschedule_orphan_task`、`app/crons.py::cron_check`。

## 调度语义与 API 兼容

### 原设计对照证据 · 地区规则的行为

以下复现记录原稿 rev.1 的地区调度行为。新方案用 UTC 规则，因此夏令时相关探针只作原设计的评估证据。

- 实测 APScheduler 3.10.4 中纽约 `2026-11-01 01:30`，传时区字符串得到 `06:30Z`，传 `ZoneInfo` 得到 `05:30Z`。纽约春季 `02:30` 的两个结果在本探针中都为 `07:30Z`，但字符串路径返回原墙钟与旧偏移，按 UTC 回转后当地实际钟点是 `03:30`。
- 同一探针的 Lord Howe 半小时切换中，字符串路径把 `2026-10-04 02:15` 对应到当地 `02:45`，`ZoneInfo` 路径给出次日 `02:15`。证据范围是本地 APScheduler 3.10.4、pytz 2020.1 和本机 ZoneInfo 数据。目标依赖钉住 pytz 2026.1.post1，须用目标镜像再冻结预期。

依据为 `requirements-core.txt`、APScheduler 3.10.4 的 `util.astimezone`、`CronTrigger.get_next_fire_time` 与本地探针。概念参考 [APScheduler 周期规则说明](https://apscheduler.readthedocs.io/en/3.x/modules/triggers/cron.html#daylight-saving-time-behavior)、[PEP 495](https://peps.python.org/pep-0495/)、[Python 3.11 ZoneInfo](https://docs.python.org/3.11/library/zoneinfo.html) 与 [IANA 时区数据库](https://www.iana.org/time-zones)。

### 高 · 本地输入与 UTC 执行的边界

表单和预览请求绑定输入时区及已确认的规范化结果。修改显示偏好后，已输入值仍按原表单的时区解释，或要求刷新预览后重新确认。已保存任务换算成任意显示时区时，资料-only 路径直接保留 UTC 规则。

周期规则换算应验证全年语义。固定时刻的每日、每周规则要处理钟点、分钟和星期移位。每月 1 日凌晨在 UTC 可能落入上月最后一天，不能把它机械地换成固定的 30 日或 31 日。复杂规则要能证明 UTC 表示等价才允许保存，否则提示用户调整规则，避免日期悄然改变。若输入时区有夏令时，建议在正式设计中以用户确认的首个触发时点确定偏移并冻结等价的 UTC 规则。其后地区偏移变化只改变显示，这一行为在保存前说明。

### 高 · 明确新建任务的 API 输入契约

`build_scheduler_kwargs` 把 `run_date` 原样交给 DateTrigger。公开 `CronUpsertIn` 说明是分钟格式，APScheduler 的日期解析还接受含秒及带偏移的日期字符串，实际 API 能走通哪些格式需要按入口验证。`validate_cron_form` 当前先用服务器本地字符串比较是否过期，`apply_status` 又按调度器时区做分钟比较。统一 UTC 调度后，两处都应改为同一个 UTC 时钟下的绝对时间比较，并定义相等时点和输入精度。

应分别列出 Web 创建、`POST /api/cron`、旧 `/api/cron/add` 的 GET/POST、API 按名更新以及新建 UTC 任务的后续编辑。Web 表单按明确标注的输入时区解释。机器 API 按单独声明的 UTC 输入契约解释，避免依赖调用者的个人显示设置。带偏移的一次性输入如属兼容接受域，应先规范化到 UTC。按 UTC 解释无偏移值的行为应在公开 API 文档中明确说明。依据 `app/api/schemas.py::CronUpsertIn`、`app/api/views.py::crons / crons_legacy`、`cron_validator.py::validate_cron_form` 与 `cron_service.py::upsert_cron_by_task_name`。

验收从新建任务开始。相同 UTC 输入在进程时区不同的环境中产生同一组 UTC 触发时点。

**在共用触发器构造处显式指定 UTC。**仅修改进程环境或调度器默认还会影响依赖默认时区的内置任务。应核对清理、对账等内置作业的预期频率和日期边界。依据 `config.py::Config.JOBS`、`cron_service.py::register_cron_job`、`cron_schedule_display.py::cron_trigger_from_item`。

## 恢复语义与两库一致性

### 高 · 把在库重启、主动恢复和缺失重建分成三条可验证路径

已登记周期任务按 JobStore 中的 `next_run_time`、`misfire_grace_time`、`coalesce`、`max_instances` 与执行器规则处理。`resume_job()` 从当前时间调用 `get_next_fire_time(None, now)`，但 DateTrigger 在首次查询时仍可能返回已过期的原时刻。独立暂停调度器探针确认，已过期 5 秒的 DateTrigger 调用 `resume_job()` 后仍得到原绝对时间。应把显式恢复时过期拒绝与普通重启时宽限窗口内允许的迟到触发分别写清，避免恢复规则误改重启语义。现有启动直接 `scheduler.start()`，若设计要求启动前核验，需给出放行位置和失败后的启动行为。依据 `app/__init__.py::create_app`、`CuBackgroundScheduler.py::_process_jobs`、`CuGeventScheduler.py::_process_jobs` 和 [APScheduler 的停机补跑说明](https://apscheduler.readthedocs.io/en/3.x/userguide.html#missed-job-executions-and-coalescing)。

现有显式重建 `reschedule_orphan_task` 捕获 JobStore 查询异常后继续，调用 `replace_existing=True`，并未显式保留暂停态。建议把状态分为已存在、确认缺失、读取失败、不可解码和配置冲突，并给出各自允许的操作及诊断。只有确认缺失、定义完整且生命周期允许时才重建。并发期间若目标已被注册，返回冲突或复读确认，不把已有对象当成可覆盖目标。新建 UTC 任务的恢复应验证其任务标识、版本、触发规则和生命周期。恢复输入不完整时返回可诊断结果。

### 高 · 相同任务 ID 防止重复记录的能力不等于防止重复执行

业务库提交后再写 JobStore，版本复读及触发器比对可发现一部分不一致。当前 `job_matches_target` 只比较触发器、调用身份、默认政策和暂停状态，无法证明实际下一时点相同，也无法证明哪个配置版本写入或已有时点曾经发出。执行器提交、JobStore 游标更新与外部 HTTP 副作用分属不同边界。当前执行记录的随机 trace ID 用于关联，无法作为同一计划时点的去重键。

rev.2 应明确区分定义匹配、调度落库、时点已提交、触发请求已发出和业务结果已确认。优先保证同一目标重复操作不覆写较新计划，业务状态在应用失败或回执丢失时可诊断，尤其覆盖当前 `save_status` 先提交状态再调用调度器的路径。调度身份或指纹要与 `edit_revision` 的职责分清，资料-only 也会推进编辑版本。JobStore 条目确认缺失后，在核实新任务规则和状态后，从未来时点恢复。依据 `cron_edit_apply.py::job_matches_target / apply_edit`、`cron_status_apply.py::save_status`、`datas/model/cron_infos.py::edit_revision` 和 `app/crons.py::cron_do`。

## 预览契约与 Demo

### 高 · 预览与实际登记需要明确共同的时间锚

同一构造器可以保证规则解释一致，仍有保存重算与实际注册之间的时钟竞态。APScheduler 3.10.4 在缺少 `next_run_time` 时于 `_real_add_job` 再取当前时间。每秒运行的任务可能在校验通过后跨过预览的时点。建议把周期预览承诺为“按此规则在指定锚点计算的预计下一时点”，正常时间流逝不拒绝保存，响应回显实际登记值。任务证据、授权或规则变化才要求重新确认。一次性以固定 UTC 时点进行校验，过期拒绝，若取舍是要冻结周期的首个登记时点，则须显式传入并定义跨界、暂停和误触发补偿。

凭证只对创建或有效调度变更生效。绑定有效目标业务组、授权后的规范化 UTC 规则、任务身份和版本，保存时仍重做 Scope 与编辑单元合并。个人时区切换只改变预览文字。需说明编辑校验过期如何反馈，仅编辑资料和无变化提交如何通过，以及同时勾选恢复时按哪个状态算预览。复杂或无解周期表达式的计算需要边界。在真实 Chrome 模拟晚到、网络失败、显示时区切换、表单不丢值和秒级连续提交。

**预览的零写入要落实到实际读取方法。**APScheduler 3.10.4 SQLAlchemyJobStore 的 `get_all_jobs()` 遇到无法反序列化的记录会删除该记录，内存 SQLite 已复现。编辑预览优先使用已授权任务的只读单记录快照路径，将缺失、读错和不可解码区分。请求校验发生在查询之前，失败时保留原 JobStore 字节。依据 `jobstores/sqlalchemy.py::lookup_job / _get_jobs`，并验证组内与组外结果、请求标识以及正常和异常路径的零业务/JobStore 写入。

### 中 · Demo 能展示概念，需要补真实表单与生命周期状态

- 演示能表达创建默认 UTC、纽约编辑、东京时间换算、一次性错时提示及缺证时只保存资料。其浏览器计算使用固定时钟和 `Intl`。JavaScript 用输入正好等于 `09:00` 来判定“当前下次执行”，没有已登记时点来源。建议加入模拟快照，令当前已登记、待保存预计和暂停后预计分别取不同证据。
- Before/After 共用精简表单，模拟周期只有每日时分，实际 Redesign 表单另有日、周、秒等字段和本地表达式预览。可见窗口还缺少暂停、已执行、触发器读取失败、凭证过期与保存冲突，以及提交后实际登记时点。建议同一完整调度区做对照，并保留实际返回按钮和 AJAX 反馈位置。Mockup 创建和编辑原定可编辑时区，rev.1 的只读方案需要在确认稿明确标出为范围取舍。
- 未知场景仍保留可编辑的任务名。现有 Web 并发编辑服务对名称摘要变更返回“任务名称不可修改”。设计 §4 将“仅改名称”作为零调度副作用验收，会测错入口。建议用允许修改的任务说明（`task_keyword`）作为资料-only 正控，再验证仅编辑资料时，已过期的一次性 UTC 计划不会被改写。依据 `app/templates/redesign/task_form.html`、`cron_edit_concurrency.py` 及 `cron_validator.py`。
- 错误使用 live region 和禁用保存能表达状态。还应让输入关联具体字段错误并提供可定位的更新反馈，让屏幕阅读器知道是哪个字段阻止了保存。个人时间行可直接标明 IANA 名称，同区时可合并相同展示。增补键盘和窄屏走查时应覆盖实际页面。

## 修订顺序与实施验收

1. **先冻结 UTC 时间契约。**在两种进程时区下用相同 UTC 输入断言新任务得到相同的 UTC 序列。覆盖一次性输入、UTC 跨日及星期、闰日、月末、空字段与显式通配符、秒级周期及无解表达式。时区切换样本用于校验本地输入的规则换算、跨日回显、表单打开后时区变化和保存后的 UTC 调度不变。以持久化前后的 UTC 序列作断言。
2. **独立合拢恢复一致性。**用专用 SQLite 与 MySQL 以新建 UTC 任务实际校验运行中、暂停、过期、已执行、JobStore 丢失或不可读、并发操作和结果不确定等场景。观察业务版本、触发器定义、实际 `next_run_time`、暂停态和真实触发次数。回退应记录当前 UTC 任务的调度状态，并说明如何暂停入口和恢复服务。测试只采用受控 HTTP 接收端，区分已计划、已派发和下游已接收。
3. **最后确认交互。**冻结端点方法、字段、鉴权与 CSRF、错误体、日志关联、节流、无写入约束，以及 Web 的本地输入和机器 API 的 UTC 输入契约。由两个受限组在真实 Chrome 走创建、详情和编辑，断言本组正常、组外拒绝、资料-only 与无变化不触碰计划，核对 API 请求按 UTC 输入契约解释执行时间。补齐测试入口和每批失败后的回退条件，再按 rev.1 已列出的产品门禁验收。

## 本轮证据与适用边界

- 四份文件交叉核对。HTML 包含可执行的 Demo 和导航。Markdown 为生成视图，Demo Markdown 仅含静态文本与入口，动态状态以 HTML 为准。
- 本地 APScheduler 3.10.4 在 UTC、纽约和上海三种进程时区下，显式 UTC 的每日、每周及一次性触发结果一致。跨日、上海和东京显示、冬夏固定 UTC 时点、带偏移输入等价断言均通过。
- 在独占临时 SQLite JobStore 中登记远未来的 UTC 周期、UTC 一次性和暂停任务。关闭并重建调度器后，UTC 规则、下一时点、一次性时点及暂停态均通过复读断言。首次探针用已到期的固定时点，关闭阶段发生执行器关闭竞态，结果未用于持久化断言。复读探针覆盖持久化和恢复读取。
- 本地纯触发器探针确认纽约和 Lord Howe 的 gap/fold 差异，独立暂停的内存调度器确认已过期 DateTrigger 可返回原时点，内存 SQLite 确认批量读取不可解码的 JobStore 行会删除该行。没有启动 CronPilot 应用、发送触发请求或连接开发及生产数据。
- 无头 Chrome 打开原设计及评估 HTML，执行 Demo 的 Before/After、UTC 与东京换算、纽约编辑、一次性缺口、重复时刻、过期、未知时区资料保存和 390 像素视窗无横向溢出检查。全部通过，无页面 JavaScript 错误。可在 Demo 选择「编辑已有任务 · 纽约」和「一次性」，分别输入 `2027-03-14T02:30`、`2027-11-07T01:30` 核对两种不同错误。
- 文档检查通过。`python scripts/html_docs_to_markdown.py --check` 确认生成 Markdown 一致，`python scripts/check_doc_completeness.py --check` 确认 511 份 HTML 已登记、零断链，`python -m unittest tests.test_check_doc_completeness -v` 通过四项检查，`bash scripts/check_pending_sync.sh` 通过。
- 本轮验证覆盖评估文档、原始模拟 Demo 和隔离的 APScheduler 探针。目标镜像、实际 Web 表单权限、公开 API、MySQL、应用重启补跑及外部触发时点，仍需在获准实施后以新任务验收。

### 复现纽约重复时段的触发差异

以下命令使用本地依赖，仅构造触发器并计算时点。比较两个 UTC 输出。

```
.venv-py311/bin/python -B - <<'PY'
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from importlib.metadata import version
from apscheduler.triggers.cron import CronTrigger

print(version('APScheduler'), version('pytz'))
now = datetime(2026, 11, 1, tzinfo=timezone.utc)
for zone in ('America/New_York', ZoneInfo('America/New_York')):
    trigger = CronTrigger(hour=1, minute=30, timezone=zone)
    fire = trigger.get_next_fire_time(None, now)
    print(type(trigger.timezone).__name__, fire.astimezone(timezone.utc))
PY
```

[Markdown 版](task-scheduling-timezone-design-review-2026-12-04.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
