import os
from redis import Redis
from rq import Queue

REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')

def get_redis_conn() -> Redis:
    return Redis.from_url(REDIS_URL)


def get_queue(name: str = 'crawler') -> Queue:
    conn = get_redis_conn()
    return Queue(name, connection=conn)


def check_worker_dependencies() -> dict[str, str]:
    """Return the Redis/RQ dependency state used by the worker service."""
    connection = get_redis_conn()
    connection.ping()
    queue = get_queue()
    return {
        'redis': 'ok',
        'queue': queue.name,
        'queue_size': str(queue.count),
    }
