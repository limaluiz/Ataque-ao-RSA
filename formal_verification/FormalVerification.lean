/-
Copyright (c) 2026
Released under Apache 2.0 license as described in the file LICENSE.

# Verificação formal do Teorema Chinês dos Restos em Lean 4

Raiz da biblioteca `FormalVerification`. O escopo deste projeto de
verificação é exclusivamente o Teorema Chinês dos Restos (TCR):

- `FormalVerification.ChineseRemainder`: existência e unicidade do TCR
  em `ℕ` e em `ℤ`, e a forma algébrica como isomorfismo de anéis
  `ZMod (m * n) ≃+* ZMod m × ZMod n`.
-/

import FormalVerification.ChineseRemainder
