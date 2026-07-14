"""`ConfigService`: assembles a sanitized configuration snapshot for `GET /config`.

Composes `veris.config.get_settings()`, `veris.llm.config.get_llm_settings()`,
and the notification configuration already loaded at startup — never
re-implements settings loading, and never returns a raw secret (webhook
URL, API key): only whether one is configured.

Optionally cached (Phase 12 Part E): assembling the snapshot is cheap but
not free (three settings objects), and it changes only when the process
restarts, so a short-lived cache entry avoids rebuilding it on every
`GET /config` call without ever returning stale-in-a-way-that-matters
data. Caching is purely additive — passing no `cache` reproduces this
service's exact pre-Phase-12 behavior.
"""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass

from veris.cache.cache import Cache
from veris.config import get_settings
from veris.llm.config import get_llm_settings
from veris.notifications.config import NotificationConfig

_LOGGER = logging.getLogger(__name__)

_CACHE_KEY = "api:config:snapshot"
_CACHE_TTL_SECONDS = 30.0


@dataclass(frozen=True)
class ConfigSnapshot:
    """A sanitized snapshot of the running application's configuration."""

    environment: str
    log_level: str
    log_format: str
    llm_provider: str
    storage_backend_configured: bool
    notifications_enabled_channels: list[str]
    notifications_slack_configured: bool
    notifications_webhook_configured: bool
    auth_mode: str


class ConfigService:
    """Builds the sanitized configuration snapshot exposed via the API."""

    def __init__(
        self,
        *,
        auth_mode: str,
        storage_configured: bool,
        notification_config: NotificationConfig,
        cache: Cache | None = None,
    ) -> None:
        """Initialize the service.

        Args:
            auth_mode: The API's active authentication mode.
            storage_configured: Whether a `RunStore` is wired into this app instance.
            notification_config: The loaded notification platform configuration.
            cache: Optional cache for the assembled snapshot. Defaults to
                None, which disables caching entirely (every call rebuilds
                the snapshot, the pre-Phase-12 behavior).
        """
        self._auth_mode = auth_mode
        self._storage_configured = storage_configured
        self._notification_config = notification_config
        self._cache = cache

    def get_config(self) -> ConfigSnapshot:
        """Assemble the sanitized configuration snapshot, using the cache if configured.

        Returns:
            The `ConfigSnapshot`.
        """
        if self._cache is not None:
            cached = self._cache.get(_CACHE_KEY)
            if cached is not None:
                return ConfigSnapshot(**cached)

        snapshot = self._build_snapshot()
        if self._cache is not None:
            self._cache.set(_CACHE_KEY, asdict(snapshot), ttl_seconds=_CACHE_TTL_SECONDS)
        return snapshot

    def _build_snapshot(self) -> ConfigSnapshot:
        """Assemble the sanitized configuration snapshot from live settings.

        Returns:
            The `ConfigSnapshot`.
        """
        app_settings = get_settings()
        llm_settings = get_llm_settings()
        return ConfigSnapshot(
            environment=app_settings.environment,
            log_level=app_settings.log_level,
            log_format=app_settings.log_format,
            llm_provider=llm_settings.provider,
            storage_backend_configured=self._storage_configured,
            notifications_enabled_channels=list(self._notification_config.enabled_channels),
            notifications_slack_configured=bool(self._notification_config.slack_webhook_url),
            notifications_webhook_configured=bool(self._notification_config.webhook_url),
            auth_mode=self._auth_mode,
        )
