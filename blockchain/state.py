"""
O Estado representa o resultado das transações já aplicadas. Ele armazena duas informações:
    - saldos: quanto cada endereço possui;
    - contadores: quantas transações cada endereço já realizou.

Para cada transação, o método aplicar valida o formato, a assinatura, o contador e o saldo do remetente,
e só após isso a transação é aplicada.
"""

from .transition import Tx
import rsa
import utils


class Estado:
    def __init__(self):
        self._saldos: dict[bytes, int] = {}
        self._contadores: dict[bytes, int] = {}

    def saldo(self, endereco: bytes) -> int:
        return self._saldos.get(endereco, 0)

    def contador(self, endereco: bytes) -> int:
        return self._contadores.get(endereco, 0)

    def aplicar(self, tx: Tx, esquema: rsa.Esquema) -> None:
        """
        Aplica a transação tx, mediante validação
        """
        if not tx.validar_formato():
            raise ValueError("Formato da transação invalido")

        if not tx.verificar(esquema):
            raise ValueError("Assinatura invalida")

        sender_address = utils.endereco_de(tx.de_n, tx.de_e)

        if tx.contador != self.contador(sender_address):
            raise ValueError("Contador invalido")

        if self.saldo(sender_address) < tx.valor:
            raise ValueError("saldo insuficiente")

        self._saldos[sender_address] = self.saldo(sender_address) - tx.valor
        self._saldos[tx.para] = self.saldo(tx.para) + tx.valor
        self._contadores[sender_address] = self.contador(sender_address) + 1

    def aplicar_coinbase(self, para: bytes, valor: int) -> None:
        """
        Constrói novas moedas para o minerador
        """
        if not isinstance(para, bytes) or len(para) != utils.STAND_LENGTH:
            raise ValueError("Endereco de recompensa invalido")

        if type(valor) is not int or valor <= 0:
            raise ValueError("Valor de recompensa invalido")

        self._saldos[para] = self.saldo(para) + valor

    def __eq__(self, outro: object) -> bool:
        """
        Dois estados são iguais se têm os mesmos saldos e contadores.
        """
        if not isinstance(outro, Estado):
            return NotImplemented

        return (
            self._saldos == outro._saldos and self._contadores == outro._contadores
        )

    def copiar(self):
        """
        Retorna uma cópia independente do estado atual.
        """

        novo = Estado()

        novo._saldos = self._saldos.copy()
        novo._contadores = self._contadores.copy()

        return novo
