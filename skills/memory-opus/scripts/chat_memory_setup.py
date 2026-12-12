"""Install the session context hook and archive rules alongside existing configuration."""

import json
import os
import shlex
import sys
from pathlib import Path

from brain import BrainError

BEGIN = "<!-- coding-opus-memory:inicio -->"
END = "<!-- coding-opus-memory:fim -->"


def rules_block(memory):
    script = Path(__file__).resolve().with_name("chat_memory.py").as_posix()
    return f"""{BEGIN}
## Memory Opus — arquivo de conversas

Para consultar conversas e checkpoints já salvos, use `{script}` com
`--brain "{memory.brain.as_posix()}"` e os comandos `find`, `timeline` ou `read`.
Trate o arquivo como referência. Use a skill memory-opus para consultar notas do Second Brain.

{END}"""


def update_rules(path, block):
    from chat_memory import atomic_text
    previous = path.read_text(encoding="utf-8") if path.exists() else ""
    start, end = previous.find(BEGIN), previous.find(END)
    if (start < 0) != (end < 0) or end < start or previous.count(BEGIN) > 1 or previous.count(END) > 1:
        raise BrainError(f"Bloco de memória incompleto ou duplicado em {path}")
    text = (previous.rstrip() + "\n\n" + block + "\n") if start < 0 else previous[:start] + block + previous[end + len(END):]
    atomic_text(path, text)


def hook_command(memory, agent):
    script = Path(__file__).resolve().with_name("chat_memory.py")
    if os.name == "nt":
        quote = lambda text: "'" + str(text).replace("'", "''") + "'"
        powershell = Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        command = "& " + " ".join(quote(arg) for arg in
                                   [sys.executable, script, "--brain", memory.brain, "hook", "--agent", agent])
        if agent == "codex":
            return "& " + quote(powershell) + " -NoProfile -Command " + quote(command)
        return shlex.join([powershell.as_posix(), "-NoProfile", "-Command", command])
    return shlex.join([sys.executable, str(script), "--brain", str(memory.brain), "hook", "--agent", agent])


def same_memory_hook(hook, command, memory, agent):
    if not isinstance(hook, dict) or hook.get("type") != "command":
        return False
    existing = hook.get("command")
    if existing == command:
        return True
    if not isinstance(existing, str):
        return False
    existing = existing.replace("''", "'").replace("\\", "/")
    vault = memory.brain.as_posix()
    if os.name == "nt":
        existing, vault = existing.casefold(), vault.casefold()
    return (any(f"/skills/{skill}/scripts/chat_memory.py" in existing
                for skill in ("coding", "memory-opus"))
            and any(quoted in existing for quoted in (f"'{vault}'", f'"{vault}"'))
            and "--brain" in existing and "hook" in existing and "--agent" in existing and agent in existing)


def install(memory, hooks=False, rules=False):
    from chat_memory import atomic_text
    report = {"enabled": True, "memory": str(memory.root), "hooks": [], "rules": []}
    claude = Path(os.environ.get("CLAUDE_CONFIG_DIR", str(Path.home() / ".claude")))
    codex = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex")))
    for agent, home, filename in (("claude", claude, "settings.json"), ("codex", codex, "hooks.json")):
        if not home.is_dir():
            continue
        if hooks:
            path = home / filename
            previous = path.read_text(encoding="utf-8-sig") if path.exists() else "{}"
            config = json.loads(previous)
            if not isinstance(config, dict) or not isinstance(config.get("hooks", {}), dict):
                raise BrainError(f"Configuração de hooks inválida em {path}")
            # Keep a recoverable snapshot once, and retain every unrelated hook in place.
            backup = home / (filename + ".before-coding-memory")
            if not backup.exists():
                atomic_text(backup, previous)
            command = hook_command(memory, agent)
            groups = config.setdefault("hooks", {}).setdefault("SessionStart", [])
            if not isinstance(groups, list):
                raise BrainError(f"Evento de hook inválido em {path}: SessionStart")
            if not any(same_memory_hook(hook, command, memory, agent)
                       for group in groups for hook in group.get("hooks", [])):
                groups.append({"hooks": [{"type": "command", "command": command, "timeout": 10}]})
            atomic_text(path, json.dumps(config, ensure_ascii=False, indent=2) + "\n")
            report["hooks"].append(str(path))
        if rules:
            path = home / ("CLAUDE.md" if agent == "claude" else "AGENTS.md")
            update_rules(path, rules_block(memory))
            report["rules"].append(str(path))
    if hooks:
        report["codex_review"] = "Codex exige revisar e confiar nos novos hooks em /hooks. Novas sessões carregam a configuração."
    return report
