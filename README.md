# claude-gratis

**Claude Code con modelos gratis de NVIDIA. Sin tarjeta gráfica y sin pagar.**

Claude Code es el agente de programación de Anthropic: lee tu proyecto, edita archivos, ejecuta comandos…
El programa se instala gratis; lo que se paga es el *modelo* que hay detrás (Claude). `claude-gratis` le pone
otro cerebro: los modelos que NVIDIA deja usar gratis en [build.nvidia.com](https://build.nvidia.com)
(Nemotron, Mistral, Kimi, MiniMax…).

> ⚠️ **No es Claude.** Usas el programa Claude Code con *otros* modelos. Son buenos, pero no llegan a Claude Opus.

Hecho para el canal de YouTube [VRAM Justa](https://www.youtube.com/@vramjusta).

---

## Instalación (3 pasos)

### 1. Consigue tu clave gratis de NVIDIA

1. Entra en [build.nvidia.com](https://build.nvidia.com) e inicia sesión (o crea una cuenta, es gratis).
2. Abre cualquier modelo y pulsa **Get API Key → Generate Key**.
3. Copia la clave (empieza por `nvapi-`). No se la enseñes a nadie.

### 2. Ejecuta el instalador

**Windows** (abre PowerShell y pega):

```powershell
irm https://raw.githubusercontent.com/vramjusta/claude-gratis/main/instalar.ps1 | iex
```

**Mac o Linux** (abre una terminal y pega):

```bash
curl -fsSL https://raw.githubusercontent.com/vramjusta/claude-gratis/main/instalar.sh | bash
```

Instala lo que falte (uv, Claude Code y el traductor) y te pide la clave. Si ya tienes Claude Code, no lo toca.

### 3. Úsalo

Abre una terminal **nueva**, entra en la carpeta de tu proyecto y escribe:

```
claude-gratis
```

Eliges el modelo con las flechas (★ = recomendados) y se abre Claude Code. Para salir: `/exit` o Ctrl+C dos veces.

Empieza en **modo normal**: te pregunta antes de cada cambio o comando. Con **Mayús+Tab** pasas a «aceptar ediciones».
El «modo automático» de Claude Code no funciona con estos modelos (su control de seguridad solo va con Claude).

---

## Comandos

| Comando | Qué hace |
|---|---|
| `claude-gratis` | Menú para elegir modelo y abre Claude Code |
| `claude-gratis --modelo NOMBRE` | Directo con ese modelo |
| `claude-gratis probar` | Prueba qué modelos responden **hoy** y saben usar herramientas |
| `claude-gratis modelos` | Lista los modelos de chat |
| `claude-gratis clave` | Cambia tu clave |
| `claude-gratis -p "explica este proyecto"` | Lo demás se le pasa tal cual a Claude Code |

Dentro de Claude Code, `/model NOMBRE` cambia a otro modelo de NVIDIA sin salir.

## Probado (diciembre de 2026)

El mismo encargo a cada modelo: *«crea una mini tienda en Python que sume el carrito y aplique un descuento,
escribe sus pruebas y ejecútalas»*. Todos estos lo terminaron con las pruebas pasando:

| Modelo | Tiempo |
|---|---|
| ★ nvidia/nemotron-3.5-super-vl-120b-a12b | 36 s |
| ★ nvidia/nemotron-3-ultra-550b-a55b | 87 s |
| ★ mistralai/mistral-large-4-1t-a52b | 128 s |
| ★ moonshotai/kimi-k3.1-pro | 167 s |
| ★ stepfun-ai/step-5-preview | 183 s |
| ★ minimaxai/minimax-m3.1-flash | 212 s |

Los tiempos cambian mucho según lo cargados que estén los servidores de NVIDIA ese día.

## Cómo funciona

```
Claude Code  ──(idioma de Anthropic)──▶  traductor LiteLLM  ──(idioma de OpenAI)──▶  NVIDIA
   tu PC                                  tu PC, solo local                         la nube
```

Claude Code solo habla el «idioma» de Anthropic y NVIDIA habla el de OpenAI. En medio arranca
[LiteLLM](https://github.com/BerriAI/litellm), que traduce. Solo escucha en tu ordenador, con una contraseña nueva
en cada sesión, y se apaga al salir.

Claude Code usa su **propia configuración** (`~/.claude-gratis/config`), así que no toca tu cuenta de Claude si
tienes una.

## Lo que tienes que saber

- **Tu código va a NVIDIA.** Los modelos corren en sus servidores. No lo uses con nada secreto o de tu empresa.
  Lee sus condiciones en build.nvidia.com.
- **Es para probar y aprender**, no para producción: así lo plantea NVIDIA.
- **Hay límite**: unas 40 peticiones por minuto. Claude Code hace muchas, así que a veces irá a tirones.
- **A veces están saturados** (error 503). Prueba otro modelo; `claude-gratis probar` te dice cuáles van.
- **Los modelos cambian.** NVIDIA añade y retira modelos. La lista de recomendados es de diciembre de 2026.
- **Tu clave** se guarda en `~/.claude-gratis/clave`, solo en tu ordenador. Si existe la variable
  `NVIDIA_API_KEY`, se usa esa.

## Desinstalar

```
uv tool uninstall claude-gratis
```

y borra la carpeta `~/.claude-gratis`. Claude Code se queda; si quieres quitarlo también, mira
[su documentación](https://code.claude.com/docs).

## Licencia

MIT. Claude Code es un producto de Anthropic con sus propias condiciones; este proyecto no tiene relación con
Anthropic ni con NVIDIA.
