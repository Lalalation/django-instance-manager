from django.contrib import admin

from .models import Cluster, DBInstance, Department, InstanceStat


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "code", "created_at"]


@admin.register(Cluster)
class ClusterAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "department", "created_at"]
    list_filter = ["department"]


@admin.register(DBInstance)
class DBInstanceAdmin(admin.ModelAdmin):
    # 后台同样不展示密文，避免误操作泄露
    list_display = ["id", "name", "cluster", "host", "port", "db_type", "password_rotated_at"]
    list_filter = ["db_type", "cluster__department"]
    search_fields = ["name", "host"]
    exclude = ["encrypted_password"]


@admin.register(InstanceStat)
class InstanceStatAdmin(admin.ModelAdmin):
    list_display = ["id", "stat_date", "department", "cluster", "instance_count"]
    list_filter = ["stat_date", "department"]
