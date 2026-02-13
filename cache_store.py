import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, Optional


class TTLCacheStore:
    """简单TTL缓存：优先文件缓存，不可写时自动降级为内存缓存。"""

    def __init__(self, cache_dir: str, ttl_seconds: int) -> None:
        self.ttl_seconds = ttl_seconds
        self.memory_cache: Dict[str, Dict[str, Any]] = {}
        self.cache_path = Path(cache_dir)
        self.file_cache_enabled = False

        try:
            self.cache_path.mkdir(parents=True, exist_ok=True)
            # 通过写入探测缓存目录是否可用。
            probe = self.cache_path / ".probe"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink(missing_ok=True)
            self.file_cache_enabled = True
        except OSError:
            self.file_cache_enabled = False

    @staticmethod
    def _hash_key(key: str) -> str:
        return hashlib.sha256(key.encode("utf-8")).hexdigest()

    def _is_expired(self, expires_at: float) -> bool:
        return time.time() > expires_at

    def _read_file_cache(self, key_hash: str) -> Optional[Any]:
        file_path = self.cache_path / f"{key_hash}.json"
        if not file_path.exists():
            return None

        try:
            payload = json.loads(file_path.read_text(encoding="utf-8"))
            expires_at = float(payload.get("expires_at", 0))
            if self._is_expired(expires_at):
                file_path.unlink(missing_ok=True)
                return None
            return payload.get("value")
        except (OSError, json.JSONDecodeError, ValueError):
            return None

    def _write_file_cache(self, key_hash: str, value: Any, expires_at: float) -> None:
        file_path = self.cache_path / f"{key_hash}.json"
        payload = {"expires_at": expires_at, "value": value}

        try:
            file_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        except OSError:
            self.file_cache_enabled = False

    def get(self, key: str) -> Optional[Any]:
        key_hash = self._hash_key(key)

        # 内存缓存优先，避免重复磁盘读取。
        memory_payload = self.memory_cache.get(key_hash)
        if memory_payload:
            if self._is_expired(memory_payload["expires_at"]):
                self.memory_cache.pop(key_hash, None)
            else:
                return memory_payload["value"]

        if self.file_cache_enabled:
            value = self._read_file_cache(key_hash)
            if value is not None:
                self.memory_cache[key_hash] = {
                    "expires_at": time.time() + self.ttl_seconds,
                    "value": value,
                }
            return value

        return None

    def set(self, key: str, value: Any) -> None:
        key_hash = self._hash_key(key)
        expires_at = time.time() + self.ttl_seconds

        self.memory_cache[key_hash] = {"expires_at": expires_at, "value": value}

        if self.file_cache_enabled:
            self._write_file_cache(key_hash, value, expires_at)
