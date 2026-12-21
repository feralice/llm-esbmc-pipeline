from research_pipeline.verification.esbmc_runner import default_esbmc


def test_env_wins_then_official_release_then_master(tmp_path):
    assert default_esbmc({"LLM_ESBMC": "/x/esbmc"}, tmp_path) == "/x/esbmc"
    assert default_esbmc({}, tmp_path) == str(tmp_path / "esbmc-master" / "esbmc.sh")
    (tmp_path / "esbmc-oficial-v8.8").mkdir()
    (tmp_path / "esbmc-oficial-v8.8" / "esbmc.sh").write_text("#!/bin/sh\n")
    assert default_esbmc({}, tmp_path) == str(tmp_path / "esbmc-oficial-v8.8" / "esbmc.sh")


def test_falls_back_to_esbmc_on_path_when_wrappers_are_absent(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    esbmc = bin_dir / "esbmc"
    esbmc.write_text("#!/bin/sh\n")
    esbmc.chmod(0o755)
    assert default_esbmc({"PATH": str(bin_dir)}, tmp_path) == str(esbmc)
