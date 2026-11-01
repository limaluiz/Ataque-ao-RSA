# from rsa import Chave, Esquema
import hashlib


def hash(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def merkle_root(leaves: list[bytes]) -> list[bytes]:
    """
    Um algoritmo que estrutura uma lista de dados em uma arvore de Merkle.
    """
    level = []
    for leave in leaves:
        level.append(hash(f"{leave}\x00{leave}".encode("utf-8")))

    while len(level) > 1:
        if not len(level) % 2:
            level.append(level[-1])
        level = [hash(f"{level[i]}\x00{level[i + 1]}".encode("utf-8"))
                 for i in range(0, len(level) - 1, 2)]
    return level[0]


STAND_LENGTH = 20
BYTEORER = "big"


def endereco_de(n: int, e: int) -> bytes:
    """
    Compressão das chaves públicas
    """
    # Tamanho minimo de bytes que possam representar n
    tam_n = (n.bit_length() + 7) // 8

    data = n.to_bytes(tam_n, BYTEORER) + e.to_bytes(4, BYTEORER)
    return hashlib.sha256(data).digest()[:STAND_LENGTH]


class Tx:
    de_n: int
    de_e: int
    para: bytes
    valor: int
    contador: int
    assinatura: int | None = None

    def payload(self) -> bytes:
        """
        Serializa os campos da classe retornando uma sequencia de bytes únicas. 
        *Campos utilizados*
        - de_n
        - de_e
        - para
        - valor
        """

        pass  # bytes que são assinados/verificados

    def id(self) -> bytes:
        pass  # hash da tx, folha do Merkle

    # def assinar(self, chave: Chave, esquema: Esquema) -> None:
    #     pass
    #
    # def verificar(self, esquema: Esquema) -> bool:
    #     pass


class Carteira:
    def __init__(self, bits: int = 1024):
        pass

    @classmethod
    def new_init(cls, bits: int = 1024):
        pass

    @property
    def endereco(self) -> bytes:
        pass

    def nova_tx(self, para: bytes, valor: int, contador: int) -> Tx:
        pass

    # def assinar_tx(self, tx: Tx, esquema: Esquema) -> None:
        # pass


class Block:
    indice: int
    prev: bytes
    timestamp: float
    alvo: int
    txs: list[Tx]
    nonce: int = 0

    def merkle(self) -> bytes:
        pass

    def hash(self) -> bytes:
        pass

    def minerar(self) -> None:
        pass  # incrementa nonce até hash() < alvo


class Estado:
    def __init__(self):
        pass

    def saldo(self, endereco: bytes) -> int:
        pass

    def contador(self, endereco: bytes) -> int:
        pass

    # def aplicar(self, tx: Tx, esquema: Esquema) -> None:
    #     pass  # ValueError se inválida


# class Blockchain:
#     def __init__(self, esquema: Esquema, dificuldade_bits: int = 16):
#         pass
#
#     def genesis(self) -> Block:
#         pass
#
#     def receber(self, tx: Tx) -> bool:
#         pass  # entra na mempool se válida
#
#     def minerar(self, recompensa_para: bytes) -> Block:
#         pass
#
#     def saldo(self, endereco: bytes) -> int:
#         pass
#
#     def validar(self) -> bool:
#         pass
#
#
# def validar_cadeia(blocos: list[Block], esquema: Esquema) -> bool:
    # pass

