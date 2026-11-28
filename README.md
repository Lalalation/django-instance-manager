# 数据库实例管理系统（Django 笔试题 · 方案 A）

用 Django + Celery 实现企业内部数据库实例管理的笔试题：多表模型、CRUD、TCP 端口探测、密码定时轮换与加密、每日多维度统计、请求耗时中间件。

## 功能对照

| 题目要求 | 实现位置 |
| --- | --- |
| 实例 / 集群 / 部门 多表模型 | `instances/models.py` |
| 模型增删改查接口 | `instances/views.py`、`instances/urls.py` |
| 探测实例 TCP 端口是否可达 | `instances/probes.py`、`/api/instances/{id}/probe/` |
| 每 12 小时随机轮换密码并加密记录 | `instances/tasks.py::rotate_instance_passwords` |
| 每天 00:00 按部门 × 集群统计实例数入库 | `instances/tasks.py::daily_instance_stats` |
| 统计请求耗时的中间件 | `common/middleware.py` |

## 技术栈

Python 3.12 / Django 5.2 / DRF / Celery 5 + Redis / cryptography（Fernet）/ SQLite

## 快速开始

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# 生成加密密钥，填入 .env 的 FIELD_ENCRYPTION_KEY
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

打开 <http://127.0.0.1:8000/api/> 查看接口索引。

启动 Celery（需要 Redis）：

```bash
celery -A config worker -l info
celery -A config beat -l info
```

没有 Redis 时可在 `.env` 中设 `CELERY_TASK_ALWAYS_EAGER=1`，任务同步执行。

## 接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET/POST | `/api/departments/` | 部门列表 / 新建 |
| GET/PUT/PATCH/DELETE | `/api/departments/{id}/` | 部门详情 |
| GET/POST | `/api/clusters/` | 集群（支持 `?department=`） |
| GET/PUT/PATCH/DELETE | `/api/clusters/{id}/` | 集群详情 |
| GET/POST | `/api/instances/` | 实例（`password` 仅写入） |
| GET/PUT/PATCH/DELETE | `/api/instances/{id}/` | 实例详情 |
| GET/POST | `/api/instances/{id}/probe/` | TCP 端口探测 |
| GET | `/api/instance-stats/` | 每日统计查询 |

```bash
curl -X POST http://127.0.0.1:8000/api/instances/1/probe/
```

返回：

```json
{"target": "10.0.1.11:3306", "reachable": false, "latency_ms": null,
 "error": "timeout", "instance_id": 1}
```

## 设计要点

- **层级关系**：Department 1—N Cluster 1—N DBInstance，外键落在“多”的一方。
- **加密**：密码用 Fernet 加密后存 `encrypted_password`，密钥只来自环境变量；序列化器 `password` 为 `write_only`，响应只返回 `********`。
- **探测**：`socket.create_connection(timeout=3)`，区分 timeout / dns_resolution_failed / connection_refused / 其他 OSError，不向上抛异常。
- **轮换**：以 `password_rotated_at` 做 12 小时时间窗过滤，任务重复触发不会连轮两次。真实改密（`ALTER USER`）无法在笔试环境执行，代码中已注释标明调用位置。
- **统计幂等**：`InstanceStat` 唯一约束为 `(stat_date, cluster)`，任务用 `update_or_create`，重跑不产生重复行。
- **时区**：`TIME_ZONE` 与 `CELERY_TIMEZONE` 均为 `Asia/Shanghai`，否则 0 点任务会在 08:00 执行。

## 测试

```bash
python manage.py test
```

覆盖加解密往返、TCP 探测的异常分支、密码轮换落密文、统计任务幂等。

## 推送到 GitHub

```bash
git remote add origin https://github.com/<你的用户名>/<仓库名>.git
git branch -M main
git push -u origin main
```
