# Ataque ao RSA — blockchain, criptografia e segurança aplicada

Este repositório implementa, em Python, uma **blockchain didática que usa
assinaturas RSA para autorizar transações**. A partir do código funcional, o
projeto discute a teoria que sustenta a implementação e ataca o próprio modelo.

O foco não é construir uma blockchain de produção, mas reunir, em um único
ambiente, os mecanismos que tornam esse tipo de sistema possível — aritmética
modular, geração de chaves, assinaturas digitais, funções de hash, Teorema
Chinês dos Restos, árvores de Merkle e prova de trabalho — e mostrar onde eles
podem falhar.

## O que o projeto contém

- **Blockchain**: blocos encadeados por hash, prova de trabalho, mempool,
  validação de transações, estado de saldos e contadores, recompensa de bloco.
- **RSA**: geração de chaves, assinatura e verificação, assinatura via CRT,
  serialização de assinaturas e dois modos de hash (`livro` e `fdh`).
- **Ataques**: ataque de cegamento contra RSA _textbook_ e simulação do ataque
  de Bellcore em um ramo da assinatura CRT.
- **Avaliação empírica**: 15 testes de unidade e integração e uma demonstração
  numérica comentada.

O relatório completo está em [`RELATORIO.md`](RELATORIO.md).

## Estrutura

```text
.
├── README.md
├── RELATORIO.md               ← fundamentação, implementação, ataques e resultados
├── numbertheory.py            ← mdc, Euclides estendido, inverso, TCR, Miller–Rabin
├── rsa.py                     ← chaves, FDH, assinatura/verificação, CRT, Bellcore
├── utils.py                   ← endereços, hash, árvore de Merkle
├── attack.py                   ← oráculo de assinatura, ataque de cegamento, cenário
├── tests.py                   ← 15 testes de unidade e integração
├── demo.py                    ← demonstração numérica comentada
└── blockchain/
    ├── block.py               ← bloco e mineração
    ├── chain.py               ← cadeia, carteira e validação
    ├── state.py               ← saldos e contadores
    └── transition.py          ← transações e assinatura
```

## Como executar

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
ok      política do serviço
ok      ataque de cegamento
ok      utils
ok      blockchain
ok      cenário de ataque

todos os 16 testes passaram
```

Os testes usam chaves pequenas (128 bits; a demonstração usa 256) e dificuldade
de mineração baixa para rodar rapidamente. Por padrão, `Carteira()` usa chaves
de 1024 bits e `Blockchain()` usa 16 bits de dificuldade.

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

## Como a blockchain funciona

Cada transação informa a chave pública do remetente, o destino, o valor, um
contador e uma assinatura. O contador impede replay: cada transação de um mesmo
remetente deve usar o próximo valor da sequência. O estado mantém saldos e
contadores por endereço.

O bloco contém índice, hash do anterior, timestamp, alvo de mineração, raiz de
Merkle das transações, nonce e dados da recompensa. A mineração procura um nonce
que faça o hash do bloco ser menor que o alvo. A validação recalcula o hash,
confere o encadeamento e reaplica as transações desde o gênese.

O endereço de uma carteira é derivado da chave pública: SHA-256 de uma
serialização de `(n, e)` truncado em 20 bytes. A recompensa de bloco é creditada
ao endereço do minerador.

## Os ataques

### Ataque de cegamento

O serviço de assinatura (`attack.ServicoDeAssinatura`) tem o mesmo código nos
dois modos: recebe um documento, calcula o representante `rep = H(documento)`,
recusa representantes proibidos pela sua política, registra os que assina e
devolve `repᵈ mod n`. A única diferença entre os modos é a função `H`.

O atacante quer a assinatura de uma mensagem `m` que o serviço recusa. Ele
escolhe `r` coprimo com `n`, calcula `c = H(m)·rᵉ mod n`, envia os bytes de `c`
e multiplica a resposta por `r⁻¹ mod n`. Como `x ↦ xᵉ` é uma bijeção de
`(ℤ/nℤ)*`, o valor `c` é uniforme e não revela `H(m)`.

- No modo `livro`, `H(bytes(c)) = c`, a resposta é `cᵈ` e o atacante obtém
  `H(m)ᵈ`: uma assinatura válida de `m`, sem conhecer `d` e sem que o
  representante de `m` tenha sido consultado (falsificação no sentido EUF-CMA).
- No modo `fdh`, a resposta é `H(bytes(c))ᵈ`. Para que ela desse `H(m)ᵈ` após o
  cegamento ser desfeito, seria preciso `H(bytes(c)) ≡ H(m)·rᵉ`, isto é,
  inverter `H`. O ataque falha (`AtaqueFalhou`).

O FDH só protege porque o serviço aplica o hash antes de elevar a `d`: um
serviço que expõe a potência crua `xᵈ mod n` é vulnerável mesmo com FDH na
verificação (ver `teste_ataque_cego`).

O cenário fim a fim (`attack.cenario`) usa esse ataque para forjar uma transação
em nome da vítima, cujo serviço proíbe essa transação. No modo `'livro'`, a
transação é aceita e o saldo é desviado; no modo `'fdh'`, o ataque não se
completa.

### Ataque de Bellcore

A assinatura via CRT calcula `s_p` e `s_q` separadamente. Se uma falha corromper
apenas um dos ramos, a assinatura deixa de verificar. Em um cenário real, o erro
permite calcular `mdc(sᵉ - H(m), n)` e fatorar `n`. A implementação simula a
falha e verifica que a assinatura é rejeitada; a etapa de fatoração não é
executada.

## Resultados

- `python3 tests.py`: **16/16 testes passam**.
- A blockchain valida blocos, rejeita transações duplicadas, rejeita assinaturas
  malformadas e detecta adulteração de recompensa.
- No cenário fim a fim, o ataque de cegamento forja uma assinatura válida no modo
  `'livro'` e falha no modo `'fdh'`.
- A assinatura via CRT coincide com a assinatura direta; a falha injetada em um
  ramo produz uma assinatura inválida.

## Limitações

- O projeto é didático: não há rede ponto a ponto, consenso distribuído,
  persistência nem reorganização de cadeia.
- A dificuldade de mineração é fixa; não há ajuste periódico.
- Não há taxas, limite de bloco nem política de priorização.
- A criptografia usa a biblioteca padrão do Python, sem proteção contra canais
  laterais; as chaves ficam em memória.
- O teste de primalidade é probabilístico e o hash FDH é uma construção
  determinística sobre SHA-256.
