# CronPilot 时区 · 页面演示

> HTML 版：[utc-display-timezone-page-Demo.html](utc-display-timezone-page-Demo.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

**CronPilot**搜索任务或操作…

浅色 / 深色运维用户

[任务中心](#dashboard)[任务详情](#detail)

**时区页面演示**改造前改造后[任务中心](#dashboard)[任务详情](#detail)

点击右上角的当前时间，搜索「东京」并保存。然后打开任务详情，核对显示时间与调度时区。

# 任务中心

业务组 · 订单运营

今日执行（UTC）**12**

运行中**2**

逾期未执行**0**

| 任务 | 调度 | 状态 | 上次运行 | 下次运行 |
| --- | --- | --- | --- | --- |
| [同步订单履约状态](#detail) | 每天 09:00 | 健康 |  |  |
| 汇总订单异常 | 每天 07:00 | 健康 |  |  |

[任务中心](#dashboard)

# 同步订单履约状态

order-fulfillment-sync · 订单运营 · 运行中

## 调度

`0 9 * * *` 每天 09:00

下次执行

调度时区：UTC

## 最近执行

执行成功

[正式设计](utc-runtime-user-display-timezone-design-2026-12-03.html#frontend) · [Markdown](utc-display-timezone-page-Demo.md) · [文档索引](../index.html)

## 当前时间

搜索城市或时区

支持英文城市名和 IANA 时区名，例如 New York、America/New\_York；部分城市也支持中文名。

可选时区 · 列表偏移按当前时间计算
使用站点默认
UTC
Asia/Tokyo
东京
America/New\_York
纽约
Europe/Paris
巴黎

未找到匹配时区

取消保存

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
