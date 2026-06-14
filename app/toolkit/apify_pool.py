"""Apify token pool with automatic rotation on quota exhaustion.

Ported + scrubbed from job-toolkit/apify_token_pool.py. Reads APIFY_TOKEN_1..N
from ai-agent's own .env (loaded by app.config). The apify-client import is
soft so a clone with no Apify setup still imports cleanly and the test suite
(which never touches Apify) keeps passing.
"""
import logging
import os

try:
    from apify_client import ApifyClient
except Exception:  # pragma: no cover - bare clone without apify-client installed
    ApifyClient = None

logger = logging.getLogger("ai-agent.apify_pool")


class ApifyTokenPool:
    """Cycles through multiple Apify tokens when one hits its free-tier quota."""

    def __init__(self):
        self._tokens = []
        for i in range(1, 10):
            token = os.getenv(f"APIFY_TOKEN_{i}", "").strip()
            if token:
                self._tokens.append(token)
        if not self._tokens:
            legacy = os.getenv("APIFY_TOKEN", "").strip()
            if legacy:
                self._tokens.append(legacy)
        self._current_index = 0
        self._exhausted: set[int] = set()
        self._clients: dict[int, object] = {}

    @property
    def available(self) -> bool:
        return (
            ApifyClient is not None
            and len(self._tokens) > 0
            and len(self._exhausted) < len(self._tokens)
        )

    @property
    def client(self):
        if not self.available:
            return None
        idx = self._current_index
        if idx not in self._clients:
            self._clients[idx] = ApifyClient(token=self._tokens[idx])
        return self._clients[idx]

    def mark_exhausted(self):
        self._exhausted.add(self._current_index)
        logger.warning("Apify token #%s quota exhausted, rotating...", self._current_index + 1)
        self._rotate()

    def _rotate(self):
        for _ in range(len(self._tokens)):
            self._current_index = (self._current_index + 1) % len(self._tokens)
            if self._current_index not in self._exhausted:
                logger.info("Apify: switched to token #%s", self._current_index + 1)
                return
        logger.error("All Apify tokens exhausted — no quota remaining")

    def run_actor(self, actor_id: str, run_input: dict, **kwargs) -> dict | None:
        attempts = len(self._tokens) - len(self._exhausted)
        for _ in range(attempts):
            cl = self.client
            if cl is None:
                logger.error("No Apify tokens available")
                return None
            try:
                return cl.actor(actor_id).call(run_input=run_input, **kwargs)
            except Exception as e:
                err = str(e).lower()
                if any(k in err for k in ("quota", "limit", "402", "payment")):
                    self.mark_exhausted()
                    continue
                raise
        logger.error("All Apify tokens exhausted during actor run")
        return None

    def get_dataset_items(self, dataset_id: str) -> list[dict]:
        cl = self.client
        if cl is None:
            return []
        result = cl.dataset(dataset_id).list_items()
        # apify-client v3 returns a ListPage object with .items; v2 returned dict
        return result.items if hasattr(result, "items") else result.get("items", [])

    def status(self) -> str:
        total = len(self._tokens)
        used = len(self._exhausted)
        return f"{total - used}/{total} tokens available"


_pool: ApifyTokenPool | None = None


def get_apify_pool() -> ApifyTokenPool:
    """Get or create the singleton token pool."""
    global _pool
    if _pool is None:
        _pool = ApifyTokenPool()
    return _pool
