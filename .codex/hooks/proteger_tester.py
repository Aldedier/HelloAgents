"""Guardia de herramientas para el agente tester de Split Bill COP.

Es una restricción de herramientas, no un sandbox del sistema operativo.
Mientras tester está activo, también limita temporalmente al hilo raíz y a
otros agentes de la sesión porque PreToolUse no identifica al agente emisor.
Tampoco puede confinar escrituras que ejecute el propio código de una prueba
autorizada; las pruebas se ejecutan con los permisos normales del proceso.
"""

from __future__ import annotations

import hashlib
import json
import re
import shlex
import sys
import tempfile
from pathlib import Path
from typing import Any


DENY = "Acción bloqueada mientras tester está activo; solo se permiten pruebas y cambios dentro de pruebas/."
READ_TOOLS = {"Read", "Glob", "Grep", "LS", "read_file", "list_files", "search"}
WRITE_TOOLS = {"Edit", "Write", "apply_patch"}
SAFE_COMMANDS = {
    "pwd", "ls", "dir", "cat", "type", "Get-Content", "Get-ChildItem",
}
SHELL_META = re.compile(r"[;&|<>`\n\r]|\$\(|\$\{|%[A-Za-z_][A-Za-z0-9_]*%")
FORBIDDEN_FLAGS = {
    "-command", "-encodedcommand", "-enc", "--exec", "--pre", "--replace",
    "--pre-glob", "--pre-glob", "-c", "/c", "-e", "--eval", "--execute",
}


def _identity_hash(value: Any) -> str:
    identity = str(value or "missing-id").encode("utf-8", "surrogatepass")
    return hashlib.sha256(identity).hexdigest()


def _state_path(session_id: Any, agent_id: Any) -> Path:
    name = f"splitbill-tester-{_identity_hash(session_id)}-{_identity_hash(agent_id)}.active"
    return Path(tempfile.gettempdir()) / name


def _session_marker_prefix(session_id: Any) -> str:
    return f"splitbill-tester-{_identity_hash(session_id)}-"


def _session_active(session_id: Any) -> bool:
    directory = Path(tempfile.gettempdir())
    return any(directory.glob(_session_marker_prefix(session_id) + "*.active"))


def _state_event(event: dict[str, Any], event_name: str) -> None:
    path = _state_path(event.get("session_id"), event.get("agent_id"))
    if event_name == "SubagentStart":
        path.write_text("tester\n", encoding="utf-8")
    else:
        path.unlink(missing_ok=True)


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _is_under_tests(value: str) -> bool:
    # Reject ambiguous path syntax before resolving, including traversal even
    # when normalization would happen to land back inside the allowed folder.
    raw = value.strip().strip('"').strip("'")
    if not raw or "\x00" in raw or ".." in Path(raw).parts:
        return False
    candidate = Path(raw)
    if candidate.is_absolute() or re.match(r"^[A-Za-z]:", raw) or raw.startswith(("\\\\", "//")):
        return False
    try:
        project_root = _project_root()
        expected_tests = project_root / "pruebas"
        tests_root = expected_tests.resolve(strict=False)
        # Reject a pruebas symlink/junction, including one targeting another
        # location inside the repository: writes must use the actual repo dir.
        if tests_root != expected_tests or tests_root.parent != project_root:
            return False
        resolved = (project_root / candidate).resolve(strict=False)
        resolved.relative_to(tests_root)
        # The pruebas directory itself is not a file target.
        return resolved != tests_root
    except (OSError, ValueError):
        return False


def _patch_paths(patch: str) -> tuple[bool, list[str]]:
    paths: list[str] = []
    for line in patch.splitlines():
        if line.startswith("*** Update File: ") or line.startswith("*** Add File: "):
            paths.append(line.split(": ", 1)[1].strip())
        elif line.startswith(("*** Delete File: ", "*** Move to: ", "*** Copy to: ")):
            return False, []
    return bool(paths), paths


def _write_allowed(tool_name: str, tool_input: dict[str, Any]) -> bool:
    if tool_name == "apply_patch":
        # Codex currently supplies apply_patch's payload as tool_input.command.
        patch = tool_input.get("command") or tool_input.get("patch") or tool_input.get("input") or ""
        if not isinstance(patch, str):
            return False
        valid, paths = _patch_paths(patch)
        return valid and all(_is_under_tests(path) for path in paths)
    # Edit/Write implementations use path or file_path; fail closed if absent.
    path = tool_input.get("file_path", tool_input.get("path"))
    return isinstance(path, str) and _is_under_tests(path)


def _bash_allowed(command: Any) -> bool:
    if not isinstance(command, str) or not command.strip() or SHELL_META.search(command):
        return False
    command = command.strip()
    allowed_tests = (
        r"python\s+-B\s+-m\s+unittest",
        r"python\s+-B\s+-m\s+unittest\s+discover\s+-s\s+pruebas\s+-v",
        r"py\s+-3\s+-B\s+-m\s+unittest",
        r"py\s+-3\s+-B\s+-m\s+unittest\s+discover\s+-s\s+pruebas\s+-v",
    )
    if any(re.fullmatch(pattern, command, flags=re.IGNORECASE) for pattern in allowed_tests):
        return True
    try:
        words = shlex.split(command, posix=False)
    except ValueError:
        return False
    if not words:
        return False
    executable = words[0].strip('"\'').split("\\")[-1].split("/")[-1]
    if executable.lower() not in {item.lower() for item in SAFE_COMMANDS}:
        return False
    if any(word.lower().split("=", 1)[0] in FORBIDDEN_FLAGS for word in words[1:]):
        return False
    if executable.lower() == "git":
        return False
    return True


def _decision(event: dict[str, Any]) -> dict[str, Any]:
    tool_name = event.get("tool_name", "")
    tool_input = event.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        tool_input = {}
    # El cwd de la sesión puede ser una subcarpeta; no debe cambiar el límite.
    if tool_name in READ_TOOLS:
        return {}
    if tool_name in WRITE_TOOLS:
        if _write_allowed(tool_name, tool_input):
            return {}
        return _deny("tester solo puede crear o editar archivos dentro de pruebas/.")
    if tool_name in {"Bash", "bash", "Shell"}:
        if _bash_allowed(tool_input.get("command")):
            return {}
        return _deny("tester solo puede ejecutar unittest autorizado o comandos de lectura seguros.")
    return _deny("Herramienta bloqueada mientras tester está activo.")


def _deny(reason: str) -> dict[str, Any]:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def main() -> int:
    event_name = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, UnicodeDecodeError):
        event = {}
    if not isinstance(event, dict):
        event = {}

    if event_name in {"SubagentStart", "SubagentStop", "SessionEnd"}:
        if event_name == "SessionEnd":
            session_id = event.get("session_id")
            if session_id is not None:
                prefix = _session_marker_prefix(session_id)
                for marker in Path(tempfile.gettempdir()).glob(prefix + "*.active"):
                    marker.unlink(missing_ok=True)
        elif event.get("agent_type") == "tester":
            _state_event(event, event_name)
        print("{}")
        return 0

    if event_name == "PreToolUse" and _session_active(event.get("session_id")):
        result = _decision(event)
        if result:
            print(json.dumps(result, ensure_ascii=False))
        else:
            print("{}")
        return 0
    print("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
