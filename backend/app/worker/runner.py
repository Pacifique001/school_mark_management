import asyncio
import logging
from sqlalchemy import text
from app.core.db import AsyncSessionLocal

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("worker")


async def process_job(job_id: str, kind: str, params: dict):
    logger.info(f"Processing job {job_id} of kind {kind}...")
    # Simulate processing or dispatch
    await asyncio.sleep(1)
    logger.info(f"Job {job_id} completed successfully.")


async def worker_loop():
    logger.info("Starting TTC SAVE Background Worker runner...")
    while True:
        try:
            async with AsyncSessionLocal() as session:
                stmt = text("""
                    SELECT id, kind, params
                    FROM ops.jobs
                    WHERE status = 'QUEUED'
                    ORDER BY created_at ASC
                    FOR UPDATE SKIP LOCKED
                    LIMIT 1
                """)
                res = await session.execute(stmt)
                job = res.mappings().first()

                if job:
                    job_id = str(job["id"])
                    logger.info(f"Picked up job {job_id}")

                    # Mark running
                    update_stmt = text("UPDATE ops.jobs SET status = 'RUNNING' WHERE id = :id")
                    await session.execute(update_stmt, {"id": job["id"]})
                    await session.commit()

                    try:
                        await process_job(job_id, job["kind"], job["params"] or {})
                        complete_stmt = text("UPDATE ops.jobs SET status = 'COMPLETED', finished_at = NOW() WHERE id = :id")
                        await session.execute(complete_stmt, {"id": job["id"]})
                        await session.commit()
                    except Exception as e:
                        logger.error(f"Error processing job {job_id}: {e}")
                        fail_stmt = text("UPDATE ops.jobs SET status = 'FAILED', error = :err, finished_at = NOW() WHERE id = :id")
                        await session.execute(fail_stmt, {"id": job["id"], "err": str(e)})
                        await session.commit()
                else:
                    await asyncio.sleep(2)
        except Exception as e:
            logger.error(f"Worker iteration error: {e}")
            await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(worker_loop())
