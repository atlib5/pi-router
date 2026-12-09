import json
from pathlib import Path


class SwitchState:
    """Tracks whether the router is enabled. Persisted to a small JSON file
    so a switch-off survives across Pi runs within a session."""

    def __init__(self, path: str, default_enabled: bool = True):
        self.path = Path(path)
        self._state = {"enabled": default_enabled, "pinned_model": None}
        if self.path.exists() and self.path.stat().st_size > 0:
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    self._state.update(loaded)
            except json.JSONDecodeError:
                # Empty, truncated, or corrupt state file: fall back to
                # defaults and rewrite. Never crash the router on bad state.
                pass
        self._save()

    def _save(self):
        self.path.write_text(json.dumps(self._state, indent=2), encoding="utf-8")

    @property
    def enabled(self) -> bool:
        return bool(self._state.get("enabled", True))

    @property
    def pinned_model(self):
        return self._state.get("pinned_model")

    def off(self, pinned_model: str):
        self._state = {"enabled": False, "pinned_model": pinned_model}
        self._save()

    def on(self):
        self._state = {"enabled": True, "pinned_model": None}
        self._save()


def switch_off_command(state: SwitchState, pinned_model: str) -> str:
    state.off(pinned_model)
    return (
        f"Routing OFF. Pi is now pinned to {pinned_model}. "
        "No further model switches will occur until you run /route on."
    )


def switch_on_command(state: SwitchState) -> str:
    state.on()
    return "Routing ON. The router will resume deciding per call."