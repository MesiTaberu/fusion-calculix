import json
import subprocess

import pytest

from scripts import dispatch
from scripts.colab_guard import metrics


@pytest.mark.parametrize("value", [
    "[true,0,0]", "[0,0,null]", "[0,0,-1]", "[0,NaN,0]",
    "[0,0,0.5]", "[1e999,0,0]", "{}", '["0",0,0]', "[0,0]",
])
def test_invalid_usage(value):
    with pytest.raises(ValueError):
        metrics(value)


@pytest.mark.parametrize("initial,after,expected", [
    ([400.27,0,0], [400.26,0.1,1], ["new","exec","stop"]),
    ([400.27,0,0], [400.26,0.1,2], ["new","stop"]),
    ([400.27,0,0], None, []), ([0.0001,0,0], None, []),
    ([0,0.0001,0], None, []), ([0,0,1], None, []),
    ([0,0,0], [0,0.01,1], ["new","stop"]),
    ([0,0,0], [0,0,2], ["new","stop"]),
    ([0,0,0], [0,0,1], ["new","exec","stop"]),
])
def test_cpu_gate(tmp_path, monkeypatch, capsys, initial, after, expected):
    monkeypatch.setattr(dispatch.platform, "system", lambda: "Linux")
    monkeypatch.setattr(dispatch.shutil, "which", lambda _: "colab")
    summary = tmp_path / "summary"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    calls = []
    monkeypatch.setenv("COLAB_USE_PREPAID", "true" if after else "false")

    def cli(args, **kw):
        assert not {"--gpu","--tpu","--high-mem","pay"}.intersection(args)
        if "scripts/colab_usage.py" in args:
            value = initial if not calls else ([0,0,0] if calls[-1]=="stop" else after)
            output = json.dumps(value)
        else:
            calls.append(args[5])
            output = "FEM_CPU_OK"
        return subprocess.CompletedProcess(args, 0, output)

    monkeypatch.setattr(dispatch.subprocess, "run", cli)
    secret = json.dumps({"type":"authorized_user","refresh_token":"secret-example"})
    result = dispatch.colab(tmp_path, [], secret, True, "smoke")
    assert calls == expected
    assert bool(result) == (expected == ["new","stop"])
    assert "secret-example" not in (summary.read_text(encoding="utf8")+capsys.readouterr().out)
    assert "開始前" in summary.read_text(encoding="utf8")
