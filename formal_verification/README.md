# Verificação formal do TCR — Lean 4 + Mathlib

Formaliza o **Teorema Chinês dos Restos (TCR)** em Lean 4 com Mathlib, sem
`sorry` e sem axiomas artificiais. Este é o único escopo da pasta
`formal_verification`: não há formalização do RSA, de protocolos, da blockchain
nem do código Python.

## Conteúdo

| Arquivo | Declarações |
|---|---|
| `FormalVerification/ChineseRemainder.lean` | `crt_exists`, `crt_unique`, `crt_int`, `crt_int_unique`, `crt_zmod_equiv`, `crt_iff_components` |
| `FormalVerification.lean` | módulo raiz (importa a formalização do TCR) |
| `CheckAxioms.lean` | imprime os axiomas usados por cada declaração |
| `build.sh` | compila sem depender do Lake, usando o Mathlib já presente em `.lake/` |

## O que é provado

Para `m` e `n` coprimos:

1. **Existência em `ℕ`** (`crt_exists`): o sistema
   `x ≡ a [MOD m]`, `x ≡ b [MOD n]` tem solução.
2. **Unicidade em `ℕ`** (`crt_unique`): duas soluções são congruentes módulo
   `m * n`.
3. **Existência em `ℤ`** (`crt_int`): o mesmo para resíduos inteiros
   arbitrários.
4. **Unicidade em `ℤ`** (`crt_int_unique`): duas soluções inteiras são
   congruentes módulo `m * n`.
5. **Forma algébrica** (`crt_zmod_equiv`): o isomorfismo de anéis

   ```lean
   ZMod (m * n) ≃+* ZMod m × ZMod n
   ```

   dado pela redução `x ↦ (x mod m, x mod n)`.
6. **Critério de igualdade por componentes** (`crt_iff_components`): duas
   classes em `ZMod (m * n)` são iguais se, e somente se, têm a mesma imagem
   em `ZMod m × ZMod n`.

## Compilar

### Neste workspace

```bash
./build.sh
```

O script usa o Lean 4.36.0 do `elan` e monta o `LEAN_PATH` apontando para o
Mathlib já compilado em `.lake/`. Os `.olean` de saída ficam em `.build/`.

### Em uma instalação limpa

```bash
# 1. Instalar elan + Lean 4.36.0 (uma vez)
curl https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh -sSf | sh

# 2. Baixar os binários prontos do Mathlib e compilar
lake exe cache get
lake build
```

O `lean-toolchain` fixa `leanprover/lean4:v4.36.0` e o `lakefile.toml` fixa
Mathlib `v4.36.0`.

## Conferir a ausência de `sorry`

```bash
grep -rn -E "\bsorry\b|\badmit\b|^\s*axiom " FormalVerification
```

O comando não deve imprimir nada.

## Axiomas

A saída de `CheckAxioms.lean` é:

```text
'FormalVerification.crt_exists' depends on axioms: [propext, Classical.choice, Quot.sound]
'FormalVerification.crt_unique' depends on axioms: [propext, Classical.choice, Quot.sound]
'FormalVerification.crt_int' depends on axioms: [propext, Classical.choice, Quot.sound]
'FormalVerification.crt_int_unique' depends on axioms: [propext, Quot.sound]
'FormalVerification.crt_zmod_equiv' depends on axioms: [propext, Classical.choice, Quot.sound]
'FormalVerification.crt_iff_components' depends on axioms: [propext, Classical.choice, Quot.sound]
```

São apenas os axiomas padrão do Lean/Mathlib. Não há `sorry`, `admit` nem
declaração local de `axiom`.

## Escopo e limitações

A formalização prova o **enunciado matemático** do TCR para dois módulos
coprimos. Ela não prova:

- a implementação Python do TCR (`numbertheory.crt`);
- o uso do TCR na assinatura RSA (`rsa.sign_crt`);
- a correção do RSA, da blockchain ou do ataque de cegamento;
- a generalização para uma família finita arbitrária de módulos.

Não há extração de código nem ligação formal entre Lean e Python. A
correspondência entre a prova e as aplicações do repositório é conceitual.
