

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _ciclo_sem_manual_real(monkeypatch, tmp_path):
    """Os testes do ciclo não leem manual/ do repositório (que ganha dados reais a cada edição)."""
    from raiox_pessoas import ciclo

    original = ciclo.rodar

    def rodar(cliente, mes, cfg, agora=None, pasta_manual=None, **kw):
        return original(cliente, mes, cfg, agora, pasta_manual=pasta_manual or tmp_path / "sem_manual", **kw)

    monkeypatch.setattr(ciclo, "rodar", rodar)
