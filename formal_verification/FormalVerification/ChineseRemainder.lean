/-
Copyright (c) 2026
Released under Apache 2.0 license as described in the file LICENSE.

# Teorema Chinês dos Restos

Este arquivo formaliza o Teorema Chinês dos Restos (TCR) em três
formulações equivalentes:

1. **Forma construtiva em `ℕ`**: para `m` e `n` coprimos, o sistema
   `x ≡ a (mod m)` e `x ≡ b (mod n)` tem solução, e duas soluções
   quaisquer são congruentes módulo `m * n`.
2. **Forma em `ℤ`**: a mesma existência e unicidade para resíduos
   inteiros arbitrários.
3. **Forma em `ZMod`**: o anel `ZMod (m * n)` é isomorfo ao produto
   `ZMod m × ZMod n` quando `m` e `n` são coprimos.

A forma em `ZMod` é a mais adequada para aplicações algébricas: ela
permite reduzir uma igualdade módulo `m * n` a duas igualdades, uma
módulo `m` e outra módulo `n`.
-/

import Mathlib.Data.ZMod.Basic
import Mathlib.Data.Nat.ModEq

namespace FormalVerification

/-! ## Existência em `ℕ` -/

/-- **TCR, existência (forma em `ℕ`).**

Se `m` e `n` são coprimos, então para quaisquer resíduos `a b : ℕ`
existe `x : ℕ` com `x ≡ a [MOD m]` e `x ≡ b [MOD n]`.

A prova usa `Nat.chineseRemainder`, que constrói explicitamente a
solução a partir do algoritmo de Euclides estendido. -/
theorem crt_exists (m n a b : ℕ) (h : m.Coprime n) :
    ∃ x : ℕ, x ≡ a [MOD m] ∧ x ≡ b [MOD n] := by
  -- `Nat.chineseRemainder h a b` devolve um `k` junto com as duas provas
  -- de congruência; extraímos `k` e suas duas propriedades.
  refine ⟨(Nat.chineseRemainder h a b : ℕ), ?_, ?_⟩
  · exact (Nat.chineseRemainder h a b).2.1
  · exact (Nat.chineseRemainder h a b).2.2

/-! ## Unicidade em `ℕ` -/

/-- **TCR, unicidade (forma em `ℕ`).**

Se `x` e `y` satisfazem o mesmo sistema de congruências, então
`x ≡ y [MOD m * n]`.

Ou seja, a solução é única módulo o produto dos módulos. -/
theorem crt_unique (m n a b x y : ℕ) (h : m.Coprime n)
    (hx : x ≡ a [MOD m] ∧ x ≡ b [MOD n])
    (hy : y ≡ a [MOD m] ∧ y ≡ b [MOD n]) :
    x ≡ y [MOD m * n] := by
  -- Ambos `x` e `y` são congruentes à solução canônica de
  -- `Nat.chineseRemainder`; concluímos por transitividade.
  exact (Nat.chineseRemainder_modEq_unique h hx.1 hx.2).trans
    (Nat.chineseRemainder_modEq_unique h hy.1 hy.2).symm

/-! ## Forma em `ℤ`

O enunciado pedido usa resíduos `a b : ℤ`. Reduzimos cada inteiro ao seu
representante não negativo módulo `m` (respectivamente `n`), aplicamos a
forma em `ℕ` e voltamos para `ℤ`. -/

/-- **TCR, existência (forma em `ℤ`).**

Para inteiros positivos coprimos `m` e `n`, e quaisquer `a b : ℤ`,
existe `x : ℤ` com `x ≡ a [ZMOD m]` e `x ≡ b [ZMOD n]`. -/
theorem crt_int (m n : ℕ) (hm : 0 < m) (hn : 0 < n) (h : m.Coprime n)
    (a b : ℤ) :
    ∃ x : ℤ, x ≡ a [ZMOD m] ∧ x ≡ b [ZMOD n] := by
  -- Representantes naturais de `a` e `b` módulo `m` e `n`.
  obtain ⟨ra, -, hra⟩ :=
    Int.existsUnique_equiv_nat a (b := (m : ℤ)) (by exact_mod_cast hm)
  obtain ⟨rb, -, hrb⟩ :=
    Int.existsUnique_equiv_nat b (b := (n : ℤ)) (by exact_mod_cast hn)
  -- Aplicamos o TCR em `ℕ` aos representantes.
  obtain ⟨x, hx1, hx2⟩ := crt_exists m n ra rb h
  refine ⟨(x : ℤ), ?_, ?_⟩
  · -- `x ≡ ra (mod m)` em `ℕ` implica `x ≡ ra (mod m)` em `ℤ`.
    have hx1' : (x : ℤ) ≡ (ra : ℤ) [ZMOD m] := by
      rw [Int.natCast_modEq_iff]
      exact hx1
    -- e `ra ≡ a (mod m)` por construção.
    exact hx1'.trans hra
  · have hx2' : (x : ℤ) ≡ (rb : ℤ) [ZMOD n] := by
      rw [Int.natCast_modEq_iff]
      exact hx2
    exact hx2'.trans hrb

/-- **TCR, unicidade (forma em `ℤ`).**

Duas soluções inteiras do sistema são congruentes módulo `m * n`. -/
theorem crt_int_unique (m n : ℕ) (h : m.Coprime n)
    (a b x y : ℤ)
    (hx : x ≡ a [ZMOD m] ∧ x ≡ b [ZMOD n])
    (hy : y ≡ a [ZMOD m] ∧ y ≡ b [ZMOD n]) :
    x ≡ y [ZMOD (m * n : ℕ)] := by
  -- `x` e `y` são ambos congruentes a `a` módulo `m`...
  have hxy_m : x ≡ y [ZMOD (m : ℤ)] := hx.1.trans hy.1.symm
  -- ... e ambos congruentes a `b` módulo `n`.
  have hxy_n : x ≡ y [ZMOD (n : ℤ)] := hx.2.trans hy.2.symm
  -- Com módulos coprimos, as duas congruências se combinam no produto.
  have hmn : ((m : ℤ).natAbs).Coprime ((n : ℤ).natAbs) := by
    simpa using h
  have hxy := (Int.modEq_and_modEq_iff_modEq_mul
    (a := x) (b := y) (m := (m : ℤ)) (n := (n : ℤ)) hmn).mp ⟨hxy_m, hxy_n⟩
  simpa using hxy

/-! ## Forma em `ZMod`: o isomorfismo de anéis -/

/-- **TCR como isomorfismo de anéis.**

Se `m` e `n` são coprimos, `ZMod (m * n)` e `ZMod m × ZMod n` são
isomorfos como anéis. Este é o enunciado algébrico do TCR e a base
formal para o raciocínio por componentes em aritmética modular.

O isomorfismo é a aplicação de redução
`x ↦ (x mod m, x mod n)`. -/
def crt_zmod_equiv (m n : ℕ) (h : m.Coprime n) :
    ZMod (m * n) ≃+* ZMod m × ZMod n :=
  ZMod.chineseRemainder h

/-- **Critério de igualdade via componentes.**

Como o mapa do TCR é um isomorfismo (em particular, injetivo), duas
classes `x y : ZMod (m * n)` são iguais se, e somente se, suas imagens
no produto `ZMod m × ZMod n` são iguais.

Em linguagem concreta: para provar `x = y` módulo `m * n`, basta provar
`x = y` módulo `m` **e** módulo `n`. -/
theorem crt_iff_components (m n : ℕ) (h : m.Coprime n)
    (x y : ZMod (m * n)) :
    x = y ↔
      ZMod.chineseRemainder h x = ZMod.chineseRemainder h y :=
  (ZMod.chineseRemainder h).injective.eq_iff.symm

end FormalVerification
