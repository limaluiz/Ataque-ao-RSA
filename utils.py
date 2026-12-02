import hashlib


STAND_LENGTH = 20
BYTEORDER = "big"


def hash_sha256(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def alvo_valido(alvo: int) -> bool:
    return type(alvo) is int and 0 < alvo <= 2**256


def endereco_de(n: int, e: int, tamanho: int = STAND_LENGTH) -> bytes:
    """
    Gera o endereço associado a uma chave pública RSA.

    `tamanho` é o número de bytes do endereço (padrão: STAND_LENGTH).
    O parâmetro opcional mantém compatibilidade com as duas formas de
    chamada usadas no projeto: `endereco_de(n, e)` em state.py e
    `endereco_de(n, e, STAND_LENGTH)` em chain.py.
    """

    if type(n) is not int or n <= 0:
        raise ValueError("Modulo RSA invalido")

    if type(e) is not int or e <= 0:
        raise ValueError("Expoente RSA invalido")

    if type(tamanho) is not int or not (1 <= tamanho <= 32):
        raise ValueError("Tamanho de endereco invalido")

    n_bytes = n.to_bytes((n.bit_length() + 7) // 8, BYTEORDER)
    e_bytes = e.to_bytes((e.bit_length() + 7) // 8, BYTEORDER)

    data = (
        len(n_bytes).to_bytes(4, BYTEORDER)
        + n_bytes
        + len(e_bytes).to_bytes(4, BYTEORDER)
        + e_bytes
    )

    return hash_sha256(data)[:tamanho]


def merkle_root(leaves: list[bytes]) -> bytes:
    """
    Constrói uma árvore de Merkle a partir de uma lista de dados.
    """

    if not leaves:
        return hashlib.sha256(b"").digest()

    level = [hash_sha256(b"\x00" + leaf) for leaf in leaves]

    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])

        level = [hash_sha256(b"\x01" + level[i] + level[i + 1])
                 for i in range(0, len(level), 2)]
    return level[0]
