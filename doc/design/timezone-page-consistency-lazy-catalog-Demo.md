# CronPilot 页面时间与时区列表对比 Demo

> HTML 版：[timezone-page-consistency-lazy-catalog-Demo.html](timezone-page-consistency-lazy-catalog-Demo.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

**CronPilot**2026 18:00（UTC+09:00）

改造前改造后
[任务中心](#dashboard)[执行详情](#run)[任务详情](#task)

使用固定 UTC 样例。目录加载和失败为本地演示，不访问服务器。

# 任务中心

## 今日失败（UTC）

1 次

## 需要关注的任务

同步订单状态 · 最近失败

| 任务 | 最近执行 | 下次执行 |
| --- | --- | --- |
| [同步订单状态](#task) |  |  |

# 执行详情

## 执行摘要

开始

结束

## 执行时间线

1. 开始执行+0 ms
2. 收到响应+125 ms

# 任务详情 · 同步订单状态

## 调度

`0 9 * * *`　每天 09:00

下次执行

调度时区：UTC

[正式设计](timezone-page-consistency-lazy-catalog-design-2026-12-04.html) · [Markdown](timezone-page-consistency-lazy-catalog-Demo.md) · [文档索引](../index.html)

## 当前时间

站点默认 UTC（UTC+00:00）

搜索城市或时区

显示时区

未找到匹配的时区

重试
取消
保存

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
