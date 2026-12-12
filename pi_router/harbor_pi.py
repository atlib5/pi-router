import json, os
from pathlib import Path
import yaml
import harbor.agents.installed.pi as pi_mod

def _patched():
    return (
        'NODE_V=22.24.0 && ARCH=$(uname -m | sed "s/x86_64/x64/;s/aarch64/arm64/") && '
        'for i in 1 2 3; do '
        'curl -fsSL "https://nodejs.org/dist/v$NODE_V/node-v$NODE_V-linux-$ARCH.tar.xz" '
        '-o /tmp/node.tar.xz && break || sleep 5; done && '
        'mkdir -p "$HOME/.nvm" && '
        'tar -xJf /tmp/node.tar.xz -C "$HOME/.nvm" --strip-components=1 && '
        'printf \'export PATH="$HOME/.nvm/bin:$PATH"\\n\' > "$HOME/.nvm/nvm.sh" && '
        '. "$HOME/.nvm/nvm.sh" && node -v && npm -v'
    )
pi_mod.nvm_node_install_snippet = _patched

ROOT = Path(__file__).resolve().parent.parent
CFG_DIR = pi_mod._REMOTE_PI_CONFIG_DIR
PLUGIN_REMOTE = (CFG_DIR / "pi_router_plugin.ts").as_posix()
CONFIG_REMOTE = (CFG_DIR / "pi_router_config.json").as_posix()


class PiFixedNvm(pi_mod.Pi):
    async def exec_as_agent(self, environment, *args, **kwargs):
        old, new = "pi -- --version", "command -v pi"
        if isinstance(kwargs.get("command"), str):
            kwargs["command"] = kwargs["command"].replace(old, new)
        elif args and isinstance(args[0], str):
            args = (args[0].replace(old, new),) + args[1:]
        return await super().exec_as_agent(environment, *args, **kwargs)


class PiRouted(PiFixedNvm):
    """Best: plain Pi plus the routing plugin (plugin/router.ts)."""

    async def install(self, environment):
        await super().install(environment)
        cfg = {
            "policy": yaml.safe_load((ROOT / "pi_router/policy/policy.yaml").read_text()),
            "pricing": yaml.safe_load((ROOT / "pi_router/cost/pricing.yaml").read_text()),
            "engine": os.environ.get("ROUTER_ENGINE", "rule_engine_v1"),
            "cache_ttl_seconds": 300,  # ASSUMPTION: confirm per provider, document in DESIGN.md
            "test_force_switch_turn": (int(os.environ["ROUTER_FORCE_TURN"]) if os.environ.get("ROUTER_FORCE_TURN") else None),
        }
        await self._ensure_config_dir(environment)
        await self._upload_config_text(environment, content=json.dumps(cfg, indent=2),
                                       remote_path=CONFIG_REMOTE, filename="pi_router_config.json")
        src = (ROOT / "plugin/router.ts").read_text().replace("__CONFIG_PATH__", CONFIG_REMOTE)
        await self._upload_config_text(environment, content=src,
                                       remote_path=PLUGIN_REMOTE, filename="pi_router_plugin.ts")

    def build_cli_flags(self):
        flags = super().build_cli_flags() or ""
        return (flags + f" --extension {PLUGIN_REMOTE}").strip()


PACE_REMOTE = (CFG_DIR / "pi_pace.ts").as_posix()


class PiPaced(PiFixedNvm):
    """A: plain Pi pinned to one model, throttled to stay under the free-tier request limit."""

    async def install(self, environment):
        await super().install(environment)
        await self._ensure_config_dir(environment)
        await self._upload_config_text(environment, content=(ROOT / "plugin/pace.ts").read_text(),
                                       remote_path=PACE_REMOTE, filename="pi_pace.ts")

    def build_cli_flags(self):
        flags = super().build_cli_flags() or ""
        return (flags + f" --extension {PACE_REMOTE}").strip()
