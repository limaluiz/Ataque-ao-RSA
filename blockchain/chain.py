"""
A classe Blockchain representa um único nó, sem rede.
Ela guarda:
    - a lista de blocos
    - o alvo
    - a mempool (transações pendentes)
    - o estado atual
    - o esquema

*Método minerar*: a ação principal da blockchain. Essa função
    - Aplica as transações da mempool, em ordem, sobre uma cópia do estado, mantendo as que passam nas verificações.
    - Após isso, constrói um bloco com o cabeçalho correspondente e calcula a prova de trabalho (Block.minerar()).
    - Por fim, credita a recompensa ao minerador, acrescenta o bloco, adota o novo estado e esvazia a mempool.
"""
import time
import rsa
import utils

from .transition import Tx
from .state import Estado
from .block import Block

RECOMPENSA_BLOCO = 50


class CadeiaInvalida(Exception):
    """
    Lançada por validar_cadeia, indicando o bloco e a verificação que falhou.
    """

    def __init__(self, indice: int, motivo: str):
        super().__init__(f"bloco {indice}: {motivo}")
        self.indice = indice
        self.motivo = motivo


# Carteira
class Carteira:
    def __init__(self, bits: int = 1024):
        self._key = rsa.keygen(bits)

    @property
    def endereco(self) -> bytes:
        return utils.endereco_de(self._key.n, self._key.e)

    def nova_tx(self, para: bytes, valor: int, contador: int) -> Tx:
        return Tx(self._key.n, self._key.e, para, valor, contador)

    def assinar_tx(self, tx: Tx, esquema: rsa.Esquema) -> None:
        tx.assinar(self._key, esquema)


# Blockchain
class Blockchain:

    def __init__(self, esquema: rsa.Esquema, dificuldade_bits: int = 16):
        if type(dificuldade_bits) is not int or not (
            0 <= dificuldade_bits <= 256
        ):
            raise ValueError("Dificuldade invalida")

        self.esquema = esquema
        self.alvo = 2**(256 - dificuldade_bits)
        self.blocos = [self.genesis()]
        self.estado = Estado()
        self.mempool: list[Tx] = []

    def genesis(self) -> Block:
        """
        Cria o bloco gênese. O timestamp é fixo (0) para que o gênese
        seja o mesmo em toda instância.
        """
        first_block = Block(
            indice=0,
            prev=bytes(32),
            alvo=self.alvo,
            nonce=0,
            txs=[],
            recompensa_para=b"",
            recompensa_valor=0,
            timestamp=0
        )

        first_block.minerar()

        return first_block

    def proximo_contador(self, endereco: bytes) -> int:
        """
        Contador que a próxima transação de `endereco` deve usar:
        contador no estado + transações dele ainda pendentes na mempool.
        """
        pendentes = sum(
            1 for tx in self.mempool
            if utils.endereco_de(tx.de_n, tx.de_e) == endereco
        )
        return self.estado.contador(endereco) + pendentes

    def receber(self, tx: Tx) -> bool:
        """
        Recebe e verifica se uma certa transação pode entrar no mempool
        """

        if not tx.verificar(self.esquema):
            return False

        tx_id = tx.id()

        if any(pendente.id() == tx_id for pendente in self.mempool):
            return False

        estado_temporario = self.estado.copiar()
        try:
            for pendente in self.mempool:
                estado_temporario.aplicar(
                    pendente,
                    self.esquema
                )

            estado_temporario.aplicar(
                tx,
                self.esquema
            )

        except ValueError:
            return False

        self.mempool.append(tx)
        return True

    def minerar(self, recompensa_para: bytes) -> Block:
        """
        Cria um bloco contendo as transações da mempool,
        realiza a prova de trabalho e atualiza o estado.
        """

        if not isinstance(recompensa_para, bytes):
            raise ValueError("Endereco de recompensa invalido")

        if len(recompensa_para) != utils.STAND_LENGTH:
            raise ValueError("Endereco de recompensa invalido")

        estado_temporario = self.estado.copiar()
        transacoes_validas = []

        # Aplica as transações pendentes em ordem.
        for tx in self.mempool:
            try:
                estado_temporario.aplicar(
                    tx,
                    self.esquema
                )
                transacoes_validas.append(tx)
            except ValueError:
                continue

        # Cria o novo bloco.
        ultimo_bloco = self.blocos[-1]

        novo_bloco = Block(
            indice=ultimo_bloco.indice + 1,
            prev=ultimo_bloco.hash(),
            alvo=self.alvo,
            txs=transacoes_validas,
            recompensa_para=recompensa_para,
            recompensa_valor=RECOMPENSA_BLOCO,
            # Nunca anterior ao bloco anterior.
            timestamp=max(ultimo_bloco.timestamp, int(time.time()))
        )

        # Executa a mineração.
        novo_bloco.minerar()

        estado_temporario.aplicar_coinbase(
            recompensa_para,
            RECOMPENSA_BLOCO
        )

        # Atualiza a blockchain.
        self.blocos.append(novo_bloco)
        self.estado = estado_temporario

        # As válidas entraram no bloco; as que falharam são descartadas.
        self.mempool = []

        return novo_bloco

    def saldo(self, endereco: bytes) -> int:
        return self.estado.saldo(endereco)

    def validar(self) -> bool:
        """
        Verifica a validade da cadeia de blocos e se o estado atual
        coincide com o estado reconstruído desde o gênese.
        Para saber o motivo de uma falha, chame validar_cadeia diretamente.
        """

        try:
            estado = validar_cadeia(
                self.blocos,
                self.esquema,
                self.alvo
            )
        except CadeiaInvalida:
            return False

        return estado == self.estado


def validar_cadeia(
    blocos: list[Block], esquema: rsa.Esquema, alvo_esperado: int
) -> Estado:
    """
    Reconstrói e verifica a blockchain desde o bloco gênese.
    Todos os blocos devem usar o alvo_esperado (dificuldade da cadeia).
    Devolve o estado reconstruído; lança CadeiaInvalida na primeira falha.
    """

    if not blocos:
        raise CadeiaInvalida(0, "cadeia vazia")

    estado = Estado()

    genesis = blocos[0]

    # Validação do bloco gênese
    if genesis.indice != 0:
        raise CadeiaInvalida(0, "indice")

    if genesis.prev != bytes(32):
        raise CadeiaInvalida(0, "encadeamento")

    if genesis.txs:
        raise CadeiaInvalida(0, "genese com transacoes")

    if genesis.recompensa_para != b"" or genesis.recompensa_valor != 0:
        raise CadeiaInvalida(0, "genese com recompensa")

    if genesis.alvo != alvo_esperado or not utils.alvo_valido(genesis.alvo):
        raise CadeiaInvalida(0, "alvo")

    if type(genesis.timestamp) is not int or genesis.timestamp < 0:
        raise CadeiaInvalida(0, "timestamp")

    if type(genesis.nonce) is not int or genesis.nonce < 0:
        raise CadeiaInvalida(0, "nonce")

    if genesis.raiz_merkle != utils.merkle_root([]):
        raise CadeiaInvalida(0, "merkle")

    if int.from_bytes(genesis.hash(), utils.BYTEORDER) >= genesis.alvo:
        raise CadeiaInvalida(0, "prova de trabalho")

    for i in range(1, len(blocos)):

        bloco = blocos[i]
        bloco_anterior = blocos[i - 1]

        if bloco.indice != i:
            raise CadeiaInvalida(i, "indice")

        if bloco.prev != bloco_anterior.hash():
            raise CadeiaInvalida(i, "encadeamento")

        if bloco.alvo != alvo_esperado or not utils.alvo_valido(bloco.alvo):
            raise CadeiaInvalida(i, "alvo")

        if (type(bloco.timestamp) is not int
                or bloco.timestamp < bloco_anterior.timestamp):
            raise CadeiaInvalida(i, "timestamp")

        if type(bloco.nonce) is not int or bloco.nonce < 0:
            raise CadeiaInvalida(i, "nonce")

        raiz = utils.merkle_root([tx.id() for tx in bloco.txs])

        if bloco.raiz_merkle != raiz:
            raise CadeiaInvalida(i, "merkle")

        if int.from_bytes(bloco.hash(), utils.BYTEORDER) >= bloco.alvo:
            raise CadeiaInvalida(i, "prova de trabalho")

        for tx in bloco.txs:
            try:
                estado.aplicar(tx, esquema)
            except (ValueError, TypeError) as ex:
                raise CadeiaInvalida(i, str(ex)) from ex

        if bloco.recompensa_valor != RECOMPENSA_BLOCO:
            raise CadeiaInvalida(i, "valor da recompensa")

        try:
            estado.aplicar_coinbase(
                bloco.recompensa_para,
                bloco.recompensa_valor
            )
        except (ValueError, TypeError) as ex:
            raise CadeiaInvalida(i, str(ex)) from ex

    return estado
