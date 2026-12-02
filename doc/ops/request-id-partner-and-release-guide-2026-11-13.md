# Request ID 合作方接入与发布验证指南

> HTML 版：[request-id-partner-and-release-guide-2026-11-13.html](request-id-partner-and-release-guide-2026-11-13.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID 合作方接入与发布验证指南

2026-11-17 · rev.3（N2转发布验收） · 承接用户已确认的Request ID B8d；本指南是协议与发布核对说明，不表示合作端已部署。[当前整体验收](../design/request-id-b8-overall-acceptance-2026-11-12.html#validation)

v4.3.0任务保存入口禁止在URL query与POST JSON顶层配置cronpilot\_trace\_id/cronpilot\_sign；它们由执行端生成。历史冲突须在升级前由有权维护者盘点和修正；add\_log仍要求回传收到的执行编号，Header诊断ID职责不变。实施/未完成项见[当前设计](../design/v4.3.0-release-blocker-closure-design-2026-12-01.html#state)。

## 版本记录

rev.3（2026-11-17）：N2并入下次实际发布验收，暂缓独立工具/演练；N3评估另有待确认设计，不改变当前业务行为。

rev.2（2026-11-16）：同步外部logrotate修复与N1受控/生产边界。

rev.1：明确触发/异步/回传同T、原E与签名、认证和缺失兼容；列出缓存、日志与发布回退门槛。不新增API参数、模型字段或配置。

## 接入契约矩阵

| 边界 | 调用者与鉴权 | 产生/承接 | 缺失/非法及验证 |
| --- | --- | --- | --- |
| 独立Web/API入口 | 原用户/Token与scope、CSRF按现有接口 | 已有有效X-Request-Id采用；缺失/非法由B1生成HTTP片段 | 响应Header返回最终采用T，业务body/schema不变；不能凭T获得权限 |
| GET/POST业务触发 | CronPilot→原授权目标；原URL校验/pinning/签名 | Header承接执行T；默认业务字段cronpilot\_trace\_id=E，原cronpilot\_sign不变 | 合作端应保存实际收到的T/E。保留字段不要在业务配置中覆盖，否则原有POST保留策略可能导致E关联失败；此行为未被本批改写 |
| 异步任务/下游接口 | 合作方任务元数据及既有授权 | 任务自己的元数据显式携T/E；下游同T，不读取全局当前ID | 线程/队列不会因为CronPilot升级自动透传；任务重启/恢复后仍需保留 |
| POST /api/cron/add\_log | 原Bearer/用户token、cron:write及任务scope | Header为原T，form继续cronpilot\_trace\_id=E及content | 缺失/非法T按B1产生新片段，不能据E推导原T；正确E/认证下业务进度仍可写。拒绝路径应无新增进度行 |
| 代理/日志/交付 | 网关与采集运维 | 核对实际采用T，应用request\_id与日志别名trace\_id=T；execution\_trace\_id=E，数据库执行trace\_id仍E | 应用摘要不代表access日志/采集器已关联；HTML与同名MD均可/docs访问；浏览器只证明自身实际运行范围 |

## 1. 接入顺序与最小样例

1. 接收触发：读取X-Request-Id为T，从既有GET query或POST JSON读取E和签名；继续原验签，不把T纳入原签名。
2. 持久任务/异步：将收到的T和E作为该任务自身的诊断元数据传递。两个并发任务分别保存，不使用进程全局变量、Web Session当前ID或E替代T。
3. 发送下游HTTP或进度：使用该任务保存的T；一次业务链不要在每个HTTP发送点重新生成。旧接入方没有T时保持业务兼容，但只能按E定位执行，不能宣称全链同T。
4. 核对响应最终Header、应用日志和E归属；按时间、接口与已授权主体辅助排障，不能因相同T就认定请求来自同一用户。

下列仅为占位样例，不含真实凭据；接入方从收到的触发中设置环境变量。不要把示例当作任务重试或幂等协议：

```
curl --request POST "${CRONPILOT_BASE_URL}/api/cron/add_log" \
  --header "Authorization: Bearer ${CRONPILOT_API_TOKEN}" \
  --header "X-Request-Id: ${REQUEST_ID_FROM_TRIGGER}" \
  --data-urlencode "cronpilot_trace_id=${EXECUTION_ID_FROM_TRIGGER}" \
  --data-urlencode "content=phase_done"
```

API body没有新增request\_id。参数位置仍为form，不能把整个进度请求改成JSON并假设原接口支持。X-Request-Id是自定义UUID关联协议，不等同于W3C traceparent/span体系；不引入自动重试，不承诺重复进度去重或exactly-once。

## 2. 缓存与日志兼容

跟踪响应附private/no-store，并保留既有其他Cache-Control语义、重复Set-Cookie、业务status/body/Location及流式响应。静态/docs/OpenAPI/metrics豁免仍按各自原策略。网关/CDN是否实际遵守需要部署实测，不由工厂比较代替。

INFO完成摘要遵循当前日志级别；部署设为ERROR时不能宣称全请求摘要。当前WARNING/DEBUG文件持久化不是本批承诺；源代码调用数量也不代表运行或落盘数量。T不能作为Prometheus高基数标签。Gunicorn access日志当前没有专门T字段；header-only请求不能靠path自动取得T。

当前方案已确定并实现：两个worker继续共写原路径，应用通过WatchedFileHandler追加/重开，由Linux系统logrotate统一rename/create归档。不是另建日志服务。安装现有scripts/logrotate/cronpilot.conf.example与cronpilot-logrotate小时入口，独立配置不放入/etc/logrotate.d以避免重复管理；替换真实目录、服务账号与unit，并使用专用state/互斥。默认/preload双worker修复已受控验证；实际cron/systemd MainPID/USR1、挂载、账号权限及采集必须现场确认，步骤见[日志部署设计](../design/multiprocess-log-rotation-assessment-2026-11-13.html#delivery)。迁移时先停尽旧内部轮转进程，旧时间戳归档另行处理保留。

## 3. 发布及回退顺序

2026-11-17已确认：本次Request ID接入的N2按低风险发布准备项处理，[合并到下次实际发布验收](../design/request-id-n2-artifact-rollback-design-2026-11-16.html#decision)，不单独建设回退工具或重复全量验证；尚无候选/旧包演练结果，不能标回退PASS。下述步骤是实际发布时执行的清单。

1. 先部署兼容接收/响应/日志底座，再逐调用者接入发送；保留业务认证、scope、CSRF和URL安全，凭据不进入URL或测试证据。
2. 对每个实际合作目标验证接收、异步保存、下游与认证add\_log同T；分别记录GET/POST、缺失/非法T、代理改写、越权拒绝和零副作用。
3. 发布候选必须绑定实际工作树源码SHA与依赖；不要从未包含本轮未提交实现的HEAD打包后冒称候选一致。提交、CI、tag、生产发布需要各自真实结果，本轮不自动执行。
4. 撤回时先撤显式发送/浏览器接入，接收兼容可保留；这类旧发送方协议验证不等于完整版本切回。实际安装/二进制回退需要明确前版/候选制品和专用资源演练；不得reset开发工作区或回退其他安全修复。

## 4. 生产证据登记模板

每个目标登记：维护方、环境、接入版本/源码或制品SHA、代理/采集配置、运行日期、预期与实际业务结果、T/E脱敏关联、权限反向及副作用、资源清理、PASS/FAIL/NOT\_RUN。目标清单未知不算0个已完成；本地回环URL解析替身不能认证生产DNS/TLS/SNI。

目前实际合作方、网关/缓存/采集、logrotate生产部署和前版配对安装回退均以[N1当前验收记录](../design/request-id-remaining-work-review-2026-11-16.html#validation)为准。日志代码修复的受控验收已完成，不再要求另选进程独占或集中单写方案。必须分别声明本地合同、受控实验及生产状态，不能把诊断实验发现风险的PASS误读为部署安全PASS。

[文档索引](../index.html) · [Markdown](request-id-partner-and-release-guide-2026-11-13.md)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
