# Ataque ao RSA — blockchain, criptografia e verificação formal do TCR

Este repositório reúne duas frentes de estudo:

1. **Implementação em Python** de uma blockchain didática que usa assinaturas
   RSA para autorizar transações, incluindo o **ataque de cegamento** contra
   RSA *textbook* (`numbertheory.py`, `rsa.py`, `utils.py`, `atack.py`,
   `blockchain/`, `tests.py` e `demo.py`).
2. **Verificação formal em Lean 4 + Mathlib** do **Teorema Chinês dos Restos**
   (TCR), na pasta `formal_verification/`.

> **Escopo da verificação formal.** A prova em Lean cobre exclusivamente o TCR:
> existência e unicidade da solução para dois módulos coprimos, nas versões em
> `ℕ`, em `ℤ` e na forma de isomorfismo de anéis. Não há formalização do RSA,
> da blockchain, do ataque de cegamento nem do código Python. O código Python é
> validado empiricamente por testes; ele **não é formalmente verificado**.

---

## Estrutura

```text
.
├── README.md                  ← visão geral do repositório
├── RELATORIO.md               ← relatório acadêmico sobre a formalização do TCR
├── numbertheory.py            ← mdc, Euclides estendido, inverso, TCR, Miller–Rabin, ordem
├── rsa.py                     ← chaves, FDH, assinatura/verificação, CRT, Bellcore
├── utils.py                   ← endereços, hash, árvore de Merkle
├── atack.py                   ← oráculo de assinatura, ataque de cegamento, cenário
├── tests.py                   ← testes de unidade e integração do código Python
├── demo.py                    ← demonstração numérica comentada
├── blockchain/                ← implementação da blockchain usando RSA
│   ├── block.py
│   ├── chain.py
│   ├── state.py
│   └── transition.py
└── formal_verification/       ← verificação formal do TCR em Lean 4
    ├── FormalVerification.lean
    ├── FormalVerification/
    │   └── ChineseRemainder.lean   ← TCR: existência, unicidade e isomorfismo
    ├── CheckAxioms.lean            ← imprime os axiomas usados por cada declaração
    ├── build.sh                    ← compila sem depender do Lake
    ├── lakefile.toml
    ├── lean-toolchain
    └── README.md                   ← instruções e escopo da formalização
```

---

## Como executar o código Python

### Testes

```bash
python3 tests.py
```

Saída esperada:

```text
ok      mdc
ok      euclides/inverso
ok      CRT
ok      Miller-Rabin
ok      geração de primos
ok      ordem/unidades
ok      RSA básico
ok      FDH
ok      RSA textbook
ok      RSA numérico
ok      assinatura CRT/Bellcore
ok      ataque de cegamento
ok      utils
ok      blockchain
ok      cenário de ataque

todos os 15 testes passaram
```

Os testes usam chaves pequenas (128–256 bits) e dificuldade de mineração baixa
para rodar rapidamente. Em produção, `Carteira()` usa 2048 bits e
`Blockchain()` usa 16 bits de dificuldade.

### Demonstração

```bash
python3 demo.py
```

A demonstração exibe:

- um sistema TCR `x ≡ 2 (mod 5)`, `x ≡ 3 (mod 7)`;
- o exemplo RSA clássico `p = 61`, `q = 53`, `N = 3233`, `e = 17`, `d = 2753`,
  incluindo o caso não coprimo `m = 61`;
- assinatura RSA direta e assinatura via CRT;
- uso normal da blockchain;
- o ataque de cegamento funcionando no modo `'livro'` e falhando no modo
  `'fdh'`.

---

## Verificação formal do TCR em Lean

```bash
cd formal_verification
./build.sh
```

O script compila `ChineseRemainder.lean`, o módulo raiz e `CheckAxioms.lean`.
A saída lista os axiomas usados por cada declaração; são apenas os axiomas
padrão do Lean/Mathlib:

```text
[propext, Classical.choice, Quot.sound]
```

Para conferir a ausência de `sorry`, `admit` ou `axiom` local:

```bash
grep -rn -E "\bsorry\b|\badmit\b|^\s*axiom " formal_verification/FormalVerification
```

O comando não deve imprimir nada. Instruções de instalação do Lean/Mathlib em
uma máquina limpa estão em `formal_verification/README.md`.

### O que é formalizado

Para `m` e `n` coprimos:

- **existência em `ℕ`** (`crt_exists`): o sistema
  `x ≡ a (mod m)`, `x ≡ b (mod n)` tem solução;
- **unicidade em `ℕ`** (`crt_unique`): duas soluções são congruentes módulo
  `m * n`;
- **versões em `ℤ`** (`crt_int`, `crt_int_unique`);
- **isomorfismo de anéis** (`crt_zmod_equiv`):

  ```lean
  ZMod (m * n) ≃+* ZMod m × ZMod n
  ```

- **critério de igualdade por componentes** (`crt_iff_components`): para provar
  `x = y` em `ZMod (m * n)`, basta provar a igualdade após a redução ao produto
  `ZMod m × ZMod n`.

O relatório `RELATORIO.md` apresenta os enunciados, as provas matemáticas, a
leitura linha a linha do código Lean, um exemplo numérico e as limitações da
formalização.

### Relação com o restante do projeto

O TCR aparece em dois pontos do código Python:

- `numbertheory.crt` resolve sistemas de congruências dois a dois coprimos;
- `rsa.sign_crt` usa a forma de dois módulos (`p` e `q`) para assinar via TCR.

A formalização em Lean prova o resultado matemático que fundamenta essas
rotinas, mas **não** prova que as implementações Python estão corretas. Não há
extração de código nem ligação automática entre Lean e Python.

---

## Resultados

- `python3 tests.py`: **15/15 testes passam**.
- A blockchain valida blocos, rejeita transações duplicadas e detecta
  adulteração de recompensa.
- No cenário fim a fim (`atack.cenario`), o ataque de cegamento forja uma
  assinatura válida no modo `'livro'` (RSA *textbook*) e falha no modo `'fdh'`.
- A formalização Lean do TCR compila com Lean 4.36.0 + Mathlib, sem `sorry` e
  sem axiomas artificiais.

---

## Limitações

- A prova em Lean garante o **teorema matemático do TCR**, não as
  implementações Python.
- A formalização cobre dois módulos coprimos; não inclui a generalização para
  uma família finita arbitrária de módulos.
- A correção do RSA, o ataque de cegamento e a blockchain não foram
  formalizados.
- O teste de primalidade usado no Python é probabilístico e não é verificado
  formalmente.
