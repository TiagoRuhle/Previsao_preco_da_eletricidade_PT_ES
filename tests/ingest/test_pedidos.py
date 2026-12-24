import pytest
import requests

from src.ingest.pedidos import com_tentativas


def erro_http(codigo):
    """Cria um erro HTTP falso com o código indicado."""
    resposta = requests.Response()
    resposta.status_code = codigo
    return requests.exceptions.HTTPError(response=resposta)


def funcao_que_falha(vezes, codigo=599):
    """Devolve uma função que falha `vezes` vezes e depois devolve 'ok'.
    Conta quantas vezes foi chamada em `chamadas`."""
    chamadas = []

    def funcao():
        chamadas.append(1)
        if len(chamadas) <= vezes:
            raise erro_http(codigo)
        return "ok"

    return funcao, chamadas


def test_tentativas_sucesso_a_primeira():
    esperas = []
    funcao, chamadas = funcao_que_falha(0)
    resultado = com_tentativas(funcao, dormir=esperas.append)
    assert resultado == "ok"
    assert len(chamadas) == 1
    assert esperas == []  # não houve espera, porque não houve falha


def test_tentativas_recupera_de_erro_do_servidor():
    esperas = []
    funcao, chamadas = funcao_que_falha(2)
    resultado = com_tentativas(funcao, dormir=esperas.append)
    assert resultado == "ok"
    assert len(chamadas) == 3
    assert esperas == [10, 20]


def test_tentativas_desiste_ao_fim():
    esperas = []
    funcao, chamadas = funcao_que_falha(10)
    with pytest.raises(requests.exceptions.HTTPError):
        com_tentativas(funcao, dormir=esperas.append)
    assert len(chamadas) == 4
    assert esperas == [10, 20, 40]  # sem uma quarta espera depois da última tentativa


def test_tentativas_nao_repete_erro_do_cliente():
    esperas = []
    funcao, chamadas = funcao_que_falha(10, codigo=401)
    with pytest.raises(requests.exceptions.HTTPError) as info:
        com_tentativas(funcao, dormir=esperas.append)
    assert info.value.response.status_code == 401
    assert len(chamadas) == 1
    assert esperas == []
