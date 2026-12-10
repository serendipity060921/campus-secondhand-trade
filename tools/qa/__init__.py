"""tools.qa —— 内部测试工具库

把测试里反复出现的三件事收进来，供 api / security / e2e / perf 各套件复用：

    from tools.qa import ApiClient, login
    from tools.qa.fixtures import publish_product, create_order, recharge
    from tools.qa.wallet import reconcile

设计原则：
  1. **不写死地址**：一律从环境变量取（API_BASE），本地默认 8082（测试库），CI 用 8081（Nginx）。
  2. **不写死账号**：账号从环境变量取，缺省用演示账号。
  3. **可当库用，也可当 CLI 用**：每个工具都有 `python -m tools.qa.xxx` 入口。
"""

from .http import ApiClient, login  # noqa: F401
from . import fixtures, report, wallet  # noqa: F401

__all__ = ["ApiClient", "login", "fixtures", "report", "wallet"]
