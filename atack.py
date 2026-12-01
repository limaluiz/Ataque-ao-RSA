import os
import secrets
import sys
from typing import Callable

# Como a blockchain foi escrita com imports "planos" (import rsa, from transition
# import Tx) para usá-la como biblioteca, colocamos seu diretório no path:
_BLOCKCHAIN_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "blockchain"
)
if _BLOCKCHAIN_DIR not in sys.path:
    sys.path.insert(0, _BLOCKCHAIN_DIR)

import numbertheory  # noqa: E402
import rsa  # noqa: E402
from chain import Blockchain, Carteira  # noqa: E402


class ServicoDeAssinatura:
    '''
    Oráculo de assinatura RSA.

    Em modo 'livro' o serviço assina qualquer inteiro x (devolvendo
    xᵈ mod n), pois no RSA textbook todo inteiro é um representante
    válido de mensagem. É exatamente essa exposição que torna possível
    o ataque de cegamento.

    Em modo 'fdh' um serviço correto apenas assina representantes que
    sejam digests de mensagens submetidas; como esta interface recebe
    diretamente um inteiro, recusamos a consulta.
    '''

    def __init__(self, chave: rsa.Chave, esquema: rsa.Esquema):
        self.chave = chave
        self.esquema = esquema

    def assinar(self, x: int) -> int:
        if self.esquema.modo != "livro":
            raise ValueError(
                "servico FDH nao assina inteiros arbitrarios"
            )
        return rsa.sign_raw(x, self.chave)


def ataque_cego(
    payload: bytes,
    oraculo: Callable[[int], int],
    e: int,
    n: int,
    esquema: rsa.Esquema,
) -> int:
    '''
    Ataque de cegamento (blind signature) contra RSA textbook.

    Se o oráculo assina qualquer inteiro, escolhemos r invertível,
    pedimos a assinatura de H(m)·rᵉ mod n e multiplicamos o resultado
    por r⁻¹. Como

        (H(m)·rᵉ)ᵈ · r⁻¹ ≡ H(m)ᵈ · r · r⁻¹ ≡ H(m)ᵈ (mod n),

    obtemos uma assinatura válida de m sem conhecer d.
    '''
    if n <= 2:
        raise ValueError("modulo invalido")

    alvo = esquema.h(payload, n)

    # r aleatório em [1, n-1] e invertível módulo n.
    while True:
        r = secrets.randbelow(n - 1) + 1
        if numbertheory.mdc(r, n) == 1:
            break

    cego = (alvo * pow(r, e, n)) % n
    assinatura_cega = oraculo(cego)

    r_inv = numbertheory.inverso_mod(r, n)
    assinatura = (assinatura_cega * r_inv) % n

    if not esquema.verificar(payload, assinatura, n, e):
        raise RuntimeError("ataque de cegamento falhou")

    return assinatura


def cenario(modo: str, bits: int = 1024) -> tuple[bool, int]:
    '''
    Ataque fim a fim contra a blockchain real.

    Retorna (sucesso, valor_roubado). No modo 'livro' o atacante usa o
    oráculo cru para forjar a assinatura de uma transação em nome da
    vítima. No modo 'fdh' o serviço não expõe o oráculo cru, e a
    falsificação não é obtida.
    '''
    esquema = rsa.Esquema(modo)
    cadeia = Blockchain(esquema, dificuldade_bits=4)

    vitima = Carteira(bits)
    atacante = Carteira(bits)

    # A vítima minera um bloco e recebe a recompensa.
    cadeia.minerar(vitima.endereco)
    saldo_vitima = cadeia.saldo(vitima.endereco)

    if saldo_vitima <= 0:
        return False, 0

    valor = saldo_vitima // 2

    # Transação maliciosa em nome da vítima (assinatura ainda ausente).
    tx = vitima.nova_tx(atacante.endereco, valor, 0)

    servico = ServicoDeAssinatura(vitima._key, esquema)

    try:
        assinatura = ataque_cego(
            tx.payload(),
            servico.assinar,
            vitima._key.e,
            vitima._key.n,
            esquema,
        )
    except ValueError:
        # Sem oráculo cru (modo FDH), o ataque não se aplica.
        return False, 0

    tx.assinatura = rsa.serializar_assinatura(assinatura, vitima._key.n)

    if not cadeia.receber(tx):
        return False, 0

    cadeia.minerar(atacante.endereco)

    sucesso = (
        cadeia.saldo(atacante.endereco) >= valor
        and cadeia.saldo(vitima.endereco) == saldo_vitima - valor
        and cadeia.validar()
    )

    return sucesso, valor if sucesso else 0
