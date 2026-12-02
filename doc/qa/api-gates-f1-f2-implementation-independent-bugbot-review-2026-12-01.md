# F1/F2实施修复独立Bugbot复审

> HTML 版：[api-gates-f1-f2-implementation-independent-bugbot-review-2026-12-01.html](api-gates-f1-f2-implementation-independent-bugbot-review-2026-12-01.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# F1/F2实施修复独立Bugbot复审

rev.1 · 2026-12-01 · 对象：[已确认rev.3及10.10、10.11、10.14补充的实施差量](../design/api-gates-automation-design-2026-11-23.html#two-findings-minimal-repair)。**无新增可行动缺陷、无新增阻断；支持F1接线/本地Python3.11格及F2局部完成，四版本整体继续阻断。**本报告不构成提交、发布或其它依赖工作的授权。

## 版本记录

rev.1（2026-12-01）：独立复审本次未提交实现、最小范围、依赖闭包及线程隔离证据；记录当前原件匹配与未验证边界。本轮只新增审查HTML/生成MD、双索引条目及审查证据，不实施修复。

## 1. 范围、独立性与输入

用户要求独立Bugbot复审，重点为最小修改范围、依赖闭包、线程日志隔离及验收证据，严格落库且先不要提交。按review-bugbot技能启动一名未继承本次实现对话上下文的独立审查代理，由其自行计算uncommitted diff、读取源规范和原生日志；主代理负责输入保全及文档交付。本宿主使用可用的通用独立子代理承担Bugbot职责，没有专用subagent\_type接口；不是远端GitHub Bugbot或Actions运行。

起点HEAD为`e82427d38f660fa7a3a0972c70ca304397e1b7b1`。审查实现范围为`.github/workflows/unit-tests.yml`、`requirements-api-gates.txt`、`scripts/api_gates/http_resources.py`、`tests/test_api_gates_runner.py`、`tests/test_api_gates_http.py`、`tests/README.md`；正式设计HTML/MD及双索引为交付文档。旧rev.2/rev.3设计评审、发布后质量评估及其原件只作为历史，不以旧结论代签本次实现，也不重复列既知阻塞为新缺陷。

复审输入时，原实施归档总SHA256为`27a9fc7f1043fb90c79bd8ecc611c76d57d7e92afa1ff7e729ca30e47112c8c6`；全部240成员路径与SHA均匹配。最终后像以`bs4-final/source/`为准，早期`after/`不是最终后像；10个最终交付文件当时均与工作区逐字节相同。475个受审源码指纹无漂移。本报告落库后双索引仅追加本条目，故不再声称两份新索引仍等于旧实施后像；原八份实现/入口及设计源文件保持，前像与差量保全见本轮归档。

## 2. 发现与签收结论

**新增发现：0。无本轮需修复的可行动缺陷。**独立审查接受当前最小实施及本地3.11证据；F1的接线与可执行格完成、F2局部完成，与[原设计唯一执行状态](../design/api-gates-automation-design-2026-11-23.html#two-findings-state)一致。该结论不等于四版本整体通过、所有测试方法均执行通过、无任何潜在Bug或可以发布。

## 3. 最小范围与依赖闭包

| 审查项 | 独立核对 | 结论与边界 |
| --- | --- | --- |
| CI接线 | 仅增加push/PR各一个精确API依赖路径、原job合并安装core/API清单和pip check；保留3.8–3.11矩阵、默认发现及上传。配置回归含合法消费，以及分别删push路径、PR路径、安装项的目标反例。 | 范围与已确认方案相符；静态路径匹配不冒称真实远端触发。 |
| 测试依赖 | 原三个validator pin不动；metrics、gevent、gunicorn及bs4增量分别对应已确认补充。前三项复用生产已有pin，bs4对应现有无条件HTML解析消费者；core与生产依赖未改，未通过删测试或改skip求绿。 | 本次依赖增量有真实消费者和缺包反例；没有扩为生产依赖升级、全量文档侧车或新workflow。 |
| 干净环境闭包 | 归档保留从仅两文件环境创建/安装开始的日志及后续补充、pip check、freeze、144项定向。最终完整unit发现/运行1625项，0失败/错误，实际方法集合与合格工具环境1625项完全相同。 | 支持本地Python3.11两文件闭包；没有把1575项收集失败或富依赖环境替代本次完整集合。 |
| 最小测试与文档 | 现有runner测试承载接线正反，现有HTTP测试新增局部线程隔离类；README与原设计原位同步。原缺包失败、准备错误、目标红灯均留存。 | 防护与真实缺陷边界对应；未引入通用依赖审计平台、上下文复制或额外生产改动。 |

## 4. 线程日志隔离及A4边界

`http_resources.py:23、98–109`复用既有ContextVar，只捕获隔离布尔值，在拥有server线程内set并在同线程finally reset原token；未copy\_context、未修改全局dispatcher或认证身份。原随机回环端口、内存保护、threaded=False、shutdown/join/server\_close保持。

两条真实socket回归覆盖HTTP200/errcode=0及实际业务线程身份；root和独立子logger内部哨兵、request.completed零外泄，无关独立线程通过Event同步仍可写，退出后外部handler继续可写。调用者body抛精确RuntimeError时核对原异常传播、线程结束、socket关闭、dispatcher恢复。归档的一次性观察脚本及runtime-logger-state.log另外核对handlers对象、levels、formatters精确恢复。

失活负控仅在OwnedWorkspace拥有副本把thread target换回server.serve\_forever，执行相同两条零泄漏断言。原生日志为准确2个目标FAIL，出现内部业务哨兵及request.completed，无启动失败或无关ERROR；脚本finally关闭拥有工作区并断言根目录已删除，summary为cleanup=PASS。负控FAIL单列，未混作产品失败或成功测试计数。

**A4准确界限：**只证明调用者异常后的退出及全局恢复，不直接观察服务线程Token reset，也未验证serve\_forever自身异常。同线程finally reset由源码审查成立，专用线程不复用；正式设计及README已明确此边界，未用主线程观察代签子线程实测，也不应为本次实际泄漏人为增加“只删reset必须失败”的新门禁。

## 5. 验收原件、skip与证据复用

| 证据 | 独立核对结果 | 限制 |
| --- | --- | --- |
| 最终unit：27ffb2bb-b761-4bf1-973d-007ced259b2b | 1625项原方法集合保持，0失败/错误；48个skip按ID/原因保存，新增必需配置/日志/bs4消费者无skip。 | 48skip不是方法PASS：11个默认实时HTTP、21个文档图像前置、13个缺jq发布shell、1＋2个图像校准。 |
| 可选方法交叉核对 | 相对合格环境24skip新增的24个可选方法，逐项在合格环境原生完整日志查到ok；另有28项专项校准日志。 | 支持同源可选路径曾实际通过，不改写两文件unit中的skip；13个jq发布测试仍未验证。 |
| 最终API HTTP：346a44ed-bddc-4fb2-9777-b89fc9e5d452 | 81场景完整PASS，报告针对最终依赖声明SHA更新。 | 内存工厂与拥有Token/回环socket；调度与外发为替身，不代签真实后端和部署。 |
| JS/HTTP/browser：b372b589-2250-4a2f-a5b4-c6f70e0d8b6c | JS6组、HTTP11场景、浏览器14场景原PASS；源代码/测试/夹具/runner及工具环境freeze复用核验存在，本轮受审源码指纹无漂移。 | 是已匹配原件的复用，不是本轮再次执行；不将截图或历史运行冒充新执行。 |

新审查原件：[独立报告原文、核验脚本/输出及起点输入](evidence/api-gates-f1-f2-implementation-independent-bugbot-review-2026-12-01/review-originals.tar.gz) · [归档及逐成员SHA](evidence/api-gates-f1-f2-implementation-independent-bugbot-review-2026-12-01/manifest.json)。完整原生审查意见保留在independent-reviewer/review-report.log；verify\_archive.py和independent-evidence-check.json为独立核验。脚本复现需保持本轮输入及其自有输出目录；改变索引后，10文件起点匹配应以本轮inputs/复核，而不是将新索引倒签旧后像。

原实施证据继续只读引用：[原安装、完整门禁、负控及历史失败](evidence/api-gates-f1-f2-implementation-2026-11-30/originals.tar.gz) · [原逐成员SHA](evidence/api-gates-f1-f2-implementation-2026-11-30/manifest.json)。本轮未重写或重签这些原件。

## 6. 已知阻塞及本轮未验证范围

Python3.8/3.9因旧core精确pin的Requires-Python不满足而安装/unit NOT\_RUN；3.10缺解释器NOT\_RUN；远端Actions/GitHub未运行。四版本整体继续阻断；F2按已确认解耦边界独立局部完成。它们是已明确记录的前置和范围，不是本轮新缺陷，也不因“独立复审无新增发现”获得通过。

本轮未安装/升级依赖，未重新启动完整unit、HTTP、JS或浏览器，未验Windows/Linux干净闭包、真实MySQL/Redis、实际调度外发、部署/发布链、serve\_forever异常或Token运行时恢复。审查基于独立源码阅读及当前字节匹配的原生证据；不将只读核验提高为上述范围的实际执行。沿已知file协议浏览器安全限制，不重试或绕过、不冒称新文档已做可见验收；纯审查不重启用户服务。

## 7. 文档交付与保全

2026-12-01实际交付检查：HTML/MD同步、完整性（499份HTML）、链接（3923引用、0断链）、术语、pending、4项索引结构回归、git diff --check全部退出0；HTML/MD文件存在。起点所有已有文件中仅doc/index.html/md追加本条目，原实现/README/设计及历史原件保持；新建范围仅本QA双格式和本轮证据。检查记录与差量审计收入本轮归档。结果补记后再核对最终同步与diff；沿已知file协议限制，未重试浏览器或冒称可见验收。

本轮为独立审查及新文档创建，没有修复实现或设计，不虚构修复七要素；原修复复盘仍见正式设计10.12–10.15。没有提交、推送、发布或连接GitHub，也不将本次报告维护成第二份执行台账。

[Markdown 版](api-gates-f1-f2-implementation-independent-bugbot-review-2026-12-01.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
