# Instalador de claude-gratis para Windows: Claude Code con modelos gratis de NVIDIA.
#   irm https://raw.githubusercontent.com/vramjusta/claude-gratis/main/instalar.ps1 | iex
# Instala lo que falte (uv, Claude Code y claude-gratis) y te pide la clave de NVIDIA. No necesita administrador.
& {
    $ErrorActionPreference = 'Stop'
    $origen = if ($env:CLAUDE_GRATIS_ORIGEN) { $env:CLAUDE_GRATIS_ORIGEN } else { 'git+https://github.com/vramjusta/claude-gratis' }
    $bin = Join-Path $env:USERPROFILE '.local\bin'
    function Paso($texto) { Write-Host "`n◆ $texto" -ForegroundColor Green }
    function Hay($exe) { [bool](Get-Command $exe -CommandType Application -ErrorAction SilentlyContinue) }
    if (-not ($env:Path -split ';' | Where-Object { $_ -eq $bin })) { $env:Path = "$bin;$env:Path" }

    try {
        Paso 'claude-gratis: Claude Code con modelos gratis de NVIDIA'

        # 1) uv: instala Python y las dependencias sin tocar nada más del sistema
        if (Hay 'uv.exe') { Write-Host '  uv ya está instalado.' }
        else {
            Paso 'Instalando uv (gestor de Python)...'
            Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
            $env:Path = "$bin;$env:Path"
            if (-not (Hay 'uv.exe')) { throw 'no se pudo instalar uv' }
        }

        # 2) Claude Code (el instalador oficial de Anthropic); si ya lo tienes, no se toca
        if (Hay 'claude.exe') { Write-Host '  Claude Code ya está instalado.' }
        else {
            Paso 'Instalando Claude Code (instalador oficial)...'
            Invoke-RestMethod https://claude.ai/install.ps1 | Invoke-Expression
            $env:Path = "$bin;$env:Path"
            if (-not (Hay 'claude.exe')) { throw 'no se pudo instalar Claude Code; prueba a instalarlo a mano: https://code.claude.com/docs' }
        }

        # 3) claude-gratis y su traductor (LiteLLM), en su propio entorno
        Paso 'Instalando claude-gratis y el traductor (puede tardar un par de minutos)...'
        & uv tool install --python 3.12 --force --quiet $origen
        if ($LASTEXITCODE -ne 0) { throw 'falló la instalación de claude-gratis' }
        & cmd.exe /d /c "uv tool update-shell >nul 2>&1"  # añade la carpeta al PATH si hace falta

        # 4) La clave de NVIDIA (si no está ya)
        $exe = Join-Path $bin 'claude-gratis.exe'
        $tieneClave = $env:NVIDIA_API_KEY -or (Test-Path (Join-Path $env:USERPROFILE '.claude-gratis\clave'))
        if (-not $tieneClave) { Paso 'Falta tu clave de NVIDIA'; & $exe clave }

        Paso '¡Listo!'
        Write-Host '  Abre una terminal NUEVA, entra en la carpeta de tu proyecto y escribe:  claude-gratis'
        if (-not (Hay 'git.exe')) {
            Write-Host '  Consejo: instala Git para Windows (https://git-scm.com) para que Claude Code pueda usar bash.' -ForegroundColor DarkGray
        }
    }
    catch {
        Write-Host "`n✗ $($_.Exception.Message)" -ForegroundColor Red
    }
}
