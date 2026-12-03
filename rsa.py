import hashlib
from dataclasses import dataclass

import numbertheory


@dataclass
class Chave:
    n: int
    e: int
    d: int | None = None      # None numa chave "só verificação"
    p: int | None = None      # guardados para CRT e para o Bellcore
    q: int | None = None


def keygen(bits: int = 1024, e: int = 65537) -> Chave:
    '''
    Gera uma chave RSA com módulo de aproximadamente `bits` bits.

    p e q têm metade dos bits cada, são primos distintos e satisfazem
    mdc(e, phi(n)) = 1, de modo que d = e⁻¹ mod phi(n) existe.
    '''
    if bits < 16:
        raise ValueError("bits insuficientes para uma chave RSA")
    if e <= 1:
        raise ValueError("expoente publico invalido")

    bits_p = bits // 2
    bits_q = bits - bits_p

    while True:
        p = numbertheory.gerar_primo(bits_p)
        q = numbertheory.gerar_primo(bits_q)

        if p == q:
            continue

        n = p * q
        phi = (p - 1) * (q - 1)

        if numbertheory.mdc(e, phi) != 1:
            continue

        d = numbertheory.inverso_mod(e, phi)

        if d == 0:
            continue

        return Chave(n=n, e=e, d=d, p=p, q=q)


def chave_publica(chave: Chave) -> Chave:
    '''
    Cópia da chave contendo apenas (n, e), sem d, p, q.
    '''
    return Chave(n=chave.n, e=chave.e)


def fdh(msg: bytes, n: int) -> int:
    '''
    Full-Domain Hash determinístico: expande SHA-256 até cobrir o
    tamanho de n e reduz o resultado para [0, n).
    '''
    if n <= 0:
        raise ValueError("modulo invalido")
    if n == 1:
        return 0

    tamanho = (n.bit_length() + 7) // 8
    saida = bytearray()
    contador = 0

    while len(saida) < tamanho:
        bloco = hashlib.sha256(
            b"FDH\x00" + contador.to_bytes(4, "big") + msg
        ).digest()
        saida.extend(bloco)
        contador += 1

    return int.from_bytes(bytes(saida[:tamanho]), "big") % n


def h(msg: bytes, n: int, modo: str = 'fdh') -> int:
    '''
    Mapeia uma mensagem para um representante em (Z/nZ).

    - 'livro': RSA textbook, o próprio inteiro da mensagem (mod n);
    - 'fdh'/'fdhl': full-domain hash.
    '''
    if n <= 0:
        raise ValueError("modulo invalido")

    if modo == 'livro':
        return int.from_bytes(msg, "big") % n

    if modo in ('fdh', 'fdhl'):
        return fdh(msg, n)

    raise ValueError(f"modo de hash desconhecido: {modo!r}")


def serializar_assinatura(s: int, n: int) -> bytes:
    '''
    Converte a assinatura inteira para bytes com o tamanho do módulo.
    A camada de blockchain (Tx) exige que assinaturas sejam bytes.
    '''
    if s < 0:
        raise ValueError("assinatura negativa")

    tamanho = max(1, (n.bit_length() + 7) // 8)
    return s.to_bytes(tamanho, "big")


def desserializar_assinatura(assinatura: bytes | bytearray | int) -> int:
    if isinstance(assinatura, int):
        return assinatura
    if isinstance(assinatura, (bytes, bytearray)):
        return int.from_bytes(assinatura, "big")
    raise TypeError("assinatura deve ser int ou bytes")


def sign(msg: bytes, chave: Chave, modo: str = 'fdh') -> int:
    '''
    Assinatura RSA: H(msg)ᵈ mod n. Devolve o inteiro da assinatura.
    '''
    if chave.d is None:
        raise ValueError("chave sem expoente privado")

    m = h(msg, chave.n, modo)
    return pow(m, chave.d, chave.n)


def sign_crt(
    msg: bytes,
    chave: Chave,
    modo: str = 'fdh',
    falha: bool = False
) -> int:
    '''
    Assinatura usando o Teorema Chinês dos Restos.

    Calcula s_p = m^{d mod (p-1)} mod p e s_q = m^{d mod (q-1)} mod q
    e recombina via TCR. Se `falha=True`, corrompe s_p, simulando uma
    falha de hardware (ataque de Bellcore).
    '''
    if chave.d is None or chave.p is None or chave.q is None:
        raise ValueError("chave sem fatores para assinatura CRT")

    p, q, d = chave.p, chave.q, chave.d
    m = h(msg, chave.n, modo)

    dp = d % (p - 1)
    dq = d % (q - 1)

    sp = pow(m, dp, p)
    sq = pow(m, dq, q)

    if falha:
        # Erro em um único ramo: válido módulo q, inválido módulo p.
        sp = (sp + 1) % p

    q_inv = numbertheory.inverso_mod(q % p, p)
    k = (q_inv * (sp - sq)) % p

    return (sq + k * q) % chave.n


def sign_raw(x: int, chave: Chave) -> int:
    '''
    xᵈ mod n, sem hash — é o que o oráculo expõe.
    '''
    if chave.d is None:
        raise ValueError("chave sem expoente privado")

    return pow(x % chave.n, chave.d, chave.n)


def verify(msg: bytes, s: int, n: int, e: int, modo: str = 'fdh') -> bool: # Verifica se o processo funcionou corretamente, se a assinatura é válida
    '''
    Verifica se sᵉ = H(msg) (mod n). 
    '''
    if n <= 0 or e <= 0:
        return False

    s = desserializar_assinatura(s)

    if s < 0 or s >= n:
        return False

    m = h(msg, n, modo)
    return pow(s, e, n) == m


class Esquema:
    def __init__(self, modo: str = 'fdh'):
        if modo not in ('livro', 'fdh', 'fdhl'):
            raise ValueError(f"modo desconhecido: {modo!r}")
        self.modo = modo

    def h(self, msg: bytes, n: int) -> int:
        return h(msg, n, self.modo)

    def assinar(self, msg: bytes, chave: Chave) -> bytes:
        # Tx.assinatura é armazenada como bytes pela blockchain.
        s = sign(msg, chave, self.modo)
        return serializar_assinatura(s, chave.n)

    def verificar(self, msg: bytes, s: int | bytes, n: int, e: int) -> bool:
        return verify(msg, s, n, e, self.modo)
