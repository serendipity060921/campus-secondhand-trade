# tools/ 索引

> 仓库根目录的**脚本区**。按用途分四类，另有 `archive/`（一次性工具，留痕）与 `dev/`（调试用小工具）。
> 说明：CI 只调用其中一部分（见 `.github/workflows/ci.yml`），**改名或移动会破坏 CI**。

## 一、生成类（出材料）

| 脚本 | 用途 |
| --- | --- |
| `gen-payment-figures.py` | **生成论文三张图**（状态机 / 支付三表 / 支付时序）→ `docs/figures/` |
| `gen-test-case-table.py` | 由各套件结果生成 `docs/测试用例表.md` |
| `gen-test-doc.py` | 生成测试文档 |
| `gen-test-report-html.py` | 测试报告转 HTML |
| `gen-28-stories-report.py` | 生成用户故事报告（含截图内嵌） |
| `gen-worklog-commits.py` | 从 git 提交生成工作日志清单 |
| `story-browser-report.py` | 用户故事浏览器版报告 |
| `build-demo-ppt.py` | 生成演示用 PPT |
| `md-to-html.py` | Markdown → 独立 HTML（手机查看用） |
| `capture-ui.py` / `capture-story-evidence.py` | 截图取证（写入 `docs/story-evidence/`） |

## 二、纪律检查类（CI 阻断项）

| 脚本 | 检查什么 | CI |
| --- | --- | :-: |
| `check-docs-consistency.py` | 文档间自相矛盾（跳过 `docs/archive/`） | ✅ |
| `check-requirements-coverage.py` | 需求 → 实现 → 测试的覆盖矩阵 | ✅ |
| `check-tokens.py` | 组件层裸色值必须为 0（设计令牌纪律） | ✅ |
| `check-ratelimit.py` | 写接口限流覆盖（未限流且无理由 = 0） | ✅ |
| `check-states.py` | 状态与可达性（页面/路由/按钮） | ✅ |
| `check-backend.py` | 后端代码卫生（棘轮：发现数只许下降） | ✅ |
| `check-authz-matrix.py` | 越权矩阵与实现是否一致 | — |

## 三、数据与运维类

| 脚本 | 用途 |
| --- | --- |
| `seed-demo-data.py` | 演示数据播种 / 基线导出 / 校验（`--reset` 需 `--force`） |
| `apply-schema.py` | 建表 + 补丁（CI 初始化库也用） |
| `clean-demo-data.py` | **演示库精确清理**（删测试噪音、修状态一致性、补流水） |
| `backfill-opening-flow.py` | 补"期初充值"流水，让 `余额 == 流水合计` 成立 |
| `backfill-settlement.py` | 补历史已完成订单的**成交结算** |
| `repair-images.py` | 图片文件缺失时回落默认图 |
| `reconcile-wallet.py` | **钱包对账**（余额 vs 流水、孤儿流水） |
| `backup-db.ps1` / `backup-db.bat` | 数据库备份 |
| `cache-stampede-test.py` | 缓存击穿场景验证 |

## 四、环境启动类

| 脚本 | 用途 |
| --- | --- |
| `启动演示环境.ps1` / `.cmd` | 一键起 MySQL/Redis/后端/Nginx |

## 五、`dev/`（调试工具，不参与发布）

| 文件 | 用途 |
| --- | --- |
| `diag.html` | 焦点诊断页（排查"Win+D 后窗口回弹"，拦截 focus/window.open/通知调用） |
| `诊断-抢焦点.ps1` | 同上问题的早期 PowerShell 版 |

## 六、`archive/`（一次性工具，仅留痕）

`soak-test.py`、`stress-write.py`、`cache-hit-rate.py`、`gen-paper-figures.py`（已被 `gen-payment-figures.py` 取代）、
`embed-images.py`、`ui-report.py`、`capture-api-doc.py`、`add-swagger-annotations.py`

> 约定：**一次性脚本用完就进 `archive/`，不要长期堆在 `tools/` 顶层**。
