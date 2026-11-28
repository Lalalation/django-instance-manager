from rest_framework.routers import DefaultRouter

from .views import (
    ClusterViewSet,
    DBInstanceViewSet,
    DepartmentViewSet,
    InstanceStatViewSet,
)

router = DefaultRouter()
router.register("departments", DepartmentViewSet, basename="department")
router.register("clusters", ClusterViewSet, basename="cluster")
router.register("instances", DBInstanceViewSet, basename="instance")
router.register("instance-stats", InstanceStatViewSet, basename="instance-stat")

urlpatterns = router.urls
