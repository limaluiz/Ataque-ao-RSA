import secrets
from typing import Callable

import numbertheory
import rsa
from blockchain.chain import Blockchain, Carteira



class ConsultaRecusada(Exception):
    '''O serviço de assinatura recusou a consulta por política.'''


class AtaqueFalhou(Exception):
    '''A assinatura obtida após desfazer o cegamento não verifica.'''


class ServicoDeAssinatura:
    '''
    Oráculo de assinatura RSA, idêntico nos dois modos.

    O serviço recebe um documento (bytes), calcula o representante
    rep = H(documento) mod n pelo esquema e devolve repᵈ mod n. A única
    diferença entre 'livro' e 'fdh' é a função H usada pelo esquema.
   '''

    def __init__(self, chave: rsa.Chave, esquema: rsa.Esquema):
        self.chave = chave
        self.esquema = esquema
        self.proibidos: set[int] = set()   # representantes recusados
        self.consultas: list[int] = []     # representantes assinados

    def proibir(self, msg: bytes) -> None:
        '''
        Proíbe a assinatura de msg. Guardamos o representante, e não os
        bytes, porque é ele que o serviço eleva a d.
        '''
        self.proibidos.add(self.esquema.h(msg, self.chave.n))

    def assinar(self, documento: bytes) -> int:
        rep = self.esquema.h(documento, self.chave.n)

        if rep in self.proibidos:
            raise ConsultaRecusada("representante proibido pela politica")

        self.consultas.append(rep)
        return rsa.sign_raw(rep, self.chave)


def ataque_cego(
    payload: bytes,
    oraculo: Callable[[bytes], int],
    e: int,
    n: int,
    esquema: rsa.Esquema,
) -> int:
    '''
    Ataque de cegamento (blind signature) contra RSA textbook.

    Escolhemos r invertível, enviamos ao oráculo o documento cujos bytes
    representam c = H(m).rᵉ mod n e multiplicamos a resposta por r⁻¹.

    - Modo 'livro': H(bytes(c)) = c, logo a resposta é cᵈ e
          (H(m).rᵉ)ᵈ . r⁻¹ = H(m)ᵈ . r . r⁻¹ = H(m)ᵈ (mod n).
    - Modo 'fdh': a resposta é H(bytes(c))ᵈ, que só daria H(m)ᵈ se
      H(bytes(c)) = H(m).rᵉ — o que exigiria inverter H.

    Levanta AtaqueFalhou se a assinatura final não verificar.
    '''
    if n <= 2:
        raise ValueError("modulo invalido")

    alvo = esquema.h(payload, n)

    # r em [2, n-1] e invertível. Com mdc(e, phi(n)) = 1, x ↦ xᵉ é bijeção
    # de (Z/nZ)*, então rᵉ = 1 só para r = 1: nesse caso c = H(m) e o
    # serviço recusaria a consulta.
    while True:
        r = secrets.randbelow(n - 2) + 2
        if numbertheory.mdc(r, n) == 1:
            break

    cego = (alvo * pow(r, e, n)) % n

    # Tamanho fixo de n: no modo 'livro', H(documento) = cego exatamente.
    tamanho = (n.bit_length() + 7) // 8
    assinatura_cega = oraculo(cego.to_bytes(tamanho, "big"))

    r_inv = numbertheory.inverso_mod(r, n)
    assinatura = (assinatura_cega * r_inv) % n

    if not esquema.verificar(payload, assinatura, n, e):
        raise AtaqueFalhou("assinatura desblindada nao verifica")

    return assinatura


def cenario(modo: str, bits: int = 1024) -> tuple[bool, int]:
    '''
    Ataque fim a fim contra a blockchain real.

    Retorna (sucesso, valor_roubado). O serviço da vítima proíbe a
    transação maliciosa, de modo que o pedido direto é recusado e o
    atacante precisa do cegamento. No modo 'livro' a falsificação é
    obtida; no modo 'fdh' o mesmo serviço, com o mesmo código, devolve
    uma assinatura inútil e o ataque falha.
    '''
    esquema = rsa.Esquema(modo)
    cadeia = Blockchain(esquema, dificuldade_bits=4)

    vitima = Carteira(bits)
    atacante = Carteira(bits)
    minerador = Carteira(bits)  # terceiro: o atacante não recebe recompensa

    # A vítima minera um bloco e recebe a recompensa.
    cadeia.minerar(vitima.endereco)
    saldo_vitima = cadeia.saldo(vitima.endereco)

    if saldo_vitima <= 0:
        return False, 0

    valor = saldo_vitima // 2

    # Transação maliciosa em nome da vítima (assinatura ainda ausente).
    tx = vitima.nova_tx(atacante.endereco, valor, 0)

    servico = ServicoDeAssinatura(vitima._key, esquema)
    servico.proibir(tx.payload())

    try:
        assinatura = ataque_cego(
            tx.payload(),
            servico.assinar,
            vitima._key.e,
            vitima._key.n,
            esquema,
        )
    except (ConsultaRecusada, AtaqueFalhou):
        return False, 0

    # Condição do jogo EUF-CMA: o alvo nunca foi assinado diretamente.
    alvo = esquema.h(tx.payload(), vitima._key.n)
    if alvo in servico.consultas:
        return False, 0

    tx.assinatura = rsa.serializar_assinatura(assinatura, vitima._key.n)

    if not cadeia.receber(tx):
        return False, 0

    cadeia.minerar(minerador.endereco)

    sucesso = (
        cadeia.saldo(atacante.endereco) == valor
        and cadeia.saldo(vitima.endereco) == saldo_vitima - valor
        and any(t.id() == tx.id() for t in cadeia.blocos[-1].txs)
        and cadeia.validar()
    )

    return sucesso, valor if sucesso else 0
