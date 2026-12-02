# API门禁rev.3最小修复方案独立复评

> HTML 版：[api-gates-rev3-minimal-repair-independent-review-2026-11-30.html](api-gates-rev3-minimal-repair-independent-review-2026-11-30.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# API门禁rev.3最小修复方案独立复评

rev.1 · 2026-11-30 · 对象：[正式设计rev.3 §10及§6](../design/api-gates-automation-design-2026-11-23.html#two-findings-minimal-repair)。**独立复评未发现新增阻断问题；R1、R2在设计层完整收敛，A4表述准确。**可供用户确认本稿实施范围，本次复评本身不构成确认或实施授权。

## 版本记录

rev.1（2026-11-30）：核销rev.2独立评审R1/R2和C1，核对F2进入、局部完成及整体签收三层边界；仅复评设计，未改源稿或实现。

## 1. 范围、输入与审查状态

用户要求：“对 rev.3 进行独立复评，重点核对 R1、R2 是否完整收敛、F2 解耦后的推进与签收边界是否一致，以及 A4 的验收表述是否准确。严格按当前工作方式落库，先不要实施。”由未参与rev.3编写的独立审查代理复评，主代理复核输入来源并持久化；沿用前轮独立Reviewer而非方案作者自评，不冒称专用Bugbot接口。

起点HEAD为1d6e8cbe1d3eb8b184fd784f962f7328f7195c1c，源HTML SHA256为`2d4bf8768d595f5a7519b914d21a08a719410f32f8a397713c276af0438e527d`。本文行号均指该前像。读取当前规则、源rev.3完整修复节/§6、[前轮独立评审](api-gates-rev2-minimal-repair-independent-review-2026-11-30.html)及相关workflow、依赖文件、smoke/service生命周期。源稿与工作区前像在证据中保留，不根据HEAD相同就复签旧结果。

审查状态：已完成独立逐项核对，无本轮待修订发现；文档交付结果见§6。归属仅本复评HTML/生成MD、双索引新增条目及本轮证据。源设计仍待确认，F1/F2尚未实施；整体四版本签收仍有已知core阻塞。本审查记录不替代源设计的唯一实施状态，不写“用户已确认”，不建立第二套实施台账。

## 2. R1、R2逐项收敛核对

| 检查项 | rev.3定位 | 独立判断 |
| --- | --- | --- |
| R1：确定阻塞而非未来风险 | §6 L24；合同L59；10.3 L67；A1 L90；风险L100 | 明确apispec6.10.0、flask-marshmallow1.5.0、marshmallow4.3.0的core精确pin要求>=3.10，3.8/3.9为已知前置阻塞；安装未运行记NOT\_RUN，未冒称实际FAIL。3.10/3.11也不预签安装PASS。 |
| R1：阶段关系 | 10.5 L84–86；A1/A2 L90–91；A6 L95 | M2不依赖M1代码完成或四版本全部成功，需自己的明确确认及合格拥有3.11前置；F2局部完成与四版本整体签收分列。已移除rev.2不可达串行前置，保留整体阻断。 |
| R1：归属与范围 | §6、10.3、范围L81、风险L100及预防L111 | core兼容性另行方案/授权，既有pin及四版本矩阵保持，不以本批修复名义默认升级、缩版本或忽略Requires-Python。局部推进不冒称依赖问题已解决。 |
| R2：安装与两事件接线 | 合同L59；10.3 L66；范围L74/77/81 | 现有workflow的push.paths及pull\_request.paths各补requirements-api-gates.txt一个精确路径，安装消费与触发要求同时明确；不再笼统冻结所有过滤。 |
| R2：正反验收与预防 | A2 L91；风险L100；预防L111 | 仅依赖文件变更须匹配两个事件，分别撤掉任一事件接线都必须被原配置断言检出；保留缺安装项反例。静态匹配不代签真实Actions。两行窄接线不扩成新workflow或全面取消paths。 |

**核销范围：**上述“收敛”只关闭原评审的设计缺口。当前实际workflow仍未安装API依赖/补触发路径，线程target也未改；原F1/F2不能据此记为修复完成。原rev.2审查结论、前像及证据保留，不倒写历史。

## 3. F2解耦后的推进与签收边界

| 层级 | rev.3条件 | 一致性结论 |
| --- | --- | --- |
| 进入M2 | 用户明确确认rev.3范围；自有3.11环境具备实际合格依赖、预检与资源前置。M1未实施时用明确安装的两requirements环境，不声称CI已修复。 | §6、L85、A1/A2一致：无需先完成M1或等待3.8/3.9阻塞解决；缺F2自身前置仍不能运行。 |
| F2局部完成 | A3/A4/A5、A6自有3.11可执行格及A7/A8实际PASS；保留真实HTTP/线程正反、unit和规定行为/文档层，不互相代签。 | L86与A6一致。M2正文提A6“可执行格”，具体局部完成集合由L86及A6的3.11最低要求明确；3.10若执行，仍独立记录，不把它变成M2进入前提。 |
| 完整方案/四版本签收 | A1/A6四格全部满足；3.8/3.9当前NOT\_RUN继续阻断，后续core另行确认前不自动处理；3.10/3.11也需实际安装/测试。 | §6、合同、L86、A1/A6及风险一致；F2局部完成不等于F1或整体验收完成，不等于发布批准。 |
| 后续输入变化 | M1若改变实际依赖，或以后core前置改变，按T04重跑失效格；同一最终候选同层结果可复用，不重复启动无变化门禁。 | L85–86及矩阵输入边界一致；没有为局部推进缩指纹、免验或将旧PASS绑定新依赖。 |

独立复评接受上述分层，未发现F2解耦与整体必需矩阵之间有实质矛盾。当前可允许的是“确认后的局部工作”，不是“本轮立即开工”；这个区分在页眉、§6和D0也一致。

## 4. A4准确性及验收充分性

rev.3 L93准确说明：service body的RuntimeError发生在调用者主线程，观察原异常传播、server线程终止/socket关闭、全局dispatcher/handlers/levels恢复及外部哨兵可写；**不是serve\_forever异常验证，也不直接观察服务线程Token恢复**。同线程finally reset保留为实现逐行核对要求，没有用主线程观察冒称子线程实测。

当前service把serve\_forever放在专用非复用线程，threaded=False；smoke的全局dispatch拦截包住线程shutdown/join生命周期。F2仅显式传smoke布尔标记，不复制Flask/request/Session Context。原泄漏的关键反例仍是：在拥有副本撤去新标记设置/恢复后，真实请求产生目标业务日志并使同一零泄漏断言FAIL；无关异常、启动失败、timeout/skip不能冒充检出。

A3的真实200/errcode=0与业务观察、内部日志/明确哨兵零泄漏、独立线程Event正控和退出后handler可写均保持。A4没有因措辞澄清而删除关键负控；“只漏reset的内部状态必须单独失败”并非原实际泄漏根因，不据此新建门禁。target异常若另做探索，明确用局部替身/同线程观察单独标层，不扩大本批签收或通用框架。该边界与前轮C1建议一致，无新增可行动发现。

## 5. 证据复用、独立性和限制

对requirements-core.txt、requirements-api-gates.txt、unit workflow、http\_resources.py及smoke\_routes.py当前字节，与前轮独立评审输入逐一核对匹配；七份已安装对应版本METADATA原件的SHA也匹配。本轮依据这些同字节源事实复核方案，不重复四版本安装、缺库反例或真实socket泄漏；没有拿旧运行冒充rev.3安装/行为PASS。HEAD变化来自其它文档提交，不能单靠HEAD判断验证有效或失效。

[本轮源稿前像、来源核对与独立分析](evidence/api-gates-rev3-minimal-repair-independent-review-2026-11-30/review-originals.tar.gz) · [归档及成员SHA](evidence/api-gates-rev3-minimal-repair-independent-review-2026-11-30/manifest.json)。独立分析记录明确非原始测试stdout；本轮没有产品/工具行为验收结果。预检run\_id为c8a709d7-1983-42be-b2fc-ac36634b9d7b，PASS只代表源码/元数据前置，不代表资源目标、安装或业务通过。

本轮未修改设计、代码、测试、依赖、CI、信任pin或历史证据；未安装、访问开发/生产资源、重启服务、联网GitHub、触发Actions、提交或推送。沿现行P-E1/P-E2/T04将必要调查局限于本次复评，未恢复退役工具或新建runner。独立审查无新增发现，不为形式补Bug；也不能证明尚未编写的实现正确。

## 6. 交付检查与后续边界

2026-11-30实际交付：html\_docs\_to\_markdown.py --check、check\_doc\_completeness.py --check（498份HTML）、check\_doc\_links.py --check（3918引用、0断链）、check\_terminology.py --check、check\_pending\_sync.sh、tests.test\_check\_doc\_completeness（4项）及git diff --check全部退出0；HTML/MD本地文件存在。源设计HTML/MD、实现及旧评审原件保持；既有文件只增加双索引条目。结果补记后再核对最终同步/链接/diff。沿已知file协议安全策略限制，未重试浏览器、未冒称可见验收。源设计仍待用户明确确认，M1/M2及全部实施验收未执行。

后续仅需由用户决定是否确认rev.3及其明确范围；本报告不自行请求安装或开始实现。原四版本阻塞继续明示，不以“复评通过”覆盖；若实现/真实依赖/并发模式改变，重新计算受影响验收义务，而非机械重开所有历史方案。

本轮是独立复评与新文档创建，没有修复设计或实现，不虚构修复七要素；原设计§10.9修订复盘及历史独立评审保持原字节。

[Markdown 版](api-gates-rev3-minimal-repair-independent-review-2026-11-30.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
