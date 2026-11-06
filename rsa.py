from dataclasses import dataclass


@dataclass
class Chave:
    n: int
    e: int
    d: int | None = None      # None numa chave "só verificação"
    p: int | None = None      # guardados para CRT e para o Bellcore
    q: int | None = None


def keygen(bits: int = 1024, e: int = 65537) -> Chave:
    pass


def chave_publica(chave: Chave) -> Chave:
    pass  # cópia sem d, p, q


def fdh(msg: bytes, n: int) -> int:
    pass


def h(msg: bytes, n: int, modo: str = 'fdh') -> int:
    pass  # modo: 'livro' | 'fdhl'


def sign(msg: bytes, chave: Chave, modo: str = 'fdh') -> int:
    pass


def sign_crt(msg: bytes, chave: Chave, modo: str = 'fdh', falha: bool = False) -> int:
    pass


def sign_raw(x: int, chave: Chave) -> int:
    pass  # xᵈ mod n, sem hash — é o que o oráculo expõe


def verify(msg: bytes, s: int, n: int, e: int, modo: str = 'fdh') -> bool:
    pass


class Esquema:
    def __init__(self, modo: str = 'fdh'):
        pass

    def h(self, msg: bytes, n: int) -> int:
        pass

    def assinar(self, msg: bytes, chave: Chave) -> int:
        pass

    def verificar(self, msg: bytes, s: int, n: int, e: int) -> bool:
        pass
