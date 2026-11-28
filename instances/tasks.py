"""方案 A 的 Celery 周期任务。"""
import logging
import secrets
from datetime import timedelta

from celery import shared_task
from django.db.models import Count, Q
from django.utils import timezone

from common.crypto import encrypt

from .models import DBInstance, InstanceStat

logger = logging.getLogger(__name__)

ROTATE_INTERVAL_HOURS = 12


def generate_password(length: int = 24) -> str:
    """生成随机强密码。"""
    return secrets.token_urlsafe(length)


@shared_task
def rotate_instance_passwords(force: bool = False) -> int:
    """每 12 小时轮换一次实例密码，并加密落库。

    真实场景应连接目标数据库执行 ALTER USER，属于笔试环境无法验证的动作，
    这里仅完成「生成 -> 加密 -> 落库 -> 记录时间」的完整链路。
    """
    now = timezone.now()
    if force:
        queryset = DBInstance.objects.all()
    else:
        stale_before = now - timedelta(hours=ROTATE_INTERVAL_HOURS)
        queryset = DBInstance.objects.filter(
            Q(password_rotated_at__isnull=True) | Q(password_rotated_at__lte=stale_before)
        )

    rotated = 0
    for instance in queryset.select_related("cluster").iterator():
        instance.encrypted_password = encrypt(generate_password())
        instance.password_rotated_at = now
        instance.save(update_fields=["encrypted_password", "password_rotated_at", "updated_at"])
        rotated += 1

    logger.info("实例密码轮换完成，轮换数量=%s", rotated)
    return rotated


@shared_task
def daily_instance_stats(stat_date: str | None = None) -> int:
    """每天 00:00 按 部门 × 集群 统计实例数量并写库（可重复执行）。"""
    day = timezone.localdate()
    if stat_date:
        from datetime import date

        day = date.fromisoformat(stat_date)

    rows = (
        DBInstance.objects.values("cluster_id", "cluster__department_id")
        .annotate(instance_count=Count("id"))
        .order_by()
    )

    written = 0
    for row in rows:
        InstanceStat.objects.update_or_create(
            stat_date=day,
            cluster_id=row["cluster_id"],
            defaults={
                "department_id": row["cluster__department_id"],
                "instance_count": row["instance_count"],
            },
        )
        written += 1

    logger.info("实例数量统计完成，日期=%s，写入行数=%s", day, written)
    return written
