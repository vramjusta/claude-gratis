"""claude-gratis: Claude Code con modelos gratis de NVIDIA (build.nvidia.com).

  claude-gratis                     menú para elegir modelo y arranca Claude Code
  claude-gratis --modelo NOMBRE     directo con ese modelo (p. ej. nvidia/nemotron-3-ultra-550b-a55b)
  claude-gratis --todos             el menú enseña también los modelos que no son de chat
  claude-gratis clave               guarda o cambia tu clave de NVIDIA
  claude-gratis modelos             lista los modelos de chat (★ = recomendados)
  claude-gratis probar              prueba cuáles responden hoy y saben usar herramientas
  claude-gratis --version

Lo que no sea de claude-gratis se le pasa tal cual a Claude Code (p. ej. -p "haz esto", --continue).
"""
from __future__ import annotations

import concurrent.futures as cf
import getpass
import sys

from . import __version__, nvidia

VERDE = "\033[38;2;118;185;0m"
GRIS = "\033[38;2;110;118;129m"
ROJO = "\033[31m"
FIN = "\033[0m"


def _consola_utf8() -> None:
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8")
        except Exception:
            pass
    if sys.platform == "win32":  # colores en la consola clásica de Windows
        import os
        os.system("")


def _error(texto: str) -> None:
    print(f"{ROJO}✗ {texto}{FIN}", file=sys.stderr)


def pedir_clave() -> bool:
    print(f"{VERDE}◆{FIN} Necesitas una clave gratis de NVIDIA:")
    print(f"  1. Entra en {nvidia.WEB_CLAVE} e inicia sesión (o crea una cuenta).")
    print("  2. Abre cualquier modelo y pulsa «Get API Key» → «Generate Key».")
    print("  3. Cópiala (empieza por nvapi-) y pégala aquí. No se verá al escribir.\n")
    for _ in range(3):
        try:
            valor = getpass.getpass("Clave: ").strip()
        except (KeyboardInterrupt, EOFError):
            print()
            return False
        if not valor:
            continue
        problema = nvidia.comprobar_clave(valor)
        if problema:
            _error(problema)
            continue
        ruta = nvidia.guardar_clave(valor)
        print(f"{VERDE}✓{FIN} Clave correcta. Guardada en {ruta} (solo en tu ordenador).\n")
        return True
    return False


def elegir_modelo(todos: bool) -> str:
    lista = nvidia.ordenar(nvidia.modelos(todos))
    if not lista:
        raise RuntimeError("NVIDIA no ha devuelto ningún modelo")
    ultimo_f = nvidia.carpeta() / "ultimo.txt"
    ultimo = ultimo_f.read_text(encoding="utf-8").strip() if ultimo_f.exists() else ""
    from prompt_toolkit.shortcuts import choice
    from prompt_toolkit.styles import Style

    opciones = [(m, ("★ " if m in nvidia.RECOMENDADOS else "  ") + m) for m in lista]
    elegido = choice(
        [("#76b900", "◆ "), ("bold", "¿Qué modelo uso?"),
         ("#6e7681", f"   ({len(lista)} modelos · ★ recomendados · flechas y Enter · Ctrl+C para salir)")],
        options=opciones, default=ultimo if ultimo in lista else lista[0],
        style=Style.from_dict({"selected-option": "#76b900 bold", "frame.border": "#76b900"}), symbol="›")
    ultimo_f.parent.mkdir(parents=True, exist_ok=True)
    ultimo_f.write_text(elegido, encoding="utf-8")
    return elegido


def cmd_modelos(todos: bool) -> int:
    lista = nvidia.ordenar(nvidia.modelos(todos))
    for m in lista:
        print(("★ " if m in nvidia.RECOMENDADOS else "  ") + m)
    print(f"{GRIS}{len(lista)} modelos · ★ = recomendados para Claude Code{FIN}")
    return 0


def cmd_probar(todos: bool) -> int:
    lista = nvidia.ordenar(nvidia.modelos(todos))
    print(f"{VERDE}◆{FIN} Probando {len(lista)} modelos (cada uno tiene que usar una herramienta)...\n")
    with cf.ThreadPoolExecutor(4) as ex:  # pocos a la vez: la cuenta gratis admite ~40 peticiones por minuto
        resultados = list(ex.map(nvidia.probar, lista))
    filas = sorted(zip(lista, resultados), key=lambda x: (x[1][0] != "ok", x[1][1]))
    for m, (res, seg) in filas:
        marca = f"{VERDE}✓{FIN}" if res == "ok" else f"{ROJO}✗{FIN}"
        print(f"{marca} {m:<48} {res:<22} {GRIS}{seg:5.1f} s{FIN}")
    buenos = sum(1 for _, (r, _) in filas if r == "ok")
    print(f"\n{buenos} de {len(lista)} funcionan ahora mismo. Cambia de un día para otro: "
          "si uno va saturado, prueba otro.")
    return 0


def main() -> None:
    _consola_utf8()
    args = sys.argv[1:]
    if args[:1] in (["-h"], ["--help"], ["ayuda"]):
        print(__doc__.strip())
        return
    if args[:1] in (["--version"], ["-v"]):
        print(f"claude-gratis {__version__}")
        return

    todos = "--todos" in args
    args = [a for a in args if a != "--todos"]
    modelo = None
    if "--modelo" in args:
        i = args.index("--modelo")
        if i + 1 >= len(args):
            _error("falta el nombre del modelo después de --modelo")
            sys.exit(2)
        modelo = args[i + 1]
        del args[i:i + 2]

    try:
        if args[:1] == ["clave"]:
            sys.exit(0 if pedir_clave() else 1)
        if not nvidia.clave() and not pedir_clave():
            sys.exit(1)
        if args[:1] == ["modelos"]:
            sys.exit(cmd_modelos(todos))
        if args[:1] == ["probar"]:
            sys.exit(cmd_probar(todos))
        if not modelo:
            try:
                modelo = elegir_modelo(todos)
            except (KeyboardInterrupt, EOFError):
                sys.exit(1)
        from .lanzar import lanzar
        sys.exit(lanzar(modelo, args))
    except RuntimeError as e:
        _error(str(e))
        sys.exit(1)
    except OSError as e:  # sin internet al pedir la lista, etc.
        _error(f"no he podido hablar con NVIDIA: {e}")
        sys.exit(1)
