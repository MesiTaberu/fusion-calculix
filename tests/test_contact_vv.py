from src.contact_vv import deck, parse
import pytest


def test_deck():
    for method in ["MORTAR", "SURFACE TO SURFACE"]:
        inp = deck(method, True)
        assert inp.count("*STATIC") == 5 and inp.count("NLGEOM") == 5
        assert "TYPE=" + method in inp and "*FRICTION" in inp


def test_incomplete(tmp_path):
    (tmp_path / "main.dat").write_text("")
    with pytest.raises(ValueError):
        parse(tmp_path)
