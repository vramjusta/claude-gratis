"""Arranca el traductor (LiteLLM) y Claude Code apuntando a él. Al salir, lo apaga todo."""
from __future__ import annotations

import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from . import nvidia

WINDOWS = os.name == "nt"


def buscar_claude() -> str:
    """El ejecutable de Claude Code. En Windows se busca claude.exe a propósito: así no se cuela
    un claude.cmd o claude.bat que alguien tenga como atajo."""
    nombres = ["claude.exe"] if WINDOWS else ["claude"]
    for n in nombres:
        ruta = shutil.which(n)
        if ruta:
            return ruta
    for candidato in (Path.home() / ".local" / "bin" / ("claude.exe" if WINDOWS else "claude"),
                      Path.home() / ".claude" / "local" / ("claude.exe" if WINDOWS else "claude")):
        if candidato.exists():
            return str(candidato)
    return ""


def _litellm() -> str:
    """LiteLLM viene instalado junto a claude-gratis, en su mismo entorno de Python."""
    bin_dir = Path(sys.executable).parent
    exe = bin_dir / ("litellm.exe" if WINDOWS else "litellm")
    if exe.exists():
        return str(exe)
    return shutil.which("litellm") or ""


def _puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _apagar(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    if WINDOWS:  # LiteLLM abre procesos hijos: se cierra el árbol entero
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
    else:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
            proc.wait(5)
        except Exception:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except Exception:
                pass


def arrancar_traductor(contraseña: str, log_dir: Path) -> tuple[subprocess.Popen, int]:
    exe = _litellm()
    if not exe:
        raise RuntimeError("no encuentro LiteLLM; vuelve a ejecutar el instalador")
    puerto = _puerto_libre()
    env = dict(os.environ, NVIDIA_API_KEY=nvidia.clave(), LITELLM_MASTER_KEY=contraseña,
               PYTHONIOENCODING="utf-8", LITELLM_LOG="ERROR")
    log_dir.mkdir(parents=True, exist_ok=True)
    salida = open(log_dir / "traductor.log", "w", encoding="utf-8")
    extra = {"creationflags": subprocess.CREATE_NO_WINDOW} if WINDOWS else {"start_new_session": True}
    config = Path(__file__).with_name("litellm.yaml")
    proc = subprocess.Popen([exe, "--config", str(config), "--host", "127.0.0.1", "--port", str(puerto)],
                            stdout=salida, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, **extra)
    for _ in range(240):  # hasta 2 minutos: la primera vez tarda más
        if proc.poll() is not None:
            break
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{puerto}/health/liveliness", timeout=2).close()
            return proc, puerto
        except Exception:
            time.sleep(0.5)
    _apagar(proc)
    raise RuntimeError(f"el traductor no ha arrancado (mira {log_dir / 'traductor.log'})")


def entorno_claude(base: dict, puerto: int, contraseña: str, modelo: str, config_dir: Path) -> dict:
    """Variables para que Claude Code hable con el traductor y no toque tu cuenta de Claude."""
    env = dict(base)
    for quitar in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK",
                   "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY", "ANTHROPIC_CUSTOM_HEADERS",
                   "NVIDIA_API_KEY"):
        env.pop(quitar, None)
    env.update({
        "CLAUDE_CONFIG_DIR": str(config_dir),            # su propia configuración, aparte de la tuya
        "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{puerto}",
        "ANTHROPIC_AUTH_TOKEN": contraseña,              # contraseña del traductor, nueva en cada sesión
        "ANTHROPIC_MODEL": modelo,
        "ANTHROPIC_DEFAULT_OPUS_MODEL": modelo,
        "ANTHROPIC_DEFAULT_SONNET_MODEL": modelo,
        "ANTHROPIC_DEFAULT_HAIKU_MODEL": modelo,
        "CLAUDE_CODE_SUBAGENT_MODEL": modelo,
        "CLAUDE_CODE_MAX_CONTEXT_TOKENS": "128000",
        "CLAUDE_CODE_ATTRIBUTION_HEADER": "0",
        "DISABLE_TELEMETRY": "1",
        "DISABLE_ERROR_REPORTING": "1",
    })
    return env


def preparar_config(config_dir: Path) -> None:
    """La primera vez, se salta la bienvenida de Claude Code (es para cuentas de Claude, aquí no hace falta)."""
    config_dir.mkdir(parents=True, exist_ok=True)
    f = config_dir / ".claude.json"
    if not f.exists():
        f.write_text('{"hasCompletedOnboarding": true, "theme": "dark"}\n', encoding="utf-8")
    # El «modo automático» de Claude Code comprueba cada acción con un servicio de Anthropic que solo funciona con
    # modelos de Claude: con los de NVIDIA se queda bloqueado a mitad de tarea. Empezamos en el modo normal, que
    # pregunta antes de cada acción (con Mayús+Tab se cambia a «aceptar ediciones»).
    s = config_dir / "settings.json"
    if not s.exists():
        s.write_text('{\n  "permissions": {"defaultMode": "default"}\n}\n', encoding="utf-8")


def lanzar(modelo: str, argumentos: list[str]) -> int:
    claude = buscar_claude()
    if not claude:
        raise RuntimeError("no encuentro Claude Code; vuelve a ejecutar el instalador")
    casa = nvidia.carpeta()
    config_dir = casa / "config"
    preparar_config(config_dir)
    contraseña = "sk-" + secrets.token_hex(20)
    print(f"◆ Arrancando el traductor para {modelo}...", flush=True)
    proc, puerto = arrancar_traductor(contraseña, casa)
    try:
        env = entorno_claude(os.environ, puerto, contraseña, modelo, config_dir)
        signal.signal(signal.SIGINT, signal.SIG_IGN)  # Ctrl+C es para Claude Code, no para nosotros
        return subprocess.call([claude, *argumentos], env=env)
    finally:
        _apagar(proc)
