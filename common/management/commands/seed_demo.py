"""生成演示数据，方便本地把接口跑起来。

用法：
    python manage.py seed_demo
    python manage.py seed_demo --skip-stats   # 不立即执行统计任务
"""
import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from common.crypto import encrypt
from instances.models import Cluster, DBInstance, Department
from instances.tasks import daily_instance_stats


class Command(BaseCommand):
    help = "生成方案 A 的演示数据"

    def add_arguments(self, parser):
        parser.add_argument("--skip-stats", action="store_true", help="不立即执行统计任务")

    def handle(self, *args, **options):
        random.seed(42)
        now = timezone.now()

        infra = Department.objects.get_or_create(name="基础架构部", defaults={"code": "INFRA"})[0]
        trade = Department.objects.get_or_create(name="交易研发部", defaults={"code": "TRADE"})[0]
        cluster_infra = Cluster.objects.get_or_create(name="公共组件集群", department=infra)[0]
        cluster_order = Cluster.objects.get_or_create(name="订单集群", department=trade)[0]

        instance_seed = [
            ("order-mysql-01", cluster_order, "10.0.1.11", 3306, "mysql"),
            ("order-mysql-02", cluster_order, "10.0.1.12", 3306, "mysql"),
            ("order-redis-01", cluster_order, "10.0.1.13", 6379, "redis"),
            ("infra-pg-01", cluster_infra, "10.0.2.11", 5432, "postgresql"),
        ]
        for name, cluster, host, port, db_type in instance_seed:
            DBInstance.objects.get_or_create(
                name=name,
                defaults={
                    "cluster": cluster,
                    "host": host,
                    "port": port,
                    "db_type": db_type,
                    "encrypted_password": encrypt(f"init-{name}-pwd"),
                    "password_rotated_at": now - timedelta(hours=random.randint(1, 11)),
                },
            )

        if not options["skip_stats"]:
            daily_instance_stats()

        self.stdout.write(self.style.SUCCESS("演示数据生成完成"))
        self.stdout.write("  /api/            查看接口索引")
        self.stdout.write("  /api/instances/  实例列表")
