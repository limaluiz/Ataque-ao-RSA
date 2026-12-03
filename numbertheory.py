import secrets



def mdc(a: int, b: int) -> int:
    '''Retorna o mdc entre a e b.'''

    a, b = abs(a), abs(b)
    while b:
        a, b = b, a % b
    return a


def euclides_estendido(a: int, b: int) -> tuple[int, int, int]:
    ''' Retorna a tupla (mdc(a, b), x, y) onde a*x + b*y = g. '''

    if b == 0:  # Condiçaõ de Parada
        return a, 1, 0
    g, x1, y1 = euclides_estendido(b, a % b)
    x = y1
    y = x1 - (a // b) * y1
    return g, x, y


def inverso_mod(a: int, n: int) -> int:
    '''
    Retorna o inverso de a módulo n, ou seja, o inteiro x tal que
    a*x = 1 (mod n). Levanta ValueError se a e n não forem coprimos).
    '''

    if n <= 0:
        raise ValueError("modulo invalido")

    if mdc(a, n) != 1:
        raise ValueError("inverso modular nao existe")

    # Devido ao Teorema de Bézout-Bachet. Normalizamos para [0, n):
    # um expoente privado negativo não é um inteiro válido para pow().
    return euclides_estendido(a % n, n)[1] % n


def crt(residuos: list[int], modulos: list[int]) -> int:  # Teorema Chinês dos Restos
    '''
    Resolve o sistema x = residuos[i] (mod modulos[i]) para módulos
    dois a dois coprimos. Retorna o representante em [0, M), M = ∏ modulos[i].
    '''

    if len(residuos) != len(modulos):
        raise ValueError("listas de residuos e modulos com tamanhos diferentes")
    if not modulos:
        raise ValueError("sistema vazio")

    x = 0  # solução parcial módulo M
    M = 1  # produto dos módulos já processados

    for r, m in zip(residuos, modulos):
        if m <= 0:
            raise ValueError("modulo invalido")
        if mdc(M, m) != 1:
            raise ValueError("modulos nao sao dois a dois coprimos")

        # Queremos x + M*t = r (mod m)  =>  t = (r - x) * M⁻¹ (mod m).
        inv = inverso_mod(M % m, m)
        t = ((r - x) % m) * inv % m
        x += M * t
        M *= m

    return x % M


# Não conhecia tive que pesquisar e precisei de ajuda para implementar
def miller_rabin(n: int, k: int = 91) -> bool: # k padrão igual a 91 porque é nosso "primo" preferido kkkkk...
    '''
    Teste de primalidade de Miller-Rabin. Retorna False se n é composto
    (com certeza) e True se n é provavelmente primo (erro < 4⁻ᵏ).
    '''

    if n < 2:
        return False

    # Bases pequenas eliminam a maioria dos compostos e tratam n pequeno.
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p

    # Escreve n - 1 = 2^r * d com d ímpar.
    d = n - 1
    r = 0
    while d % 2 == 0:
        d //= 2
        r += 1

    for _ in range(k):
        a = secrets.randbelow(n - 3) + 2  # base em [2, n - 2]
        x = pow(a, d, n)

        if x == 1 or x == n - 1:
            continue

        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False

    return True


# Gera um primo aleatório com exatamente `bits` bits (bit mais alto ligado).
def gerar_primo(bits: int) -> int:
    if bits < 2:
        raise ValueError("Todo primo precisa de pelo menos 2 bits")

    while True:
        candidato = secrets.randbits(bits) | (1 << (bits - 1)) | 1
        if miller_rabin(candidato):
            return candidato


def ordem(a: int, n: int) -> int:  # ordem de a em (Z/nZ)* — experimento 1
    '''
    Menor k >= 1 tal que aᵏ = 1 (mod n), para a unidade módulo n.
    '''

    if n <= 1:
        raise ValueError("modulo invalido")

    a %= n  # Coocando a definitivamente em (Z/nZ)*
    if mdc(a, n) != 1:
        raise ValueError("a nao e invertivel modulo n")

    k = 1
    x = a
    while x != 1:
        x = (x * a) % n
        k += 1
        if k > n:
            raise ValueError("a nao tem ordem finita (nao deveria ocorrer)")

    return k


def unidades(n: int) -> list[int]:  # elementos de (Z/nZ)* — experimento 1
    '''
    Elementos invertíveis de (Z/nZ), representados em {1, ..., n-1}.
    '''
    if n <= 1:
        return []

    return [a for a in range(1, n) if mdc(a, n) == 1]
