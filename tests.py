import attack
import numbertheory as nt
import rsa
import utils
from blockchain.chain import Blockchain, Carteira


# Teoria dos números


def teste_mdc():
    assert nt.mdc(48, 18) == 6
    assert nt.mdc(0, 7) == 7
    assert nt.mdc(7, 0) == 7
    assert nt.mdc(0, 0) == 0
    assert nt.mdc(-48, 18) == 6


def teste_euclides_inverso():
    g, x, y = nt.euclides_estendido(240, 46)
    assert g == 2
    assert 240 * x + 46 * y == g

    assert nt.inverso_mod(3, 11) == 4
    assert (3 * nt.inverso_mod(3, 11)) % 11 == 1

    try:
        nt.inverso_mod(6, 9)
    except ValueError:
        pass
    else:
        raise AssertionError("inverso_mod deveria falhar para mdc != 1")


def teste_crt():
    # x = 2 (mod 5), x = 3 (mod 7)  =>  x = 17 (mod 35)
    assert nt.crt([2, 3], [5, 7]) == 17

    # Sistema com três módulos.
    x = nt.crt([1, 2, 3], [2, 3, 5])
    assert x % 2 == 1 and x % 3 == 2 and x % 5 == 3
    assert 0 <= x < 30

    # Módulo 1 é permitido (anel trivial).
    assert nt.crt([0, 4], [1, 5]) == 4

    for ruins in (([1], [4, 6]), ([1], [])):
        try:
            nt.crt(*ruins)
        except ValueError:
            pass
        else:
            raise AssertionError("crt deveria rejeitar o sistema inválido")


def teste_miller_rabin():
    primos = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 97, 7919]
    compostos = [0, 1, 4, 6, 9, 15, 21, 25, 49, 91, 561, 1105, 1729]

    assert all(nt.miller_rabin(p) for p in primos)
    assert not any(nt.miller_rabin(c) for c in compostos)


def teste_gerar_primo():
    for bits in (16, 32, 64):
        p = nt.gerar_primo(bits)
        assert p.bit_length() == bits
        assert nt.miller_rabin(p)


def teste_ordem_unidades():
    assert nt.ordem(2, 7) == 3          # 2, 4, 1
    assert nt.ordem(3, 7) == 6          # gerador
    assert nt.ordem(1, 11) == 1
    assert nt.unidades(10) == [1, 3, 7, 9]
    assert nt.unidades(1) == []

    try:
        nt.ordem(2, 8)
    except ValueError:
        pass
    else:
        raise AssertionError("2 não é unidade módulo 8")


# RSA testes de integração

def teste_rsa_basico():
    chave = rsa.keygen(128)
    pub = rsa.chave_publica(chave)

    assert chave.d is not None and chave.p is not None and chave.q is not None
    assert chave.p * chave.q == chave.n
    assert pub.d is None and pub.p is None and pub.q is None

    msg = b"mensagem de teste"
    s = rsa.sign(msg, chave)
    assert rsa.verify(msg, s, chave.n, chave.e)
    assert not rsa.verify(b"outra mensagem", s, chave.n, chave.e)

    esquema = rsa.Esquema("fdh")
    assinatura = esquema.assinar(msg, chave)
    assert isinstance(assinatura, bytes)
    assert esquema.verificar(msg, assinatura, pub.n, pub.e)
    assert not esquema.verificar(msg, assinatura[:-1] + b"\x00", pub.n, pub.e)


def teste_fdh():
    n = 3233
    a = rsa.fdh(b"abc", n)
    b = rsa.fdh(b"abc", n)
    c = rsa.fdh(b"abd", n)
    assert a == b
    assert a != c
    assert 0 <= a < n
    assert 0 <= rsa.h(b"abc", n, "livro") < n


def teste_rsa_textbook_multiplicativo():
    chave = rsa.keygen(128)
    msg = b"textbook"
    h = rsa.h(msg, chave.n, "livro")
    s = rsa.sign(msg, chave, "livro")
    assert pow(s, chave.e, chave.n) == h


def teste_rsa_numerico():
    # Exemplo clássico: p=61, q=53, n=3233, phi=3120, e=17, d=2753.
    p, q, e, d = 61, 53, 17, 2753
    n, phi = p * q, (p - 1) * (q - 1)

    assert n == 3233 and phi == 3120
    assert (e * d) % phi == 1

    for m in (65, 61, 53, 0, 1, 3232):
        assert pow(m, e * d, n) == m

    chave = rsa.Chave(n, e, d, p, q)
    assert rsa.verify(b"exemplo", rsa.sign(b"exemplo", chave), n, e)


def teste_sign_crt():
    chave = rsa.keygen(128)
    msg = b"assinatura CRT"

    s_normal = rsa.sign(msg, chave)
    s_crt = rsa.sign_crt(msg, chave)
    assert s_normal == s_crt
    assert rsa.verify(msg, s_crt, chave.n, chave.e)

    # Falha injetada em um ramo (Bellcore): assinatura inválida.
    s_falha = rsa.sign_crt(msg, chave, falha=True)
    assert s_falha != s_crt
    assert not rsa.verify(msg, s_falha, chave.n, chave.e)


def teste_politica_recusa_pedido_direto():
    chave = rsa.keygen(128)
    for modo in ("livro", "fdh"):
        servico = attack.ServicoDeAssinatura(chave, rsa.Esquema(modo))
        servico.proibir(b"pague 25")
        try:
            servico.assinar(b"pague 25")
        except attack.ConsultaRecusada:
            pass
        else:
            raise AssertionError(f"{modo}: pedido direto deveria ser recusado")


def teste_ataque_cego():
    chave = rsa.keygen(128)
    msg = b"pague 25 para o atacante"

    # Serviço honesto (assina o hash): funciona em 'livro', falha em 'fdh'.
    for modo, deve_funcionar in (("livro", True), ("fdh", False)):
        esquema = rsa.Esquema(modo)
        servico = attack.ServicoDeAssinatura(chave, esquema)
        servico.proibir(msg)
        try:
            s = attack.ataque_cego(msg, servico.assinar, chave.e, chave.n, esquema)
            assert deve_funcionar and esquema.verificar(msg, s, chave.n, chave.e)
            assert esquema.h(msg, chave.n) not in servico.consultas
        except attack.AtaqueFalhou:
            assert not deve_funcionar

    # O FDH não protege se o serviço expõe a potência crua.
    esquema = rsa.Esquema("fdh")
    def cru(b): return rsa.sign_raw(int.from_bytes(b, "big"), chave)  # noqa: E731
    s = attack.ataque_cego(msg, cru, chave.e, chave.n, esquema)
    assert esquema.verificar(msg, s, chave.n, chave.e)


# Utilitários e blockchain


def teste_utils():
    n, e = 3233, 17
    assert len(utils.endereco_de(n, e)) == utils.STAND_LENGTH
    # assert len(utils.endereco_de(n, e, utils.STAND_LENGTH)) == utils.STAND_LENGTH
    # assert len(utils.endereco_de(n, e, 8)) == 8
    assert utils.alvo_valido(2**256)
    assert not utils.alvo_valido(0)
    assert not utils.alvo_valido(2**256 + 1)

    raiz = utils.merkle_root([b"a", b"b", b"c"])
    assert len(raiz) == 32
    assert raiz == utils.merkle_root([b"a", b"b", b"c"])


def teste_blockchain_integracao():
    esquema = rsa.Esquema("fdh")
    cadeia = Blockchain(esquema, dificuldade_bits=3)

    alice = Carteira(128)
    bob = Carteira(128)

    cadeia.minerar(alice.endereco)
    assert cadeia.saldo(alice.endereco) == 50

    tx = alice.nova_tx(bob.endereco, 20, 0)
    alice.assinar_tx(tx, esquema)
    assert cadeia.receber(tx)
    assert not cadeia.receber(tx)  # duplicada

    cadeia.minerar(bob.endereco)
    assert cadeia.saldo(alice.endereco) == 30
    assert cadeia.saldo(bob.endereco) == 70
    assert cadeia.validar()

    # Assinatura malformada/incorreta é rejeitada.
    tx2 = alice.nova_tx(bob.endereco, 5, 1)
    tx2.assinatura = b"\x00" * 16
    assert not cadeia.receber(tx2)

    # Adulteração de um bloco invalida a cadeia.
    cadeia.blocos[1].recompensa_valor = 999
    assert not cadeia.validar()


def teste_cenario_ataque():
    sucesso_livro, valor = attack.cenario("livro", bits=128)
    assert sucesso_livro
    assert valor == 25

    sucesso_fdh, valor_fdh = attack.cenario("fdh", bits=128)
    assert not sucesso_fdh
    assert valor_fdh == 0


def main():
    testes = [
        ("mdc", teste_mdc),
        ("euclides/inverso", teste_euclides_inverso),
        ("CRT", teste_crt),
        ("Miller-Rabin", teste_miller_rabin),
        ("geração de primos", teste_gerar_primo),
        ("ordem/unidades", teste_ordem_unidades),
        ("RSA básico", teste_rsa_basico),
        ("FDH", teste_fdh),
        ("RSA textbook", teste_rsa_textbook_multiplicativo),
        ("RSA numérico", teste_rsa_numerico),
        ("assinatura CRT/Bellcore", teste_sign_crt),
        ("política do serviço", teste_politica_recusa_pedido_direto),
        ("ataque de cegamento", teste_ataque_cego),
        ("utils", teste_utils),
        ("blockchain", teste_blockchain_integracao),
        ("cenário de ataque", teste_cenario_ataque),
    ]

    falhas = 0
    for nome, teste in testes:
        try:
            teste()
        except Exception as exc:  # noqa: BLE001
            falhas += 1
            print(f"FALHOU  {nome}: {type(exc).__name__}: {exc}")
        else:
            print(f"ok      {nome}")

    print()
    if falhas:
        print(f"{falhas} teste(s) falharam")
        raise SystemExit(1)

    print(f"todos os {len(testes)} testes passaram")


if __name__ == "__main__":
    main()
