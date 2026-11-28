import socket
from unittest import mock

from django.test import TestCase

from .models import Cluster, DBInstance, Department, InstanceStat
from .probes import probe_tcp
from .tasks import daily_instance_stats, rotate_instance_passwords


class ProbeTcpTest(TestCase):
    def test_closed_port_is_reported_unreachable(self):
        # 127.0.0.1:1 基本不会有人监听，期望快速返回而不是挂住
        result = probe_tcp("127.0.0.1", 1, timeout=1)
        self.assertFalse(result["reachable"])
        self.assertIsNotNone(result["error"])
        self.assertEqual(result["target"], "127.0.0.1:1")

    def test_dns_failure_is_reported(self):
        # 用 mock 固定异常类型，避免本机 DNS 劫持导致结果不稳定
        with mock.patch(
            "instances.probes.socket.create_connection",
            side_effect=socket.gaierror("Name or service not known"),
        ):
            result = probe_tcp("no-such-host.invalid", 80, timeout=1)
        self.assertFalse(result["reachable"])
        self.assertEqual(result["error"], "dns_resolution_failed")

    def test_timeout_is_reported(self):
        with mock.patch(
            "instances.probes.socket.create_connection",
            side_effect=socket.timeout("timed out"),
        ):
            result = probe_tcp("10.255.255.1", 80, timeout=1)
        self.assertFalse(result["reachable"])
        self.assertEqual(result["error"], "timeout")


class InstanceTaskTest(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="基础架构部")
        self.cluster = Cluster.objects.create(name="订单集群", department=self.department)
        self.instance = DBInstance.objects.create(
            name="order-mysql-01",
            cluster=self.cluster,
            host="127.0.0.1",
            port=3306,
            db_type="mysql",
        )

    def test_rotate_password_encrypts_and_records_time(self):
        rotated = rotate_instance_passwords()
        self.instance.refresh_from_db()
        self.assertEqual(rotated, 1)
        self.assertTrue(self.instance.encrypted_password)
        self.assertIsNotNone(self.instance.password_rotated_at)

    def test_daily_stats_is_idempotent(self):
        daily_instance_stats(stat_date="2026-01-01")
        daily_instance_stats(stat_date="2026-01-01")
        stats = InstanceStat.objects.filter(stat_date="2026-01-01")
        self.assertEqual(stats.count(), 1)
        stat = stats.first()
        self.assertEqual(stat.instance_count, 1)
        self.assertEqual(stat.department_id, self.department.id)
