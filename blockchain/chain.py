import rsa
import utils
from transition import Tx
from state import Estado
from block import Block

RECOMPENSA_BLOCO = 50


# Carteira
class Carteira:
    def __init__(self, bits: int = 2048):
        self._key = rsa.keygen(bits)

    @property
    def endereco(self) -> bytes:
        return utils.endereco_de(self._key.n, self._key.e, utils.STAND_LENGTH)

    def nova_tx(self, para: bytes, valor: int, contador: int) -> Tx:
        return Tx(self._key.n, self._key.e, para, valor, contador)

    def assinar_tx(self, tx: Tx, esquema: rsa.Esquema) -> None:
        tx.assinar(self._key, esquema)


# Blockchain
class Blockchain:
    recompensa_para: bytes
    recompensa_valor: int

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
        Cria o bloco gênese.
        """
        first_block = Block(
            indice=0,
            prev=bytes(32),
            alvo=self.alvo,
            nonce=0,
            txs=[],
            recompensa_para=b"",
            recompensa_valor=0
        )

        first_block.minerar()

        return first_block

    def receber(self, tx: Tx) -> bool:
        """
        Recebe e verifica se uma certa transação pode entrar no mempool
        """

        if not tx.validar_formato():
            return False
        if not tx.verificar(self.esquema):
            return False

        # Impede transações duplicadas na mempool.
        tx_id = tx.id()

        if any(pendente.id() == tx_id for pendente in self.mempool):
            return False

        # Cria um estado temporário.
        estado_temporario = self.estado.copiar()
        try:
            # Reaplica as transações pendentes.
            for pendente in self.mempool:
                estado_temporario.aplicar(
                    pendente,
                    self.esquema
                )

            # Verifica a nova transação.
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
            recompensa_valor=RECOMPENSA_BLOCO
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

        # Remove da mempool as transações incluídas.
        ids_incluidos = {
            tx.id()
            for tx in transacoes_validas
        }
        self.mempool = [
            tx for tx in self.mempool
            if tx.id() not in ids_incluidos
        ]

        return novo_bloco

    def saldo(self, endereco: bytes) -> int:
        return self.estado.saldo(endereco)

    def validar(self) -> bool:
        """
        Verifica a validade da cadeia de blocos.
        """

        return validar_cadeia(
            self.blocos,
            self.esquema
        )


def validar_cadeia(blocos: list[Block], esquema: rsa.Esquema) -> bool:
    """
    Reconstrói e verifica a blockchain desde o bloco gênese.
    """

    if not blocos:
        return False

    estado = Estado()

    genesis = blocos[0]

    # Validação do bloco gênese

    if genesis.indice != 0:
        return False

    if genesis.prev != bytes(32):
        return False

    if genesis.txs:
        return False

    if genesis.recompensa_para != b"":
        return False

    if genesis.recompensa_valor != 0:
        return False

    if not utils.alvo_valido(genesis.alvo):
        return False

    if type(genesis.timestamp) is not int or genesis.timestamp < 0:
        return False

    if type(genesis.nonce) is not int or genesis.nonce < 0:
        return False

    genesis_hash = genesis.hash()

    if int.from_bytes(genesis_hash, utils.BYTEORDER) >= genesis.alvo:
        return False

    alvo_esperado = genesis.alvo

    # Validação dos demais blocos

    for i in range(1, len(blocos)):

        bloco = blocos[i]
        bloco_anterior = blocos[i - 1]

        # 1. Índice

        if bloco.indice != i:
            return False

        # 2. Encadeamento

        if bloco.prev != bloco_anterior.hash():
            return False

        # 3. Alvo de mineração

        if bloco.alvo != alvo_esperado:
            return False

        if not utils.alvo_valido(bloco.alvo):
            return False

        # 4. Timestamp e nonce

        if type(bloco.timestamp) is not int or bloco.timestamp < 0:
            return False

        if type(bloco.nonce) is not int or bloco.nonce < 0:
            return False

        # 5. Prova de trabalho

        valor_hash = int.from_bytes(
            bloco.hash(),
            utils.BYTEORDER
        )

        if valor_hash >= bloco.alvo:
            return False

        # 6. Validação das transações

        for tx in bloco.txs:

            try:
                estado.aplicar(tx, esquema)

            except (ValueError, TypeError):
                return False

        # 7. Validação da recompensa

        if bloco.recompensa_valor != RECOMPENSA_BLOCO:
            return False

        try:
            estado.aplicar_coinbase(
                bloco.recompensa_para,
                bloco.recompensa_valor
            )

        except (ValueError, TypeError):
            return False

    return True

