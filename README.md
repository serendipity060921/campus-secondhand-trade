# 校园二手交易平台（Campus Secondhand Trade）

> 毕业设计项目 · **v0.21** · 前端 Vue 3 / 后端 Spring Boot 3 / 15 张数据表 / 64 个接口
>
> 一句话：把校园闲置交易的「发布 → 发现 → 沟通 → 交易 → 评价」接成一条**有据可查**的闭环。

[![CI](https://github.com/serendipity060921/campus-secondhand-trade/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/serendipity060921/campus-secondhand-trade/actions/workflows/ci.yml)
[![Docs](https://github.com/serendipity060921/campus-secondhand-trade/actions/workflows/docs.yml/badge.svg?branch=master)](https://github.com/serendipity060921/campus-secondhand-trade/actions/workflows/docs.yml)
![tests](https://img.shields.io/badge/automated%20tests-1058-brightgreen)
![coverage](https://img.shields.io/badge/line%20coverage-88.80%25-brightgreen)

## 这个仓库最值得看的三件事

1. **交易闭环**：六状态订单机（待付款/待发货/待收货/已完成/已取消/已退款）+ 虚拟余额支付，
   含 30 分钟超时取消、支付幂等（钱包流水唯一键）、退款回退、成交结算与逐笔对账。
2. **质量保障**：**1058 条**自动化用例、后端行覆盖率 **88.80%**（JaCoCo 门禁 83%，棘轮只升不降）、
   5 个 CI job、**31 条**缺陷记录并归纳成四类问题模式（见 [缺陷日志](docs/defect-log.md)）。
3. **AI 辅助开发的实践与反思**：记录了两类真实风险（"编译通过但运行期静默失败"、
   "框架隐性约束被忽略"）与对应机制（全局错误兜底、静态检查脚本）。

---

## 界面预览

| 首页目录 | 商品详情 |
| --- | --- |
| ![首页目录](docs/screenshots/01-首页目录.png) | ![商品详情](docs/screenshots/02-商品详情.png) |

| 聊天与已读回执 | 后台数据看板 |
| --- | --- |
| ![聊天](docs/screenshots/03-聊天与已读回执.png) | ![看板](docs/screenshots/04-后台看板.png) |

> 机审拦截示例见 [docs/screenshots/05-机审拦截.png](docs/screenshots/05-机审拦截.png)。
> 全部截图来自端到端测试归档（`docs/story-evidence/`），与论文附录证据一致。

---

## 快速开始

### 方式一：本机运行（Windows 演示环境，已在答辩/演示中验证）

```powershell
# 1) 数据库（15 张表 + 演示数据）
mysql -h 127.0.0.1 -uroot -p < db/schema/01-schema.sql
mysql -h 127.0.0.1 -uroot -p campus_trade < db/schema/04-moderation.sql
mysql -h 127.0.0.1 -uroot -p campus_trade < db/schema/07-order-card.sql
python tools/seed-demo-data.py --reset --db campus_trade

# 2) 后端与前端
cd backend  && ./mvnw spring-boot:run
cd frontend && pnpm install && pnpm dev
```

### 方式二：Docker Compose（可选）

```bash
cd deploy/docker
cp .env.example .env        # 按需修改密码/密钥
docker compose up -d --build
# 前端 http://localhost、后端 http://localhost:8080/api/health
```

> Compose 编排 MySQL 8.4、Redis 7、后端、前端与 Nginx（见 `deploy/docker/docker-compose.yml`）。
> 说明：本机未装 Docker，这条路径**未经完整验证**，仅作为部署形态的参考；
> 答辩与演示走的是「方式一 + `deploy/windows` 下的 Nginx 反向代理」。

---

## 质量保障

### 一、分层测试（合计 1058 条）

| 层次 | 数量 | 工具 | 覆盖内容 |
| --- | :-: | --- | --- |
| 后端单元测试 | 760 | JUnit 5 + Mockito | 服务层逻辑、状态机迁移、钱包与支付边界、缓存失效、卡片生成 |
| 前端纯函数 | 92 | Node test runner | 图片解析、订单动作判定、卡片文案与按钮映射 |
| 前端组件 | 15 | Vitest + Vue Test Utils | 评价组件、状态组件 |
| 接口与业务 | 61 | Python HTTP 脚本 | 订单/支付/举报/审核的正常与异常分支 |
| 安全 | 68 | Python HTTP 脚本 | 越权、令牌失效、参数注入、限流 |
| 部署验证 | 28 | Python HTTP 脚本 | D1–D28：Nginx 反代、健康检查、数据完整性 |
| 端到端（真实浏览器） | 31 | Playwright | 注册到收货主链路、聊天实时性、卡片交互 |
| 界面验证 | 61 | Playwright | 支付/评价/订单状态/卡片等界面断言 |
| 并发与对账 | 3 | 多线程 + 对账脚本 | 并发支付不重复扣款、钱包余额 = 流水累计 |
| pytest 框架套件（并行维护） | 34 | pytest + pytest-html | 接口/安全主要分支的框架化重写，CI 产出 HTML 报告 |

**pytest 框架化套件**（`tests/pytest`，34 条）：把接口与安全的主要分支用 pytest 重写 ——
`conftest.py` 提供登录态/余额/商品池 fixture，边界值用 `parametrize`，
产出 pytest-html 报告并接入 CI（与自研脚本套件并存，总数统计仍以 1058 条为准）。

**性能压测**（`tools/perf`，locust）：50 并发 / 60 秒，汇总 **74 QPS、0 失败**，
商品列表 P95 12 ms；瓶颈定位在登录接口（bcrypt）与详情接口 P99 尖刺。
详见 [压测报告](tools/perf/报告-压测-20261210.md)。

> 分层原则是「按出错代价」：逻辑算错用单元测试兜（跑得快、定位准）；契约与权限用接口与安全测试；
> 钱算错最贵，单独做并发与对账；"用户点下去到底发生了什么"，只能靠真实浏览器。

### 二、覆盖率与门禁

| 项 | 值 |
| --- | --- |
| 后端行覆盖率 | **88.80%**（JaCoCo） |
| 覆盖率门禁 | **83%**，棘轮上调（`pom.xml` 中 `0.83`，覆盖率只许升不许降） |
| 设计令牌纪律 | 组件层裸色值 **0**（只许保持） |
| 后端代码卫生 | 棘轮门禁，发现数只许下降 |

### 三、CI 流水线（GitHub Actions）

| Job | 做什么 | 是否阻断 |
| --- | --- | :-: |
| `design-guard` | 设计令牌、状态完备性、键盘可达性、写接口限流覆盖 | ✅ |
| `frontend` | 构建、纯函数单测、Vitest 组件测试、覆盖率、依赖漏洞审计（critical） | ✅ |
| `backend` | 单元测试 + 打包 + JaCoCo 覆盖率棘轮 | ✅ |
| `security` | service 容器起 MySQL/Redis，跑安全套件 52 条 | ✅ |
| `deploy` | 起后端 + Nginx，跑 D1–D28、Playwright 各 UI 套件、资金安全、并发与对账 | ✅ |

此外 `docs.yml` 只处理文档改动（一致性检查、模板单根检查、敏感信息扫描），
纯 `.md` 提交不再触发全量流水线。

### 四、本地如何复现

```bash
# 1. 后端单元测试 + 覆盖率（门禁不达标会失败）
cd backend && ./mvnw test jacoco:report

# 2. 前端纯函数与组件测试
cd frontend && pnpm test:unit && pnpm test:component

# 3. 端到端 / 界面 / 安全（需先按"启动步骤"起服务）
python tests/e2e/e2e-browser-test.py          # 31 条主闭环
python tests/e2e/test-payment-ui.py           # 19 条支付界面
python tests/e2e/test-order-card-ui.py        # 11 条卡片与结算
python tests/security/test-payment-security.py # 16 条资金安全
python tests/concurrency/test-payment-concurrency.py

# 4. 钱包对账（余额 == 流水累计）
python tools/reconcile-wallet.py
```

### 五、缺陷闭环

| 指标 | 数值 |
| --- | --- |
| 缺陷记录 | **31 条**（现象 / 根因 / 修复 / 验证四段式） |
| 归纳的问题模式 | **4 类**：运行期静默失败、框架隐性约束、缓存失效与依赖不一致、状态与可操作性脱节 |
| 对应的机制 | 全局错误兜底、模板单根静态检查、缓存失效单测、按视角生成文案 + 推进时清空旧动作 |

> 详细案例：见 [缺陷日志](docs/defect-log.md) 与论文第 5.5 节；
> 需求到用例的映射见 [用户故事验证总表](docs/用户故事验证总表.md)（28 条故事 / 92 条验收标准，全覆盖）。

### 功能一览

| 模块 | 内容 |
| --- | --- |
| 商品 | 发布（多图上传）、机审三级规则（违禁词/引流/价格）、上下架、分类树筛选、搜索、分页 |
| 交易 | 收藏、下单、六状态订单机、虚拟余额支付、超时取消、退款、成交结算、评价与信用分 |
| 沟通 | WebSocket 私信（握手 JWT 鉴权、Redis 在线状态、已读回执）+ 订单系统卡片（按收件人视角） |
| 推荐 | 候选生成 + 加权排序（分类匹配、新鲜度、热度、信用分），含行为埋点 |
| 后台 | 数据看板（ECharts）、商品审核、用户管理、举报处理、机审日志、操作审计 |
| 基础设施 | Redis 缓存与限流、JWT 鉴权、Nginx 反向代理、Docker Compose |

更多证据：[测试覆盖率说明](docs/测试覆盖率说明.md) · [测试用例表](docs/测试用例表.md) ·
[性能测试报告](docs/性能测试报告-缓存效果对照.md) · [工作日志](docs/工作日志.md) ·
[需求文档（28 条用户故事）](docs/user-stories.md)

---

## 一、环境要求

| 软件 | 版本要求 | 说明 |
| --- | --- | --- |
| JDK | **17 或以上** | Spring Boot 3 最低要求 JDK 17（JDK 8/11 无法启动） |
| Maven | 3.8+ | 项目自带 Maven Wrapper（`mvnw.cmd`），无需单独安装 |
| MySQL | **8.0 或以上** | 字符集 utf8mb4 |
| Node.js | 18+（推荐 20 LTS） | 前端构建 |
| pnpm 或 npm | pnpm 8+ / npm 9+ | 二者任选，命令见下文 |

> 检查环境：`java -version`、`mysql --version`、`node -v`

---

## 二、目录结构

```
campus-secondhand-trade/
├── README.md                       # 项目简介、快速开始、文档索引（本文件）
├── CHANGELOG.md                    # 版本变更记录（v0.01 ~ 当前）
├── LICENSE                         # 开源许可
├── spec.md                         # 需求与设计规格说明书
│
├── backend/                        # 后端：Spring Boot 3 + MyBatis-Plus
│   └── src/main/java/com/campus/trade/
│       ├── common/                 # 统一响应 Result、全局异常、JWT 工具、缓存与限流基础设施
│       │   ├── result/  exception/  annotation/  aspect/  cache/  constant/  context/  util/
│       ├── config/                 # 跨域、MyBatis-Plus、上传、Redis、WebSocket、推荐/缓存参数
│       ├── entity/  mapper/        # 实体与持久层（10 张表）
│       ├── dto/  vo/               # 入参与出参对象
│       ├── service/ + service/impl # 业务层（含推荐、缓存、在线状态等协作服务）
│       ├── controller/             # 接口层（用户/商品/分类/收藏/消息/订单/推荐/举报/管理后台/健康检查）
│       └── websocket/              # 实时私信：握手鉴权、会话注册表、JSON 信封协议
│
├── frontend/                       # 前端：Vue 3 + Vite + Element Plus + ECharts
│   └── src/
│       ├── api/                    # 按模块封装的接口（request.js 统一注入 Token）
│       ├── layout/                 # 前台布局 + 管理后台布局
│       ├── router/index.js         # 路由表 + 登录/管理员双层守卫
│       ├── store/                  # Pinia：user（登录态）、chat（实时状态）
│       ├── utils/                  # auth（Token）、product、websocket（单例连接）
│       ├── components/             # 通用组件（推荐面板等）
│       └── views/                  # 页面：product / message / order / profile / admin
│
├── db/                             # 数据库脚本（v0.16 起集中管理）
│   ├── schema/                     # 生产建库脚本，按顺序执行
│   │   ├── 01-schema.sql           #   建表 + 分类初始化数据
│   │   ├── 02-recommend.sql        #   user_behavior 表 + 行为数据回填
│   │   └── 03-admin.sql            #   report / admin_log 表 + 演示数据
│   ├── test-data/                  # 仅测试用的造数脚本（勿在生产执行）
│   └── 常用查询.sql                 # 排查问题常用的 SQL 片段
│
├── tests/                          # 测试资产（按类型分目录，见各目录内 README）
│   ├── api/                        # 接口级用例（含部署验证 D1–D28、安全套件 52 条）
│   ├── e2e/                        # 浏览器端到端（主闭环 / 支付 19 / 卡片与结算 11 / 评价）
│   ├── security/                   # 资金接口安全（16 条：认证 / 越权 / 金额 / 重复支付 / 限流）
│   ├── concurrency/                # 并发支付（两线程同时支付同一订单，断言不重复扣款）
│   └── unit/                       # 前端纯函数用例（node 直跑）
│
├── tools/                          # 工具与生成器（**索引见 tools/README.md**）
│   ├── check-*.py                  # 纪律检查（令牌 / 限流 / 状态 / 文档一致性 / 需求覆盖）→ CI 阻断
│   ├── gen-*.py                    # 材料生成（论文图、测试用例表、报告、PPT）
│   ├── *-data.py / *-flow.py       # 数据维护（播种、清理、补账、对账）
│   ├── archive/                    # 一次性工具留痕（不参与流程）
│   └── dev/                        # 调试工具（含焦点诊断页 diag.html）
│
├── docs/                           # 文档（现行文档在根目录，历史材料在 archive/）
│   ├── figures/                    # 论文插图（状态机 / 三表关系 / 支付时序）
│   ├── story-evidence/             # 用户故事截图证据
│   └── archive/2026-11/            # 历史报告与过期材料（留痕，不参与一致性检查）
│
├── deploy/                         # 部署：windows/（Nginx + 启动脚本）、docker/（compose）
│
└── .github/workflows/ci.yml        # CI：设计令牌 / 前端构建 / 后端编译+覆盖率 / 安全 / 部署验证
│
```

---

## 三、启动步骤

### 第 0 步：初始化数据库（只需执行一次）

```bash
# 在项目根目录执行，会创建 campus_trade 库、15 张表和初始化数据
mysql -u root -p < db/schema/01-schema.sql

# 验证
mysql -u root -p -e "USE campus_trade; SHOW TABLES; SELECT COUNT(*) FROM category;"
# 预期：15 张表
```

### 第 1 步：启动后端

**方式 A：IDEA / Eclipse（推荐）**

1. 用 IDEA 打开 `backend` 目录（作为 Maven 项目导入）；
2. 确认 Project SDK 为 **JDK 17**；
3. 修改数据库账号密码：`backend/src/main/resources/application-dev.yml`
   ```yaml
   spring:
     datasource:
       url: jdbc:mysql://localhost:3306/campus_trade?...
       username: root
       password: 你的MySQL密码      # ← 改成自己的密码
   ```
4. 运行 `CampusTradeApplication.java`。

**方式 B：命令行（Maven Wrapper）**

```bash
cd backend

# Windows
set JAVA_HOME=D:\path\to\jdk-17
mvnw.cmd spring-boot:run

# macOS / Linux
export JAVA_HOME=/path/to/jdk-17
./mvnw spring-boot:run
```

**方式 C：打包后运行**

```bash
cd backend
mvnw.cmd clean package -DskipTests
java -jar target/campus-trade-backend-0.0.3.jar
```

> 数据库账号密码也可以用环境变量覆盖，无需改代码：
> `MYSQL_HOST` / `MYSQL_PORT` / `MYSQL_DB` / `MYSQL_USER` / `MYSQL_PASSWORD`
> 例如：`set MYSQL_PASSWORD=123456 && mvnw.cmd spring-boot:run`

**启动成功标志**

```
============================================================
  校园二手交易平台后端启动成功
  接口地址：http://localhost:8080/api/health
  版本信息：v0.03 - 前后端分离脚手架
============================================================
```

浏览器访问 <http://localhost:8080/api/health> 应返回：

```json
{ "code": 200, "message": "后端服务运行正常", "data": { "status": "UP", "version": "v0.03", ... } }
```

### 第 2 步：启动前端

```bash
cd frontend

# 安装依赖（任选其一）
pnpm install          # 推荐
# npm install

# 启动开发服务器
pnpm dev              # 或 npm run dev
```

启动成功后会输出：

```
  VITE v5.x  ready in xxx ms
  ➜  Local:   http://localhost:5173/
```

**验证前后端连通**

1. 浏览器打开 <http://localhost:5173/>；
2. 首页会自动请求 `/api/health`、`/api/health/db`、`/api/categories`、`/api/products`，
   页面上会显示：后端版本与 JDK、MySQL 中的用户/分类/商品数量、分类表真实数据；
3. 打开 <http://localhost:5173/login>，点击「检测后端接口」也可查看连通状态。

命令行验证（Vite 代理是否生效）：

```bash
curl http://localhost:5173/api/health        # 经 Vite 代理访问后端
curl http://localhost:8080/api/health/db     # 直连后端（含 MySQL 查询）
```

---

## 四、脚手架阶段已提供的接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 后端存活检查（返回应用名、版本、环境、JDK 版本） |
| GET | `/api/health/db` | MySQL 连通性检查（真实 count 查询：用户/分类/商品） |
| GET | `/api/categories?parentId=0` | 分类列表（演示 Controller→Service→Mapper→MySQL 分层调用） |
| GET | `/api/products?page=1&size=10` | 商品分页（演示 MyBatis-Plus 分页插件 + 统一分页响应） |
| GET | `/api/products/{id}` | 商品详情（演示路径参数与不存在时的统一错误响应） |

**统一响应格式**

```json
{ "code": 200, "message": "success", "data": {}, "timestamp": 1717200000000 }
```

分页响应 data 结构：

```json
{ "total": 0, "pages": 0, "current": 1, "size": 10, "records": [] }
```

**全局异常处理已覆盖**：业务异常、参数校验失败、缺少参数、类型不匹配、JSON 格式错误、
请求方法不支持、404、数据库唯一键冲突、兜底异常 —— 全部返回统一 JSON，不会出现 Spring 默认错误页。

---

## 五、跨域说明

前后端分离下有两种方式，本项目**两种都已配置**，任选其一：

| 方式 | 位置 | 特点 |
| --- | --- | --- |
| Vite 代理（开发推荐） | `frontend/vite.config.js` 的 `server.proxy` | 前端只写 `/api/xxx`，浏览器认为同源，无跨域 |
| 后端 CORS | `backend/.../config/CorsConfig.java` + `application-dev.yml` 的 `app.cors.allowed-origins` | 前端直连 `http://localhost:8080` 时需要 |

---

## 六、常见问题

| 现象 | 原因与解决 |
| --- | --- |
| 启动报 `UnsupportedClassVersionError` / 编译报版本错误 | 用了 JDK 8/11，必须换成 **JDK 17**（`java -version` 确认） |
| 启动报 `Access denied for user 'root'@'localhost'` | `application-dev.yml` 中的密码不对 |
| 启动报 `Public Key Retrieval is not allowed` | JDBC URL 已带 `allowPublicKeyRetrieval=true`，若自行修改请保留该参数 |
| 首页显示「后端未连通」 | 后端未启动或端口不是 8080；检查 `http://localhost:8080/api/health` |
| 首页显示「数据库未连通」 | MySQL 未启动、库未创建（未执行 `db/schema/01-schema.sql`）或账号密码错误 |
| `Port 8080 was already in use` | 改 `application.yml` 的 `server.port`，同时同步修改 `vite.config.js` 的代理 target |
| 前端 `pnpm dev` 报 Node 版本错误 | Node 需 18+，推荐 20 LTS |
| pnpm 提示 `Ignored build scripts: esbuild, vue-demi` | 项目已提供 `frontend/pnpm-workspace.yaml` 允许这两个包执行构建脚本，重新执行 `pnpm install` 即可消除 |
| 命令行启动时中文日志乱码 | 中文 Windows 控制台默认 GBK 编码，先执行 `chcp 65001`，或加参数 `-Dfile.encoding=UTF-8`（IDEA 控制台无此问题） |
| 接口返回 404 JSON「接口不存在」 | 路径写错（后端接口统一以 `/api` 开头） |

---

## 七、v0.03 验收记录（实测）

| 验收项 | 命令 / 方式 | 结果 |
| --- | --- | --- |
| 后端编译打包 | `mvnw clean package -DskipTests` | BUILD SUCCESS，产物 `campus-trade-backend-0.0.3.jar`（28MB） |
| 后端启动 | `java -jar campus-trade-backend-0.0.3.jar` | 2.7 秒启动，Tomcat 监听 8080，profile=dev |
| 后端存活接口 | `GET /api/health` | `code=200`，返回应用名、v0.03、JDK 17.0.2、服务端时间 |
| 数据库连通 | `GET /api/health/db` | `code=200`，真实 count：用户 1、分类 32、商品 0 |
| 分层调用（真实表查询） | `GET /api/categories?parentId=0` | `code=200`，返回 8 个一级分类（Controller→Service→Mapper→MySQL） |
| MyBatis-Plus 分页 | `GET /api/products?page=1&size=5` | `code=200`，返回 `{total:0,pages:0,current:1,size:5,records:[]}` |
| 全局异常：不存在的数据 | `GET /api/products/999` | `code=404`，`商品不存在：id=999` |
| 全局异常：接口不存在 | `GET /api/not-exist` | `code=404`，`接口不存在：/api/not-exist` |
| 全局异常：参数类型错误 | `GET /api/categories?parentId=abc` | `code=400`，`参数类型错误：parentId` |
| 跨域预检 | `OPTIONS /api/health`（Origin: http://localhost:5173） | 200，返回 `Access-Control-Allow-Origin` 等完整响应头 |
| 前端依赖安装 | `pnpm install` | 83 个包，无错误 |
| 前端生产构建 | `pnpm build` | 1677 个模块转换成功，产出 `dist/` |
| 前端开发服务器 | `pnpm dev` | Vite 5.4.21 启动于 5173 |
| 前端页面与模块编译 | `GET /`、`/login`、全部 `.vue`/`.js` 模块 | 全部 HTTP 200，无编译错误 |
| **前后端连通（端到端）** | `curl http://localhost:5173/api/health/db` | 经 Vite 代理返回后端 JSON：`{userCount:1, categoryCount:32, productCount:0}` |

> 结论：v0.03 里程碑达成 —— 前端（Vue3+Vite）、后端（Spring Boot 3 + MyBatis-Plus）、数据库（MySQL 8）
> 三层已打通，脚手架可直接作为 v0.04 用户模块开发的起点。

---

## 八、版本记录

| 版本 | 里程碑 | 内容 |
| --- | --- | --- |
| v0.01 | 需求分析 | `spec.md`：角色、42 项功能清单、业务流程、目录规划 |
| v0.02 | 数据库设计 | `db/schema/01-schema.sql`：7 张表 + 初始化数据，已在 MySQL 8.4.4 实测通过 |
| **v0.03** | **前后端分离脚手架** | 本文件：Spring Boot 分层骨架 + Vue3/Vite 骨架 + 连通性验证 |
| **v0.04** | **用户注册登录模块（JWT 身份认证）** | 注册、登录、BCrypt 加密、JWT 工具类、`@LoginRequired` 拦截器、登录/注册页、路由守卫（详见 [v0.04-用户模块](docs/milestones/v0.04-用户模块.md)） |
| **v0.05** | **商品核心模块（含商品占位图方案）** | 发布商品、图片上传、商品列表/详情、上下架、分类列表、9 张 800×800 占位图（详见 [v0.05-商品核心模块](docs/milestones/v0.05-商品核心模块.md)） |
| **v0.06** | **商品收藏模块** | 收藏/取消收藏、我的收藏分页、是否已收藏查询、详情页收藏按钮、我的收藏页（详见 [v0.06-商品收藏模块](docs/milestones/v0.06-商品收藏模块.md)） |
| **v0.07** | **私信聊天模块** | 发送私信、会话列表、聊天记录分页、已读更新、会话列表页、聊天窗口页、详情页「私聊卖家」（详见 [v0.07-私信聊天模块](docs/milestones/v0.07-私信聊天模块.md)） |
| **v0.08** | **订单交易模块** | 下单、订单三态流转、买家/卖家订单列表、订单详情与权限校验、下单弹窗、订单页面（详见 [v0.08-订单交易模块](docs/milestones/v0.08-订单交易模块.md)） |
| **v0.09** | **辅助功能模块** | 个人资料修改与头像上传、商品搜索（名称模糊+分类筛选+分页）、分类新增/修改、顶部搜索框、资料编辑页、搜索结果页（详见 [v0.09-辅助功能模块](docs/milestones/v0.09-辅助功能模块.md)） |
| **v0.10** | **系统测试与 bug 修复** | 127 条测试用例、完整闭环冒烟、越权专项检查、修复 3 个缺陷、接口文档（详见 [v0.10-系统测试与bug修复](docs/milestones/v0.10-系统测试与bug修复.md)） |
| **v0.11** | **个性化推荐模块** | 用户行为埋点表、Item-CF + 内容召回 + 热门三路融合、猜你喜欢/相似商品接口、离线评测实验（6 种策略对比）、首页与详情页推荐位（详见 [v0.11-个性化推荐模块](docs/milestones/v0.11-个性化推荐模块.md)） |
| **v0.12** | **Redis 缓存与限流** | 商品列表/详情/分类/推荐缓存、穿透·雪崩·击穿防护、浏览量 Redis 去重与批量回写、行为热门榜（ZSet）、注解式限流（Lua）、JWT 登出黑名单、**压测：QPS 提升约 10 倍、数据库负载下降 99.9%**（详见 [v0.12-缓存与限流](docs/milestones/v0.12-缓存与限流.md)） |
| **v0.13** | **管理后台与数据看板** | 后台布局与路由守卫、ECharts 数据看板（概览/7 天趋势/分类与状态分布）、商品审核（通过·驳回）、强制下架、用户启用禁用、举报提交与处理、管理员操作日志（详见 [v0.13-管理后台与数据看板](docs/milestones/v0.13-管理后台与数据看板.md)） |
| **v0.14** | **WebSocket 实时私信** | 替换 5 秒轮询：握手鉴权、心跳保活、指数退避重连、已读回执、在线状态（Redis ZSet）、多端在线、离线消息不丢、WS 通道限流、REST 兜底（详见 [v0.14-实时私信](docs/milestones/v0.14-实时私信.md)） |
| **v0.15.1** | **修复：版本号显示与打包瘦包** | 前端版本号收敛到 `src/utils/version.js` 单一来源（原先 5 处硬编码 v0.04）；`start.ps1` 增加 jar 完整性检查，拦截"后端运行中打包"产生的瘦包 |
| **v0.15** | **部署与交付** | 生产配置分离（环境变量注入/日志滚动/限流收紧/健康探针关闭）、Nginx 反向代理（SPA 回退 + `/api` 反代 + **`/ws` 协议升级**）、Docker Compose 一键编排、Windows 原生一键启停脚本、部署验证用例 **28/28**、E2E **31/31 经 Nginx 通过**（详见 [v0.15-部署与交付](docs/milestones/v0.15-部署与交付.md)） |

---

## 九、本机已安装的开发环境（2026-10-02 安装记录）

| 组件 | 版本 | 安装路径 | 说明 |
| --- | --- | --- | --- |
| OpenJDK | 17.0.2 | `D:\major\tool\openjdk-17.0.2_windows-x64_bin\jdk-17.0.2` | 系统变量 `JAVA_HOME` 与 `PATH` 原本就指向该目录，恢复后 `java -version` 直接可用，无需再配置 |
| MySQL | 8.4.4 | `D:\major\tool\mysql-8.4.4-winx64` | 已注册为 Windows 服务 `MySQL`，启动类型「自动」，端口 3306 |
| Maven | 3.9.9 | `C:\Users\<用户名>\.m2\wrapper\dists\apache-maven-3.9.9-bin\...` | 由项目自带 `mvnw.cmd` 首次运行时自动下载，无需单独安装 |

**数据库信息**

- 连接：`127.0.0.1:3306`，账号 `root`，密码 `123456`（与 `application-dev.yml` 默认值一致，无需改配置）
- 配置文件：`D:\major\tool\mysql-8.4.4-winx64\my.ini`（utf8mb4、时区 +08:00、错误日志 `data\mysql-error.log`）
- 数据目录：`D:\major\tool\mysql-8.4.4-winx64\data`
- 已导入数据库 `campus_trade`：7 张表、32 条分类、管理员账号 `admin / 123456`

**常用命令**

```bat
:: 查看 / 启动 / 停止 MySQL 服务（启动、停止服务需要管理员权限）
sc query MySQL
net start MySQL
net stop MySQL

:: 以管理员身份启动服务（会弹一次 UAC 确认框）
D:\major\tool\start-mysql-service.bat

:: 连接数据库
mysql -h 127.0.0.1 -P 3306 -u root -p123456
```

> 提示：`mysql` / `mysqld` 命令可在任意命令行直接使用 —— 系统 PATH 里的 `D:\major\tool\mysql84\bin`
> 已通过目录联接（Junction）指向 `D:\major\tool\mysql-8.4.4-winx64`，因此无需修改 PATH。

---

---

## 文档索引

| 文档 | 内容 |
| --- | --- |
| [spec.md](spec.md) | 需求与设计规格说明书（角色、功能清单、业务流程） |
| [docs/api.md](docs/api.md) | 接口文档：53 个 REST 接口 + WebSocket 协议 |
| [docs/数据库说明.md](docs/数据库说明.md) | 10 张表、逐字段说明、表关系（自动生成，与真实库一致） |
| [docs/推荐算法说明.md](docs/推荐算法说明.md) | Item-CF + 内容 + 热门三路融合设计与离线实验数据 |
| [docs/缓存与限流说明.md](docs/缓存与限流说明.md) | 缓存三防策略、浏览量优化、压测对比（QPS 10 倍提升） |
| [docs/管理后台说明.md](docs/管理后台说明.md) | 后台功能、权限双层校验、审核状态机、举报流程 |
| [docs/实时通信说明.md](docs/实时通信说明.md) | WebSocket 握手鉴权、消息协议、可靠性设计、在线状态 |
| [docs/部署说明.md](docs/部署说明.md) | 部署手册：Docker Compose 与 Windows 原生两条路径、运维手册 |
| [docs/数据库查看指南.md](docs/数据库查看指南.md) | 怎么看库结构、常用查询语句 |
| [docs/archive/2026-11/test-report-v0.16.md](docs/archive/2026-11/test-report-v0.16.md) | **v0.16 系统测试报告**：三套测试 90 条全通过、静态质量检查、界面指标对比、遗留问题 |
| [docs/defect-log.md](docs/defect-log.md) | **缺陷跟踪表**：12 条缺陷的编号、严重级别、现象、根因、修复与验证，含根因分析与预防措施 |
| [docs/archive/2026-11/test-report-v0.10.md](docs/archive/2026-11/test-report-v0.10.md) | v0.10 系统测试报告（功能与安全测试 161 条） |
| [docs/test-cases.md](docs/test-cases.md) | 测试用例表（v0.10：含预期/实际/结论） |
| [CHANGELOG.md](CHANGELOG.md) | 版本变更记录 |

## 版本里程碑详解

各版本的实现细节、关键代码与验收记录已拆分到独立文件：

| 版本 | 里程碑 | 详解 |
| --- | --- | --- |
| v0.03 | 前后端分离脚手架 | 见上文「七、v0.03 验收记录」 |
| v0.04 | 用户注册登录（JWT） | [docs/milestones/v0.04-用户模块.md](docs/milestones/v0.04-用户模块.md) |
| v0.05 | 商品核心模块 | [docs/milestones/v0.05-商品核心模块.md](docs/milestones/v0.05-商品核心模块.md) |
| v0.06 | 商品收藏 | [docs/milestones/v0.06-商品收藏模块.md](docs/milestones/v0.06-商品收藏模块.md) |
| v0.07 | 私信聊天 | [docs/milestones/v0.07-私信聊天模块.md](docs/milestones/v0.07-私信聊天模块.md) |
| v0.08 | 订单交易 | [docs/milestones/v0.08-订单交易模块.md](docs/milestones/v0.08-订单交易模块.md) |
| v0.09 | 辅助功能 | [docs/milestones/v0.09-辅助功能模块.md](docs/milestones/v0.09-辅助功能模块.md) |
| v0.10 | 系统测试与 bug 修复 | [docs/milestones/v0.10-系统测试与bug修复.md](docs/milestones/v0.10-系统测试与bug修复.md) |
| v0.11 | 个性化推荐 | [docs/milestones/v0.11-个性化推荐模块.md](docs/milestones/v0.11-个性化推荐模块.md) |
| v0.12 | Redis 缓存与限流 | [docs/milestones/v0.12-缓存与限流.md](docs/milestones/v0.12-缓存与限流.md) |
| v0.13 | 管理后台与数据看板 | [docs/milestones/v0.13-管理后台与数据看板.md](docs/milestones/v0.13-管理后台与数据看板.md) |
| v0.14 | WebSocket 实时私信 | [docs/milestones/v0.14-实时私信.md](docs/milestones/v0.14-实时私信.md) |
| v0.15 | 部署与交付 | [docs/milestones/v0.15-部署与交付.md](docs/milestones/v0.15-部署与交付.md) |
