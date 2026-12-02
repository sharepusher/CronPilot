# 请求追踪恢复窗口真实路径验证（2026-11-09）

> HTML 版：[request-id-restore-reachability-2026-11-09.html](request-id-restore-reachability-2026-11-09.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 请求追踪恢复窗口真实路径验证

2026-11-09 · rev.1 · 用户要求“进行论证复现” · 已完成可用环境实验；未修改业务实现、未commit。

## 版本记录

rev.1：用真实页面导航及人为延迟的真实标签fetch检验[此前恢复窗口发现](uncommitted-full-review-2026-11-09.html#f1)。当前未观察到用户路径故障；缓存能力对照未命中，因此跨浏览器可达性仍未证实，不能用组件模拟直接认定当前产品P2。

## 验证契约

只在专用localhost:50995内存数据库中测试，真实Operator登录、生产表单/追踪JS/认证链；调度与外呼禁用。旧请求由测试进程延迟，不改生产JS逻辑、不合成pageshow、不创建业务任务。可见诊断记录真实pageshow/pagehide、performance.timeOrigin、表单种子及fetch完成；诊断脚本/简单控制页仅存在于专用fixture，不进入产品代码。开发服务127.0.0.1:5001保持原状。

## 1. 明确结论及下一步

- **用户操作正常：**新增表单输入标签后离开，再按浏览器后退返回，是应支持的正常流程，不需要用户先等联想结束。
- **实际观察正常：**可用IAB Chrome/156中，联想未完成时离开会取消前端fetch；后退重新GET表单，新文档、新ID，新查询使用新ID，未观察到恢复后继续沿用旧T。
- **不是全浏览器无故障证明：**允许缓存、无业务代码且无未完成请求的简单对照页也重新加载，没有观察到pageshow.persisted=true；原因字段为null。不能确认是no-store、浏览器/自动化配置还是其他条件阻止缓存，也不能据此覆盖其他浏览器。
- **处置：**此前代码组件中“人为置入pending后继续capture旧T”的事实保留，但真实用户路径触发尚未成立。原P2应归为“组件边界候选、产品可达性未证实”，不作为当前已确认产品缺陷阻断。暂不实施复杂上下文重构；以后若在可确认命中bfcache的环境复现，再冻结最小修复设计和优先级。

## 2. 实际步骤与观察

### 2.1 正常返回基线

真实Operator登录→新建任务→点击表单“返回”到列表→浏览器后退。离开前文档1794192756959.8、种子a22a87e2…；回来为新文档1794192765105.1、种子5cd244e4…。navigation=back\_forward，但pageshow.persisted=false。因此“历史后退”不等于“内存页面恢复”。服务端记录新的GET /cron\_add。

### 2.2 真正未结束的标签查询

在表单输入hold-slow-first；诊断pending=1，服务端hold\_start记录旧ID `5cd244e4-bb99-4ad7-83d3-f1223c556243`。点击“返回”再浏览器后退，未提前释放服务端延迟：

1. 原页面fetch在1794192786180记录suggest\_rejected；1794192786182发生pagehide，pending已为0、persisted=false。
2. 返回表单pageshow在1794192786673发生，persisted=false、pending=0，新文档1794192786531.3、新种子`efd3e129-eb4e-4378-81bb-f447954be1ab`。
3. 再次输入b3-after-return，真实GET /api/tags/suggest的Header和响应ID均为新ID efd3e129…，没有复用旧ID 5cd244e4…。
4. 之后才释放原服务端等待；原响应仍对应旧ID，但其前端请求已被取消。这也说明“服务器尚在等待”不能等同于“恢复页面仍持有未完成JS请求”。

动态表单和标签响应实际为`Cache-Control: private, no-store`。本轮不通过修改缓存头来制造产品故障。

### 2.3 缓存恢复能力对照

专用fixture提供简单A/B页面，响应Cache-Control为max-age=60、无未完成fetch、不加载产品组件。真实点击A→B→浏览器后退到A：A的文档标识由1794192812500.7变为1794192817585.1，pageshow.persisted仍false。对照没有证明当前环境能恢复bfcache，所以产品路径的阴性结果只适用于本次运行。notRestoredReasons为null，不能编造未缓存原因。

浏览器库存只有IAB和MCP Apps；原生应用控制服务启动失败，没有可用的外部Chrome/Firefox/Safari控制通道，未进行跨浏览器验证。

## 3. 证据与可复验方式

[隔离服务与诊断源码](evidence/restore-validation-2026-11-09/serve_probe.py) · [CUA可见诊断转录](evidence/restore-validation-2026-11-09/browser-observations.json) · [实际服务端观察](evidence/restore-validation-2026-11-09/server-observations.json) · [源码快照与旧审查差异](evidence/restore-validation-2026-11-09/source-integrity.json)。浏览器数据明确标注从实际CUA可见诊断转录，不冒称自动导出的HAR；服务端JSON独立归档，可按ID交叉核对。

```
.venv-py311/bin/python doc/qa/evidence/restore-validation-2026-11-09/serve_probe.py --port 50995 --output-dir /private/tmp/cronpilot-restore-new-empty
# 输出目录必须全新；仅内存数据库，禁止调度/外呼
# 浏览器打开 http://localhost:50995/rbac/login
# 专用测试账号 b3-operator / b3-isolated-browser（仅本内存环境）
# 正常导航：列表→新建任务→返回→浏览器后退
# 慢查询：先打开 /__review__/arm，再回新增页输入hold开头标签；
# pending=1时点击返回并后退；再次输入普通标签，对照前后文档/ID。
# 最后打开 /__review__/release 释放服务器等待。
# 对照：/__review__/control-a → Other control page → 浏览器后退。
```

不要向开发/生产业务库填写测试任务。fixture中的测试口令不对应现有业务账号。可用环境的复现服务保持运行供复验；重建时须先释放旧测试端口或另选端口。

**版本边界：**测试期间检测到工作区存在其他批次更新；当前JS、common、模板和测试文件与早前审查SHA不同。本任务未编辑产品源码；快照记录最终SHA和mtime。关键脚本在本次浏览器测试开始时实际返回200，随后304复用；mtime早于本次测试。不能将本实验称为原审查冻结版本的完整E2E。pending/rotate/capture的相关逻辑仍存在，组件级模拟事实与真实路径阴性并不矛盾。

## 4. 评估口径校准复盘

1. **定位：**此前报告将组件合成恢复事件的结果列为P2，用户容易理解成正常产品操作已经证实故障。
2. **根因：**审查直接根据状态机可构造的组合确定优先级，没有先验证真实浏览器是否能进入该组合；组件逻辑、浏览器可达性与产品影响未分层。
3. **验证漏洞：**Node fake DOM和原合成pageshow测试都不检查浏览器缓存资格，也没有实际可缓存对照，无法证明产品触发前提。
4. **修正：**新增本次真实导航/延迟查询实验及对照；回写旧审查的当前状态，保留原组件证据，不改产品实现。
5. **防护验证：**归档真实页面事件、文档ID、服务器新GET、前后请求ID和对照结果；明确对照未命中则结论只能为“未观察到，跨环境未知”。
6. **同类排查：**同时区分原生POST与自动导航、浏览器back\_forward与persisted、服务端请求未结束与前端持有未释放；不推翻已经成立的HTTP/日志单元测试。
7. **预防方案：**本报告§2/§3及新增serve\_probe.py固定“组件复现→真实导航→缓存能力对照→可达性判定”检查。以后此类问题必须记录persisted、文档标识及实际新GET，未验证前提时不得仅用合成事件关闭为产品P2或宣称全浏览器无问题。

## 5. 公开行为依据与限制

[浏览器官方bfcache说明](https://web.dev/articles/bfcache)区分完整内存恢复与重新加载，并说明异步任务暂停/恢复及persisted事件。[Chrome对no-store页面的说明](https://developer.chrome.com/docs/web-platform/bfcache-ccns)列出额外准入与淘汰条件，包括fetch/XHR响应no-store。它们说明可达性必须实测；并不能替代本应用实装浏览器的证据。

本轮只验证可用IAB环境；不声称浏览器被明确禁用了缓存，不声称所有浏览器不会出现原组件组合，不扩大为生产部署验证。当前决定是不阻断交付、不改业务代码，保留候选及复验入口。

## 6. 本次验证命令及实际门禁结果

```
.venv-py311/bin/python doc/qa/evidence/restore-validation-2026-11-09/verify_results.py
# PASS archive cross-check: real held request; cancellation; new ID; no-store preserved
# RESULT: NO_FAILURE_OBSERVED; BFCache positive control NOT_ESTABLISHED
.venv-py311/bin/ruff check doc/qa/evidence/restore-validation-2026-11-09/serve_probe.py doc/qa/evidence/restore-validation-2026-11-09/verify_results.py
# All checks passed!
.venv-py311/bin/python -m unittest tests.test_check_doc_completeness -q
# 4 tests, OK
bash scripts/check_pending_sync.sh
git diff --check
# 通过
```

两份本轮HTML源文档与生成Markdown逐字生成比对通过；本页及同名Markdown可从本地/docs访问。全仓同步/登记/链接检查的当次结果未全绿，原因是并行工作新增的`doc/design/request-id-b4a-form-rollout-2026-11-09.html`尚未登记、对应Markdown尚未同步；本任务没有替其他工作改写该文件或掩盖门禁失败。该外部状态不改变本次真实路径观察，也不表示全工作区已经可以提交。没有把此前108项测试/86条路由结果当作本次重跑。

[Markdown 版](request-id-restore-reachability-2026-11-09.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
