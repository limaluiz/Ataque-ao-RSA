# Relatório de Verificação Formal

## Teorema Chinês dos Restos em Lean 4

---

## Resumo

Este relatório descreve a verificação formal, em Lean 4 com a biblioteca
Mathlib, do **Teorema Chinês dos Restos (TCR)**. O trabalho faz parte de um
projeto maior que estuda assinaturas RSA, uma blockchain didática e o ataque de
cegamento contra RSA *textbook*. Dentro desse projeto, a verificação formal foi
delimitada a um único objetivo: provar, de modo verificável por máquina, o
resultado matemático que fundamenta a recombinação modular usada em aplicações
como a assinatura RSA via TCR.

A formalização cobre:

1. a existência de solução para duas congruências com módulos coprimos, em
   `ℕ`;
2. a unicidade dessa solução módulo o produto dos módulos, em `ℕ`;
3. as versões correspondentes para resíduos inteiros arbitrários, em `ℤ`;
4. a forma algébrica do TCR como isomorfismo de anéis
   `ZMod (m * n) ≃+* ZMod m × ZMod n`;
5. um critério de igualdade por componentes em `ZMod (m * n)`.

A prova não contém `sorry`, `admit` nem declaração local de `axiom`. A saída de
`#print axioms` mostra apenas os axiomas padrão do Lean/Mathlib: `propext`,
`Classical.choice` e `Quot.sound`. O relatório apresenta os enunciados, as
provas matemáticas, a leitura do código Lean, os comandos de compilação e as
limitações do trabalho.

**Palavras-chave:** Teorema Chinês dos Restos; verificação formal; Lean 4;
Mathlib; congruências; isomorfismo de anéis.

---

## 1. Introdução

### 1.1 Contexto do projeto

O repositório em que este trabalho se insere implementa, em Python, uma
blockchain didática que usa assinaturas RSA para autorizar transações. O código
inclui ainda um estudo do ataque de cegamento contra RSA *textbook* e uma
comparação entre dois modos de hash, `livro` e `fdh`.

O Teorema Chinês dos Restos aparece em dois pontos desse projeto:

- `numbertheory.crt` resolve sistemas de congruências com módulos dois a dois
  coprimos, combinando as congruências duas a duas;
- `rsa.sign_crt` usa a forma de dois módulos, com os primos `p` e `q`, para
  calcular uma assinatura RSA por recombinação modular.

A correção matemática dessas rotinas depende do TCR. Por isso, o TCR foi
escolhido como o objeto da verificação formal.

### 1.2 Delimitação do escopo

Este trabalho verifica formalmente **apenas o TCR**. Não fazem parte do escopo:

- a correção do RSA;
- a implementação Python;
- a blockchain;
- o ataque de cegamento;
- protocolos de assinatura;
- extração de código Lean para Python.

A correspondência entre a prova formal e o código Python é conceitual. O código
Python é validado por testes empíricos, não por prova formal. Afirmar que o
Python foi “formalmente verificado” seria incorreto.

### 1.3 Objetivos

Os objetivos específicos são:

1. enunciar o TCR nas formas em `ℕ`, em `ℤ` e em `ZMod`;
2. formalizar a existência e a unicidade da solução;
3. formalizar o isomorfismo de anéis associado ao TCR;
4. verificar que a prova compila sem `sorry` e sem axiomas artificiais;
5. documentar a prova de modo reproduzível e academicamente legível.

### 1.4 Organização do relatório

A Seção 2 apresenta a fundamentação matemática. A Seção 3 descreve o ambiente
Lean e a metodologia. A Seção 4 analisa cada declaração formalizada. A Seção 5
registra os comandos e os resultados da verificação. A Seção 6 relaciona a
formalização ao restante do projeto. A Seção 7 discute limitações e ameaças à
validade. A Seção 8 conclui, e a Seção 9 lista as referências.

---

## 2. Fundamentação matemática

### 2.1 Congruências

Para `a, b, n : ℕ`, escreve-se

```text
a ≡ b [MOD n]
```

quando `n ∣ a - b`, com a convenção usual para a subtração truncada em `ℕ`.
Equivalentemente, `a % n = b % n`.

Em `ℤ`, a notação correspondente é

```text
a ≡ b [ZMOD n].
```

As propriedades usadas na prova são:

- a congruência é uma relação de equivalência;
- é compatível com soma e produto;
- se `d ∣ n` e `a ≡ b [MOD n]`, então `a ≡ b [MOD d]`;
- com módulos coprimos, duas congruências equivalem a uma única congruência
  módulo o produto.

### 2.2 Enunciado do Teorema Chinês dos Restos

**Teorema (TCR, duas congruências).** Sejam `m` e `n` inteiros positivos
coprimos. Para quaisquer resíduos `a` e `b`, existe `x` tal que

```text
x ≡ a (mod m)
x ≡ b (mod n).
```

Além disso, se `x` e `y` são duas soluções do mesmo sistema, então

```text
x ≡ y (mod m · n).
```

Em palavras: **o sistema tem solução, e a solução é única módulo o produto dos
módulos**.

### 2.3 Prova de existência

Como `gcd(m, n) = 1`, a identidade de Bézout fornece inteiros `u` e `v` tais que

```text
u · m + v · n = 1.
```

Definem-se

```text
e₁ = v · n,        e₂ = u · m.
```

Então:

- `e₁ ≡ 1 (mod m)` e `e₁ ≡ 0 (mod n)`;
- `e₂ ≡ 0 (mod m)` e `e₂ ≡ 1 (mod n)`.

Logo

```text
x = a · e₁ + b · e₂
```

satisfaz

```text
x ≡ a (mod m),        x ≡ b (mod n).
```

Essa é a construção clássica dos idempotentes ortogonais associados aos módulos.
Na Mathlib, `Nat.chineseRemainder` realiza uma construção equivalente usando o
algoritmo de Euclides estendido (`xgcd`).

### 2.4 Prova de unicidade

Se `x` e `y` são soluções, então

```text
m ∣ x - y        e        n ∣ x - y.
```

Como `m` e `n` são coprimos, segue que

```text
m · n ∣ x - y,
```

isto é,

```text
x ≡ y (mod m · n).
```

### 2.5 Forma algébrica

A forma algébrica do TCR identifica o anel `ZMod (m * n)` com o produto de
anéis `ZMod m × ZMod n` quando `m` e `n` são coprimos:

```lean
ZMod (m * n) ≃+* ZMod m × ZMod n.
```

O mapa é a redução

```text
x ↦ (x mod m, x mod n).
```

Nessa correspondência:

- a **sobrejetividade** corresponde à existência: todo par de resíduos tem
  pré-imagem;
- a **injetividade** corresponde à unicidade: há uma única classe módulo
  `m * n` para cada par.

Essa é a formulação mais adequada para aplicações algébricas, pois permite
provar uma igualdade em `ZMod (m * n)` provando as duas igualdades componentes,
em `ZMod m` e em `ZMod n`.

### 2.6 Exemplo numérico

Considere

```text
m = 5,   n = 7,   a = 2,   b = 3.
```

Como `gcd(5, 7) = 1`, o TCR se aplica.

- `7⁻¹ mod 5 = 3`, pois `7 · 3 = 21 ≡ 1 (mod 5)`; logo `e₁ = 21`.
- `5⁻¹ mod 7 = 3`, pois `5 · 3 = 15 ≡ 1 (mod 7)`; logo `e₂ = 15`.

Assim,

```text
x = 2 · 21 + 3 · 15 = 42 + 45 = 87 ≡ 17 (mod 35).
```

Conferindo:

```text
17 mod 5 = 2,        17 mod 7 = 3.
```

As soluções são

```text
…, -18, 17, 52, 87, …
```

e todas são congruentes módulo `35 = 5 · 7`.

Um segundo exemplo, com três módulos coprimos:

```text
x ≡ 1 (mod 2),   x ≡ 2 (mod 3),   x ≡ 3 (mod 5).
```

A solução é `x ≡ 23 (mod 30)`. Esse exemplo é resolvido pela rotina Python
`numbertheory.crt`, embora a formalização Lean deste trabalho trate do caso de
dois módulos. A generalização para uma família finita pode ser obtida por
indução ou por composição sucessiva do caso binário.

---

## 3. Ambiente de verificação e metodologia

### 3.1 Lean 4 e Mathlib

A formalização usa:

- **Lean 4**, versão fixada em `leanprover/lean4:v4.36.0`;
- **Mathlib**, versão `v4.36.0`;
- o gerenciador de pacotes Lake, configurado em `lakefile.toml`;
- o arquivo `lean-toolchain`, que fixa a versão do compilador.

O Lean é um assistente de provas baseado no cálculo de construções indutivas.
Uma prova aceita pelo Lean é checada pelo seu núcleo (kernel), que é pequeno e
independente das táticas usadas pelo usuário. As táticas apenas constroem o
termo de prova; o núcleo verifica se esse termo tem o tipo declarado.

### 3.2 Estrutura da pasta de verificação

```text
formal_verification/
├── FormalVerification.lean
├── FormalVerification/
│   └── ChineseRemainder.lean
├── CheckAxioms.lean
├── build.sh
├── lakefile.toml
├── lean-toolchain
└── README.md
```

O arquivo `ChineseRemainder.lean` contém toda a formalização do TCR. O módulo
raiz `FormalVerification.lean` importa esse arquivo. `CheckAxioms.lean` imprime
os axiomas usados por cada declaração. `build.sh` compila os arquivos sem
depender do Lake, usando o Mathlib já presente em `.lake/`.

### 3.3 Escolhas de formalização

- **`theorem`** é usado para proposições, isto é, declarações cujo tipo está em
  `Prop`.
- **`def`** é usado para dados. O isomorfismo `crt_zmod_equiv` é um dado (um
  isomorfismo de anéis), não uma proposição; por isso é declarado com `def`.
- **`lemma`** é usado para resultados auxiliares, embora em Lean `lemma` e
  `theorem` sejam sinônimos.
- A prova usa táticas como `refine`, `obtain`, `rw`, `simpa`, `exact`, `trans`
  e `symm`. Essas táticas não acrescentam confiança: apenas facilitam a
  construção do termo de prova que o kernel verifica.

### 3.4 Critérios de confiabilidade

A verificação é considerada bem-sucedida quando:

1. todos os arquivos compilam sem erros;
2. não há `sorry`, `admit` nem `axiom` local;
3. `#print axioms` mostra somente os axiomas padrão do Lean/Mathlib;
4. os enunciados correspondem ao TCR clássico.

Esses critérios são checados na Seção 5.

---

## 4. Formalização em Lean

Esta seção apresenta cada declaração, seu enunciado em Lean e uma leitura
comentada da prova.

### 4.1 `crt_exists` — existência em `ℕ`

```lean
theorem crt_exists (m n a b : ℕ) (h : m.Coprime n) :
    ∃ x : ℕ, x ≡ a [MOD m] ∧ x ≡ b [MOD n] := by
  refine ⟨(Nat.chineseRemainder h a b : ℕ), ?_, ?_⟩
  · exact (Nat.chineseRemainder h a b).2.1
  · exact (Nat.chineseRemainder h a b).2.2
```

| Linha | O que faz |
|---|---|
| `theorem crt_exists …` | Declara o TCR na forma de existência para `m n a b : ℕ`, sob a hipótese `h : m.Coprime n`. |
| `refine ⟨…, ?_, ?_⟩` | Fornece a testemunha `x` e deixa duas metas: `x ≡ a [MOD m]` e `x ≡ b [MOD n]`. |
| `(Nat.chineseRemainder h a b : ℕ)` | `Nat.chineseRemainder` devolve um subtipo `{k // k ≡ a [MOD m] ∧ k ≡ b [MOD n]}`. A coerção para `ℕ` extrai o valor `k`. |
| `.2.1` | O campo `.2` é a conjunção das duas provas; `.2.1` é a primeira congruência. |
| `.2.2` | A segunda congruência. |

O ponto importante é que a existência não é postulada: ela é construída a partir
de `Nat.chineseRemainder`, cuja implementação na Mathlib usa o algoritmo de
Euclides estendido. A formalização confia nessa construção da biblioteca, mas o
resultado final é checado pelo kernel do Lean.

### 4.2 `crt_unique` — unicidade em `ℕ`

```lean
theorem crt_unique (m n a b x y : ℕ) (h : m.Coprime n)
    (hx : x ≡ a [MOD m] ∧ x ≡ b [MOD n])
    (hy : y ≡ a [MOD m] ∧ y ≡ b [MOD n]) :
    x ≡ y [MOD m * n] := by
  exact (Nat.chineseRemainder_modEq_unique h hx.1 hx.2).trans
    (Nat.chineseRemainder_modEq_unique h hy.1 hy.2).symm
```

| Linha | O que faz |
|---|---|
| `hx`, `hy` | Dizem que `x` e `y` satisfazem o mesmo sistema. |
| `Nat.chineseRemainder_modEq_unique h hx.1 hx.2` | Toda solução é congruente à solução canônica `c` módulo `m * n`; aplicado a `x`, dá `x ≡ c`. |
| `… hy.1 hy.2` | Idem para `y`: `y ≡ c`. |
| `.symm` | Inverte a segunda congruência: `c ≡ y`. |
| `.trans` | Transitividade: `x ≡ c` e `c ≡ y` implicam `x ≡ y`. |

A unicidade é, portanto, reduzida à unicidade da solução canônica fornecida pela
Mathlib. O lema `Nat.chineseRemainder_modEq_unique` usa internamente que
`lcm m n = m * n` quando `m` e `n` são coprimos.

### 4.3 `crt_int` — existência em `ℤ`

```lean
theorem crt_int (m n : ℕ) (hm : 0 < m) (hn : 0 < n) (h : m.Coprime n)
    (a b : ℤ) :
    ∃ x : ℤ, x ≡ a [ZMOD m] ∧ x ≡ b [ZMOD n] := by
  obtain ⟨ra, -, hra⟩ :=
    Int.existsUnique_equiv_nat a (b := (m : ℤ)) (by exact_mod_cast hm)
  obtain ⟨rb, -, hrb⟩ :=
    Int.existsUnique_equiv_nat b (b := (n : ℤ)) (by exact_mod_cast hn)
  obtain ⟨x, hx1, hx2⟩ := crt_exists m n ra rb h
  refine ⟨(x : ℤ), ?_, ?_⟩
  · have hx1' : (x : ℤ) ≡ (ra : ℤ) [ZMOD m] := by
      rw [Int.natCast_modEq_iff]
      exact hx1
    exact hx1'.trans hra
  · have hx2' : (x : ℤ) ≡ (rb : ℤ) [ZMOD n] := by
      rw [Int.natCast_modEq_iff]
      exact hx2
    exact hx2'.trans hrb
```

| Linha | O que faz |
|---|---|
| `hm`, `hn` | Garantem que os módulos são positivos, condição necessária para representantes canônicos em `ℤ`. |
| `Int.existsUnique_equiv_nat a …` | Para `a : ℤ` e módulo positivo, devolve um natural `ra` com `↑ra < m` e `↑ra ≡ a [ZMOD m]`. |
| `hra`, `hrb` | Guardam as congruências `ra ≡ a` e `rb ≡ b`. |
| `crt_exists m n ra rb h` | Aplica a versão em `ℕ` aos representantes `ra` e `rb`. |
| `refine ⟨(x : ℤ), ?_, ?_⟩` | Reutiliza a mesma testemunha, agora vista em `ℤ`. |
| `rw [Int.natCast_modEq_iff]` | Converte a meta `(x : ℤ) ≡ (ra : ℤ) [ZMOD m]` na congruência de naturais `x ≡ ra [MOD m]`. |
| `.trans hra` | `x ≡ ra` e `ra ≡ a` implicam `x ≡ a`. |

A estratégia é reduzir `ℤ` a `ℕ`: cada inteiro é substituído por seu
representante não negativo módulo o respectivo módulo, aplica-se o TCR em `ℕ` e
transportam-se as congruências de volta para `ℤ`.

### 4.4 `crt_int_unique` — unicidade em `ℤ`

```lean
theorem crt_int_unique (m n : ℕ) (h : m.Coprime n)
    (a b x y : ℤ)
    (hx : x ≡ a [ZMOD m] ∧ x ≡ b [ZMOD n])
    (hy : y ≡ a [ZMOD m] ∧ y ≡ b [ZMOD n]) :
    x ≡ y [ZMOD (m * n : ℕ)] := by
  have hxy_m : x ≡ y [ZMOD (m : ℤ)] := hx.1.trans hy.1.symm
  have hxy_n : x ≡ y [ZMOD (n : ℤ)] := hx.2.trans hy.2.symm
  have hmn : ((m : ℤ).natAbs).Coprime ((n : ℤ).natAbs) := by
    simpa using h
  have hxy := (Int.modEq_and_modEq_iff_modEq_mul
    (a := x) (b := y) (m := (m : ℤ)) (n := (n : ℤ)) hmn).mp ⟨hxy_m, hxy_n⟩
  simpa using hxy
```

| Linha | O que faz |
|---|---|
| `hxy_m` | `x ≡ a` e `y ≡ a` dão `x ≡ y (mod m)`. |
| `hxy_n` | Idem para `n`. |
| `hmn` | Transporta `m.Coprime n` para os valores absolutos dos inteiros. |
| `Int.modEq_and_modEq_iff_modEq_mul … .mp` | Com módulos coprimos, duas congruências equivalem a uma congruência módulo o produto. |
| `simpa using hxy` | Ajusta a coerção `(m * n : ℕ)` vista em `ℤ`. |

Aqui não é necessário repetir a construção da solução: a unicidade é obtida
diretamente da equivalência entre “congruente módulo `m` e módulo `n`” e
“congruente módulo `m * n`” quando os módulos são coprimos.

### 4.5 `crt_zmod_equiv` — o isomorfismo de anéis

```lean
def crt_zmod_equiv (m n : ℕ) (h : m.Coprime n) :
    ZMod (m * n) ≃+* ZMod m × ZMod n :=
  ZMod.chineseRemainder h
```

Aqui se usa `def`, e não `theorem`, porque o resultado é um **dado**: um
isomorfismo de anéis. Em Lean, `theorem` exige que o tipo da declaração esteja
em `Prop`; declarar um isomorfismo como teorema produziria o erro “type of
theorem … is not a proposition”.

O mapa é a redução

```text
x ↦ (x mod m, x mod n),
```

e sua inversa recombina o par via TCR. Essa declaração é a tradução algébrica
exata do enunciado de existência e unicidade:

- sobrejetividade = existência;
- injetividade = unicidade.

### 4.6 `crt_iff_components` — igualdade por componentes

```lean
theorem crt_iff_components (m n : ℕ) (h : m.Coprime n)
    (x y : ZMod (m * n)) :
    x = y ↔
      ZMod.chineseRemainder h x = ZMod.chineseRemainder h y :=
  (ZMod.chineseRemainder h).injective.eq_iff.symm
```

Como o mapa do TCR é injetivo, duas classes são iguais em `ZMod (m * n)` se, e
somente se, suas imagens no produto são iguais. O lado direito é uma igualdade
de pares; por `Prod.ext_iff`, equivale a

```text
(x mod m = y mod m) ∧ (x mod n = y mod n).
```

Esse é o critério que permite transportar uma igualdade modular para os
componentes coprimos. Ele é útil, por exemplo, quando se quer provar uma
igualdade módulo `p * q` provando separadamente as igualdades módulo `p` e
módulo `q`.

### 4.7 Síntese da formalização

| Declaração | Conteúdo formal |
|---|---|
| `crt_exists` | Existência em `ℕ` para dois módulos coprimos. |
| `crt_unique` | Unicidade em `ℕ` módulo `m * n`. |
| `crt_int` | Existência em `ℤ` para resíduos arbitrários. |
| `crt_int_unique` | Unicidade em `ℤ` módulo `m * n`. |
| `crt_zmod_equiv` | Isomorfismo `ZMod (m * n) ≃+* ZMod m × ZMod n`. |
| `crt_iff_components` | Igualdade em `ZMod (m * n)` iff igualdade das imagens no produto. |

As seis declarações cobrem o TCR em suas formulações mais usuais: aritmética de
naturais, aritmética de inteiros e álgebra de anéis. A formalização é
deliberadamente modular: cada declaração reutiliza resultados da Mathlib ou
declarações anteriores, sem duplicar provas.

---

## 5. Verificação e compilação

### 5.1 Comando de compilação

```bash
cd formal_verification
./build.sh
```

O script compila, nesta ordem:

1. `FormalVerification/ChineseRemainder.lean`;
2. `FormalVerification.lean`;
3. `CheckAxioms.lean`.

A saída observada é:

```text
==> ChineseRemainder.lean
==> FormalVerification.lean
==> CheckAxioms.lean (diagnóstico)
'FormalVerification.crt_exists' depends on axioms: [propext, Classical.choice, Quot.sound]
'FormalVerification.crt_unique' depends on axioms: [propext, Classical.choice, Quot.sound]
'FormalVerification.crt_int' depends on axioms: [propext, Classical.choice, Quot.sound]
'FormalVerification.crt_int_unique' depends on axioms: [propext, Quot.sound]
'FormalVerification.crt_zmod_equiv' depends on axioms: [propext, Classical.choice, Quot.sound]
'FormalVerification.crt_iff_components' depends on axioms: [propext, Classical.choice, Quot.sound]

Compilação concluída. Nenhum 'sorry' ou axioma artificial é usado;
veja acima a lista de axiomas (apenas os padrão do Lean/Mathlib).
```

### 5.2 Ausência de `sorry`

O comando

```bash
grep -rn -E "\bsorry\b|\badmit\b|^\s*axiom " formal_verification/FormalVerification
```

não produz saída. Isso indica que não há:

- `sorry`, que fecharia uma meta sem prova;
- `admit`, que é uma forma equivalente de admitir uma meta;
- `axiom` local, que introduziria uma hipótese não provada.

### 5.3 Axiomas usados

Os axiomas listados são os axiomas padrão do Lean/Mathlib:

- **`propext`**: extensionalidade proposicional; duas proposições logicamente
  equivalentes são iguais.
- **`Classical.choice`**: princípio da escolha na forma usada pela lógica
  clássica.
- **`Quot.sound`**: princípio de soundness para quocientes.

Esses axiomas são aceitos pela comunidade Lean/Mathlib. O ponto relevante é que
não há axioma específico do projeto, nem `sorryAx`. A declaração
`crt_int_unique` usa apenas `propext` e `Quot.sound`, o que é consistente com
sua prova mais direta.

### 5.4 Reprodutibilidade

A versão do Lean está fixada em `lean-toolchain`:

```text
leanprover/lean4:v4.36.0
```

A versão da Mathlib está fixada em `lakefile.toml`:

```toml
rev = "v4.36.0"
```

Assim, a compilação é reprodutível em uma instalação limpa, desde que as
dependências sejam obtidas com `lake exe cache get` e `lake build`, conforme
descrito em `formal_verification/README.md`.

---

## 6. Relação com o restante do projeto

### 6.1 Onde o TCR é usado no código Python

| Função Python | Uso do TCR |
|---|---|
| `numbertheory.crt` | Resolve sistemas com módulos dois a dois coprimos, combinando congruências duas a duas. |
| `rsa.sign_crt` | Calcula a assinatura nos componentes `p` e `q` e recombina o resultado via TCR. |

### 6.2 Correspondência conceitual

| Declaração Lean | Uso correspondente no Python | O que a formalização garante |
|---|---|---|
| `crt_exists`, `crt_unique` | `numbertheory.crt` | O sistema tem solução única módulo o produto dos módulos. |
| `crt_zmod_equiv`, `crt_iff_components` | `rsa.sign_crt` | A redução módulo `p` e `q` é um isomorfismo de anéis; igualdades podem ser checadas por componentes. |

Essa tabela expressa uma **correspondência conceitual**, não uma verificação do
código. A formalização prova o teorema abstrato; o Python implementa uma versão
concreta. Um erro de implementação, de serialização ou de uso da API não seria
detectado pela prova em Lean.

### 6.3 Por que formalizar apenas o TCR?

O TCR foi escolhido por três razões:

1. **Centralidade:** ele é o resultado que sustenta a recombinação modular usada
   na assinatura CRT e na resolução de sistemas de congruências.
2. **Clareza:** o enunciado é preciso, bem delimitado e independente de
   detalhes de implementação.
3. **Viabilidade:** a Mathlib já oferece construções como
   `Nat.chineseRemainder` e `ZMod.chineseRemainder`, o que permite concentrar o
   trabalho na compreensão e na organização da prova, em vez de reimplementar
   aritmética básica.

A formalização do RSA exigiria hipóteses adicionais sobre primos, totiente,
expoentes e periodicidade de potências. A formalização do ataque de cegamento
exigiria modelar oráculos e probabilidade. Esses escopos foram deliberadamente
excluídos para manter o trabalho focado e verificável.

### 6.4 Validação empírica do código Python

Embora não faça parte da prova formal, o código Python do projeto é validado
empiricamente por `tests.py`, que executa 15 testes de unidade e integração.
Entre eles estão testes do TCR, do RSA, da assinatura CRT, do ataque de
cegamento, da blockchain e do cenário fim a fim. A demonstração `demo.py`
reproduz numericamente os exemplos discutidos neste relatório.

Essa validação empírica é complementar à prova formal, não substituta dela: os
testes aumentam a confiança no código, mas não demonstram teoremas.

---

## 7. Limitações e ameaças à validade

1. **A prova é do modelo matemático, não do código.** A formalização prova o TCR
   abstrato. O código Python pode conter bugs que a prova não vê.
2. **Escopo binário.** A formalização cobre dois módulos coprimos. A rotina
   Python aceita uma lista arbitrária de módulos. A extensão formal para listas
   exigiria indução ou composição sucessiva, e não foi incluída.
3. **Sem extração.** Não há extração de código Lean para Python nem ligação
   automática entre os dois. A correspondência é argumentada, não provada.
4. **Base de confiança.** A prova depende da correção do kernel do Lean, da
   Mathlib e das versões fixadas. A confiança na Mathlib é compartilhada pela
   comunidade, mas continua sendo uma hipótese metodológica.
5. **Axiomas clássicos.** `propext`, `Classical.choice` e `Quot.sound` são
   axiomas padrão. Eles não são “gratuitos”, mas são o preço usual de trabalhar
   com lógica clássica e quocientes.
6. **Fora do escopo.** A correção do RSA, a blockchain, o ataque de cegamento e
   o teste de primalidade não foram formalizados.

---

## 8. Conclusão

Este trabalho formalizou em Lean 4 + Mathlib o Teorema Chinês dos Restos, com
existência e unicidade em `ℕ` e em `ℤ`, além da forma algébrica como isomorfismo
de anéis e de um critério de igualdade por componentes. A formalização compila
sem `sorry` e sem axiomas artificiais; os únicos axiomas usados são os padrão do
Lean/Mathlib.

O resultado é uma prova verificável por máquina de um teorema central para a
aritmética modular e para aplicações como a assinatura RSA via TCR. Ao mesmo
tempo, o trabalho delimita claramente o que foi e o que não foi provado: a
verificação cobre o TCR, não o código Python nem o RSA como um todo. Essa
distinção é essencial para uma avaliação academicamente honesta do que a
formalização oferece.

Como trabalhos futuros, podem-se citar:

- a generalização do TCR para uma família finita arbitrária de módulos;
- a formalização da correção do RSA;
- a modelagem formal do ataque de cegamento;
- a ligação formal entre a especificação e uma implementação executável.

---

## 9. Referências

1. **Lean 4.** *The Lean Theorem Prover*. Disponível em:
   <https://lean-lang.org/>.
2. **Mathlib4.** *The Lean Mathematical Library*. Disponível em:
   <https://github.com/leanprover-community/mathlib4>.
3. **AVIGAD, J.; DE MOURA, L.; KONG, S.** *Theorem Proving in Lean 4*.
   Disponível em: <https://lean-lang.org/theorem_proving_in_lean4/>.
4. **BUENO, A.; et al.** *Mathematics in Lean*. Disponível em:
   <https://leanprover-community.github.io/mathematics_in_lean/>.
5. **GAUSS, C. F.** *Disquisitiones Arithmeticae*. 1801.
6. **IRELAND, K.; ROSEN, M.** *A Classical Introduction to Modern Number
   Theory*. 2. ed. Springer, 1990.
7. **DUMMIT, D. S.; FOOTE, R. M.** *Abstract Algebra*. 3. ed. Wiley, 2003.
8. **RIVEST, R. L.; SHAMIR, A.; ADLEMAN, L.** *A Method for Obtaining Digital
   Signatures and Public-Key Cryptosystems*. Communications of the ACM, 1978.
9. **CHAUM, D.** *Blind Signatures for Untraceable Payments*. CRYPTO, 1982.
