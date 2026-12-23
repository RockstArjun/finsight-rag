"""Tenant-scoped LRU/TTL + optional Redis cache for query embeddings and search results."""

from __future__ import annotations

import copy
import hashlib
import json
import logging
import os
import time
from collections import OrderedDict
from threading import Lock
from typing import Any

_logger = logging.getLogger(__name__)


def _is_truthy(raw: str | None) -> bool:
    return (raw or "").strip().lower() in {"1", "true", "yes", "on"}


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class RetrievalCache:
    """Thread-safe cache isolating search hits per tenant epoch with fail-open Redis support."""

    def __init__(
        self,
        *,
        enabled: bool | None = None,
        ttl_seconds: int | None = None,
        max_entries: int | None = None,
        redis_client: Any | None = None,
    ) -> None:
        self.enabled = (
            enabled
            if enabled is not None
            else _is_truthy(os.getenv("RETRIEVAL_CACHE_ENABLED", "true"))
        )
        self.ttl_seconds = max(
            1,
            ttl_seconds
            if ttl_seconds is not None
            else int(os.getenv("RETRIEVAL_CACHE_TTL_SECONDS", "300")),
        )
        self.max_entries = max(
            8,
            max_entries
            if max_entries is not None
            else int(os.getenv("RETRIEVAL_CACHE_MAX_ENTRIES", "512")),
        )
        self._lock = Lock()
        self._entries: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._tenant_epochs: dict[str, int] = {}
        self._redis = redis_client if redis_client is not None else self._connect_redis()

        self._embedding_hits = 0
        self._embedding_misses = 0
        self._search_hits = 0
        self._search_misses = 0
        self._estimated_ms_saved = 0.0

    @staticmethod
    def _connect_redis() -> Any | None:
        redis_url = (os.getenv("REDIS_URL") or "").strip()
        if not redis_url:
            return None
        try:
            import redis

            client = redis.Redis.from_url(redis_url, socket_timeout=0.5, socket_connect_timeout=0.5)
            client.ping()
            return client
        except Exception:  # noqa: BLE001 - fail open to in-memory cache.
            return None

    @property
    def backend(self) -> str:
        if not self.enabled:
            return "off"
        return "redis" if self._redis is not None else "memory"

    def _epoch_for(self, tenant_scope: str) -> int:
        if self._redis is not None:
            try:
                raw = self._redis.get(f"finsight:cache:epoch:{tenant_scope}")
                if raw is not None:
                    return int(raw)
            except Exception as exc:  # noqa: BLE001 - fail open cleanly.
                _logger.debug("redis epoch read skipped error=%s", type(exc).__name__)
        return self._tenant_epochs.get(tenant_scope, 0)

    def invalidate_tenant(self, org_id: str | None) -> int:
        """Advance the tenant cache epoch so all prior cached searches for that org miss."""
        scope = (org_id or "").strip() or "__public__"
        with self._lock:
            next_epoch = self._tenant_epochs.get(scope, 0) + 1
            self._tenant_epochs[scope] = next_epoch
            stale_prefix = f"finsight:search:v1:{scope}:"
            for key in [k for k in self._entries if k.startswith(stale_prefix)]:
                self._entries.pop(key, None)
            if self._redis is not None:
                try:
                    self._redis.incr(f"finsight:cache:epoch:{scope}")
                except Exception as exc:  # noqa: BLE001
                    _logger.debug("redis epoch incr skipped error=%s", type(exc).__name__)
            return next_epoch

    def _mem_get(self, key: str) -> Any | None:
        now = time.monotonic()
        item = self._entries.get(key)
        if item is None:
            return None
        expires_at, payload = item
        if expires_at <= now:
            self._entries.pop(key, None)
            return None
        self._entries.move_to_end(key)
        return copy.deepcopy(payload)

    def _mem_set(self, key: str, payload: Any) -> None:
        expires_at = time.monotonic() + self.ttl_seconds
        self._entries[key] = (expires_at, copy.deepcopy(payload))
        self._entries.move_to_end(key)
        while len(self._entries) > self.max_entries:
            self._entries.popitem(last=False)

    def _get_json(self, key: str) -> Any | None:
        if self._redis is not None:
            try:
                raw = self._redis.get(key)
                if raw is not None:
                    text = raw.decode("utf-8") if isinstance(raw, (bytes, bytearray)) else str(raw)
                    return json.loads(text)
            except Exception as exc:  # noqa: BLE001 - fall back to memory store.
                _logger.debug("redis cache get skipped error=%s", type(exc).__name__)
        return self._mem_get(key)

    def _set_json(self, key: str, payload: Any) -> None:
        self._mem_set(key, payload)
        if self._redis is not None:
            try:
                self._redis.setex(key, self.ttl_seconds, json.dumps(payload))
            except Exception as exc:  # noqa: BLE001
                _logger.debug("redis cache set skipped error=%s", type(exc).__name__)

    def get_embedding(self, model_name: str, query: str) -> list[float] | None:
        if not self.enabled:
            return None
        key = f"finsight:emb:v1:{model_name}:{_sha256_text(query)}"
        with self._lock:
            hit = self._get_json(key)
            if hit is None:
                self._embedding_misses += 1
                return None
            self._embedding_hits += 1
            self._estimated_ms_saved += 95.0
            return [float(x) for x in hit]

    def set_embedding(self, model_name: str, query: str, vector: list[float]) -> None:
        if not self.enabled:
            return
        key = f"finsight:emb:v1:{model_name}:{_sha256_text(query)}"
        with self._lock:
            self._set_json(key, [float(x) for x in vector])

    @staticmethod
    def _search_key(
        *,
        tenant_scope: str,
        snapshot_id: str | None,
        epoch: int,
        mode: str,
        query: str,
        top_k: int,
        candidate_k: int,
        filters: dict[str, Any],
        expand_context: bool,
    ) -> str:
        norm_query = " ".join(query.strip().lower().split())
        canonical_filters = json.dumps(filters, sort_keys=True, default=str)
        sig = _sha256_text(f"{canonical_filters}\n{norm_query}")
        snap = (snapshot_id or "none").replace(":", "_")
        return (
            f"finsight:search:v1:{tenant_scope}:{snap}:{epoch}:"
            f"{mode}:{top_k}:{candidate_k}:{int(expand_context)}:{sig}"
        )

    def get_search(
        self,
        *,
        tenant_id: str | None,
        snapshot_id: str | None,
        mode: str,
        query: str,
        top_k: int,
        candidate_k: int,
        filters: dict[str, Any],
        expand_context: bool,
    ) -> list[dict[str, Any]] | None:
        if not self.enabled:
            return None
        scope = (tenant_id or "").strip() or "__public__"
        with self._lock:
            epoch = self._epoch_for(scope)
            key = self._search_key(
                tenant_scope=scope,
                snapshot_id=snapshot_id,
                epoch=epoch,
                mode=mode,
                query=query,
                top_k=top_k,
                candidate_k=candidate_k,
                filters=filters,
                expand_context=expand_context,
            )
            hit = self._get_json(key)
            if hit is None:
                self._search_misses += 1
                return None
            self._search_hits += 1
            self._estimated_ms_saved += 120.0
            return hit

    def set_search(
        self,
        *,
        tenant_id: str | None,
        snapshot_id: str | None,
        mode: str,
        query: str,
        top_k: int,
        candidate_k: int,
        filters: dict[str, Any],
        expand_context: bool,
        results: list[dict[str, Any]],
    ) -> None:
        if not self.enabled:
            return
        scope = (tenant_id or "").strip() or "__public__"
        with self._lock:
            epoch = self._epoch_for(scope)
            key = self._search_key(
                tenant_scope=scope,
                snapshot_id=snapshot_id,
                epoch=epoch,
                mode=mode,
                query=query,
                top_k=top_k,
                candidate_k=candidate_k,
                filters=filters,
                expand_context=expand_context,
            )
            self._set_json(key, results)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()
            self._tenant_epochs.clear()
            self._embedding_hits = 0
            self._embedding_misses = 0
            self._search_hits = 0
            self._search_misses = 0
            self._estimated_ms_saved = 0.0

    def stats(self) -> dict[str, Any]:
        with self._lock:
            hits = self._embedding_hits + self._search_hits
            misses = self._embedding_misses + self._search_misses
            total = hits + misses
            return {
                "enabled": self.enabled,
                "backend": self.backend,
                "hits": hits,
                "misses": misses,
                "hit_rate": round(hits / total, 4) if total else 0.0,
                "embedding_hits": self._embedding_hits,
                "embedding_misses": self._embedding_misses,
                "search_hits": self._search_hits,
                "search_misses": self._search_misses,
                "estimated_ms_saved": round(self._estimated_ms_saved, 2),
                "entries": len(self._entries),
            }


class CachedEmbedder:
    """Thin embedder proxy caching single-query vectors while forwarding document batches."""

    def __init__(self, inner: Any, cache: RetrievalCache, model_name: str = "bge-m3") -> None:
        self._inner = inner
        self._cache = cache
        self._model_name = model_name

    def embed_query(self, text: str) -> list[float]:
        cached = self._cache.get_embedding(self._model_name, text)
        if cached is not None:
            return cached
        vector = list(self._inner.embed_query(text))
        self._cache.set_embedding(self._model_name, text, vector)
        return vector

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._inner.embed_documents(texts)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)
