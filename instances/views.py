from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Cluster, DBInstance, Department, InstanceStat
from .probes import probe_tcp
from .serializers import (
    ClusterSerializer,
    DBInstanceSerializer,
    DepartmentSerializer,
    InstanceStatSerializer,
)


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer


class ClusterViewSet(viewsets.ModelViewSet):
    serializer_class = ClusterSerializer

    def get_queryset(self):
        queryset = Cluster.objects.select_related("department").all()
        department = self.request.query_params.get("department")
        keyword = self.request.query_params.get("keyword")
        if department:
            queryset = queryset.filter(department_id=department)
        if keyword:
            queryset = queryset.filter(name__icontains=keyword)
        return queryset


class DBInstanceViewSet(viewsets.ModelViewSet):
    serializer_class = DBInstanceSerializer

    def get_queryset(self):
        queryset = DBInstance.objects.select_related("cluster__department").all()
        cluster = self.request.query_params.get("cluster")
        department = self.request.query_params.get("department")
        keyword = self.request.query_params.get("keyword")
        if cluster:
            queryset = queryset.filter(cluster_id=cluster)
        if department:
            queryset = queryset.filter(cluster__department_id=department)
        if keyword:
            queryset = queryset.filter(name__icontains=keyword)
        return queryset

    @action(detail=True, methods=["get", "post"])
    def probe(self, request, pk=None):
        """主动探测实例 TCP 端口是否可达（带超时，不会挂住请求）。"""
        instance = self.get_object()
        try:
            timeout = float(request.query_params.get("timeout", 3))
        except (TypeError, ValueError):
            timeout = 3.0
        timeout = min(max(timeout, 0.1), 10.0)

        result = probe_tcp(instance.host, instance.port, timeout=timeout)
        result["instance_id"] = instance.id
        return Response(result)


class InstanceStatViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = InstanceStatSerializer

    def get_queryset(self):
        queryset = InstanceStat.objects.select_related("department", "cluster").all()
        stat_date = self.request.query_params.get("stat_date")
        department = self.request.query_params.get("department")
        cluster = self.request.query_params.get("cluster")
        if stat_date:
            queryset = queryset.filter(stat_date=stat_date)
        if department:
            queryset = queryset.filter(department_id=department)
        if cluster:
            queryset = queryset.filter(cluster_id=cluster)
        return queryset
