from transition import Tx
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

    def merkle(self) -> bytes:
        txID_list = [tx.id() for tx in self.txs]

        return utils.merkle_root(txID_list)

    def hash(self) -> bytes:
        """
        Calcula o hash o cabeçalho do bloco
        """

        fields = {
            "index": self.indice,
            "prev": self.prev.hex(),
            "timestamp": self.timestamp,
            "alvo": self.alvo,
            "merkle_root_hash": self.merkle().hex(),
            "nonce": self.nonce,
            "recompensa_para": self.recompensa_para.hex(),
            "recompensa_valor": self.recompensa_valor
        }
        bytes_sqn = json.dumps(fields, sort_keys=True, separators=(',', ':')).encode("utf-8")
        return utils.hash_sha256(bytes_sqn)

    def minerar(self) -> None:
        """
        Calcula um valor para nonce que satisfaça a prova de trabalho
        """
        while True:
            self.nonce += 1
            hash_value = int.from_bytes(self.hash(), utils.BYTEORDER)

            if hash_value < self.alvo:
                return


