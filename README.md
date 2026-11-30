# 山东大学二手交易平台

一个面向校园场景的二手交易 Web 应用，基于 Flask + MySQL 构建，支持商品发布、搜索筛选、购物车、线下交易订单、站内私信、校园实名认证和管理员审核。

> 本项目仅用于课程学习与技术分享，请勿用于商业盈利。仓库中不包含任何真实用户数据，演示账号均为虚构信息。

## 功能特性

- 游客：浏览商品、分类查看、关键词搜索、价格/成色/时间排序、商品详情。
- 用户：注册登录、找回密码、编辑资料、校园实名认证。
- 买家：加入购物车（20 分钟保留）、结算生成订单、确认/取消订单、收藏商品。
- 卖家：发布商品、管理商品、处理订单、与买家站内私信。
- 管理员：商品审核、实名认证审核、审核结果站内通知。
- 其他：热门商品缓存、定时任务刷新、可选 Redis / 七牛云 / 邮件服务。

## 技术栈

- 后端：Python 3.12+、Flask 3、Flask-SQLAlchemy、Flask-Mail
- 数据库：MySQL 8（PyMySQL 驱动）
- 缓存：Redis（可选，未启动时自动回退到进程内缓存）
- 存储：本地 `static/uploads/` 或七牛云（可选）
- 前端：Jinja2 模板、原生 JavaScript、CSS

## 目录结构

```text
.
├── app.py                 # 应用入口、路由与定时任务
├── config.py              # 配置（敏感项均从环境变量读取）
├── pojo.py                # 数据模型
├── extend.py              # 数据库与图片存储扩展
├── redis_cache.py         # Redis / 内存缓存封装
├── mail.py                # 邮件扩展
├── blueprint/             # 用户、商品、验证码蓝图
├── templates/             # Jinja2 模板
├── static/                # 静态资源（不包含用户上传图片）
├── migrations/            # Alembic 迁移脚本
├── docs/                  # 用例图等设计资料
├── requirements.txt       # Python 依赖
├── setup.ps1 / start.ps1  # Windows 一键安装与启动脚本
└── *.sql                  # 数据库结构与演示数据
```

## 快速开始（Windows）

### 1. 准备环境

安装 Python 3.12+ 与 MySQL 8，然后在 PowerShell 中进入项目目录：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

如果 PowerShell 禁止运行脚本，可先对当前窗口放开：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 2. 创建数据库并导入结构

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -uroot -p -e "CREATE DATABASE IF NOT EXISTS new_shop CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -uroot -p --default-character-set=utf8mb4 new_shop -e "SOURCE new_shop.sql;"
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -uroot -p --default-character-set=utf8mb4 new_shop -e "SOURCE product_images.sql;"
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -uroot -p --default-character-set=utf8mb4 new_shop -e "SOURCE user_images.sql;"
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -uroot -p --default-character-set=utf8mb4 new_shop -e "SOURCE marketplace_features.sql;"
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -uroot -p --default-character-set=utf8mb4 new_shop -e "SOURCE book_category.sql;"
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -uroot -p --default-character-set=utf8mb4 new_shop -e "SOURCE pants_category.sql;"
```

`new_shop.sql` 会删除并重建表，只初始化一次，不要在有数据的库上重复执行。

### 3. 配置环境变量

敏感配置不写入源码，启动前在当前 PowerShell 窗口设置：

```powershell
$env:MYSQL_USER = "root"
$env:MYSQL_PASSWORD = "你的MySQL密码"
$env:MYSQL_HOST = "127.0.0.1"
$env:MYSQL_PORT = "3306"
$env:MYSQL_DATABASE = "new_shop"
```

可选配置：

```powershell
$env:SECRET_KEY = "请替换为随机字符串"
$env:REDIS_HOST = "127.0.0.1"
$env:REDIS_PORT = "6379"
$env:QINIU_ACCESS_KEY = "你的七牛AccessKey"
$env:QINIU_SECRET_KEY = "你的七牛SecretKey"
$env:QINIU_BUCKET_NAME = "你的空间名"
$env:MAIL_USERNAME = "你的邮箱"
$env:MAIL_DEFAULT_SENDER = "你的邮箱"
$env:MAIL_PASSWORD = "你的邮箱授权码"
```

未配置 Redis、七牛云或邮件时，应用仍可正常使用本地缓存、本地图片存储和基础功能。

### 4. 启动应用

先启动一次以自动补齐新增字段：

```powershell
.\.venv\Scripts\python.exe app.py
```

关闭窗口后导入演示账号，再重新启动：

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -uroot -p --default-character-set=utf8mb4 new_shop -e "SOURCE demo_accounts.sql;"
.\start.ps1
```

打开 <http://127.0.0.1:5000>，按 `Ctrl+C` 停止服务。

## 演示账号

所有演示账号密码均为 `123456`。

```text
管理员：admin@example.com
卖家：seller_wang@example.com
卖家：seller_li@example.com
买家：buyer_zhang@example.com
买家：buyer_chen@example.com
未实名：unverified_lin@example.com
未实名：unverified_zhou@example.com
待审核：pending_sun@example.com
待审核：pending_guo@example.com
```

演示账号仅用于本机调试，部署到公网前请务必修改密码并配置真实的数据库与邮件服务。

## 隐私与安全说明

- 仓库不包含真实姓名、学号、手机号、邮箱、身份证等个人信息。
- SQL 中的用户数据均为虚构演示数据，邮箱统一使用 `example.com`。
- 数据库密码、邮箱授权码、七牛云密钥等敏感信息全部通过环境变量注入。
- 用户上传的图片位于 `static/uploads/`，已在 `.gitignore` 中排除，不会随代码提交。
- 课程 PPT、PDF 等非代码资料不纳入仓库。

## 许可

本项目仅用于学习交流，禁止用于商业盈利。第三方静态素材版权归原作者所有。
