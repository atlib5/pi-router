import harbor.agents.installed.pi as pi_mod

# Install Node from nodejs.org instead of cloning nvm from GitHub, which
# dropped the connection mid-clone. Also writes a ~/.nvm/nvm.sh shim, because
# Harbor's run command does `. ~/.nvm/nvm.sh` before starting pi.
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


class PiFixedNvm(pi_mod.Pi):
    async def exec_as_agent(self, environment, *args, **kwargs):
        # `pi -- --version` sends "--version" to the default model as a prompt
        # and 404s when that default model is unavailable. Check the binary only.
        old, new = "pi -- --version", "command -v pi"
        if isinstance(kwargs.get("command"), str):
            kwargs["command"] = kwargs["command"].replace(old, new)
        elif args and isinstance(args[0], str):
            args = (args[0].replace(old, new),) + args[1:]
        return await super().exec_as_agent(environment, *args, **kwargs)
