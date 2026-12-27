"""
Jan Setu · Celery Tasks — ServiceBot
──────────────────────────────────────
"""
import asyncio
import json
import logging
from apps.workers.celery_app import app

logger = logging.getLogger(__name__)


@app.task(name="servicebot.execute_run", bind=True, max_retries=1,
          time_limit=300, queue="servicebot")
def execute_run(self, run_id: str, service_id: str, profile: dict,
                mock: bool = True, resume_from: int = 0):
    """
    Execute a ServiceBot run. Publishes step updates to Redis channel.
    Pauses when human confirmation gate is hit.
    """
    import sys
    sys.path.insert(0, "/app")
    try:
        import redis as redis_lib
        from packages.servicebot.agent import ServiceBotAgent
        from apps.api.core.config import settings

        r = redis_lib.from_url(settings.REDIS_URL)
        channel = f"servicebot:run:{run_id}"

        agent = ServiceBotAgent(service_id=service_id, profile=profile,
                                run_id=run_id, mock=mock)

        async def _run():
            async for step_result in agent.run(resume_from=resume_from):
                data = json.dumps(step_result.to_dict())
                r.publish(channel, data)
                r.hset(f"servicebot:state:{run_id}", mapping={
                    "last_step": step_result.step_id,
                    "status": step_result.status,
                    "paused_at": str(agent.paused_at or ""),
                })
                if step_result.status == "waiting_human":
                    r.hset(f"servicebot:state:{run_id}", "waiting_human", "true")
                    break
            if agent.ref_number:
                r.hset(f"servicebot:state:{run_id}", mapping={
                    "ref_number": agent.ref_number,
                    "status": "complete",
                })

        asyncio.run(_run())
        return {"run_id": run_id, "status": "done"}
    except Exception as exc:
        logger.error("ServiceBot task error run_id=%s: %s", run_id, exc)
        raise self.retry(exc=exc)
