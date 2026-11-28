"""TCP 端口探测：带超时，返回结构化结果，不向上抛异常。"""
import socket
import time


def probe_tcp(host: str, port: int, timeout: float = 3.0) -> dict:
    """探测 host:port 是否可建立 TCP 连接。

    返回:
        {
          "target": "host:port",
          "reachable": bool,
          "latency_ms": float | None,
          "error": str | None,
        }
    """
    started = time.perf_counter()
    target = f"{host}:{port}"
    try:
        with socket.create_connection((host, int(port)), timeout=timeout):
            latency = round((time.perf_counter() - started) * 1000, 2)
            return {"target": target, "reachable": True, "latency_ms": latency, "error": None}
    except socket.timeout:
        return {"target": target, "reachable": False, "latency_ms": None, "error": "timeout"}
    except socket.gaierror:
        return {
            "target": target,
            "reachable": False,
            "latency_ms": None,
            "error": "dns_resolution_failed",
        }
    except ConnectionRefusedError:
        return {
            "target": target,
            "reachable": False,
            "latency_ms": None,
            "error": "connection_refused",
        }
    except OSError as exc:
        return {
            "target": target,
            "reachable": False,
            "latency_ms": None,
            "error": f"{type(exc).__name__}: {exc}",
        }
