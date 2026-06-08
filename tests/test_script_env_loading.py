from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_provider_touching_scripts_load_env_file_before_config():
    scripts = [
        ROOT / "scripts" / "check_audio.py",
        ROOT / "scripts" / "check_camera.py",
        ROOT / "scripts" / "check_tts.py",
    ]

    for script in scripts:
        source = script.read_text(encoding="utf-8")
        assert "from moss.utils.env import load_env_file" in source
        assert 'load_env_file(ROOT / ".env")' in source
        assert source.index('load_env_file(ROOT / ".env")') < source.index(
            "load_project_config("
        )


def test_main_entry_scripts_pass_env_path_to_run_dev():
    scripts = [
        ROOT / "scripts" / "run_dev.py",
    ]

    for script in scripts:
        source = script.read_text(encoding="utf-8")
        assert 'env_path=ROOT / ".env"' in source


def test_edge_entry_is_explicitly_disabled():
    source = (ROOT / "scripts" / "run_edge.py").read_text(encoding="utf-8")

    assert "edge 入口暂不实现" in source
    assert "run_dev(" not in source


def test_package_app_passes_env_path_to_run_dev():
    source = (ROOT / "moss" / "app.py").read_text(encoding="utf-8")

    assert 'env_path=root / ".env"' in source
