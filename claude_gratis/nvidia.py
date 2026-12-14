"""Todo lo que habla con NVIDIA (build.nvidia.com): la clave, la lista de modelos y la prueba rápida."""
from __future__ import annotations

import json
import os
import re
import stat
import time
import urllib.error
import urllib.request
from pathlib import Path

URL = "https://integrate.api.nvidia.com/v1"
WEB_CLAVE = "https://build.nvidia.com"

# Modelos que no son de chat (imágenes, voz, búsqueda, seguridad...). Claude Code no puede usarlos.
NO_CHAT = re.compile(
    r"embed|rerank|reward|guard|safety|retriev|parse|clip|detector|ocr|vila|neva|kosmos|paligemma|deplot|fuyu|"
    r"bge|grounding|topic-control|jailbreak|pii|esm|molmim|diffdock|whisper|riva|canary|parakeet|tts|flux|sdxl|"
    r"stable-diffusion|cosmos|usdcode|usdsearch|gliner|nvclip|calibration|starcoder|decider", re.I)

# Los que mejor me han ido con Claude Code (probados en diciembre de 2026). Si NVIDIA quita alguno,
# simplemente no sale en el menú. `claude-gratis probar` dice cuáles responden hoy.
RECOMENDADOS = [
    "nvidia/nemotron-3-ultra-550b-a55b",       # 87 s en la prueba de la tienda
    "nvidia/nemotron-3.5-super-vl-120b-a12b",  # 36 s, el más rápido
    "mistralai/mistral-large-4-1t-a52b",       # 128 s
    "moonshotai/kimi-k3.1-pro",                # 167 s (a ratos saturado)
    "stepfun-ai/step-5-preview",               # 183 s
    "minimaxai/minimax-m3.1-flash",            # 212 s
]


def carpeta() -> Path:
    """Donde guarda sus cosas: la clave, el último modelo y la configuración aislada de Claude Code."""
    base = os.environ.get("CLAUDE_GRATIS_HOME")
    return Path(base) if base else Path.home() / ".claude-gratis"


def _archivo_clave() -> Path:
    return carpeta() / "clave"


def clave() -> str:
    """La variable NVIDIA_API_KEY manda; si no está, la que guardó `claude-gratis clave`."""
    v = os.environ.get("NVIDIA_API_KEY", "").strip()
    if v:
        return v
    f = _archivo_clave()
    return f.read_text(encoding="utf-8").strip() if f.exists() else ""


def guardar_clave(valor: str) -> Path:
    f = _archivo_clave()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(valor.strip() + "\n", encoding="utf-8")
    try:  # que solo la pueda leer tu usuario (en Windows la carpeta de usuario ya es privada)
        f.chmod(stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass
    return f


def _pedir(ruta: str, cuerpo: dict | None = None, valor_clave: str | None = None, espera: float = 30) -> dict:
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    req = urllib.request.Request(URL + ruta, data=datos, headers={
        "Authorization": f"Bearer {valor_clave if valor_clave is not None else clave()}",
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=espera) as r:
        return json.load(r)


def comprobar_clave(valor: str) -> str:
    """'' si la clave funciona; si no, por qué."""
    try:
        _pedir("/models", valor_clave=valor, espera=20)
        return ""
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            return "NVIDIA dice que esa clave no vale (¿la has copiado entera? empieza por nvapi-)"
        return f"NVIDIA ha respondido con un error {e.code}; prueba otra vez en un rato"
    except Exception as e:  # sin internet, cortafuegos...
        return f"no he podido hablar con NVIDIA ({type(e).__name__})"


def es_chat(modelo: str) -> bool:
    return not NO_CHAT.search(modelo)


def modelos(todos: bool = False) -> list[str]:
    ids = sorted(m["id"] for m in _pedir("/models")["data"])
    return ids if todos else [i for i in ids if es_chat(i)]


def ordenar(lista: list[str]) -> list[str]:
    """Primero los recomendados (en su orden), luego el resto por orden alfabético."""
    rec = [m for m in RECOMENDADOS if m in lista]
    return rec + sorted(m for m in lista if m not in rec)


_HERRAMIENTA = [{"type": "function", "function": {
    "name": "crear_archivo", "description": "Crea un archivo de texto",
    "parameters": {"type": "object", "required": ["ruta", "contenido"],
                   "properties": {"ruta": {"type": "string"}, "contenido": {"type": "string"}}}}}]


def probar(modelo: str, espera: float = 90) -> tuple[str, float]:
    """Le pide que use una herramienta, que es lo que hace Claude Code todo el rato.
    Devuelve (resultado, segundos): 'ok', 'no usa herramientas', 'saturado', 'no disponible', 'tarda demasiado'..."""
    t = time.monotonic()
    try:
        r = _pedir("/chat/completions", {
            "model": modelo, "max_tokens": 400, "tools": _HERRAMIENTA,
            "messages": [{"role": "user",
                          "content": "Crea el archivo hola.txt con el texto 'hola mundo'. Usa la herramienta."}],
        }, espera=espera)
        llamadas = r["choices"][0]["message"].get("tool_calls") or []
        ok = bool(llamadas) and llamadas[0]["function"]["name"] == "crear_archivo"
        return ("ok" if ok else "no usa herramientas"), time.monotonic() - t
    except urllib.error.HTTPError as e:
        texto = {429: "demasiadas peticiones", 503: "saturado", 404: "no disponible", 410: "retirado"}
        return texto.get(e.code, f"error {e.code}"), time.monotonic() - t
    except TimeoutError:
        return "tarda demasiado", time.monotonic() - t
    except urllib.error.URLError as e:
        if isinstance(e.reason, TimeoutError):
            return "tarda demasiado", time.monotonic() - t
        return "sin conexión", time.monotonic() - t
    except Exception as e:
        return type(e).__name__, time.monotonic() - t
