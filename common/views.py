"""公共视图：接口索引与健康检查。"""
from django.http import JsonResponse


def api_index(request):
    return JsonResponse(
        {
            "project": "数据库实例管理系统（Django 笔试题方案 A）",
            "departments": "/api/departments/",
            "clusters": "/api/clusters/",
            "instances": "/api/instances/",
            "实例端口探测": "/api/instances/{id}/probe/",
            "统计查询": "/api/instance-stats/",
        }
    )


def health(request):
    return JsonResponse({"status": "ok"})
