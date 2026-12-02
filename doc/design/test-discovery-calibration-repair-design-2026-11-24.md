# 发现模式校准测试修复设计

> HTML 版：[test-discovery-calibration-repair-design-2026-11-24.html](test-discovery-calibration-repair-design-2026-11-24.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# 发现模式校准测试修复设计

rev.1 · 2026-11-24 · 用户已明确确认rev.1；C1通过，C2待验收；不commit。

授权：2026-11-24，用户明确确认“按发现模式校准测试修复设计 rev.1 实施这一行修复，验证包模式和完整发现模式，补齐七要素复盘，再冻结源码重跑完整统一门禁；全部通过后汇总交付，先不要 commit”。

## 版本记录

rev.1：三项P2最终稳定门禁发现范围外的模块命名问题；仅计划一行测试修复。

## 问题与根因

tests/test\_api\_gates\_retirement.py:73写死patch目标tests.test\_api\_gates\_retirement.check\_retirement。完整unittest discover以test\_api\_gates\_retirement加载，实际方法的全局变量属于另一个模块，校准未关闭目标，assertRaises未触发。包导入模式可通过，完整发现失败；并非retirement生产扫描器放行。

## 方案与范围

拟将patch目标绑定当前模块：patch(\_\_name\_\_ + '.check\_retirement', return\_value=([], []))。只改这一行测试；保留原assertRaises、生产扫描器、发现矩阵及门禁阈值。无前端可见变更，无业务API变更。已读测试全文、生产check\_retirement及run\_test\_gates发现入口核对调用。

## 分批

C1：确认后修改一行，双加载方式验证并补七要素复盘；C2：冻结全部候选，重跑完整unit/js/http/browser，复核源码前后一致、失败0及可选skip单列；全部PASS才汇总三项P2交付。

## 验收

```
python -m unittest tests.test_api_gates_retirement -v
python -m unittest discover -s tests -p test_api_gates_retirement.py -v
```

两种加载方式均实际通过；关闭目标扫描器时shared-removal断言必须失败，原始正控和扫描负控不减少。完整门禁使用原命令和新的空目录；不排除该测试，不以定向代签。原稳定候选1660项、24可选skip、1失败、0错误，JS/HTTP/browser通过，来源无变化，详[修复验证报告](../qa/three-p2-repair-delivery-2026-11-20.html)。

## 风险与预防

仅测试定位字符串变更；风险是包模式自洽掩盖发现模式，故双入口命令固定在tests/README对应API专项。回滚只撤本行差量，保留失败证据；不修改用户其它工作。

## 唯一执行状态 · 2026-11-24

需求：发现模式校准修复，设计rev.1已明确确认。C1完成：仅一行patch目标绑定当前模块；包模式10项、discover模式10项全部PASS；原assertRaises和扫描器不变。C2待执行完整unit/js/http/browser；源码冻结后不改测试/规则/runner。无阻塞，不commit。工作区原有文档差量保留；本轮不清理或提交其它工作。

## 复盘：发现模式校准未命中实际模块

1. Bug定位：tests/test\_api\_gates\_retirement.py:test\_disabled\_scanner\_calibration，包模式通过而完整discover失败。
2. 根因：将模块的固定包名当成所有加载方式的身份，patch落到另一个模块对象，当前方法全局变量未被替换。
3. 测试漏洞：只在tests.test\_api\_gates\_retirement包入口验收，未按runner的test\_api\_gates\_retirement发现入口校准。
4. 修复：单行改为patch(\_\_name\_\_ + '.check\_retirement', return\_value=([], []))，保留原断言与生产算法。
5. 防护验证：原十项正控/负控及失活校准均保留；包模式10项PASS、discover模式10项PASS，关闭目标扫描器仍须触发原业务断言失败。[包模式原始输出](../qa/evidence/discovery-calibration-repair-2026-11-24/package.log) · [发现模式原始输出](../qa/evidence/discovery-calibration-repair-2026-11-24/discovery.log)。
6. 同类排查：搜索tests内写死tests.\*的patch，仅另见tests.integration\_base.db.init\_app；它明确patch共享依赖模块而非当前测试模块，属正确消费位置，无需改动。
7. 预防方案：tests/README增加该专项双入口命令与“当前模块patch绑定\_\_name\_\_”契约；可重现命令为本文两条unittest入口。完整门禁继续使用原发现矩阵，不排除该测试，不放宽阈值。

[Markdown 版](test-discovery-calibration-repair-design-2026-11-24.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
