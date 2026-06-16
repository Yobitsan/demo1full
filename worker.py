from redis import Redis
from rq import Queue
from rq.worker import SimpleWorker

redis_conn = Redis(
    host="localhost",
    port=6379,
    db=0
)

queue = Queue(
    "subtitle_jobs",
    connection=redis_conn
)

worker = SimpleWorker(
    [queue],
    connection=redis_conn
)

print("Worker started. Waiting for jobs...")

worker.work()