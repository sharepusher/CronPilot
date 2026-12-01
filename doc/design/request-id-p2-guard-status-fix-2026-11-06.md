# Request ID P2 验证守卫与实施状态修正

> HTML 版：[request-id-p2-guard-status-fix-2026-11-06.html](request-id-p2-guard-status-fix-2026-11-06.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# Request ID P2 验证守卫与实施状态修正

2026-11-06 · rev.1 · 用户已明确要求实施上一轮F2/F3评估方案；本页在实现前固定细节。本轮不改业务应用、数据库或B2～B8功能。

## 版本记录

rev.1：锁定现行归档守卫入口、严格环境检查模式、共享规则和状态单一来源；已实施；实际验证及七项复盘见§7。

## 交付契约矩阵

| 对象 | 输入/责任 | 异常语义 | 交付/验收 |
| --- | --- | --- | --- |
| 现行验证入口 | 新增scripts/verify\_request\_id\_evidence.py；B0归档输入只读，Git对象按记录HEAD读取 | 默认只认证归档三类守卫，明确不认证当前应用完整行为；必需规则未验证不得PASS | 共享纯校验及真实CLI回归；不覆盖原工具/输入/输出 |
| 严格源树模式 | 显式--source-tree目录，必须与B0源集合及SHA匹配 | 漂移/缺失为NOT\_RUN、非零；不进入阴性套件 | 当前已变更工作区应拒绝，匹配临时源树应通过 |
| 阴性套件 | 正向控制及三个单点变异调用同一真实规则 | 必须匹配稳定reason及目标subject；未变异、错误异常/原因/对象均不得成功 | 移除实际守卫后用例失败；普通和-O行为一致 |
| 状态文档 | 计划§7为唯一当前执行状态；其他位置链接引用 | 区别历史记录、功能验收、复审关闭及未实施批次 | 有效合同rev.11/WSGI同步；历史版本不全局替换；HTML/MD双索引 |

## 1. 问题与根因

原阴性脚本捕获任意AssertionError，环境漂移也被当作目标规则拒绝；裸assert在-O下可消失。原计划将当前状态和技术摘要重复维护，出现B1完成/未开始矛盾及rev.10/after\_request过期步骤。

## 2. 方案

新增一个现行入口和一个针对性测试文件。归档输入继续保留在原B0目录；新工具显式校验补丁SHA、caller集合/唯一性/批次元数据、按记录HEAD读取的源SHA，三类负例复用同一组函数。正常归档输入是正向控制；随后仅改变caller、batch、hash各一项；失败类型、reason、subject全部匹配才计成功。真正条件使用if/局部GuardFailure，-O不移除检查。

默认范围只为“归档证据三类守卫及控制实验”，不冒充原完整B0路由/HTTP/环境验收。--source-tree是另外明确请求的严格环境预检，不匹配时NOT\_RUN并退出2；数据守卫失败退出1；非预期读文件/Git/解析异常ERROR退出2；全部规则及三负例真实通过才PASS退出0。输出一个结构化结果，失败不输出部分PASS。

F3直接修订原计划到rev.4：§7独立列B0～B8并链接验收；当前摘要只引用§7。有效步骤改为WSGI出口并引用主设计rev.11/P1设计。索引与主设计仅指向当前登记，不再维护平行批次状态；历史rev.1～3及修复前记录保留。

## 3. API假设与范围

已读旧verify\_baseline/verify\_negative\_cases及本机unittest异常检查实现；使用标准库Git子进程/JSON/哈希和纯函数，不引入应用或DB API。新规则是正式入口直接调用的规则，测试不复制另一套判定。无前端应用可见改动，无业务表/字段/API/权限/配置变更；无需页面Before/After。

## 4. 分批

先建立正式入口与正反用例；验证真实归档、严格源树、-O、故障归因和移除守卫；再统一状态与技术引用；最后更新复盘、Release Notes、索引与可访问文档。仅用户要求时commit。

## 5. 验收

合法输入通过；三个变异匹配专属reason和subject；no-op/错误原因/错误目标/非预期异常不绿；移除caller/hash守卫能被负例捕获；-O合法输入仍真实通过、坏输入仍拒绝；当前严格源树非零NOT\_RUN，重建匹配源树通过。原B0目录全部文件和应用源码SHA不变；状态单一来源、历史保留、有效版本/步骤一致；文档门禁通过且HTML/MD可访问。

## 6. 风险与回退

默认PASS不是当前源码等于B0，也不是完整业务回归，输出/文档必须声明；Git历史对象不可读取属于ERROR，不能假装成功。旧脚本留作历史复现，现行验收必须使用新入口。回退新入口/测试和当前文档即可，无数据库回滚；生产轮转风险仍不在本批。

## 7. 实施与七项复盘

**F2/F3已实施并通过本批验收，尚未commit。**当前批次状态统一见[计划§7](request-id-implementation-plan-2026-11-05.html#tracking)；生产轮转风险仍留B8处理，B2～B8功能没有实施。

### 7.1 实际修改

新增scripts/verify\_request\_id\_evidence.py和tests/test\_request\_id\_evidence\_guards.py；原B0目录未改，新入口不再使用原来笼统捕获AssertionError的负例脚本。归档默认只认证三类守卫及正向/阴性控制，不替代原完整路由/HTTP/环境验收；严格源树模式另行明确请求。无应用、数据库、API、权限或模板代码变更。

计划rev.4的§7逐项登记批次；标题、章节、索引和主设计引用它。有效合同与步骤为rev.11/WSGI；历史rev.1～3、旧评估和修复前输出保留，新增版本说明防止历史“未开始/仍开放”被误当当前状态。

### 7.2 可复验命令与结果

```
.venv-py311/bin/python -m unittest tests.test_request_id_evidence_guards -q
.venv-py311/bin/python -O -m unittest tests.test_request_id_evidence_guards -q
.venv-py311/bin/python scripts/verify_request_id_evidence.py
.venv-py311/bin/python -O scripts/verify_request_id_evidence.py
.venv-py311/bin/python scripts/verify_request_id_evidence.py --source-tree .
.venv-py311/bin/python doc/qa/evidence/request-id-p2-fix-2026-11-06/verify_delivery.py
.venv-py311/bin/ruff check app/ scripts/verify_request_id_evidence.py tests/test_request_id_evidence_guards.py
```

- 18项不同用例在普通和-O模式分别通过，不虚称36项独立测试。覆盖正确控制、三目标原因/对象、no-op、无关异常/错误对象、正向失败停执行、完整/缺失配置的严格源树、移除真实caller/hash守卫、CLI破损输入/补丁校验及环境漂移。
- 默认归档入口普通/-O都PASS：记录HEAD的133个Git源对象、正向控制与3个变异确实验证；输出明确不认证当前应用行为。
- `--source-tree .`在当前后续工作区预期退出2、NOT\_RUN、environment\_mismatch，且不输出negative\_cases；这项拒绝是正确结果，不是脚本验证失败后被跳过。匹配临时源树两种模式可通过；再改临时源则非零拒绝。
- 7组真实CLI实验通过；原B0文件和应用源码142个受保护文件SHA不变；开发库18表保留。Ruff通过。F3定点验收确认当前登记逐项覆盖B0～B8，有效引用正确、历史保留；不增加冻结当前状态文字的永久测试。

证据：[普通测试](../qa/evidence/request-id-p2-fix-2026-11-06/unit-tests.txt) · [优化模式测试](../qa/evidence/request-id-p2-fix-2026-11-06/unit-tests-optimized.txt) · [7组CLI](../qa/evidence/request-id-p2-fix-2026-11-06/cli-results.json) · [文档语义验收](../qa/evidence/request-id-p2-fix-2026-11-06/document-checks.json) · [源码指纹与汇总](../qa/evidence/request-id-p2-fix-2026-11-06/delivery-summary.json)。

### 7.3 七项复盘

1. **Bug定位：**原negative\_cases捕获任意AssertionError；原baseline的裸assert可在-O被移除；计划头部/正文/§7矛盾并引用过时出口；严格源树首版沿用配置文件总存在假设，会将配置缺失误分类为ERROR，已修为仅采集实际存在文件。
2. **根因：**把异常发生等同于目标规则命中，没有把环境预检与规则因果分开；多处手动复制当前状态及技术摘要，后续修复只更新部分位置。
3. **测试漏洞：**旧负例不核对原因/对象，没有正常对照、无变异对照或移除守卫实验；补充严格源配置文件缺失用例，避免预检误分类；文档门禁原本只检查结构/链接，无法证明多个当前状态描述一致。
4. **修复：**正式入口使用共享纯规则、局部reason/subject、显式条件、前置NOT\_RUN非零与单一结果；保留历史输入/旧工具；§7集中登记，其他当前位置改引用，技术版本/WSGI同步。
5. **防护测试：**新增真实规则及真实CLI的18项测试，两种模式均执行；移除caller/hash守卫会触发negative\_not\_rejected；故意错误原因、目标、无关异常和no-op不能被记PASS。
6. **同类排查：**核对旧B0预检、三类变异、当前主设计/计划/索引/B0/B1/P1及评审版本说明；只修本次Request ID交付链，不改其他历史项目记录或业务校验。
7. **预防方案：**新增可被unittest discover执行的tests/test\_request\_id\_evidence\_guards.py，直接测试现行真实入口和真实守卫；§7为唯一当前状态来源，入口/索引只链接，历史单独标注。验证命令见§7.2，第三方可复验普通/-O拒绝以及守卫移除捕获，避免再次只凭PASS字样关闭验收。

### 7.4 本地交付

本次为离线工具/文档修正，应用源码未改；CLI可按§7.2直接运行，归档通过应返回PASS且范围明确，严格当前源应NOT\_RUN退出2。文档通过本地/docs提供，无需登录即可读取。已按项目交付规范重启Web-only服务：登录页GET返回200，浏览器实际POST登录后进入任务中心；没有启动调度器、注入任务故障或新增调试路由。

文档验收：check\_doc\_completeness.py --check通过（426份HTML登记、0损坏引用）；check\_doc\_links.py --check通过（3262条引用、0损坏）；tests.test\_check\_doc\_completeness的4项测试通过。HTML/Markdown同步与git diff --check通过。浏览器已打开当前状态登记并留存[验收截图](../assets/screenshots/02b866a15c4ee30066faa06aa0408be88e0dd457cbce5ca4d59d4b3e4fac93ff.png)。本地服务保持运行；文档无需登录，业务验收可用现有admin账号和conf.ini配置的登录密码。

[Markdown 版](request-id-p2-guard-status-fix-2026-11-06.md) · [评估依据](../qa/request-id-p2-solution-assessment-2026-11-06.html) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
