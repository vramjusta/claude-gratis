from pathlib import Path

from claude_gratis import lanzar, nvidia


def test_ordenar_pone_recomendados_primero():
    lista = ["z/otro", "nvidia/nemotron-3-ultra-550b-a55b", "a/uno", "moonshotai/kimi-k3.1-pro"]
    assert nvidia.ordenar(lista) == ["nvidia/nemotron-3-ultra-550b-a55b", "moonshotai/kimi-k3.1-pro", "a/uno", "z/otro"]


def test_es_chat_filtra_lo_que_no_es_chat():
    assert nvidia.es_chat("mistralai/mistral-large-4-1t-a52b")
    assert not nvidia.es_chat("nvidia/nv-embedqa-e5-v5")
    assert not nvidia.es_chat("meta/llama-guard-4-12b")
    assert not nvidia.es_chat("black-forest-labs/flux.1-dev")


def test_clave_variable_manda_sobre_archivo(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_GRATIS_HOME", str(tmp_path))
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    assert nvidia.clave() == ""
    ruta = nvidia.guardar_clave("  nvapi-archivo \n")
    assert ruta == tmp_path / "clave"
    assert nvidia.clave() == "nvapi-archivo"
    monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-variable")
    assert nvidia.clave() == "nvapi-variable"


def test_entorno_claude_aisla_la_cuenta(tmp_path):
    base = {"ANTHROPIC_API_KEY": "sk-ant-de-verdad", "CLAUDE_CODE_OAUTH_TOKEN": "x", "NVIDIA_API_KEY": "nvapi-x",
            "PATH": "algo"}
    env = lanzar.entorno_claude(base, 4321, "sk-local", "nvidia/modelo", tmp_path / "config")
    assert "ANTHROPIC_API_KEY" not in env and "CLAUDE_CODE_OAUTH_TOKEN" not in env
    assert "NVIDIA_API_KEY" not in env  # Claude Code no necesita la clave de NVIDIA: la tiene el traductor
    assert env["ANTHROPIC_BASE_URL"] == "http://127.0.0.1:4321"
    assert env["ANTHROPIC_AUTH_TOKEN"] == "sk-local"
    assert env["ANTHROPIC_MODEL"] == env["CLAUDE_CODE_SUBAGENT_MODEL"] == "nvidia/modelo"
    assert env["CLAUDE_CONFIG_DIR"] == str(tmp_path / "config")
    assert env["PATH"] == "algo"
    assert base["ANTHROPIC_API_KEY"] == "sk-ant-de-verdad"  # no toca el original


def test_preparar_config_no_pisa_lo_existente(tmp_path):
    cfg = tmp_path / "config"
    lanzar.preparar_config(cfg)
    assert '"hasCompletedOnboarding": true' in (cfg / ".claude.json").read_text(encoding="utf-8")
    import json
    assert json.loads((cfg / "settings.json").read_text(encoding="utf-8"))["permissions"]["defaultMode"] == "default"
    (cfg / ".claude.json").write_text("{}", encoding="utf-8")
    lanzar.preparar_config(cfg)
    assert (cfg / ".claude.json").read_text(encoding="utf-8") == "{}"


def test_el_traductor_va_dentro_del_paquete():
    yaml = Path(nvidia.__file__).with_name("litellm.yaml").read_text(encoding="utf-8")
    assert "nvidia_nim/*" in yaml and "os.environ/NVIDIA_API_KEY" in yaml
