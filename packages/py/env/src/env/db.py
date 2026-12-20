from pydantic import Field

from env._base import BaseEnv


def _to_async_url(url: str) -> str:
    if url.startswith("sqlite+aiosqlite:///"):
        return url
    if url.startswith("sqlite:///"):
        return "sqlite+aiosqlite:///" + url[len("sqlite:///") :]
    return url


class Env(BaseEnv):
    database_url: str = "sqlite+aiosqlite:///./app.db"
    db_echo: bool = False
    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_pool_pre_ping: bool = False
    db_pool_recycle_s: int = 240
    db_connect_timeout_s: float = Field(default=5.0, gt=0, allow_inf_nan=False)
    db_keepwarm_enabled: bool = False
    db_keepwarm_interval_s: float = Field(default=230.0, gt=0, allow_inf_nan=False)
    db_keepwarm_active_hours: str = ""
    db_keepwarm_timezone: str = "UTC"
    db_keepwarm_weekdays_only: bool = False

    @property
    def async_database_url(self) -> str:
        return _to_async_url(self.database_url)


env = Env()
