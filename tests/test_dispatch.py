import json, subprocess, sys, zipfile
from pathlib import Path
import pytest
from scripts import dispatch as d


def test_selector():
    assert d.changed(["variants/flat/config/study.yaml"]) == "v02"
    assert d.changed(["variants/v03/cad/stand.step"]) == "v03"
    assert d.changed(["variants/v03/cad/stand.step", "config/extra.yaml"]) == "all"


def test_custom(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["dispatch", "--loadcases", "lc03, LC04,LC04"])
    assert d.request()["loadcases"] == "LC03,LC04"
    monkeypatch.setattr(sys, "argv", ["dispatch", "--loadcases", "LC04;echo"])
    with pytest.raises(ValueError):
        d.request()


def test_ci_no_secrets(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv(
        "REQUEST",
        json.dumps(dict(backend="colab", loadcases="custom", custom="LC05,LC06")),
    )
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    monkeypatch.setenv("COLAB_ADC_JSON", "malformed")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary"))
    monkeypatch.setattr(sys, "argv", ["dispatch", "--ci"])

    def fallback(args, **kw):
        assert kw["env"]["FEM_BACKEND"] == "github"
        assert "COLAB_ADC_JSON" not in kw["env"]
        assert "LC05,LC06" in args
        Path("out").mkdir()

    monkeypatch.setattr(d.subprocess, "run", fallback)
    d.main()
    assert json.loads(Path("out/backend.json").read_text())["actual"] == "github"


def test_release_on_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(d.platform, "system", lambda: "Linux")
    monkeypatch.setattr(d.shutil, "which", lambda _: "colab")
    calls = []

    def cli(args, **kw):
        calls.append(args)
        if "scripts/colab_usage.py" in args:
            active = int(any("new" in a for a in calls) and not any("stop" in a for a in calls))
            return subprocess.CompletedProcess(args, 0, json.dumps([0, 0, active]))
        if "exec" in args:
            raise subprocess.TimeoutExpired(args, 1)
        return subprocess.CompletedProcess(args, 0, "")

    monkeypatch.setattr(d.subprocess, "run", cli)
    assert "solve" in d.colab(tmp_path, [], "", False)
    assert "stop" in calls[-2]
    assert all("--gpu" not in args and "--high-mem" not in args for args in calls)
    with zipfile.ZipFile(tmp_path / "job.zip") as z:
        assert "src/mesh.py" in z.namelist()
        assert not any(
            k.startswith(("tools/", "out/", ".")) or "adc.json" in k
            for k in z.namelist()
        )
