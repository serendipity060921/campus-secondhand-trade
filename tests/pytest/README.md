# 接口/安全套件（pytest 版）

原 `tests/api`、`tests/security` 是**自研脚本**：每个脚本自己实现 `login / http / check`，
断言失败只打印 `✗` 不抛错，靠最后数数决定退出码。这套是 pytest 改造版：

| 维度 | 改造前 | 改造后 |
| --- | --- | --- |
| 登录态 | 每个脚本重复登录 | `conftest.py` 里 session 级 fixture，三个账号各登一次 |
| 断言 | 自研 `check()` 计数 | `assert`，失败给出具体表达式与值 |
| 数据准备 | "假定演示库有货" | fixture 按需造，池空自动补（不依赖发布接口） |
| 参数化 | for 循环 + if | `@pytest.mark.parametrize`，每条单独出结果 |
| 报告 | 控制台文字 | `pytest-html` 自包含 HTML + JUnit XML（CI 归档） |
| 选择执行 | 无 | `pytest -k payment` / `-m smoke` |

## 跑法

```bash
# 本地（默认连 8082 测试库）
pytest tests/pytest -q

# 指定目标（CI 用 8081 Nginx 部署形态）
API_BASE=http://127.0.0.1:8081 pytest tests/pytest -q

# 只跑冒烟 / 只跑支付相关
pytest tests/pytest -m smoke -q
pytest tests/pytest -k payment -q

# 生成 HTML 报告（自包含，可直接发人）
pytest tests/pytest -q --html=reports/pytest-report.html --self-contained-html
```

## 文件

| 文件 | 内容 |
| --- | --- |
| `conftest.py` | 登录态、余额、商品池、待付款/已支付订单等 fixture |
| `test_auth.py` | 登录、错误密码、无令牌、伪造令牌、登出后令牌失效 |
| `test_wallet.py` | 钱包存在性、充值非法金额（参数化）、充值生效、余额与流水对账 |
| `test_order.py` | 下单、取消、支付扣款、重复支付幂等、发货收货结算、退款、终态退款拒绝 |
| `test_security.py` | 越权读/改订单（参数化）、买家改状态被拒、卖家代付被拒、后台权限、违禁词发布 |
| `test_tools.py` | 工具库自测（纯逻辑，不依赖服务端） |

## 三个实测踩出来的坑（写在这里，避免后人重踩）

1. **鉴权失败是 HTTP 200 + 业务码 401**，不是 HTTP 401 —— 断言要看 `body["code"]`。
2. **同一秒重复登录会拿到完全相同的 JWT**，所以"重新登录再登出"会把共享令牌一起打进黑名单；
   登出用例必须用临时注册的账号。
3. **发布/下单接口有「300 秒 10 次」限流**：功能用例不该被限流打断，
   因此跑 pytest 的后端要加 `--campus.cache.rate-limit-skip-local=true`；
   限流本身由 `tests/security/test-payment-security.py` 在严格模式下验证。

## 与 CI 的关系

`ci.yml` 的 deploy job 末尾会**重启一次后端**（跳过本机限流）再跑本套件，
避免与前面"必须真实限流"的用例冲突；报告作为 artifact 上传。
