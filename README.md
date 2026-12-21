# 校园食刻 · 大学生外卖订单数据分析与管理系统

订单保存在 `orders` 表中，另有一张 `users` 用户表和简单的登录、注册页以及三个业务页面。FastAPI 同时提供网页和接口，PyMySQL 直接执行 SQL。
前端用 Vue 3、Vite 和 Chart.js，源码在 `frontend/`，构建后的文件放在 `app/static/`，由 FastAPI 提供。运行项目只需要 Python；只有修改前端源码时才需要 Node.js。

已使用单表版的同学可直接沿用现有数据库和连接配置，无需重建 `orders`。按 [sql/takeout_manager.sql](sql/takeout_manager.sql) 中 `users` 表的定义补建 `users` 表并写入演示账号即可；旧配置中不再使用的 `auth` 可以直接删除。旧配置缺少 `ranking_limit` 时默认展示前三名。

## 第一次运行

1. 准备 Python 3.10+ 和 MySQL 8.0.16+，启动 MySQL。
2. 用数据库客户端打开并完整执行 [sql/takeout_manager.sql](sql/takeout_manager.sql)。它新建 `takeout_mvp.users` 和 `takeout_mvp.orders` 两张表，写入演示账号和 49 笔订单。只执行一次，不会删表。如果已有同名表，请先换库名，并同步改配置。
3. 在 [config.json](config.json) 填写自己的 MySQL 地址、端口、账号和密码。默认连接本机 3306，数据库名是 `takeout_mvp`。登录账号在数据库的 `users` 表中，默认用户名 `admin`、密码 `123456`。提交作业前请清空数据库密码。
4. 在项目根目录用 uv 安装依赖并启动。uv 根据 `pyproject.toml` 和 `uv.lock` 创建项目虚拟环境。

```bash
uv sync --locked
uv run run.py
```

在 PyCharm 里选择项目下的 `.venv/bin/python`（Windows 为 `.venv\Scripts\python.exe`），直接运行 `run.py` 即可。

如果同学使用 pip，可以在单独的 Python 3.10+ 虚拟环境中运行以下命令。

```bash
python -m pip install -r requirements.txt
python run.py
```

打开 [系统首页](http://127.0.0.1:8000/)。[接口文档](http://127.0.0.1:8000/docs) 由 FastAPI 自动生成。
以后只需运行对应的启动命令。用 Ctrl+C 停止。修改配置后要重启。

## 登录和注册怎么用、代码在哪

- 打开首页先看到登录页，默认用户名 `admin`、密码 `123456`，来自数据库的 `users` 表。登录后进入数据看板，侧栏底部显示“当前用户：admin”和“退出登录”。也可以点“去注册”创建新账号：输入用户名和密码并点击“注册”，新账号写入 `users` 表，随后直接进入看板；退出后可用这个账号从登录页进入。
- 后端有两个接口：[app/main.py](app/main.py) 的 `login(data)` 和 `register(data)`，分别调用 [app/database.py](app/database.py) 的 `login(name, password)` 和 `register(name, password)`。登录到 `users` 表里查用户名和密码都匹配的一行，查不到返回 401“用户名或密码错误”；注册用 `INSERT` 新增一行，用户名已存在返回 409“用户名已存在”。注册时用户名去掉首尾空格后和密码都不能为空，且都不能超过 30 个字符。没有令牌、Cookie、会话或其他登录校验。
- 登录、注册共用 [LoginView.vue](frontend/src/components/LoginView.vue) 的一张表单：`isRegister` 决定当前是登录模式还是注册模式，两个输入框、一个主按钮和“去注册/去登录”切换按钮。主按钮调用 `POST /api/login` 或 `POST /api/register`，成功后通知 App.vue。[App.vue](frontend/src/App.vue) 的 `user` 保存当前用户名，只用来决定显示登录页还是后台；退出登录就是清空 `user` 并回到登录页。
- `users` 表的初始数据写在 [sql/takeout_manager.sql](sql/takeout_manager.sql) 中，只有 `name`、`password` 两列，且密码为明文；注册不需要改表。刷新页面后需要重新登录，业务接口也没有服务端登录校验，**只适合课堂演示**。要换演示密码，可执行 `UPDATE users SET password = '新密码' WHERE name = 'admin';`。

## 修改前端（Vue）

前端源码在 [frontend/src](frontend/src)，前后端共用一个项目目录，但开发时分别启动。
Node.js 需为 20.19+ 或 22.12+。第一次修改前端前，在 `frontend/` 目录安装依赖：

```bash
cd frontend
npm install
```

开发时打开两个终端：

```bash
# 终端 1：项目根目录，启动 FastAPI 的 8000 端口
uv run run.py

# 终端 2：启动 Vite 的 5173 端口
cd frontend
npm run dev
```

然后打开 `http://localhost:5173/`。Vite 会把 `/api` 请求代理到 `http://127.0.0.1:8000`。
修改 `.vue` 源码后页面会自动刷新，不需要重启 FastAPI。

确认修改完成后，执行以下命令重新生成静态文件：

```bash
cd frontend
npm run build
```

构建会清空并重写 `app/static/`，之后刷新 `http://127.0.0.1:8000/` 就能看到新页面。不要手工修改 `app/static/` 里的文件，也不要把 `.vue` 源码放进去。

## 第一次演示

- 打开首页先看到登录页。输入错误密码会提示“用户名或密码错误”；用正确账号登录后进入数据看板，侧栏底部能看到“当前用户：admin”和“退出登录”按钮。也可以点“去注册”新建账号，注册成功会直接进入看板，退出后可用新账号登录。
- 看板应显示 49 笔订单、39 笔已完成、消费总额 1025 元。
- 展开看板的“消费分析”。初始样本的下单高峰是 17:00–17:59，共 12 笔。下载完整分析 CSV 可以查看所有商家、餐品和全天 24 小时明细。
- 新建一笔 12.50 元的炒饭，填 2 份。订单管理里搜索学生，点击完成，消费总额应增加 25 元。
- 另建一笔，演示编辑、取消、删除。只有已取消订单可删除。
- 在数据清洗页下载示例 CSV，再选择文件并清洗导入。首次应成功 3 笔、剔除 6 笔。重复导入新增 0 笔。
- 订单管理可导出全部记录，包含九个原始字段。金额由单价和份数计算。

## 三个类怎么分工

| 类 | 负责什么 | 先读哪个方法 |
| --- | --- | --- |
| [Order](app/orders.py) | 一笔订单 | `amount()` 算金额，`finish()` 检查并改变状态 |
| [OrderStatistics](app/analysis.py) | 一批订单 | `merchant_ranking()` 把订单分到不同商家再汇总 |
| [CleaningReport](app/csv_io.py) | 一次导入 | `reject()` 记录坏行，`to_dict()` 生成报告 |

## 从哪里读代码

从 [三人答辩指南](docs/答辩指南.md) 开始，再看 [课程报告](docs/课程设计报告.md)、[接口表](docs/API.md) 和 [AI 辅助说明](docs/AI辅助说明.md)。
[frontend/src](frontend/src) 是 Vue 源码：`App.vue` 管当前用户、加载数据、导航和提示，`components/LoginView.vue` 是一个很短的登录/注册表单，其余组件负责看板、订单表、数据清洗和订单弹窗。`app/static/` 是 `npm run build` 生成的产物，不需要手改。

后端登录、注册相关代码是 [app/main.py](app/main.py) 的 `login`、`register` 和 [app/database.py](app/database.py) 的 `login`、`register`，账号在 [sql/takeout_manager.sql](sql/takeout_manager.sql) 的 `users` 表中。

数据库连不上时，先检查配置端口、密码和库名，再查看 `logs/orders.log`。最近的清洗报告在 `data/report.json`。
可选自查命令见 [测试记录](docs/测试记录.md)。
