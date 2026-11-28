"""方案 A：数据库实例管理系统的数据模型。

层级关系：Department 1—N Cluster 1—N DBInstance
"""
from django.db import models


class Department(models.Model):
    name = models.CharField("部门名称", max_length=64, unique=True)
    code = models.CharField("部门编码", max_length=32, blank=True, default="")
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        verbose_name = "部门"
        verbose_name_plural = "部门"
        ordering = ["id"]

    def __str__(self):
        return self.name


class Cluster(models.Model):
    name = models.CharField("集群名称", max_length=64)
    department = models.ForeignKey(
        Department, on_delete=models.PROTECT, related_name="clusters", verbose_name="所属部门"
    )
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        verbose_name = "集群"
        verbose_name_plural = "集群"
        ordering = ["id"]
        unique_together = [("name", "department")]
        indexes = [models.Index(fields=["department"])]

    def __str__(self):
        return f"{self.department.name}/{self.name}"


class DBInstance(models.Model):
    DB_TYPE_CHOICES = [
        ("mysql", "MySQL"),
        ("postgresql", "PostgreSQL"),
        ("redis", "Redis"),
        ("mongodb", "MongoDB"),
    ]

    name = models.CharField("实例名称", max_length=64, unique=True)
    cluster = models.ForeignKey(
        Cluster, on_delete=models.PROTECT, related_name="instances", verbose_name="所属集群"
    )
    host = models.CharField("主机地址", max_length=255)
    port = models.PositiveIntegerField("端口", default=3306)
    db_type = models.CharField("数据库类型", max_length=16, choices=DB_TYPE_CHOICES, default="mysql")
    # 只存密文，任何接口与日志都不得输出明文
    encrypted_password = models.TextField("加密后的密码", blank=True, default="")
    password_rotated_at = models.DateTimeField("密码最近轮换时间", null=True, blank=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "数据库实例"
        verbose_name_plural = "数据库实例"
        ordering = ["id"]
        indexes = [models.Index(fields=["cluster"])]

    def __str__(self):
        return f"{self.name}({self.host}:{self.port})"


class InstanceStat(models.Model):
    """每天 00:00 按 部门 × 集群 维度落库的实例数量快照。"""

    stat_date = models.DateField("统计日期")
    department = models.ForeignKey(
        Department, on_delete=models.CASCADE, related_name="instance_stats", verbose_name="部门"
    )
    cluster = models.ForeignKey(
        Cluster, on_delete=models.CASCADE, related_name="instance_stats", verbose_name="集群"
    )
    instance_count = models.PositiveIntegerField("实例数量", default=0)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "实例数量统计"
        verbose_name_plural = "实例数量统计"
        ordering = ["-stat_date", "department_id", "cluster_id"]
        # 集群已唯一归属部门，因此按 (日期, 集群) 唯一即可保证任务重跑幂等
        unique_together = [("stat_date", "cluster")]
        indexes = [models.Index(fields=["stat_date", "department"])]

    def __str__(self):
        return f"{self.stat_date} {self.cluster} = {self.instance_count}"
