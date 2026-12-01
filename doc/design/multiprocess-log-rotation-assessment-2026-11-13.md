# 双进程共享日志轮转丢失：评估与修复设计

> HTML 版：[multiprocess-log-rotation-assessment-2026-11-13.html](multiprocess-log-rotation-assessment-2026-11-13.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 双进程共享日志轮转丢失：评估与修复设计

2026-11-13设计 · 2026-11-16续验完成 · rev.2.2 · 本次修复受控验收通过，生产待验证。[最小实现](#implementation) · [配置样例](#configuration) · [验收](#acceptance)。无前端可见变更。

**范围与确认：**用户已明确确认按rev.2实施并完成真实双worker验证。本轮据此替换应用/访问日志处理器、提供系统样例和隔离验证；原B8实验继续作为历史风险负控。最终结论以§10实际续验结果为准。

## 版本记录

| 版本 | 日期 | 变更 |
| --- | --- | --- |
| rev.2.2 | 2026-11-16 | 恢复真实Docker引擎并关闭缓存API假就绪判断；完成双gevent worker默认/preload、四轮logrotate、USR1、worker替换、目标负控与系统保留/权限检查。本次受控验收PASS，生产NOT\_RUN；旧部分验收证据原样保留。 |
| rev.2.1 | 2026-11-16 | 按确认实现两个产品文件和系统样例；9项专项及冻结副本unit/js/http回归通过，实际浏览器登录正常。Docker引擎500阻断必需Linux双worker验证；整体PARTIAL\_ACCEPTANCE，生产未认证。 |
| rev.2 | 2026-11-13 | 推荐调整为 logrotate + 标准库 WatchedFileHandler；明确 root/private handler 不受 Gunicorn 默认遍历覆盖，保留官方 USR1 配合；固定轮转策略、小时调度、迁移与验收。取消新增 Python 包、进程锁协议及 fork 重建路线。 |
| rev.1 | 2026-11-13 | 完成丢失根因与四类方案比较，原优先候选为多进程安全第三方处理器。本版替代该推荐；原受控复验证据保留，不回写为修复通过。 |

## 交付契约矩阵

| 对象 / 调用方 / 认证边界 | 唯一性与责任 | 缺失 / 故障行为 | 关联与验收 / 交付 |
| --- | --- | --- | --- |
| info.log、error.log；HTTP/调度/模块 logger；原业务鉴权不变 | 应用只追加，不删除/改名归档；外部唯一轮转入口；保留 request\_id、execution\_trace\_id 等原字段 | 运行期重开/写入/格式错误保持业务隔离、固定脱敏 stderr 提示；路径不可写仍须启动失败 | 真实双进程外部轮转前后逐条核销，JSON/text 和等级分流不变 |
| access.log；Gunicorn 自定义 logger；无新接口 | 同样只追加，保留现有 JSON 字段；进入 handler.handle 的受保护通道 | 私有 handler 由 WatchedFileHandler 检测文件替换，不假定 USR1 自动覆盖；访问日志错误不影响请求 | 真实 Gunicorn 请求产生记录；轮转后写新文件且不重复、不丢失；不顺带新增 access request\_id 字段 |
| logrotate / root 调度 / 服务用户目录 | 只有一个小时入口、一个配置、一个 state；标准 flock 防止旧发行版调度重叠；所有手动验收也走同一入口 | 轮转/权限/信号失败返回非零；不使用 copytruncate、不无条件吞失败；由现有 cron 运维通道提醒 | 确认实际执行、权限及新 inode；轮转失败不等于业务自动重试；配置由 root 管理 |
| Gunicorn 原生日志 / 进程管理 | systemd 部署时向现有服务 MainPID 发 USR1，由 master 转发 worker；不新建 PID 文件、不按端口猜 PID | 服务正常运行时发信号失败须可见；非 systemd 模式不盲发信号 | 自有三文件不依赖信号；原生 Gunicorn 默认 stderr 不变；未来额外文件输出需对齐重开契约 |
| 文档 / 只读 /docs | HTML 源、同名 Markdown、双索引；不修改管理端页面 | 文档可访问不等于产品已修复 | 浏览器打开本页、HTML/MD 200；用户可按§7复验；生产未知事项单列 |

## 1. 为什么可以直接采用官方 logrotate 路线

**可以，而且对当前 Linux 裸机部署更合适。**前稿优先新增多进程处理器没有充分利用现有系统部署条件，虽然技术方向可行，但增加了包兼容和锁协议适配。本版改用成熟的外部统一轮转，让 Python 完全退出文件归档管理。不是简单再加一份配置：必须先移除进程内轮转，否则两套机制仍会争用同一文件。

[Gunicorn 官方部署文档](https://gunicorn.org/deploy/)给出的路线是 logrotate 后发 USR1 重开；[Python 官方 WatchedFileHandler](https://docs.python.org/3.11/library/logging.handlers.html#watchedfilehandler)则为 Unix 上配合外部轮转提供标准实现。两者组合无需自建日志进程或引入第三方 Python 包。

```
各 worker：只追加写入 → 发现当前路径换了文件 → 自动重开
                                    ↑
logrotate：统一改名 → 创建新文件 → 保留旧文件 → 按既定份数清理
                                    ↓
systemd 部署：向 Gunicorn master 发 USR1（原生日志配合重开）
```

改名与重开之间仍可能有少量记录落在刚改名的归档中，这些记录应保留并计入验收，而不是要求所有记录严格按时刻落到新文件。本修复解决已复现的轮转覆盖竞争，不把一般文件追加宣称为事务性审计存储。

## 2. 修复前现状与根因（rev.2设计时）

- `gun.py`：两个 gevent worker，使用 CronPilotLogger；没有配置 pidfile，原生错误日志默认 stderr。
- `app/logging_config.py`：\_SafeRotatingFileHandler 继承 TimedRotatingFileHandler；两个进程各自轮转 info.log / error.log，前者每小时、保留7份，后者每日间隔、保留15份。异常捕获不协调归档。
- `app/gunicorn_logger.py`：access.log 另有标准库定时轮转，保留7份；handler 在 master setup 中创建，access 直接 emit。
- `scripts/run_production.sh`：exec Gunicorn；仓库已有 systemd 服务样例，默认服务用户/组 www-data；Linux 安装支持 Ubuntu 与 CentOS/RHEL 系，不能假设所有机器的 cron 与 logrotate 版本相同。
- **关键源码细节：**已读 Gunicorn 22.0.0 的 glogging.loggers/reopen\_files 与 master/worker USR1 实现。其遍历已注册的命名 logger，不包含 root handler；私有 \_access\_handler 也未注册在 logger.handlers 中。因此仅添加 postrotate 发信号，不改这两个接入点，不能可靠让三类文件切换。

既有真实双进程实验复现：A 先生成归档，B 按相同归档名再轮转，删除刚生成的历史文件；A-before/B-before 丢失，独占对照四条齐全。风险证据保持 [原归档](../qa/evidence/log-rotation-assessment-2026-11-13/evidence.tar.gz)及[SHA](../qa/evidence/log-rotation-assessment-2026-11-13/evidence.sha256.txt)。这是修复前机制的强制交错/spawn负控，不是本版真实Linux logrotate验收。当前代码已改为外部轮转，受控Linux验收已通过，生产实际部署待验证，详§10。

## 3. 最小实现：两个产品文件

1. **应用 handler：**将 \_SafeRotatingFileHandler 的基类换为 WatchedFileHandler，名称调整为 \_SafeWatchedFileHandler，去掉 when/interval/backupCount/utc 等进程内轮转参数，使用追加模式、UTF-8。保留 handle/handleError 的固定脱敏提示、INFO 精确过滤、ERROR+ 分流、JSON/text 格式和 ContextVar 字段。
2. **访问 handler：**\_build\_access\_handler 使用同一安全 WatchedFileHandler；现有 JSON 构造保持原样，最终通过 handle 调用，覆盖 reopenIfNeeded 抛异常的路径。以小范围安全边界包含访问记录构造故障，避免异常冒出；不增加新日志字段、不改变写入目标。
3. **初始化清理：**替换当前本应用拥有的旧 handler 时先移除并 close，防止重复初始化遗留旧轮转对象；按实际所有权识别，不扩展成全局 logger 重构，也不关闭无关第三方 handler。

已读本机 Python 3.11 WatchedFileHandler 的构造、emit 和 reopenIfNeeded：写入前比较路径与打开文件的设备号/inode，发现变化后关闭旧流并重新打开。它不执行归档、删除或跨进程选主。这恰好使 root/private 接入不再依赖 Gunicorn 的遍历，无需覆写 reopen\_files、增加 fork hook 或把 root 全部迁入命名 logger。

Unix/macOS 本地与 Linux 均可使用；Windows 不在本方案支持范围。当前共享追加已完成长JSON/异常记录的受控并发实测，实际生产仍须验证；WatchedFileHandler 不是跨进程整条消息原子性的新增保证。无需重新初始化所有 fork 对象来解决轮转覆盖，因为 worker 已没有轮转权。

## 4. 系统配置：一份轮转规则、一个小时入口

以下配置已落盘为部署样例，**受控Linux运行已通过，尚未在生产安装或验证**。路径及 www-data 必须替换为实际部署目录和服务用户/组，不能将 Ubuntu 用户名原样用于所有 RHEL 环境。三个活跃文件路径不变；info 保留小时轮转7份，error 每日15份，access 每日7份。daily 为 UTC 日历日轮转，不再是某进程启动后累计86400秒；需在发布说明明确该边界。

`/etc/cronpilot/logrotate.conf`，root 拥有、服务用户不可修改；不放入 /etc/logrotate.d，避免系统每日任务再次处理同组文件：

```
su www-data www-data
create 0640 www-data www-data
missingok
notifempty
nocompress
nocopytruncate
nodateext

/opt/cronpilot/CronPilot/datas/logs/info.log {
    hourly
    rotate 7
}

/opt/cronpilot/CronPilot/datas/logs/error.log {
    daily
    rotate 15
}

/opt/cronpilot/CronPilot/datas/logs/access.log {
    daily
    rotate 7
    postrotate
        if /bin/systemctl is-active --quiet cronpilot.service; then
            /bin/systemctl kill --kill-who=main --signal=USR1 cronpilot.service
        fi
    endscript
}
```

这里仅在 access 实际轮转时发送一次官方 USR1；应用三文件依靠标准 handler 自动重开，并不要求每小时都发信号。Gunicorn 自带 stderr 无需轮转。非 systemd 启动时部署版配置移除 postrotate 段，不猜 master PID；当前三文件依旧按 inode 变化重开。若未来将 Gunicorn 原生错误日志改为文件，再为其新增匹配规则与可信 master 信号入口，不纳入本修复。

`/etc/cron.hourly/cronpilot-logrotate`，root 拥有、0755，实际路径由安装时确认：

```
#!/bin/sh
set -eu
export TZ=UTC
exec /usr/bin/flock -n /var/lock/cronpilot-logrotate.lock \
    /usr/sbin/logrotate --state /var/lib/logrotate/cronpilot.status \
    /etc/cronpilot/logrotate.conf
```

使用发行版自带 flock 包装唯一入口，兼容不能假设 state 自动加锁的老版本；手动执行也调用这个入口，不绕过锁直接 force。需要调试或强制验证时仅在隔离副本/隔离锁及 state 下执行。安装准备检查 logrotate 支持 hourly、su 等所用指令、flock/systemctl 实际路径、state 父目录、cron.hourly 调度实际启用且运行用户是 root。仅写 hourly 不会使默认每日调度自动变成每小时；不支持时不能宣布部署完成。

保留现状不启用压缩，采用 rename/create，不用 copytruncate。数字归档变为 info.log.1 等；旧时间戳归档不会自动计入新 rotate 份数，需运维一次性保全并按原到期策略单独清理，不能删除全部历史文件来完成迁移。禁用压缩也避免切换窗口仍写旧 inode 时被提前压缩移除；不因此承诺任意长时间停顿、断电或磁盘故障都无损。参考 [logrotate 手册](https://man7.org/linux/man-pages/man8/logrotate.8.html)。

## 5. 变更范围和明确不做

产品仅 app/logging\_config.py、app/gunicorn\_logger.py；增加 scripts/logrotate 下的配置和小时入口样例，补部署文档、Release Notes、针对性测试/隔离验证工具及七项复盘。B8 源合同因产品字节变化必须审阅后更新，旧证据原样保留。

不新增 Python 依赖，不改 gun.py worker 数，不加请求参数/数据库表/业务重试，不增加日志进程、队列、平台或应用级进程锁。现有本地启动不自动修改 /etc；部署人按说明安装系统样例。开发机未安装外部轮转时文件会持续增长，文档必须明确由本地运维按需轮转；不再保留一套自动 TimedRotating 作为隐式回落。Docker 无宿主轮转配置时也不宣称完成此部署，须按挂载、路径和轮转执行端补验证。

## 6. 实施步骤与迁移

1. **S1 产品最小改动：**两个文件去掉内部轮转，保留安全提示及字段；在自有临时目录验证 rename/create 后下一次写入切换 inode，两个进程均可切换，运行期重开失败不影响业务。
2. **S2 部署样例与真实验证：**补单入口样例/文档，隔离 Linux 上用实际 logrotate + 两个 Gunicorn gevent worker 验证；检查 hourly 调度、su/create 权限、信号和非 systemd 分支。测试不能只模拟 rename。
3. **S3 切换与交付：**停止所有仍在使用旧 TimedRotating 的进程；保全归档，先装好规则/小时调度并做 debug 校验，再启动新实现，实际轮转核验后启用。禁止旧内部轮转与外部规则同时操作，也禁止新旧实现混合滚动发布。补复盘、回归、本地可复验入口与生产清单。

若规则失败而应用可写，文件继续增长，cron 非零及磁盘监控必须可见；修配置后恢复外部轮转，无需重试业务。若需回退，先停新任务与写入者，不回到已知不安全的“双 worker + 内部轮转”；保留追加处理器、修复外部规则是优先恢复方式。真正回退旧制品必须另外准备并验证安全运行配置，本稿不编造回退已通过。

## 7. 简明验收标准

1. **源码：**三个活跃文件均无内部 doRollover/TimedRotating 写入者；所有调用点旧类名清理；只替换归档机制，不改变等级、格式、request\_id/execution\_trace\_id 或 access 字段。
2. **双进程实际轮转：**隔离 Gunicorn22/gevent23 两 worker 各产生可核销的应用/错误/访问日志；执行真实 logrotate 多轮，检查所有当前与归档文件：保留期内 missing=0、duplicate=0、invalid\_json=0；不能只查看新文件。包含中文、长消息和异常堆栈。
3. **重开边界：**写入时轮转、轮转后空闲再写、worker 重启；验证 root/private handler 无 USR1 也会写入新 inode；systemd 官方信号路径另测 master 及 worker 存活、不重启业务。无需穷举未经修改的所有 Gunicorn hook。
4. **故障：**重开权限错误有固定脱敏提示且 HTTP 业务正常；启动目录不可写拒绝；logrotate 规则/权限/信号错误非零可见。故障期间无法落盘的记录明示，不伪称无损。
5. **运维：**实际小时入口启动并记录成功，两个入口并发只能有一个执行，daily 不因每小时调用而每小时轮转；份数和文件属主正确；旧归档有保全/到期清理安排。隔离 force 不替代生产正常小时调度。

实现后的验收工具须接受自有临时目录/独立 state，不运行开发目录的 logrotate -f，不触发真实现有任务。保留旧不安全负控，新增关闭 Watched 检测/遗漏 access 的故障变体，确保判定器能发现错接。新类不再提供 doRollover，原 B8 探针需调整为明确的旧机制负控及外部轮转正控，不可简单让旧脚本报错或删除风险测试。

当前实际运行命令和结果见§10.3；文档门禁为 check\_doc\_completeness.py --check、check\_doc\_links.py --check、html\_docs\_to\_markdown.py --check、check\_terminology.py --check、git diff --check。产品实现还需 ruff check app/、受影响 Request ID 专项及统一 unit/http 回归；改 Python 后按仓库规范重启5001并浏览器登录/主页确认。生产还需真实挂载/权限、调度、磁盘监控、告警触达及实际轮转证据。

## 8. rev.2.1实施初期状态（历史）

本节与§9.3记录上轮阻断，已由§10续验结果取代；不代表当前Docker或受控验收状态。

**代码与样例已落地，整体部分验收。**已按确认替换应用与访问处理器，当前运行期安全边界和字段回归通过；未新增依赖或修改本机/生产/etc。必需的真实Linux双worker与logrotate尚未运行，生产阻断保留；详§9.3。

rev.2确认前的只读评估与文档校验属于历史设计阶段；不能替代实施验收。当前状态与本轮源码、完整输出、环境障碍见§9.3，原负控归档不回写。

## 9. 已确认实施、部署步骤与复盘

**本次实现：**两个产品文件使用同一安全 WatchedFileHandler；应用重复初始化只关闭自有handler，访问日志经过安全handle及构造异常边界。系统样例为 scripts/logrotate/cronpilot.conf.example 与 scripts/logrotate/cronpilot-logrotate，不自动修改开发机 /etc；gun.py、worker数、依赖和业务数据库不变。

### 9.1 Linux部署步骤

先读本页§4，以实际绝对目录、服务用户/组和systemd unit替换样例。非systemd启动移除postrotate；当前三个文件依靠标准handler检测重开，无需猜PID。以下是部署操作说明，本轮未对用户生产机器执行：

```
sudo install -d -m 0755 /etc/cronpilot /var/lib/logrotate
sudo install -m 0644 scripts/logrotate/cronpilot.conf.example /etc/cronpilot/logrotate.conf
# 编辑上述配置的路径、用户/组、unit；确认配置由root拥有且服务用户不可写
sudo logrotate --debug --state /var/lib/logrotate/cronpilot.status /etc/cronpilot/logrotate.conf
sudo install -m 0755 scripts/logrotate/cronpilot-logrotate /etc/cron.hourly/cronpilot-logrotate
# 确认实际cron.hourly已启用，logrotate/flock路径及所用指令受支持
# 停止所有旧内部轮转进程，再启动新版；不要新旧混跑
sudo /etc/cron.hourly/cronpilot-logrotate
```

debug只检查语法/计划，不执行轮转。第一次正常执行可能只建立state，并不立即生成归档；须观察后续正常小时/跨日调度及实际归档。生产不得以随意force代替正常调度验收。旧时间戳归档保全并按旧策略到期清理；新数字归档由新规则管理。磁盘容量和cron非零必须接入已有运维提醒。

### 9.2 修复复盘（七项）

1. **定位：**双worker的info/error/access各自执行同路径TimedRotating，导致归档被后轮转者覆盖。
2. **根因：**应用内轮转的文件所有权与多进程部署不匹配；集成时只验证能写日志，没有核对轮转协调协议和root/private重开接入面。
3. **测试漏洞：**单进程格式/异常测试不能暴露跨进程归档删除；原最小spawn实验只证明风险，不能认证外部系统轮转。
4. **修复：**三类文件统一追加与inode检测，归档操作由外部logrotate独占；访问构造/重开错误安全隔离，保留字段与业务响应。
5. **防护测试：**tests/test\_logrotate\_handlers.py测试真实rename/create、访问handler、故障提示、初始化所有权；scripts/verify\_logrotate\_linux.py提供真实Gunicorn/gevent与logrotate核销入口；rev.2.1时未运行，rev.2.2已完成实际执行及目标负控，见§10。
6. **同类排查：**已核对root、private access和原生stderr三种输出；app/不再有TimedRotating写入者；旧脚本明确改为历史标准库负控，不把其PASS解释为产品仍有风险或已修好。
7. **预防方案：**新增可独立重现的Linux专项工具，要求自有源副本标记、内存配置及禁止DB连接；保留无watch/漏access变体和记录缺失/重复负控。部署验收固定检查实际小时调度、唯一轮转入口、rename/create及三类文件切换，不再以文件存在替代轮转验证。具体路径见上两项，实际运行结果/命令见下节。

### 9.3 上轮部分验收记录（rev.2.1历史）

以下为已保全的上轮状态；最新结果见§10。

**整体：PARTIAL\_ACCEPTANCE；生产：NOT\_RUN，未就绪。**代码回归和本地登录正常；用户要求的真实Linux双worker＋logrotate属于必需项，当前NOT\_RUN，因此本次请求尚未完全闭环，不声称轮转问题已通过部署验收。

| 层级 | 实际结果 | 边界 |
| --- | --- | --- |
| 专项 | 9项PASS；ruff check app/、shell语法PASS | 真实rename/create、访问handler、重开/格式故障、等级和上下文；不是多进程外部轮转 |
| 冻结源码统一门禁 | PASS：1416项Python，1392通过、24跳过；6个JS文件；11个自有HTTP场景 | 自有完整副本隔离并发修改，数据库为内存/自有临时资源；129个app产品文件与主工作区逐字节一致。并行治理工具的后续工作区改动不在该快照认证范围 |
| 本地产品 | 登录页200；CUA实际POST登录成功并进入/cron\_list任务中心 | 保持5001运行、调度关闭；仅验证重启/认证/渲染，不触发业务任务；开发库只读表清单可见18张表，不宣称数据库字节不变 |
| 真实Linux双worker / 外部logrotate | NOT\_RUN\_BLOCKED\_DOCKER | Docker Desktop/API持续500，后端记录no route to host；构建、无网络容器创建、兼容API、官方重启及已报告残留进程清理均未恢复。没有任何真实轮转PASS证据 |
| 生产 | NOT\_RUN | 真实用户/挂载、hourly/跨日调度、原生USR1、容量告警、历史归档及安全切换仍需补齐 |

**实际命令：**`.venv-py311/bin/python -m unittest tests.test_logrotate_handlers tests.test_request_tracking.TestLoggingHandlers -v`（9项）；`.venv-py311/bin/ruff check app/`；`sh -n scripts/logrotate/cronpilot-logrotate`。冻结副本在.artifacts/logrotate-rev2-20261113/frozen，用同一venv执行 `scripts/run_test_gates.py --gates unit js http --output-dir ../frozen-gates-final`（最终PASS，重跑用新空目录）。已审B8 caller/route合同校验通过，新增两个日志源SHA；既有B0—B8归档原样保留，不冒称B8运行层已在新代码全量复认证。

**失败保全与修正：**主工作区运行受本轮工具补充、其他任务并发修改及沙箱HTTP禁绑端口影响，ERROR/FAIL输出保留；转入自有冻结副本、沙箱外自有HTTP。冻结首次单测因夹具Git历史只含app入口而缺config对象发生1项错误，补齐副本config/configs历史对象后该项复验通过，最终完整门禁重跑PASS；未改产品或放宽断言来“修绿”。可复现预防检查：在冻结副本先运行 `git cat-file -e HEAD:config.py` 和 `git cat-file -e HEAD:configs.py`，再运行完整门禁。没有向用户工作区提交Git commit。

**资源说明：**本轮Docker创建未返回容器ID，不能断言创建一定未发生；只清理本轮命名cronpilot-logrotate-20261113的命令也返回500，清理未获认证。引擎恢复后先仅检查/清理该命名资源，不停止其他项目。冻结副本/精确输出保留在.artifacts供复核；本地5001保持运行。

**文档交付检查：**check\_doc\_completeness、check\_doc\_links、html\_docs\_to\_markdown、check\_postmortem\_completeness、check\_doc\_debt\_reconciliation、check\_terminology、git diff --check、check\_pending\_sync均通过；旧证据与历史图片保全检查通过。HTML/MD及归档URL在交付时逐一检查。

**恢复后的下一步：**先完成隔离Linux实际logrotate的双worker默认/preload、无watch/漏access变体验证及份数/权限/调度检查，再更新整体结论；未完成前不发布多worker生产。然后由实际运维确认安装路径/服务账号、小时入口确实被执行、跨日保留及告警触达。强制轮转正控不替代生产正常时钟观察。

**用户复验：**http://127.0.0.1:5001/，使用现有本地admin账号（CUA已登录），期望进入任务中心；再打开本设计§9.3，期望显示PARTIAL\_ACCEPTANCE与Linux NOT\_RUN。后台无自动业务重试；不要求用户用现有任务执行触发来验收日志。

[实施与部分验收证据](../qa/evidence/logrotate-rev2-2026-11-16/evidence.tar.gz) · [SHA-256](../qa/evidence/logrotate-rev2-2026-11-16/evidence.sha256.txt)。含源码、样例、失败输出、最终门禁、历史负控、登录截图及Linux NOT\_RUN说明；无成功Linux日志轮转结果。

## 10. Docker恢复与真实Linux续验（rev.2.2当前结果）

**本次日志修复整体验收：PASS\_CONTROLLED\_LINUX。**此前受阻的真实Linux双worker＋logrotate必需项已完成，代码/本地回归与受控环境证据闭环。**生产：NOT\_RUN，待实际运维验证。**本结论只认证本次日志修复，不把B8合作方、真实网关、完整制品回退等其他未完成事项自动改成PASS。

### 10.1 Docker定位与恢复

最初Desktop CLI报告stopped，而version、镜像/容器读取仍返回数据；host日志明确记录apicache响应。读取成功不能证明Linux VM在线。完整执行Desktop stop后再start，再运行无网络、无挂载、自动删除的临时容器，实际返回LIVE\_LINUX\_CONTAINER/Linux，才确认恢复。此前仅start会返回“already running”，与引擎就绪并非同一判断。缓存与空闲VM机制参见[Docker官方Resource Saver说明](https://docs.docker.com/desktop/use-desktop/resource-saver/)。

已证实“API缓存可读＋Linux不可执行”的状态分离；此前自动唤醒失败的Docker内部具体原因未确证，不宣称修复了Docker上游缺陷。没有重置Docker数据、删除用户镜像/卷、修改context或关闭Resource Saver。保活容器仅用于本轮验证，结束后清理；正常空闲节省行为不应再被直接判为故障。

首轮真实启动另发现已有应用镜像缺APIFlask等当前固定依赖，未误判为轮转失败。保全该ERROR输出后，仅在专用验证镜像按仓库requirements.txt安装固定版本，逐项核对48个pin且pip check无冲突；产品依赖文件未改。旧镜像标签不再作为环境一致性证明。

### 10.2 实际环境、范围与结果

Ubuntu22.04容器、Python3.10、Gunicorn22.0.0、gevent23.9.1、logrotate3.19.0；源为本轮裁剪副本＋内存配置，无开发数据库/日志挂载，容器network=none。实际执行gun.py中的双gevent配置，HTTP为最小Flask夹具，使用真实setup\_logging、访问logger和Request ID上下文；禁止DB连接、不启动调度。不是完整业务应用或生产业务压力验收。主/worker正控在容器root下运行，权限专项另使用实际www-data UID/GID33。

| 场景 | 实际观察 | 结论 |
| --- | --- | --- |
| 默认非preload双worker | 560次独立HTTP；INFO/ERROR/access各560条。两个初始worker与一个替换worker有响应PID证据；四次真实外部轮转、同小时正常state、USR1及worker替换后继续写入。 | PASS：missing=0、duplicate=0、invalid\_json=0 |
| preload双worker | 656次独立HTTP；三类各656条。继承handler的fork路径、USR1及worker替换后再次轮转均实际执行。 | PASS：missing=0、duplicate=0、invalid\_json=0 |
| 记录核销 | 合计1216请求、3648条目标日志；从当前文件和全部保留归档按独立期望多重集核销。中文长JSON、异常堆栈、request\_id和execution\_trace\_id逐条验证；不要求跨进程全局排序。 | PASS；请求数量随替换worker就绪重试批次变化，不能硬当吞吐SLO |
| 关闭watch负控 | 故意禁用reopenIfNeeded，实际因inode\_not\_replaced被拒绝；不是把任意异常或非零退出当成功。 | EXPECTED\_REJECTION |
| 遗漏access负控 | 故意不写访问日志，实际因record\_multiset\_mismatch:access被拒绝。 | EXPECTED\_REJECTION |
| 小时与每日策略 | 真实样例规则；同小时重复正常执行不轮转；仅回拨自有state中INFO时刻，正常调用只轮转INFO，ERROR/access当日不动。 | PASS；受控due-state，未等待真实小时/跨日 |
| 份数与权限 | 18轮真实logrotate后，INFO7份、ERROR15份、access7份；剩余内容与允许保留区间完全一致；当前及归档www-data:33/33、0640。 | PASS；有意过期清理不当作误丢失 |
| 小时入口与故障恢复 | 执行原小时脚本，仅替换临时lock/state/config路径；真实flock争用拒绝、释放后恢复。实际UID33遇root-only替换文件时重开被拒绝，固定提示一次，日志调用返回False而未抛异常；恢复属主后下一条成功写入。 | PASS；不是PermissionError mock |
| 当前专项回归 | 13项PASS（原9项＋4项独立核销器校准）；校准包含丢失、重复、错误上下文、坏JSON、禁用目标守卫后放入重复但仍拒绝无关故障。ruff检查通过。 | PASS；本轮产品文件未再修改 |

上轮同产品字节的冻结副本unit/js/http结果保留（1416项、24跳过、6个JS文件、11个HTTP场景），本轮没有冒称再次整仓执行或为新工具重新认证全部B8。当前生产日志模块、gun.py和实际运行验证工具的SHA已逐项比对；48个运行依赖pin及不可变镜像ID另有记录。

### 10.3 可复验命令与证据

```
.venv-py311/bin/python -m unittest tests.test_logrotate_handlers tests.test_logrotate_linux_oracle tests.test_request_tracking.TestLoggingHandlers -v
.venv-py311/bin/ruff check app/ scripts/verify_logrotate_linux.py scripts/verify_logrotate_policy.py tests/test_logrotate_linux_oracle.py
# 仅在有本次所有权标记的Linux裁剪副本中，使用新空输出目录；policy工具需自有容器root以构造UID33权限夹具：
python scripts/verify_logrotate_linux.py --output-dir /owned-proof/default
python scripts/verify_logrotate_linux.py --preload --output-dir /owned-proof/preload
# 两项必须按精确原因失败：
python scripts/verify_logrotate_linux.py --mutant no-watch --output-dir /owned-proof/no-watch
python scripts/verify_logrotate_linux.py --mutant no-access --output-dir /owned-proof/no-access
python scripts/verify_logrotate_policy.py --output-dir /owned-proof/policy
```

原始目录为.artifacts/logrotate-linux-20261116：包含裁剪源码、固定依赖Dockerfile、初轮缺依赖失败、两轮正控、最终正负控原始文件/console、系统策略命令、环境与核销结果。源码副本须保留CURATED\_NO\_DEVELOPER\_DATABASE标记并使用conf.ci.ini作为conf.ini，禁止在开发/生产目录直接执行或挂载实际数据库。仓库样例和测试工具已落盘并纳入证据，未提交Git；本轮无产品代码变更、无生产部署。

[Linux续验完整证据](../qa/evidence/logrotate-linux-validation-2026-11-16/evidence.tar.gz) · [归档SHA-256](../qa/evidence/logrotate-linux-validation-2026-11-16/evidence.sha256.txt)。旧[部分验收归档](../qa/evidence/logrotate-rev2-2026-11-16/evidence.tar.gz)保持原字节，不回写NOT\_RUN为PASS。

### 10.4 仍待生产验证

1. 实际部署目录、服务用户/组、属主、umask、挂载/文件系统下的rename与inode可见性；容器overlay上的通过不认证宿主bind mount、NFS或跨主机。
2. 实际cron.hourly确实运行，正常小时/跨日轮转和容量上限被观察；本轮due-state和force不能代替真实时钟与负载SLO。
3. 真实systemd unit、MainPID和发USR1权限；本轮为直接向真实Gunicorn master发信号，没有运行systemd。
4. 旧时间戳归档保全与到期清理，停止所有旧内部轮转worker后全量切换，真实采集端跟随新文件及告警触达；本轮没有安装用户生产/etc。
5. 按实际流量确认磁盘增长、写入/重开失败提示、监控与安全恢复；不承诺断电、磁盘满、长时间暂停下绝对零丢失。

### 10.5 本轮修复复盘与预防

1. **定位：**Desktop应用/缓存API可读，但真实VM不可执行；首次启动还有旧镜像缺当前依赖。
2. **根因：**此前用只读API当引擎活性、用镜像标签当依赖一致性的证据，缺少真实执行层验证；Docker内部自动唤醒失败机制未被确证。
3. **测试漏洞：**单进程rename和本地单测无法认证Linux双worker轮转；非零退出若不核对原因，会将缺依赖错算为负控成功。
4. **修复：**完整停启后以真实无网络容器确认恢复，专用镜像对齐48个pin，再运行实际生产handler、gun配置和logrotate；未引入新产品依赖/平台。
5. **防护测试：**两种双worker模式、worker替换、USR1、四轮轮转、两项精确负控以及四组系统策略实测均通过。
6. **同类排查：**统一覆盖INFO/ERROR/access、root/private handler、UID33权限、小时入口及继承FD；上一轮命名资源缺失已实际确认。
7. **预防落地：**新增scripts/verify\_logrotate\_policy.py与tests/test\_logrotate\_linux\_oracle.py；上述unittest命令第三方可重现重复/缺失/上下文/坏JSON拒绝及禁用守卫校准。现场准入按“真实容器命令成功→固定依赖逐项核验→源SHA一致→精确正负控”执行，不再只看version/列表。源码、工具、命令和失败输出同时归档。

资源清理PASS：实际确认旧20261113命名容器不存在；本轮两个有标签且无挂载的验证容器已删除，--rm保活容器已自行退出，匹配本轮标签的残留为0；删除前实际扫描Gunicorn进程为0。保留验证镜像供复验，没有删除其他项目镜像/卷，没有修改Docker资源节省设置。5001登录页200，既有本地服务保留；本轮产品字节未改，无需重启。最终check\_doc\_completeness、check\_doc\_links、html\_docs\_to\_markdown、check\_postmortem\_completeness、check\_doc\_debt\_reconciliation、check\_terminology、git diff --check、check\_pending\_sync及shell语法均通过；旧图片/历史引用保全检查通过，HTML/Markdown与证据URL交付前逐一核验。

[Markdown 版](multiprocess-log-rotation-assessment-2026-11-13.md) · [文档索引](../index.html) · [B8 状态](request-id-b8-overall-acceptance-2026-11-12.html#implementation-validation)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
