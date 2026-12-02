# B3 Linux视觉基线候选审查包 · 画面已确认

> HTML 版：[test-governance-b3-linux-baseline-candidate-2026-11-12.html](test-governance-b3-linux-baseline-candidate-2026-11-12.html) · [文档索引](../index.html) · [索引 Markdown](../index.md)

# B3 Linux视觉基线候选审查包

rev.3 · 2026-11-13 · **12页截图画面已获用户确认 · 原捕获状态仍为CANDIDATE · 未启用可信基线**

**本地图片审查结论：**用户已明确确认现有12页截图画面。本轮只登记该结论并绑定原图SHA，不重拍、不改图、不提升可信基线；不连接GitHub，远端仍未验证，原捕获记录不改写。

## 版本记录

rev.3：记录用户对现有12页截图画面的明确确认。[用户确认记录及12图SHA](evidence/test-governance-b3-image-review-2026-11-13/user-content-review.json)与[本轮文档及保全验证](evidence/test-governance-b3-image-review-2026-11-13/checks.json)可复验；此前“待确认”为历史状态。原始review.json、run-manifest、图片与归档字节不变；CANDIDATE标识继续表示捕获类型，不再表示画面尚未审查。

rev.2：仅同步本地收尾边界。用户要求不连接GitHub，可信ref配置和远端Actions保持未配置／未验证；截图基线独立待确认，不重复截图，不批准或提升候选。原12图、来源、SHA和原始证据全部保留。B3本地结果见[收尾报告](test-governance-b3-delivery-2026-11-11.html#closeout)。

rev.1：按用户要求先交付Linux候选供确认，承接[B3候选生成设计](../design/test-governance-process-design-2026-11-11.html#b3-linux-candidate)。首轮及探针关闭警告原件保留；最终完整捕获无该警告，仍为CANDIDATE。

## 交付契约矩阵

| 对象/调用方 | 认证/资源 | 来源与失败行为 | 当前结果 |
| --- | --- | --- | --- |
| 12页候选；用户Review | 真实Chrome+HTTP+Jinja；gov-admin非种子账号；内存DB | 200、最终路径/main/heading、PNG/SHA/完整集合；原件不覆盖 | 捕获完整；12页画面用户已确认（CONFIRMED），基线未启用 |
| 基线批准检查 | 既有只读验证器 | CANDIDATE必须被拒绝；不修改状态伪造通过 | 实际visual\_baseline\_not\_approved |
| 可信ref/远端Actions | 按用户要求不连接GitHub | 候选确认不授权远端操作；不能偷换source\_head | 未配置／未验证；不再安排远端推进 |

## 1. 环境和来源

| 项 | 实际记录 |
| --- | --- |
| Linux环境 | Ubuntu24.04.4 Noble，linux/amd64，独立Docker容器；不是GitHub-hosted runner执行 |
| Python / Playwright / Pillow | 3.11.18 (main, Nov 5 2026, 08:03:00) [GCC 12.2.0] / 1.62.0 / 12.3.0 |
| Chromium / 字体 | 151.0.7922.34；中文匹配WenQuanYi Zen Hei；完整字体/包清单在原件归档 |
| 视口与上下文 | 1280×900、full\_page、dark、zh-CN、浏览器UTC；表单原图可高于视口，不裁剪 |
| 镜像ID | `sha256:ddca358a4ae4b8cb954dd1cec25002dc460363bc31fbe244024c0c246a744f34`；[固定基础镜像摘要的构建文件](evidence/test-governance-b3-linux-candidate-2026-11-12/Dockerfile.pinned) |
| 原工作区 | HEAD `764a3ad117eb0cff4335eb4bb843144d949937f7`，dirty=true，本轮未作项目commit/stage/push |
| 捕获副本 | 私有快照 `3c436b43a168974af696dd17ae40ea4d5de88331`，Git clean、字节/执行位与来源匹配；该commit未发布，不能直接当可信远端源 |

[Linux/依赖/浏览器环境](evidence/test-governance-b3-linux-candidate-2026-11-12/environment.json) · [原始来源、逐文件SHA与执行位](evidence/test-governance-b3-linux-candidate-2026-11-12/source-origin.json) · [捕获运行清单](evidence/test-governance-b3-linux-candidate-2026-11-12/run-manifest.json) · [原始CANDIDATE元数据](evidence/test-governance-b3-linux-candidate-2026-11-12/review.json) · [完整性与拒绝负控](evidence/test-governance-b3-linux-candidate-2026-11-12/validation.json)。

**重要边界：**副本clean不等于原工作区clean；候选promotion\_eligible=false。源码bundle包含当前Git可见源码与既有文档/证据，仅供内部复现；本次12图内容Review不代替全仓源码/历史材料的公开发布审查。后续若采用不同已发布源，必须验证等价性或重新捕获，不能只改元数据。

**捕获后工作区差异：**本候选冻结后，当前工作区又出现执行追踪相关变更：`app/common/functions.py, app/crons.py, app/execution_tracking.py, scripts/verify_request_id_execution_http.py, tests/test_request_tracking_execution.py`。模板与静态文件未变，但运行时Python来源已有差异；本图仅代表记录的私有冻结版本，不能直接替变化后的当前源码配置可信ref。本图仅代表冻结来源；用户已明确日志追踪改动不需重复截图确认，12页画面现已获用户确认。按最新指令不推进远端引用或Actions。[逐文件SHA差异](evidence/test-governance-b3-linux-candidate-2026-11-12/source-drift.json) · [门禁、旧资产和原基线保全核对](evidence/test-governance-b3-linux-candidate-2026-11-12/preservation-check.json)。

## 2. 审查范围与观察

12个页面、单一业务管理员、受控默认状态：任务/执行/标签/注册/变更为空，用户3个、业务组1个、访问审计1条。不是实盘数据，也未覆盖所有角色、满数据表格、弹窗、写操作或真实调度执行；scheduler/外联执行为既有明确替身。

我已逐图查看12张原图：中文可读、页面身份对应，只有gov-\*和example.invalid隔离数据；密码字段为空，Token未签发。用户管理操作列在1280视口较宽，保留真实横向滚动表现供你确认，不为截图改布局。

同一源码两次捕获的最大像素差为0.0115%，沿用既有0.5%阈值，只用于拍摄稳定性观察；[原始差异数据](evidence/test-governance-b3-linux-candidate-2026-11-12/repeatability.json)。**这不是与已审批基线的回归通过，不构成批准。**

## 3. 逐页候选

[1. 任务中心](#scene-1) · [2. 执行记录](#scene-2) · [3. 新建定时任务](#scene-3) · [4. 标签管理](#scene-4) · [5. 业务组](#scene-5) · [6. 用户管理](#scene-6) · [7. 注册审批](#scene-7) · [8. 访问审计](#scene-8) · [9. 变更记录](#scene-9) · [10. API Token](#scene-10) · [11. 修改密码](#scene-11) · [12. 新建业务组](#scene-12)

### 1. 任务中心 CANDIDATE

`/` · HTTP200/正确页面身份 · 1280×916 · SHA `d2bc2475f858d7233182aaae3de56cc86c7003e4faceca228f5790ff9108466a`

受控空任务状态；未覆盖有任务行、长名称和异常任务的视觉状态。

[![Linux候选 任务中心，非已批准基线](../assets/screenshots/d2bc2475f858d7233182aaae3de56cc86c7003e4faceca228f5790ff9108466a.png)](../assets/screenshots/d2bc2475f858d7233182aaae3de56cc86c7003e4faceca228f5790ff9108466a.png)

点击查看原尺寸PNG；展示图与原件字节完全相同，未裁剪、遮罩或重新编码。 [返回场景目录](#gallery)

### 2. 执行记录 CANDIDATE

`/job_log_all_list` · HTTP200/正确页面身份 · 1280×916 · SHA `923ed2e9b14be4c2c81354268e340188e545fc30ba124486372ffacfe0397ad1`

默认/空数据状态，未对页面内容做美化或脱敏替换。

[![Linux候选 执行记录，非已批准基线](../assets/screenshots/923ed2e9b14be4c2c81354268e340188e545fc30ba124486372ffacfe0397ad1.png)](../assets/screenshots/923ed2e9b14be4c2c81354268e340188e545fc30ba124486372ffacfe0397ad1.png)

点击查看原尺寸PNG；展示图与原件字节完全相同，未裁剪、遮罩或重新编码。 [返回场景目录](#gallery)

### 3. 新建定时任务 CANDIDATE

`/cron_add` · HTTP200/正确页面身份 · 1280×1129 · SHA `490f356b1736f73cc2fcb535a88b3cf8f03e47afaef655c60674d0f529dd35f4`

完整长页面；不裁剪表单底部。

[![Linux候选 新建定时任务，非已批准基线](../assets/screenshots/490f356b1736f73cc2fcb535a88b3cf8f03e47afaef655c60674d0f529dd35f4.png)](../assets/screenshots/490f356b1736f73cc2fcb535a88b3cf8f03e47afaef655c60674d0f529dd35f4.png)

点击查看原尺寸PNG；展示图与原件字节完全相同，未裁剪、遮罩或重新编码。 [返回场景目录](#gallery)

### 4. 标签管理 CANDIDATE

`/rbac/tags` · HTTP200/正确页面身份 · 1280×916 · SHA `ca51e565c0de64b203b083f69f00988fe4b7c1b729a1b94f52af37a72addc2f8`

默认/空数据状态，未对页面内容做美化或脱敏替换。

[![Linux候选 标签管理，非已批准基线](../assets/screenshots/ca51e565c0de64b203b083f69f00988fe4b7c1b729a1b94f52af37a72addc2f8.png)](../assets/screenshots/ca51e565c0de64b203b083f69f00988fe4b7c1b729a1b94f52af37a72addc2f8.png)

点击查看原尺寸PNG；展示图与原件字节完全相同，未裁剪、遮罩或重新编码。 [返回场景目录](#gallery)

### 5. 业务组 CANDIDATE

`/rbac/groups` · HTTP200/正确页面身份 · 1280×916 · SHA `12e214250695c74e5e3a9338746ae5d08a76c84c341feb1f1018040f73cbdc3c`

一个本次拥有的测试业务组、两名组成员。

[![Linux候选 业务组，非已批准基线](../assets/screenshots/12e214250695c74e5e3a9338746ae5d08a76c84c341feb1f1018040f73cbdc3c.png)](../assets/screenshots/12e214250695c74e5e3a9338746ae5d08a76c84c341feb1f1018040f73cbdc3c.png)

点击查看原尺寸PNG；展示图与原件字节完全相同，未裁剪、遮罩或重新编码。 [返回场景目录](#gallery)

### 6. 用户管理 CANDIDATE

`/rbac/users` · HTTP200/正确页面身份 · 1280×916 · SHA `10cd73ed55f105ebfdbd6046eb4131887fc9a6ac7502a69bfac3cc4ffe300ae0`

3个隔离用户；当前1280视口下操作列较宽，原图保留横向滚动区域的真实表现，请重点审查。

[![Linux候选 用户管理，非已批准基线](../assets/screenshots/10cd73ed55f105ebfdbd6046eb4131887fc9a6ac7502a69bfac3cc4ffe300ae0.png)](../assets/screenshots/10cd73ed55f105ebfdbd6046eb4131887fc9a6ac7502a69bfac3cc4ffe300ae0.png)

点击查看原尺寸PNG；展示图与原件字节完全相同，未裁剪、遮罩或重新编码。 [返回场景目录](#gallery)

### 7. 注册审批 CANDIDATE

`/rbac/registration_review` · HTTP200/正确页面身份 · 1280×916 · SHA `b8ba0ab99cdd96928afae5e23ef1d482e76aa2103d908ab0ff732a59c326ef66`

默认/空数据状态，未对页面内容做美化或脱敏替换。

[![Linux候选 注册审批，非已批准基线](../assets/screenshots/b8ba0ab99cdd96928afae5e23ef1d482e76aa2103d908ab0ff732a59c326ef66.png)](../assets/screenshots/b8ba0ab99cdd96928afae5e23ef1d482e76aa2103d908ab0ff732a59c326ef66.png)

点击查看原尺寸PNG；展示图与原件字节完全相同，未裁剪、遮罩或重新编码。 [返回场景目录](#gallery)

### 8. 访问审计 CANDIDATE

`/rbac/audit-logs` · HTTP200/正确页面身份 · 1280×916 · SHA `e0390a2d38fc9766cb7b5e6f3f14f8f6ac2304fe0271d83931f7226ad81094a9`

只有本次隔离账号登录审计；时间戳为实际捕获时间。

[![Linux候选 访问审计，非已批准基线](../assets/screenshots/e0390a2d38fc9766cb7b5e6f3f14f8f6ac2304fe0271d83931f7226ad81094a9.png)](../assets/screenshots/e0390a2d38fc9766cb7b5e6f3f14f8f6ac2304fe0271d83931f7226ad81094a9.png)

点击查看原尺寸PNG；展示图与原件字节完全相同，未裁剪、遮罩或重新编码。 [返回场景目录](#gallery)

### 9. 变更记录 CANDIDATE

`/operation_log_list` · HTTP200/正确页面身份 · 1280×916 · SHA `973ccd10828c7c2bd0c74a0e5f69bde01ec917f6d3b45e582fe7bc49cdaa23a8`

默认/空数据状态，未对页面内容做美化或脱敏替换。

[![Linux候选 变更记录，非已批准基线](../assets/screenshots/973ccd10828c7c2bd0c74a0e5f69bde01ec917f6d3b45e582fe7bc49cdaa23a8.png)](../assets/screenshots/973ccd10828c7c2bd0c74a0e5f69bde01ec917f6d3b45e582fe7bc49cdaa23a8.png)

点击查看原尺寸PNG；展示图与原件字节完全相同，未裁剪、遮罩或重新编码。 [返回场景目录](#gallery)

### 10. API Token CANDIDATE

`/rbac/api_token` · HTTP200/正确页面身份 · 1280×916 · SHA `267c37591d5e7a7611fe909e5f9ca3b1cdaff533596db4a3dfbad39a0b664134`

隔离账号未签发Token；此图不含访问令牌。

[![Linux候选 API Token，非已批准基线](../assets/screenshots/267c37591d5e7a7611fe909e5f9ca3b1cdaff533596db4a3dfbad39a0b664134.png)](../assets/screenshots/267c37591d5e7a7611fe909e5f9ca3b1cdaff533596db4a3dfbad39a0b664134.png)

点击查看原尺寸PNG；展示图与原件字节完全相同，未裁剪、遮罩或重新编码。 [返回场景目录](#gallery)

### 11. 修改密码 CANDIDATE

`/rbac/password` · HTTP200/正确页面身份 · 1280×916 · SHA `5e146eeb0bd545c0b79c43326e9d941732aa49ce6955077355d7433bbba0133d`

默认/空数据状态，未对页面内容做美化或脱敏替换。

[![Linux候选 修改密码，非已批准基线](../assets/screenshots/5e146eeb0bd545c0b79c43326e9d941732aa49ce6955077355d7433bbba0133d.png)](../assets/screenshots/5e146eeb0bd545c0b79c43326e9d941732aa49ce6955077355d7433bbba0133d.png)

点击查看原尺寸PNG；展示图与原件字节完全相同，未裁剪、遮罩或重新编码。 [返回场景目录](#gallery)

### 12. 新建业务组 CANDIDATE

`/rbac/groups/add` · HTTP200/正确页面身份 · 1280×916 · SHA `baec0943dfee8816b42c2ab9c42db138d2d28b9d0069ffd045f9968ef43b6385`

默认/空数据状态，未对页面内容做美化或脱敏替换。

[![Linux候选 新建业务组，非已批准基线](../assets/screenshots/baec0943dfee8816b42c2ab9c42db138d2d28b9d0069ffd045f9968ef43b6385.png)](../assets/screenshots/baec0943dfee8816b42c2ab9c42db138d2d28b9d0069ffd045f9968ef43b6385.png)

点击查看原尺寸PNG；展示图与原件字节完全相同，未裁剪、遮罩或重新编码。 [返回场景目录](#gallery)

## 4. 原始证据与复现

[两轮全部原始截图、日志、环境/字体/包清单和探针脚本](evidence/test-governance-b3-linux-candidate-2026-11-12/candidate-originals.tar) · [归档/逐文件SHA台账](evidence/test-governance-b3-linux-candidate-2026-11-12/package-ledger.json) · [原图到内容寻址展示图映射](evidence/test-governance-b3-linux-candidate-2026-11-12/image-map.json) · [冻结源码Git bundle（约52MiB）](evidence/test-governance-b3-linux-candidate-2026-11-12/source.bundle) · [bundle完整性校验](evidence/test-governance-b3-linux-candidate-2026-11-12/source-bundle-verification.log)。所有原图原件、首轮警告和最终结果均保留；展示图逐字节复制，不重新编码；现有测试基线和历史保全材料不改。自有容器/镜像保留，未清理其他容器。

捕获期无外网、无宿主端口发布、只读源输入；源码/执行位前后相同。原件tar可按member路径还原，源码bundle可独立校验；精确argv、源版本和环境在原始manifest/容器元数据中。

## 5. 七要素复盘与防护

1. **定位：**缺少Linux候选；首轮仅查询浏览器路径的环境探针退出时出现pending-task/TargetClosed警告。
2. **根因：**macOS不能代表Linux；探针只读路径后立即关闭连接，没有实际浏览器生命周期验证，连接清理阶段产生可观察警告。
3. **测试漏洞：**仅记录可执行文件路径不足以证明该环境能实际启动浏览器；捕获成功与元数据诊断状态需分开。
4. **修复：**官方Noble镜像叠加支持的Python3.11，探针实际启动/读取版本/显式关闭浏览器；新容器、新目录完整重拍；不改Playwright库、门禁或阈值。
5. **防护验证：**最终12页完整、全部200/正确身份、PNG可解码及SHA匹配、源/执行位稳定；最终driver日志无该警告；实际验证器仍拒绝CANDIDATE。首轮原始警告未删除。
6. **同类排查：**12张图逐张查看，副本clean与来源dirty分开，容器无网络/端口和退出0有原始inspect证据；没有把本地Linux当成Actions或全部UI状态。
7. **预防：**复现使用归档内record\_environment.py、capture.sh、validate\_candidate.py及固定镜像摘要；只有显式浏览器启动成功、完整矩阵和拒绝负控成立才生成审查包，仍需用户独立确认。

官方环境依据：[Playwright Python Docker说明](https://playwright.dev/python/docs/docker)及[该版本官方Noble构建文件](https://raw.githubusercontent.com/microsoft/playwright-python/v1.62.0/utils/docker/Dockerfile.noble)；实际版本以本包原始环境记录为准。Ubuntu Docker与Actions的字体/库版本差异需在后续阶段核验。

## 6. 历史门禁记录与当前边界

以下门禁输出保留生成候选当时的事实，不冒称本轮最新结果。当前B3本地收尾状态以专用报告rev.5为准；远端未验证、12页截图画面已确认。

候选图片、文档完整性/链接/同步、复盘引用、历史图片与原件保全、OPT、pending-sync、Ruff及diff检查已实际通过。当前全仓术语检查被另一批新增的执行追踪验证脚本阻断，版本门禁仍有Unreleased；均保留失败，未改检查器、未豁免、未将待验内容移入已发布版本。[逐项命令/退出码](evidence/test-governance-b3-linux-candidate-2026-11-12/checks.json) · [术语原始输出](evidence/test-governance-b3-linux-candidate-2026-11-12/terminology.log) · [版本原始输出](evidence/test-governance-b3-linux-candidate-2026-11-12/version.log)。视觉审查与全仓签收不是同一保证；后续可信ref和Actions前必须解决实际阻断并重新验证最终源。

**12页截图画面已获用户确认；可信基线未启用。**不要求因日志追踪改动重复截图确认，也不把候选写成APPROVED。按用户要求不连接GitHub、不配置可信引用、不触发Actions；本地收尾和发布/远端验收分开，不能将未验证项写成通过。

[Markdown版](test-governance-b3-linux-baseline-candidate-2026-11-12.md) · [文档索引](../index.html)

---

[← 文档索引（HTML）](../index.html) · [← 文档索引（Markdown）](../index.md)
