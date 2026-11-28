from collections.abc import Callable
from datetime import date
from functools import wraps

from jobscan.models import SourceResult

REGISTRY: dict[str, Callable[[dict, date], SourceResult]] = {}


def adapter(name: str):
    """Register a fetch(cfg, today) -> list[Job]; any exception becomes a failed SourceResult."""
    def deco(fn):
        @wraps(fn)
        def run(cfg: dict, today: date) -> SourceResult:
            src = cfg.get("org", name)
            try:
                return SourceResult(src, True, fn(cfg, today))
            except Exception as e:  # one broken source must not stop the run
                return SourceResult(src, False, [], f"{type(e).__name__}: {e}")
        REGISTRY[name] = run
        return run
    return deco


from jobscan.adapters import avature, html_list, jibe, jobspy_src, jobvite_cards, oracle_hcm, successfactors  # noqa: E402,F401
