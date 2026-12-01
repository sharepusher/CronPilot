# 未提交代码与文档全面审查及 Bugbot（2026-11-20）

> HTML 版：[uncommitted-full-review-2026-11-20.html](uncommitted-full-review-2026-11-20.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 未提交代码与文档全面审查及 Bugbot

rev.1 · 2026-11-20（Asia/Shanghai）· 结论：**4 项确认问题，当前不建议直接提交。**本轮只审查、复现和新增审查记录，未修复产品、测试或 CI，未 commit。

## 版本记录

rev.1：完整工作区清单、主代理审查与一次独立 Bugbot、当前门禁执行、连接前隔离探针、已安装 Chrome 补验及限制。结果仅对应本次工作字节，不以历史 PASS 替代当前验收。

## 审查范围与证据契约

基点 HEAD `764a3ad117eb0cff4335eb4bb843144d949937f7`；报告写入前 101 个已跟踪修改文件、914 个未跟踪文件，未提交文件共 1015 个。新增原始证据和二进制也纳入路径/字节数/SHA256清单：[完整清单](evidence/uncommitted-review-2026-11-20/inventory.json)。这是工作区相对 HEAD 的审查，不是分支 merge-base 审查。

主代理按生产调用链、资源所有权、CI 阻断和文档承诺审查；Bugbot 专项子代理独立审查一次，确认 F2。当前环境没有技能中指定的专用 `subagent_type=bugbot` 接口，实际使用通用子代理按 Bugbot 提示和未提交范围执行，不冒称调用了外部 Bugbot 服务。用户已经选择 Bugbot，因此不再询问审查类型。

- 产品：Request ID 解析/WSGI最终响应/缓存/ContextVar、URL同源和诊断字段剥离、认证与表单动作、JS快照/防重复提交/导航、执行透传、日志故障与外部轮转、下线权限可见性。
- 工具与CI：统一单测/JS/HTTP/浏览器/视觉门禁、独立基线审批、拥有资源与清理、后端验证工具、安装/容器生产验收及旧shell委托。
- 文档：全部HTML注册、双格式、全仓链接、图片资产与冻结保全、复盘、术语、OPT及本次历史记录适用边界。二进制主要以哈希、清单和相应判定器核对；未逐一重新执行全部历史归档。

## F1 · P1 · 新增默认发现测试调用未隔离的 smoke 工厂

**定位：**`tests/test_ui_test_contract.py:203–205`；调用 `scripts/smoke_routes.py:157–185`；默认入口 `scripts/run_unittest_gate.py:25–29`。

**触发：**在已有开发conf、未提前设置隔离环境的本地仓库执行统一 unit 门禁。discover 在加载该测试前已导入 config；`TestingConfig.SQLALCHEMY_DATABASE_URI` 已固定为磁盘 `data-test.sqlite`。smoke 内写环境变量太晚，且 `create_app('testing')` 后才改 app.config，无法重建已绑定的 SQLAlchemy engine。调度器默认仍启用，在 `db.drop_all()` 前就会启动并触及开发jobstore/业务读取。

**证据：**连接前探针先阻断真实 scheduler.start；第二阶段替换start为空操作并拒绝所有 Engine.connect，捕获到开发 `datas/job_log.sqlite` 和磁盘 `data-test.sqlite` 的连接企图。探针未打开这些连接。新增测试让此旧工厂风险首次进入默认unittest发现；HEAD的tests中未搜索到同类smoke调用。11月17日TS0文档已记录该风险，尚未永久解决，本轮不当作新根因包装。

**影响与建议：**运行声称内存隔离的单测可能改变本地持久化调度器状态，重建磁盘测试库；若外部指定了其它TEST\_DATABASE\_URL，后置配置也不能保护绑定目标。应在工厂创建前显式固定TestingConfig内存URI、关闭scheduler并安装连接前守卫；新增测试应在config已导入的情形校准持久化目标拒绝。仅由使用者临时设置环境不能修复默认入口。

## F2 · P2 · Docker创建响应丢失后留资源却记录清理成功

**定位：**`scripts/backend_test_resources.py:197` 与 `323–339`，影响 B4 MySQL/Redis 的 `OwnedDockerService`。

**触发：**daemon成功创建容器，客户端在返回ID前超时/断链/取消。仅正常返回才赋值container\_id；异常经过\_\_enter\_\_→close时它仍为空，close跳过docker rm，却记录cleanup=PASS并删除私有Redis配置目录。MySQL还可能遗留匿名卷。

**证据：**主代理与Bugbot均用生产类、Docker控制替身复现：`external_resource_remaining=["daemon-created-container"], container_id=null, closed=true, cleanup="PASS", private_configuration_exists=false`。这是故障边界复现，不宣称实际制造了Docker孤儿。

**建议：**创建前持久登记intent及daemon/nonce/name/image/mount；不确定结果必须按这些身份核对协调，再精确清理或明确ERROR保留现场。参照另一类 `scripts/acceptance_resources.py` 已有reconcile；其B4.4通过不能代替本类。补“daemon创建成功但客户端超时”的目标负控，断言无遗留且禁止虚报清理成功。

## F3 · P2 · 下线权限模板变更使冻结Request ID契约失效

**定位：**`tests/fixtures/request_id_coverage_contract.json:19`；对应 `app/templates/redesign/_dashboard_rows.html:92–96、115–118`；判定器 `scripts/verify_request_id_acceptance.py:117–118`。

**证据：**冻结模板SHA为 `27b58c3e4f94f9ba2c89a407232c587d9d2cf216a9e9d70aabec8140f0edc074`，当前为 `bb51c96badebaafe8dd7097497cb6c15833988de883164412b7299cc1e137cd3`。本轮逐项比对reviewed\_source\_sha256，仅此文件不匹配。1505项发现中TestCoverageOracle的两个用例均在正控处抛出 `reviewed_source_changed:app/templates/redesign/_dashboard_rows.html`，统一unit及依赖它的Request ID验收因此不能通过。

**建议：**审查本次权限可见性差量、调用点及证据适用范围后，更新受审契约和对应契约哈希pin并补关联验收。不能直接删除源码检查或将旧B8证据改写成当前PASS；下线权限修正本身与其引起的契约过期应分开判断。

## F4 · P2 · 合法新增截图引用与冻结元数据整体相等门禁冲突

**定位：**`scripts/check_doc_debt_reconciliation.py:210–214`；`doc/assets/screenshots/manifest.json:3126–3129`。

**触发与证据：**下线按钮评估新增了历史截图 `7a4d7aa83135fef5e27247a833f6bbb707400dc161cf8c8cee021d0bbe843f91.png` 的两条referenced\_by记录。图片SHA/字节数/来源/复核属性未改变，冻结existing-assets.json中却没有这两条新引用。检查器对整条asset字典做相等比较，因此实际CLI退出1：`existing_asset_metadata_changed`；新增doc-completeness CI步骤将必然阻断。这不是图片内容被篡改的证据。

**建议：**区分不可变来源/内容元数据与可增长引用索引；保留冻结记录，受控允许且验证新增引用、禁止删除旧引用，补追加合法引用正控及篡改原内容负控。不要删除真实引用或悄悄改冻结文件及其pin以凑绿。

## 本轮最新实测

- 只读preflight：PASS；资源目标检查明确未执行，不能当数据库隔离保证。
- 统一unit：1505发现/执行，1479普通成功、24 skip、0 failure、2 error，最终FAIL；skip未当通过。耗时476.552秒；详[逐方法结果](evidence/uncommitted-review-2026-11-20/unit-result.json.log)和[错误栈](evidence/uncommitted-review-2026-11-20/unit-errors.log)。
- JavaScript：自动发现6个cjs文件全部通过；受控HTTP：11项通过，含真实socket/auth/CSRF/DB，scheduler和触发为明确替身。
- 浏览器首次因Playwright浏览器缓存缺文件未启动；保留原FAIL及错误，不作为产品Bug。使用系统Chrome 157.0.8103.79补验：14场景PASS（12页面及Viewer两项403），真实登录/HTTP/截图，内存库、scheduler/trigger替身；结果与14张截图见[结果](evidence/uncommitted-review-2026-11-20/browser-chrome-result.json)和[归档](evidence/uncommitted-review-2026-11-20/browser-chrome-evidence.tar.gz)。
- 12项静态/文档检查：11 PASS、1 FAIL（F4）。Ruff、467个HTML注册、3733个链接、图片资产、OPT、HTML↔Markdown、复盘、UI契约、颜色、术语、pending-sync通过。完整命令及原始尾部见[检查清单](evidence/uncommitted-review-2026-11-20/checks.json)。写入本报告后另验注册/链接/同步和索引测试，结果见final-checks.json。
- `git diff --check`：PASS。本轮无产品字节修改，保留5001原服务；文档URL及登录页200、开发库表清单复核见final-checks.json。

### 复现命令与边界

```
# 安全缺陷探针：Docker纯替身，所有Engine.connect与scheduler.start连接前阻断
.venv-py311/bin/python doc/qa/evidence/uncommitted-review-2026-11-20/probe_review_findings.py
# 当前源码的冻结契约错误（纯扫描，不启动业务工厂）
.venv-py311/bin/python -m unittest tests.test_request_id_acceptance.TestCoverageOracle -v
# 冻结图片元数据门禁
.venv-py311/bin/python scripts/check_doc_debt_reconciliation.py --check
# 本轮已执行的统一入口；unit默认隔离风险见F1，修复前不要盲目重跑
.venv-py311/bin/python scripts/run_test_gates.py --gates unit js http browser --output-dir /private/tmp/cronpilot-review-20261120-gates
# 浏览器补验（必须使用新/空目录）
.venv-py311/bin/python scripts/run_test_gates.py --gates browser --executable-path '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' --output-dir /private/tmp/cronpilot-review-20261120-browser-chrome
```

## 执行偏差与验收限制

**本轮执行偏差：**主代理在完整追踪smoke资源边界之前启动了全量unit；随后读到TS0既有风险记录并尝试中止，但沙箱拒绝信号，取得权限时子进程已经结束。该测试实际执行并返回ok，不能据此认为隔离安全。之后只用连接前阻断探针定位，未再执行不安全smoke、未恢复或手工写开发库。没有运行前的开发库内容副本，因而无法证明或排除本轮对持久化jobstore/数据的影响；仅有事后表存在和登录页可用证据，不等于数据字节完整性。后续复验应先解决F1或在进程导入前配置隔离并加连接守卫。

本轮没有执行真实Docker/MySQL/Redis新矩阵、离线新venv安装、根Dockerfile新构建、生产部署、外部触发伙伴、受信任Linux视觉像素基线比较或远端Actions。Chrome页面身份验证不是Linux视觉签收，也不是所有交互端到端验收。历史B3/B4.4、Request ID、S2、TS0证据仅保留当时范围；不重签其源码变化后的有效性。未找到新的已确认Request ID权限绕过或数据写坏证据，不等于对所有运行组合提供无Bug保证。

建议先处理F1隔离风险，再处理F2生命周期完整性及F3/F4门禁一致性；修复需另按设计确认、七要素复盘和目标反例验收。本报告不包含修复，也不将审查建议当作已确认设计。

[Markdown 版](uncommitted-full-review-2026-11-20.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
