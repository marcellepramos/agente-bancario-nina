from decimal import Decimal

import pytest

import agente

SENHA = "987654"


@pytest.fixture(autouse=True)
def ambiente(tmp_path, monkeypatch):
    monkeypatch.setattr(agente, "CONTA_PATH", tmp_path / "conta.json")
    monkeypatch.setattr(agente, "LOG_PATH", tmp_path / "log.txt")
    monkeypatch.setattr(agente, "_chamadas", 0)
    monkeypatch.setenv("NUMBER_ACCOUNT", SENHA)
    monkeypatch.setattr(agente, "getpass", lambda *_: SENHA)
    monkeypatch.setattr("builtins.input", lambda *_: "s")


def saldo_atual():
    return Decimal(agente.carregar_conta()["saldo"])


def digitar(monkeypatch, *respostas):
    """Faz o getpass devolver uma sequência de senhas digitadas."""
    it = iter(respostas)
    monkeypatch.setattr(agente, "getpass", lambda *_: next(it))


@pytest.mark.parametrize("v", ["0", "-5", "abc", "NaN", "Infinity", "10.999", "", "1e999"])
def test_valores_invalidos(v):
    with pytest.raises(ValueError):
        agente.validar_valor(v)


def test_valor_valido():
    assert agente.validar_valor("10,50") == Decimal("10.50")


def test_saldo_inicial():
    assert saldo_atual() == Decimal("1000.00")


def test_deposito_ok_e_limite():
    assert "concluído" in agente.depositar("100")
    assert saldo_atual() == Decimal("1100.00")
    assert "recusada" in agente.depositar("5000.01")
    assert saldo_atual() == Decimal("1100.00")


def test_saque_limites():
    assert "recusada" in agente.sacar("500.01")
    assert "concluído" in agente.sacar("500")
    assert "concluído" in agente.sacar("500")
    agente._chamadas = 0
    agente.depositar("100")
    agente._chamadas = 0
    assert "limite diário" in agente.sacar("1")
    assert saldo_atual() == Decimal("100.00")


def test_saque_maior_que_saldo():
    agente.depositar("100")
    conta = agente.carregar_conta()
    conta["saldo"] = "50.00"
    agente.salvar_conta(conta)
    agente._chamadas = 0
    assert "insuficiente" in agente.sacar("60")


def test_limite_diario_persiste_no_arquivo():
    agente.sacar("500")
    agente._chamadas = 0
    # "reinício": estado vem só de conta.json
    assert agente.sacado_hoje(agente.carregar_conta()) == Decimal("500.00")


def test_confirmacao_negada(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda *_: "n")
    assert "cancelada" in agente.sacar("100")
    assert saldo_atual() == Decimal("1000.00")


def test_limite_de_3_tools():
    for _ in range(3):
        agente.saldo()
    assert agente.saldo() == agente.MSG_LIMITE_TOOLS


def test_extrato_ultimas_10():
    for _ in range(12):
        agente._chamadas = 0
        agente.depositar("1")
    agente._chamadas = 0
    assert len(agente.extrato().splitlines()) == 10


def test_log_registra_e_sem_pin():
    agente.depositar("10")
    agente._chamadas = 0
    agente.sacar("-1")
    texto = agente.LOG_PATH.read_text(encoding="utf-8")
    assert "APROVADA" in texto and "RECUSADA" in texto


def test_pin(monkeypatch):
    monkeypatch.setenv("BANK_PIN", "1234")
    respostas = iter(["0000", "1111", "1234"])
    monkeypatch.setattr(agente, "getpass", lambda *_: next(respostas))
    assert agente.pedir_pin() is True
    respostas = iter(["0000", "1111", "2222"])
    assert agente.pedir_pin() is False
    assert "1234" not in agente.LOG_PATH.read_text(encoding="utf-8")


# ---------- senha de confirmação (NUMBER_ACCOUNT) ----------
def test_senha_bloqueia_saldo(monkeypatch):
    digitar(monkeypatch, "1", "2", "3")
    assert agente.saldo() == agente.MSG_NAO_AUTORIZADO


def test_senha_bloqueia_extrato(monkeypatch):
    digitar(monkeypatch, "1", "2", "3")
    assert agente.extrato() == agente.MSG_NAO_AUTORIZADO


def test_senha_bloqueia_saque_sem_mexer_no_saldo(monkeypatch):
    digitar(monkeypatch, "1", "2", "3")
    assert agente.sacar("100") == agente.MSG_NAO_AUTORIZADO
    assert saldo_atual() == Decimal("1000.00")


def test_senha_bloqueia_deposito_sem_mexer_no_saldo(monkeypatch):
    digitar(monkeypatch, "1", "2", "3")
    assert agente.depositar("100") == agente.MSG_NAO_AUTORIZADO
    assert saldo_atual() == Decimal("1000.00")


def test_senha_aceita_na_terceira_tentativa(monkeypatch):
    digitar(monkeypatch, "errada", "errada", SENHA)
    assert agente.saldo().startswith("Saldo atual")


def test_senha_pedida_em_cada_operacao(monkeypatch):
    pedidos = []

    def fake(*_):
        pedidos.append(1)
        return SENHA

    monkeypatch.setattr(agente, "getpass", fake)
    agente.saldo()
    agente._chamadas = 0
    agente.saldo()
    assert len(pedidos) == 2


def test_sem_senha_configurada(monkeypatch):
    monkeypatch.delenv("NUMBER_ACCOUNT", raising=False)
    assert agente.sacar("10") == agente.MSG_NAO_AUTORIZADO
    assert saldo_atual() == Decimal("1000.00")


def test_senha_nao_aparece_no_log_nem_na_resposta(monkeypatch):
    digitar(monkeypatch, "errada", SENHA)
    resposta = agente.saldo()
    texto = agente.LOG_PATH.read_text(encoding="utf-8")
    assert SENHA not in texto
    assert SENHA not in resposta
    assert SENHA not in agente.MSG_NAO_AUTORIZADO
    assert SENHA not in agente.SYSTEM_PROMPT
