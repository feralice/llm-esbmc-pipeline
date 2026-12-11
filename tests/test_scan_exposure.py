from research_pipeline.scan.exposure import ACTIVE, INTERNAL, LATENT, exposure, is_public, module_all


def test_public_by_name_without_all():
    assert is_public("read") and is_public("Codec.decode") and is_public("Codec.__init__")
    assert not is_public("_helper") and not is_public("Codec._parse") and not is_public("_Codec.decode")


def test_all_decides_when_the_module_has_one():
    exported = module_all('__all__ = ["Codec", "read"]\n')
    assert exported == {"Codec", "read"}
    assert is_public("Codec.decode", exported) and is_public("read", exported)
    assert not is_public("other", exported) and not is_public("Codec._parse", exported)


def test_all_that_is_not_a_literal_is_ignored():
    assert module_all("__all__ = names()\n") is None
    assert module_all("x = 1\n") is None
    assert module_all("def broken(:\n") is None


def test_exposure_values():
    assert exposure("read", 2) == ACTIVE
    assert exposure("read", 0) == LATENT
    assert exposure("_helper", 0) == INTERNAL
