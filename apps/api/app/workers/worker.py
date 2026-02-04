from redis import Redis
from rq import Worker, Queue

from app.core.config import settings


def main():
    redis_conn = Redis.from_url(settings.redis_url)
    queue = Queue("default", connection=redis_conn)

    worker = Worker([queue])
    worker.work(with_scheduler=False)


if __name__ == "__main__":
    main()
