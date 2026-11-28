from django.utils import timezone
from rest_framework import serializers

from common.crypto import encrypt

from .models import Cluster, DBInstance, Department, InstanceStat


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "name", "code", "created_at"]


class ClusterSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = Cluster
        fields = ["id", "name", "department", "department_name", "created_at"]


class DBInstanceSerializer(serializers.ModelSerializer):
    # 仅写入：明文密码不会出现在任何响应中
    password = serializers.CharField(
        write_only=True, required=False, allow_blank=False, min_length=8, max_length=128
    )
    password_masked = serializers.SerializerMethodField(read_only=True)
    cluster_name = serializers.CharField(source="cluster.name", read_only=True)
    department_name = serializers.CharField(source="cluster.department.name", read_only=True)

    class Meta:
        model = DBInstance
        fields = [
            "id",
            "name",
            "cluster",
            "cluster_name",
            "department_name",
            "host",
            "port",
            "db_type",
            "password",
            "password_masked",
            "password_rotated_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["password_rotated_at", "created_at", "updated_at"]

    def get_password_masked(self, obj):
        return "********" if obj.encrypted_password else ""

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        instance = DBInstance(**validated_data)
        if password:
            instance.encrypted_password = encrypt(password)
            instance.password_rotated_at = timezone.now()
        instance.save()
        return instance

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if password:
            instance.encrypted_password = encrypt(password)
            instance.password_rotated_at = timezone.now()
        instance.save()
        return instance


class InstanceStatSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    cluster_name = serializers.CharField(source="cluster.name", read_only=True)

    class Meta:
        model = InstanceStat
        fields = [
            "id",
            "stat_date",
            "department",
            "department_name",
            "cluster",
            "cluster_name",
            "instance_count",
        ]
