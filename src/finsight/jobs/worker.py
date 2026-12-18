"""Dedicated RQ worker entrypoint (`python -m finsight.jobs.worker`)."""

from __future__ import annotations

import logging
import sys

from dotenv import load_dotenv

from finsight.config.secrets import load_startup_secrets
from finsight.jobs.queue import AGENT_QUEUE_NAME, EVAL_QUEUE_NAME, resolve_redis_url


def main(argv: list[str] | None = None) -> int:
    del argv
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    load_dotenv(".env", override=False)
    load_startup_secrets()

    import redis
    from rq import SimpleWorker

    conn = redis.Redis.from_url(resolve_redis_url())
    worker = SimpleWorker([AGENT_QUEUE_NAME, EVAL_QUEUE_NAME], connection=conn)
    worker.work(with_scheduler=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
