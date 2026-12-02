"""
A estrutura do bloco armazena um lote de transações e um cabeçalho.
Todas as transações são representadas por um único hash calculado através de uma árvore de Merkle.

O cabeçalho armazena informações como:
    - indice: posição na cadeia
    - prev: hash do bloco anterior
    - timestamp: momento de criação do bloco
    - alvo: limite da prova de trabalho
    - raiz_merkle: hash que resume todas as transações do bloco
    - nonce: número variado até o hash ficar abaixo do alvo
    - recompensa_para, recompensa_valor: quem recebe a recompensa do bloco e quanto

*Prova de trabalho*: dada uma função de hash e um alvo, a prova de trabalho verifica a condição

    hash(header || nonce) < alvo

A partir dessa condição, a cadeia determina se um bloco é válido ou não.

*Método minerar*: responsável por buscar um nonce que satisfaça a prova de trabalho.
"""

from .transition import Tx
import time
import utils
import json


class Block:

    def __init__(
        self,
        indice: int,
        prev: bytes,
        alvo: int,
        txs: list[Tx],
        nonce: int = 0,
        recompensa_para: bytes = b"",
        recompensa_valor: int = 0,
        timestamp: int | None = None
    ):

        if not utils.alvo_valido(alvo):
            raise ValueError("Alvo de mineracao invalido")

        self.indice = indice
        self.prev = prev
        self.timestamp = (
            int(time.time())
            if timestamp is None
            else timestamp
        )
        self.alvo = alvo
        self.txs = txs
        self.nonce = nonce

        self.recompensa_para = recompensa_para
        self.recompensa_valor = recompensa_valor

        # A raiz é calculada uma única vez e fica no cabeçalho.
        # validar_cadeia recalcula a partir de txs e compara.
        self.raiz_merkle = self.calcular_merkle()

    def calcular_merkle(self) -> bytes:
        """
        Calcula a raiz de Merkle a partir dos ids das transações atuais.
        """
        txID_list = [tx.id() for tx in self.txs]

        return utils.merkle_root(txID_list)

    def hash(self) -> bytes:
        """
        Calcula o hash do cabeçalho do bloco
        """

        fields = {
            "index": self.indice,
            "prev": self.prev.hex(),
            "timestamp": self.timestamp,
            "alvo": self.alvo,
            "merkle_root_hash": self.raiz_merkle.hex(),
            "nonce": self.nonce,
            "recompensa_para": self.recompensa_para.hex(),
            "recompensa_valor": self.recompensa_valor
        }
        bytes_sqn = json.dumps(fields, sort_keys=True, separators=(',', ':')).encode("utf-8")
        return utils.hash_sha256(bytes_sqn)

    def minerar(self) -> None:
        """
        Calcula um valor para nonce que satisfaça a prova de trabalho.
        Testa o nonce atual antes de incrementar (inclui nonce = 0).
        """
        while int.from_bytes(self.hash(), utils.BYTEORDER) >= self.alvo:
            self.nonce += 1
