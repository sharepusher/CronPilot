# 测试治理B1/B2专业复核、实施与验收

> HTML 版：[test-governance-b1-b2-delivery-2026-11-11.html](test-governance-b1-b2-delivery-2026-11-11.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 测试治理B1/B2专业复核、实施与验收

rev.1 · 2026-11-11 · 用户明确授权B1/B2。当前结果：B1/B2实现及本地验收完成；全仓既有门禁边界见末节。未提交代码；保留任务开始前工作树变更。

## 版本记录

rev.1：代码依据复核、B1规范/前置/命令引用、B2判定器修复与正反校准，隔离全量、真实HTTP和CUA页面验证；逐项复盘。

## 交付契约

| 对象/调用者 | 边界/失败行为 | 证据/交付 |
| --- | --- | --- |
| 规范与只读前置 | 前置PASS仅证明元数据读取，不表示业务/资源目标已验证；缺依赖/Git非零NOT\_RUN，未知工具异常ERROR。 | 权威规范+短规则+README，前置清单和可发现命令测试。 |
| HTTP/浏览器 | 本次随机端口内存服务，真实工厂登录/Session/CSRF/权限/DB；调度与触发执行为显式替身，不连接开发库或外部地址。 | 原始HTTP测试/副作用观察；CUA管理员与viewer截图；不是云端视觉比较。 |
| 检查器/持久化 | 生产判定函数和真实SQLite文件重开；错误放行必须失败，失败截图不发布覆盖旧基线。 | 修复前失败日志、通过日志、关系丢失负控、生产NoOp失效负控。 |
| 产品/CI/发布 | 产品app和workflow与本轮起点指纹一致，未迁移API或业务权限。B3–B5独立保留。 | 源码边界记录、HTML/Markdown双格式、索引及本地URL。 |

## 1. 准确性、合理性与专业性复核

**结论：**B1/B2针对已证实的保证缺口，方向成立；本轮实现补足可执行的判定边界和证据口径，保持原业务契约与既有测试框架。

| 对象 | 准确性 | 合理性/取舍 | 专业性与实际落点 |
| --- | --- | --- | --- |
| B1规范 | “默认内存”与“禁止开发库”分离；临时文件是为重开/持久化能力，而非因内存引擎没有约束/ID复用。 | 保留原故障经验和专用内存守卫；简短mdc引用权威源，不再复制测试数量/历史框架。 | [规范](测试质量与验收规范.html)、tests/README.md、cronpilot-testing.mdc；test\_preflight只读且不虚报业务PASS；完整执行汇总仍在B3。 |
| F02 HTTP | 当前CSRF拒绝是HTTP200+errcode1；权限拒绝403，不能混同。正向应整数0且任务/目标结果正确。 | 不改产品响应以迎合测试；先证明身份，操作采用明确目标，拒绝后核对状态。 | 生产真实工厂HTTP7项成功；5次否定请求的理由、调用次数和状态可观察。执行器替身只写真实JobLog，不声称外联执行已测。 |
| F03视觉 | 访问成功必须匹配状态、最终同源路由、main作用域和heading；业务管理员有权限，viewer错误页无对应main。 | 共享清单避免漂移；全场景验证完才发布截图，保留旧基线；像素尺寸不裁剪。 | 确定性替身校准完整capture/compare流程；真实CUA另外验证全部目标页面。未运行Python Playwright截图runner的真实浏览器全链路，未重建正式基线，CI独立参考问题仍在B3。 |
| F05生命周期 | 原始delete产生孤儿是旧模型演示，非当前支持的产品下线入口。 | 替换成create→retire→create，明确旧身份和关系保留、新任务独立，不改生产删除策略。 | 真实文件库独立engine重开；故意删除旧关系使同一回归测试精准失败，无skip。原用例源保存在证据中。 |
| F06指标 | 测试实际生产except ImportError兜底，不再测测试文件复制类。 | 子进程隔离可选依赖缺失、注册表及环境，不增加产品依赖。 | 全部生产导出及链式API可用；删除导出/破坏生产方法会被校准检出。 |
| F07冒烟 | 必需内容对空串/None也必须失败；宽状态冒烟仍只是无500。 | 只改一个判定条件，保留既有路由契约。 | 空/错正文、错状态和500负控，合法正文/仅状态正控；实际86路由通过。 |

实施前已核对生产路由、CSRF、JSON序列化、指标模块、create/retire服务和源模板；证据前置SHA见[起点](evidence/test-governance-b1-b2-2026-11-11/before-source.json)，范围结果见[稳定性记录](evidence/test-governance-b1-b2-2026-11-11/scope-stability.json)。此处B1/B2均指测试治理设计批次，不是Request ID同名批次。

## 2. 已实施内容

- B1：新增QA权威源、专用短规则和只读前置；更新AGENTS/project/documentation及测试README。历史P0手册加适用范围，现行发布资产文档纠正测试模块入口。tests.test\_testing\_documentation用AST检查现行代码块的模块/类/方法和脚本路径，历史/计划文档不误报。
- B2：smoke空正文拒绝；共用视觉页面清单/身份、完整截图集暂存后发布、尺寸差和非法阈值拒绝；HTTP先核对真实登录、精确正向成功及原因特异拒绝；生产NoOp兜底子进程；支持的下线再建身份关系重开回归。
- 新增隔离HTTP验证工具仅管理自身内存进程，用于本轮校准和后续重现；不把它当作所有服务/浏览器测试的统一执行器。

## 3. 实际验证

**最终隔离全量：**1312项，1288通过，24跳过，零失败/错误，485.209秒，退出0。跳过为11条实时HTTP显式禁用和13条缺jq的发布shell；逐项原始输出见[日志](evidence/test-governance-b1-b2-2026-11-11/full-final.log)和[摘要](evidence/test-governance-b1-b2-2026-11-11/full-final-summary.json)。本次全量不为跳过能力背书。

```
SKIP_INTEGRATION=1 .venv-py311/bin/python -m unittest discover -s tests -p 'test_*.py' -v
# cwd: /private/tmp/cronpilot-gov-b1b2-final
# Ran 1312 tests in 485.209s; OK (skipped=24)
.venv-py311/bin/python -m unittest tests.test_testing_documentation tests.test_test_preflight tests.test_test_governance_validators tests.test_metrics tests.test_cron_persistence -v
# 39项通过，零跳过
.venv-py311/bin/python scripts/verify_test_governance_b2.py --output-dir /private/tmp/cronpilot-gov-b2-http-host
# PASS: 7项，0跳过，5次否定请求，1次执行替身
.venv-py311/bin/python scripts/smoke_routes.py --check
# 86路由通过
```

实际定向日志见[targeted](evidence/test-governance-b1-b2-2026-11-11/targeted-final.log)，路由见[routes](evidence/test-governance-b1-b2-2026-11-11/routes.log)；HTTP见[原始测试](evidence/test-governance-b1-b2-2026-11-11/http/http-tests.log)、[服务端状态/调用观察](evidence/test-governance-b1-b2-2026-11-11/http/observations.json)和[摘要](evidence/test-governance-b1-b2-2026-11-11/http/result.json)。HTTP已单独执行的7项与全量中被跳过条目重叠，不能合计成新的独立测试数；其余4条HTTP仍未验证。

修复前新增检查器校准实际失败，见[red日志](evidence/test-governance-b1-b2-2026-11-11/red-before-fix.log)；现在同一目标已通过。关系丢失负控使实际持久化回归产生1次预期失败、零错误/跳过，见[校准](evidence/test-governance-b1-b2-2026-11-11/lifecycle-negative.json)及[日志](evidence/test-governance-b1-b2-2026-11-11/lifecycle-negative.log)。前置PASS记录见[manifest](evidence/test-governance-b1-b2-2026-11-11/preflight-final-manifest.json)，其中明确tests未运行、资源未验证。

首轮1311项全量日志保留为full.log；Git只读边界及依赖夹具调整后，以最终1312项全量为当前证据。中间一次被替代运行未产生完整摘要，保留full-superseded-incomplete.log，不计为通过。缺Playwright校准的完整12项输出见[日志](evidence/test-governance-b1-b2-2026-11-11/no-playwright.log)。

### 真实浏览器与截图边界

本轮CUA在独立内存服务真实POST登录gov-admin，并逐页确认全部12个目标的最终路径、main作用域和标题；另以gov-viewer真实登录验证/cron\_add和/rbac/users为“无权访问”，错误页无业务main。逐页结果见[管理员](evidence/test-governance-b1-b2-2026-11-11/browser/admin-page-identities.json)与[viewer拒绝](evidence/test-governance-b1-b2-2026-11-11/browser/viewer-denials.json)；服务HTTP状态见[服务日志](evidence/test-governance-b1-b2-2026-11-11/browser-server.log)。

![业务管理员的新建任务页面身份](../assets/screenshots/02e478eb989bc54b1aa5590ace29e34c4a78c0ada8f089280406dd2437c6a6aa.png)![只读角色无法访问任务表单](../assets/screenshots/7a4d7aa83135fef5e27247a833f6bbb707400dc161cf8c8cee021d0bbe843f91.png)

这些是本次真实浏览器验证，不是历史回放；也不是Python截图脚本真实Playwright运行或独立基线视觉比较。捕获/比较的失败分支由确定性替身及真实Pillow校准，保证边界分别记录。

## 4. 合并根因复盘（七要素）

| 要素 | B1文档/环境 | B2判定器 |
| --- | --- | --- |
| Bug定位 | README、规则和P0旧手册混用；发布设计引用不存在模块；前置缺Git/运行时曾使审查失败。 | HTTP允许403、capture只要有一页就成功、compare裁剪差异、metrics复制类、原持久化复现后skip、smoke空body绕过。 |
| 行为根因 | 以手抄历史计数/说明代替可执行源，环境准备只关注DB隔离而未验证工具/Git契约。 | 将“返回/没有异常”当作成功，未建立独立错误判定；用测试中的复制对象代替生产分支；将旧模型演示当现行生命周期。 |
| 测试漏洞 | 原文档门禁只检查HTML/链接结构，不验证命令符号；前置没有缺依赖/Git的原因特异检查。 | 没有对检查器输入错误状态/空内容/部分矩阵/尺寸变化做正反校准；仅检查无CSRF文案或最终结果；复制类不随生产退化。 |
| 修复 | 单一QA权威、短规则引用、现行入口与历史范围；只读preflight元数据清单和命令AST检查。 | 精确HTTP与身份/状态；共享视觉身份及完整暂存发布；尺寸失败；真实生产兜底子进程；支持的下线再建及独立重开；smoke内容条件。 |
| 防护测试 | test\_test\_preflight覆盖合法、缺依赖/Git、未知异常脱敏、非空证据拒绝、SHA变化；test\_testing\_documentation覆盖模块/类/方法/脚本缺失。 | test\_test\_governance\_validators覆盖403/业务错误/错原因、空/错正文、缺/错页、部分截图保护、非法阈值/缺基线/尺寸；metrics故意损坏生产导出/方法；lifecycle真实负控。 |
| 同类排查 | 已核对测试总则、AGENTS、文档落点、现行发布命令；历史计划/归档不被批量改成当前事实。 | 两视觉入口都改为共享检查；检查HTTP同模块各入口、指标全部兜底导出和同层生命周期。其他CSRF HTTP模块、CI自动重建、总验收外部清理仍有独立待办，不宣称全仓已关闭。 |
| 预防方案与位置 | 新增scripts/test\_preflight.py和tests/test\_testing\_documentation.py，以上命令可重现；新cronpilot-testing规则引用权威源，禁止复制计数/混称边界。 | 新tests/test\_test\_governance\_validators.py及生产模块子进程校准进入现有discovery；共享scripts/visual\_verification.py消除双份页面定义，错误放行有具体反例，非“加强Review”口号。 |

## 5. 环境故障处理与局限

首次HTTP因沙箱禁止绑定端口未运行，日志保留；在获批准的宿主权限下重跑通过。初次全量副本因磁盘空间不足未形成运行结果，已在明确批准后仅清理本任务创建的旧副本/失败目录，改用共享只读Git对象并复制独立索引，重建隔离副本后完成全量。未删除仓库源文件或历史证据，未停止原服务。

本轮只改变验证工具、测试及规范。F01自动重建基线、JS/浏览器CI接入、完整统一执行清单（B3），真实MySQL/Redis及verify\_all资源清理（B4），全量历史命令/性能治理（B5）均未关闭。没有对生产外联触发、真JobStore或跨平台截图差异作新保证。原Scope/鉴权/编辑待确认能力保持原状态。

## 6. 可执行复验与交付自证

原服务文档入口：http://127.0.0.1:5001/docs/qa/test-governance-b1-b2-delivery-2026-11-11.html，无需登录。产品字节未变，因此按已授权B1例外保持原服务，不重启调度器；开发库表清单须在末节环境检查记录。新规范入口见本页第1节。

独立内存预览：http://127.0.0.1:63118/rbac/login；测试账号gov-admin / gov-viewer，临时专用口令见scripts/verify\_test\_governance\_b2.py的PASSWORD常量。均为本次自建内存账号，不是用户既有凭据；文档不复制口令。打开/cron\_add：管理员应显示“新建定时任务”，viewer应显示“无权访问”；执行/调度边界为替身。若进程已退出，用规范§6的HTTP命令自动重新创建随机端口并验收，或以--serve启动自有内存预览。

**Agent自证：**默认全量1312项、1288通过/24跳过；专项39通过；真实HTTP7通过；路由86通过；新增生产/测试输入与全量副本SHA完全一致，见[指纹对照](evidence/test-governance-b1-b2-2026-11-11/full-source-match.json)。产品app/workflow相对本轮起点无变化，原登录页和报告/规范双格式URL均HTTP200，开发库18张表保留，服务继续运行。

HTML↔Markdown、索引登记、文档链接、术语、当前命令/索引/版本相关15项、发布文档13项、ruff app及新增工具、pending-sync、git diff --check通过；JS四份脚本均退出0，见[组件JS记录](evidence/test-governance-b1-b2-2026-11-11/js-results.json)。各项原始退出码见[终验日志](evidence/test-governance-b1-b2-2026-11-11/final-gates.json)。

**全仓尚非所有门禁通过：**图片门禁仍退出1，32条既有legacy PNG错误与本轮起点隔离副本完全相同，零新增，见[错误集合对照](evidence/test-governance-b1-b2-2026-11-11/image-gate-baseline.json)。复盘引用门禁退出0但保留53条历史告警，与任务开始前Release Notes一致，见[告警对照](evidence/test-governance-b1-b2-2026-11-11/postmortem-warning-baseline.json)。未更改其他未提交证据，不能将本轮完成等同整仓发布就绪。

本轮新增两张插图先以JPEG原始捕获留证，图片门禁指出4条HTML/MD非规范引用后，按既有内容寻址规范登记为PNG并记录原始SHA、来源和审查；原JPEG保留，未做像素脱敏或裁剪。见[登记映射](evidence/test-governance-b1-b2-2026-11-11/image-registration.json)。这是交付材料修正：定位为本报告img路径，根因是生成报告前未核对资产协议，测试漏洞是此前仅跑链接/双格式未跑图片门禁；修复为规范登记，防护为全仓图片门禁和本轮错误集合对照；同类排查区分既有32项；新增预防步骤已落到权威规范§7，要求引用前完成SHA/来源/审查/引用集合及命令核对。

### 最终只读边界与可选依赖复核

前置元数据命令也可能有隐式副作用：Git默认可刷新索引，部分克隆可延迟获取对象，配置的fsmonitor可启动外部工具。已限定Git子进程GIT\_OPTIONAL\_LOCKS=0、GIT\_ALLOW\_PROTOCOL为空、core.fsmonitor=false，不修改用户全局配置。依据[Git官方环境变量说明](https://git-scm.com/docs/git)，可选锁关闭限制可选写入，空协议集合拒绝传输。新增测试实际比较索引字节并在显式允许file的配置下验证传输仍被拒绝。

复核还发现空页面矩阵测试曾隐式依赖本机Playwright安装。定位是测试夹具而非产品路由；根因是其他捕获用例安装了替身，此例遗漏；漏洞是仅在依赖齐全环境执行。已统一提供显式浏览器替身，并在屏蔽Playwright模块条件下执行整个验证器模块，12项通过。真实浏览器保证仍来自单独CUA证据。上述两项的同类排查覆盖所有preflight Git调用及capture/compare校准入口；预防分别落在test\_test\_preflight与test\_test\_governance\_validators，标准§7新增外部工具隐式行为和可选依赖缺失条件核对。

[Markdown版](test-governance-b1-b2-delivery-2026-11-11.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
