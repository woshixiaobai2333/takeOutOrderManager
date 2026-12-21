# 接口速查

运行后打开 [FastAPI 文档](http://127.0.0.1:8000/docs)。接口出错时网页读取返回的 detail 提示。

## 登录和注册接口

| 方法及路径 | 作用 |
| --- | --- |
| POST /api/login | 请求体为 `{"name":"admin","password":"123456"}`。用户名和密码与数据库 `users` 表中的一行同时匹配时返回 `{"name":"admin"}`；否则返回 401 `{"detail":"用户名或密码错误"}` |
| POST /api/register | 请求体为 `{"name":"新用户名","password":"新密码"}`。用户名去掉首尾空格后和密码都不能为空，且都不能超过 30 个字符，否则返回 400。用户名不能与已有的重复，成功写入 `users` 表并返回 `{"name":"新用户名"}`；重名返回 409 `{"detail":"用户名已存在"}` |

注册成功后不会自动登录或下发 Cookie：前端收到返回后直接进入看板，刷新或退出后再用新账号登录。注册和登录接口都不需要先登录。

## 业务接口

下表所有接口都不需要登录，也不检查 Cookie、令牌或会话。登录只控制网页显示登录页还是后台，是课堂演示用的极简写法；这些接口不能直接当成生产系统的访问控制。

| 方法及路径 | 作用 |
| --- | --- |
| GET /api/orders | 全部订单 rows、看板 stats、消费排行和高峰 analysis、分类和输入上限 |
| GET /api/analysis | 下载所有已完成订单的分析汇总 analysis.csv |
| POST /api/orders | 新建待处理订单 |
| PUT /api/orders/{order_id} | 编辑待处理订单 |
| PATCH /api/orders/{order_id}?status=已完成 | 结束订单，也可传已取消 |
| DELETE /api/orders/{order_id} | 删除已取消的订单 |
| GET /api/export | 导出全部订单 CSV |
| GET /api/sample | 下载异常样本 |
| POST /api/import | 请求体为 text/csv 文件内容，返回清洗报告 |
| GET /api/report | 下载最近报告，没有报告时返回 null |

新建和编辑使用相同的 JSON 请求体。

```json
{"student":"小林","merchant":"一食堂","dish":"炒饭","category":"主食","price":"12.50","quantity":2}
```

## 两种 CSV 的区别

- `/api/export` 下载九列订单明细，可以重新导入。重复订单号会被剔除。
- `/api/analysis` 下载合计、商家、餐品和小时汇总，用于分析。下载时重新读取数据库。各组统计同一批已完成订单，不能把各组数字相加。
- 网页的 `analysis.merchants` 与 `analysis.dishes` 只显示配置中的前几项，`peaks` 保留所有并列最高的小时段，`peak_count` 是其中每个时段的笔数。
- 清洗报告新增时间、剔除总数和原因计数。若出现 `warning`，表示订单已提交但报告文件保存失败。
