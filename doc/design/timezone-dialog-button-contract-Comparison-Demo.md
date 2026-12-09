# CronPilot 时区弹窗完整对比 Demo

> HTML 版：[timezone-dialog-button-contract-Comparison-Demo.html](timezone-dialog-button-contract-Comparison-Demo.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# CronPilot 时区弹窗对比 Demo

第三个问题 · 旧按钮类使前端静态检查失败。两侧使用同一组模拟任务和时点，可独立操作。[返回修复方案](release-scope-and-schedule-repair-design-2026-12-07.html#page-compare)

并排对比
Before 全页
After 全页
390 像素窄屏

## Before · 现有时区弹窗

## After · Redesign 按钮方案

## 怎么走查

1. 点击顶栏时钟，搜索 `Tokyo` 或 `Asia/Tokyo`。选择后按 Esc 或点「取消」，再打开看原选中项。
2. 再次选择 Tokyo 并保存。顶栏和任务钟点各前进一小时。样例当前时点从 Shanghai 12 月 4 日 23:43 变成 Tokyo 12 月 5 日 00:43，「今日已执行」从 2 条变为 1 条。
3. 输入一个不存在的城市查看空态。切到暗色或 390 像素窄屏，用 Tab、Enter 和 Esc 复查焦点、按钮顺序与恢复焦点。

## 差异和边界

| 项目 | Before | After |
| --- | --- | --- |
| 取消按钮 | `btn-secondary`，使用弹窗局部样式 | `btn-c btn-line`，沿用 Redesign 次操作样式 |
| 保存按钮 | `btn-primary`，被静态检查报为 `legacy-class` | `btn-c btn-accent`，使用 Redesign 主操作、焦点及交互样式 |
| 页脚样式 | 弹窗局部规则设置按钮背景、边框及间距 | 弹窗保留页脚布局，按钮外观由共享样式接管，避免高优先级局部选择器覆盖主按钮 |
| 保存与取消 | 原动作和顺序。Demo 使用固定样例和页内状态，保存约 350 毫秒后刷新样例。无实际偏好接口或调度状态写入。 | |

[Markdown 版](timezone-dialog-button-contract-Comparison-Demo.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
