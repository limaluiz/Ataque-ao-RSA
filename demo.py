"""
Demonstração didática dos resultados usados no trabalho.

Execução:
    python3 demo.py
"""

import attack
import numbertheory as nt
import rsa
from blockchain.chain import Blockchain, Carteira


def secao(titulo: str) -> None:
    print()
    print("=" * 72)
    print(titulo)
    print("=" * 72)


def demo_crt() -> None:
    secao("1. Teorema Chinês dos Restos")

    m, n = 5, 7
    a, b = 2, 3
    x = nt.crt([a, b], [m, n])

    print(f"Sistema: x = {a} (mod {m}) e x = {b} (mod {n})")
    print(f"Solução encontrada: x = {x}")
    print(f"Verificação: {x} mod {m} = {x % m}, {x} mod {n} = {x % n}")
    print(f"mdc({m}, {n}) = {nt.mdc(m, n)}")
    print()
    print("Unicidade módulo m*n =", m * n)
    print("Outras soluções:", [x + k * m * n for k in range(-1, 3)])

    # Exemplo com três módulos.
    residuos, modulos = [1, 2, 3], [2, 3, 5]
    y = nt.crt(residuos, modulos)
    print()
    print(f"Sistema triplo {residuos} mod {modulos}: x = {y} (mod 30)")


def demo_rsa() -> None:
    secao("2. Correção do RSA — exemplo numérico")

    p, q = 61, 53
    n = p * q
    phi = (p - 1) * (q - 1)
    e = 17
    d = nt.inverso_mod(e, phi)

    print(f"p = {p}, q = {q}")
    print(f"N = p*q = {n}")
    print(f"phi(N) = (p-1)(q-1) = {phi}")
    print(f"e = {e}, d = e⁻¹ mod phi(N) = {d}")
    print(f"e*d mod phi(N) = {(e * d) % phi}")

    for m in (65, 61, 0):
        c = pow(m, e, n)
        recuperado = pow(c, d, n)
        print()
        print(f"m = {m}")
        print(f"  c = m^e mod N = {c}")
        print(f"  c^d mod N   = {recuperado}")
        print(f"  m^(ed) mod N = {pow(m, e * d, n)}")
        if nt.mdc(m, n) == 1:
            print("  gcd(m,N)=1: caso coberto pelo Teorema de Euler")
        else:
            print("  gcd(m,N)!=1: caso que exige o TCR (múltiplo de p ou q)")

    print()
    print("Euler: para m=65, m^phi(N) mod N =", pow(65, phi, n))

    chave = rsa.Chave(n, e, d, p, q)
    msg = b"exemplo"
    s = rsa.sign(msg, chave)
    print()
    print(f"Assinatura de {msg!r}: s = {s}")
    print("Verificação:", rsa.verify(msg, s, n, e))
    print("Assinatura CRT igual à direta:", rsa.sign_crt(msg, chave) == s)


def demo_blockchain() -> None:
    secao("3. Blockchain: uso normal")

    esquema = rsa.Esquema("fdh")
    cadeia = Blockchain(esquema, dificuldade_bits=4)
    luciano = Carteira(256)
    tengan = Carteira(256)

    cadeia.minerar(luciano.endereco)
    print("luciano minerou; saldo =", cadeia.saldo(luciano.endereco))

    tx = luciano.nova_tx(tengan.endereco, 20, 0)
    luciano.assinar_tx(tx, esquema)
    print("Transação aceita:", cadeia.receber(tx))

    cadeia.minerar(tengan.endereco)
    print("Saldo luciano:", cadeia.saldo(luciano.endereco))
    print("Saldo tengan:  ", cadeia.saldo(tengan.endereco))
    print("Cadeia válida:", cadeia.validar())
    print("Transação duplicada rejeitada:", not cadeia.receber(tx))


def demo_ataque() -> None:
    secao("4. Ataque de cegamento contra RSA textbook")

    chave = rsa.keygen(256)
    esquema = rsa.Esquema("livro")
    msg = b"transfira 25 moedas para o atacante"

    servico = attack.ServicoDeAssinatura(chave, esquema)
    s = attack.ataque_cego(msg, servico.assinar, chave.e, chave.n, esquema)

    print("O atacante NÃO conhece d.")
    print("Consulta ao oráculo: assinatura de H(m).rᵉ mod N")
    print("Assinatura forjada verificada:", esquema.verificar(msg, s, chave.n, chave.e))
    print()
    print("Por que funciona:")
    print("  (H(m).rᵉ)ᵈ . r⁻¹ = H(m)ᵈ . r . r⁻¹ = H(m)ᵈ (mod N)")



    print()
    print("Cenário fim a fim na blockchain")
    ok, valor = attack.cenario("livro", bits=128)
    print(f"  modo 'livro': ataque bem-sucedido = {ok}, valor = {valor}")
    ok, valor = attack.cenario("fdh", bits=128)
    print(f"  modo 'fdh':   ataque bem-sucedido = {ok}, valor = {valor}")


def main() -> None:
    print("Blockchain baseada em RSA — demonstração")
    demo_crt()
    demo_rsa()
    demo_blockchain()
    demo_ataque()


if __name__ == "__main__":
    main()
