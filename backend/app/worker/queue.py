import os
from redis import Redis
from rq import Queue, Worker

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")


def get_redis_conn() -> Redis:
    return Redis.from_url(REDIS_URL)


def get_queue(name: str = "crawler") -> Queue:
    conn = get_redis_conn()
    return Queue(name, connection=conn)


def check_worker_dependencies() -> dict[str, object]:
    """Return Redis, queue, and active-worker state for health endpoints."""
    connection = get_redis_conn()
    connection.ping()
    queue = get_queue()
    active_workers = Worker.all(connection=connection)
    return {
        "redis": "ok",
        "queue": queue.name,
        "queue_size": queue.count,
        "active_workers": len(active_workers),
    }
