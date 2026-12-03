# Blockchain com assinaturas RSA: implementação, fundamentação teórica e ataque

## Resumo

Este relatório descreve o desenvolvimento de uma blockchain didática, escrita em
Python, cujas transações são autorizadas por assinaturas RSA. O ponto de partida
é uma implementação funcional; a partir dela, o texto reconstrói a teoria que
sustenta cada mecanismo empregado — aritmética modular, geração de chaves,
correção do RSA, assinaturas digitais, funções de hash, Teorema Chinês dos Restos,
árvores de Merkle e prova de trabalho — e, em seguida, ataca a própria
implementação.

O ataque central é o de cegamento contra RSA _textbook_. Quando o signatário
aceita assinar inteiros arbitrários, a propriedade multiplicativa do RSA permite
que um atacante obtenha uma assinatura válida sem conhecer a chave privada.
Também é simulado o ataque de Bellcore, que explora uma falha em um dos ramos da
assinatura calculada via Teorema Chinês dos Restos. Os resultados mostram que o
ataque de cegamento forja uma transação válida no modo _textbook_ e deixa de
funcionar quando o serviço restringe o domínio de assinatura ao hash de mensagens
submetidas. A avaliação é empírica, apoiada em 15 testes automatizados e em uma
demonstração numérica.

**Palavras-chave:** blockchain; RSA; assinaturas digitais; ataque de cegamento;
Teorema Chinês dos Restos; segurança aplicada.

---

## 1. Introdução

Blockchains são estruturas de dados mantidas por vários participantes e usadas
para registrar operações de forma verificável. Em geral, a integridade da
cadeia é protegida por funções de hash e por um mecanismo de consenso, enquanto a
autorização das operações é feita por assinaturas digitais. Neste projeto, o
esquema de assinatura escolhido foi o RSA, por ser simples de implementar e por
permitir discutir, em um único ambiente, tópicos centrais de teoria dos números e
de criptografia aplicada.

O objetivo do trabalho não foi construir uma blockchain pronta para produção, mas
montar um modelo completo o suficiente para que a teoria pudesse ser discutida a
partir do código. A implementação cobre geração de chaves, assinatura e
verificação, transações, blocos, mineração, validação da cadeia e um cenário de
ataque fim a fim. A partir desse material, o relatório procura responder a três
perguntas:

1. quais resultados matemáticos tornam a implementação possível;
2. como esses resultados aparecem no código;
3. em que condições a implementação pode ser atacada.

O escopo é deliberadamente didático. Não há rede ponto a ponto, consenso entre
nós, persistência em disco, ajuste de dificuldade nem proteção contra canais
laterais. Essas ausências são discutidas como limitações, e não como falhas
acidentais do modelo.

O restante do texto está organizado da seguinte forma. A Seção 2 apresenta a
fundamentação teórica. A Seção 3 descreve a implementação. A Seção 4 explica a
metodologia de avaliação. A Seção 5 apresenta os ataques. A Seção 6 discute os
resultados e as limitações, e a Seção 7 conclui.

---

## 2. Fundamentação teórica

### 2.1 Congruências e o Teorema Chinês dos Restos

Para inteiros `a`, `b` e um módulo positivo `n`, escreve-se

```text
a = b (mod n)
```

quando `n` divide `a - b`. A relação é de equivalência e é compatível com soma e
produto, o que permite manipular congruências quase como igualdades.

O Teorema Chinês dos Restos (TCR) afirma que, se `m` e `n` são coprimos, então o
sistema

```text
x = a (mod m)
x = b (mod n)
```

tem solução, e duas soluções quaisquer são congruentes módulo `m · n`. A
existência segue da identidade de Bézout: como `mdc(m, n) = 1`, existem inteiros
`u` e `v` tais que `u · m + v · n = 1`. A partir dela constroem-se os
idempotentes `e₁ = v · n` e `e₂ = u · m`, que valem `1` em um módulo e `0` no
outro; a solução é `x = a · e₁ + b · e₂`. A unicidade segue de que `m` e `n`
dividem `x - y` e, sendo coprimos, `m · n` também divide.

No projeto, o TCR aparece em dois pontos. A função `numbertheory.crt` resolve
sistemas com uma lista de módulos dois a dois coprimos, combinando as
congruências sucessivamente. A função `rsa.sign_crt` usa o caso de dois módulos,
com os primos `p` e `q`, para calcular assinaturas de forma mais eficiente.

Um exemplo pequeno: para `x = 2 (mod 5)` e `x = 3 (mod 7)`, a solução é
`x = 17`, única módulo `35`. A implementação retorna exatamente esse
representante canônico.

### 2.2 RSA: geração de chaves e correção

O RSA parte de dois primos distintos `p` e `q`, define `n = p · q` e
`/phi(n) = (p - 1)(q - 1)`. Escolhe-se um expoente público `e` coprimo com `/phi(n)` e
calcula-se o expoente privado `d` como o inverso de `e` módulo `/phi(n)`, de modo
que

```text
e · d = 1 (mod /phi(n)).
```

A chave pública é o par `(n, e)`; a chave privada é `d`, acompanhada de `p` e
`q` quando se deseja usar o TCR.

A correção da descriptografia, `(mᵉ)ᵈ = m (mod n)`, é imediata quando
`mdc(m, n) = 1`, pois o Teorema de Euler garante que
`m^/phi(n) = 1 (mod n)`. O caso em que `m` não é coprimo com `n` também é válido,
mas exige o TCR: se `m = 0 (mod p)`, então ambos os lados são `0` módulo `p`;
caso contrário, aplica-se o Pequeno Teorema de Fermat módulo `p`. O mesmo
argumento vale módulo `q`, e a igualdade segue módulo `n = p · q`. Esse detalhe
importa porque, em uma implementação real, a mensagem pode ser múltipla de `p`
ou de `q`.

O exemplo clássico usado na demonstração é `p = 61`, `q = 53`, `n = 3233`,
`/phi(n) = 3120`, `e = 17` e `d = 2753`. A demonstração inclui o caso `m = 61`, que
não é coprimo com `n`, justamente para evidenciar a necessidade do argumento via
TCR.

### 2.3 Assinaturas digitais com RSA

Uma assinatura RSA aplica a chave privada a um representante da mensagem. Com
hash, o procedimento é

```text
s = H(m)ᵈ mod n,
```

e a verificação consiste em checar

```text
sᵉ = H(m) (mod n).
```

A assinatura só é válida se o verificador obtiver o mesmo representante que o
signatário usou. A segurança do esquema depende da dificuldade de extrair raízes
`e`-ésimas módulo `n` sem conhecer a fatoração de `n`, além das propriedades da
função de hash.

Na implementação, a chave privada é representada pelo campo `d`, e `p` e `q` são
mantidos opcionalmente para a assinatura via TCR. A verificação rejeita
assinaturas fora do intervalo `[0, n)` e compara `sᵉ mod n` com o hash da
mensagem.

### 2.4 RSA _textbook_ e _full-domain hash_

A implementação oferece dois modos de mapeamento da mensagem para um inteiro
módulo `n`:

- **`livro`**: o próprio inteiro da mensagem é reduzido módulo `n`. É o RSA
  _textbook_, sem padding. Todo inteiro em `[0, n)` é um representante válido.
- **`fdh`**: um _full-domain hash_ determinístico, que expande SHA-256 com um
  contador até cobrir o tamanho de `n` e reduz o resultado módulo `n`.

A diferença é conceitual e prática. No modo `livro`, a função de assinatura é
multiplicativa:

```text
S(x · y) = S(x) · S(y) (mod n).
```

Essa propriedade é conveniente para a teoria, mas perigosa quando o signatário
expõe uma interface que assina inteiros arbitrários. O modo `fdh` procura
destruir a estrutura algébrica da mensagem, aproximando o hash de uma função
aleatória. Ainda assim, como será discutido, o hash sozinho não impede o ataque
se o oráculo continuar assinando inteiros arbitrários: a proteção efetiva está
em restringir o domínio do que é assinado.

### 2.5 Assinatura via Teorema Chinês dos Restos

Calcular `H(m)ᵈ mod n` diretamente usa um expoente do tamanho de `n`. Como o
signatário conhece `p` e `q`, pode calcular a assinatura separadamente em cada
primo:

```text
d_p = d mod (p - 1),     s_p = H(m)^d_p mod p,
d_q = d mod (q - 1),    s_q = H(m)^d_q mod q.
```

Em seguida, recombina-se o par via TCR:

```text
k = q⁻¹ · (s_p - s_q) mod p,
s = s_q + k · q mod n.
```

O resultado é idêntico ao da exponenciação direta, mas com expoentes e módulos
menores. A implementação usa essa forma em `rsa.sign_crt`, o que também permite
simular uma falha em apenas um dos ramos.

### 2.6 Ataque de cegamento

O ataque de cegamento explora a multiplicatividade do RSA _textbook_. Suponha que
um serviço assine qualquer inteiro `x` submetido, devolvendo `xᵈ mod n`, e que o
atacante queira a assinatura de uma mensagem `m` sem conhecer `d`.

O atacante escolhe um inteiro `r` coprimo com `n`, calcula

```text
c = H(m) · rᵉ mod n
```

e pede ao serviço a assinatura de `c`. O serviço devolve

```text
s' = cᵈ = H(m)ᵈ · r (mod n).
```

Multiplicando por `r⁻¹` módulo `n`, obtém-se

```text
s = s' · r⁻¹ = H(m)ᵈ (mod n),
```

que é uma assinatura válida de `m`. O signatário não precisa saber qual mensagem
assinou; por isso o nome “cegamento”. Em um sistema de assinaturas cegas, esse
comportamento é uma funcionalidade. Em uma blockchain que usa RSA _textbook_ como
autorização de transações, ele se torna uma vulnerabilidade.

### 2.7 Ataque de Bellcore

O ataque de Bellcore explora erros de hardware durante a assinatura via TCR. Se
o dispositivo calcula um dos ramos (`s_q`, por exemplo) corretamente, mas uma
falha corrompe o outro (`s_p`), a assinatura resultante `s` satisfaz a congruência em um primo e falha
no outro. Assim,

```text
sᵉ - H(m) = 0 (mod q)    mas    sᵉ - H(m) ≢ 0 (mod p).
```

Portanto `mdc(sᵉ - H(m), n)` revela `q` (ou `p`), e a fatoração de `n` expõe a
chave privada. A implementação simula a falha somando `1` ao ramo `s_p`; o
objetivo didático é observar que a assinatura deixa de verificar. A etapa de
fatoração propriamente dita não é executada, mas o argumento teórico é
apresentado porque explica por que um único erro pode destruir a chave.

### 2.8 Blockchain: blocos, Merkle e prova de trabalho

A blockchain implementada segue o modelo de blocos encadeados por hash. Cada
bloco contém um índice, o hash do bloco anterior, um timestamp, um alvo de
mineração, a raiz de Merkle das transações, um nonce e os dados da recompensa. O
hash do bloco é calculado sobre uma serialização determinística desses campos.

A raiz de Merkle resume a lista de transações. As folhas são hasheadas com um
prefixo `0x00` e os nós internos com um prefixo `0x01`, o que evita ambiguidade
entre folhas e nós. Quando a quantidade de nós em um nível é ímpar, o último é
duplicado; por isso, listas como `[a, b, c]` e `[a, b, c, c]` têm a mesma raiz.
Nesta cadeia isso não é explorável, pois o contador impede que a mesma transação
apareça duas vezes em um bloco válido. A raiz permite detectar qualquer
alteração em uma transação a partir de um único hash de 32 bytes no cabeçalho.

A prova de trabalho consiste em encontrar um nonce tal que o hash do bloco, visto
como inteiro, seja menor que o alvo. Com dificuldade `d`, o alvo é `2^(256-d)`,
de modo que cada tentativa tem probabilidade `2^-d` de sucesso. A mineração é,
portanto, um processo de tentativa e erro; a validação, por outro lado, é barata:
basta recalcular um hash e compará-lo ao alvo.

O estado da cadeia é mantido no modelo de contas: cada endereço tem saldo e
contador. O contador impede a reutilização de uma assinatura (replay), pois cada
transação de um mesmo remetente deve usar o próximo valor da sequência. A
recompensa de bloco é uma operação de coinbase que credita um valor fixo ao
endereço indicado pelo minerador.

---

## 3. Implementação

### 3.1 Organização do código

O projeto está organizado da seguinte forma:

```text
.
├── numbertheory.py    ← aritmética modular, primos e TCR
├── rsa.py             ← chaves, hash, assinatura e verificação
├── utils.py           ← hash, endereços e árvore de Merkle
├── attack.py           ← oráculo de assinatura e ataques
├── blockchain/
│   ├── transition.py  ← transações
│   ├── state.py       ← saldos e contadores
│   ├── block.py       ← bloco e mineração
│   └── chain.py       ← cadeia, carteira e validação
├── tests.py           ← 15 testes de unidade e integração
└── demo.py            ← demonstração numérica comentada
```

A separação não é apenas estética. `numbertheory.py` concentra as rotinas
matemáticas; `rsa.py` usa essas rotinas para construir o esquema de assinatura;
`blockchain/` usa o esquema sem conhecer detalhes de sua implementação interna.
Essa divisão facilita testar cada camada e substituir o esquema criptográfico
sem reescrever a cadeia.

### 3.2 Aritmética modular e geração de primos

`numbertheory.py` implementa:

- `mdc`, pelo algoritmo de Euclides;
- `euclides_estendido`, que devolve `(g, x, y)` com `a·x + b·y = g`;
- `inverso_mod`, que usa o Euclides estendido e normaliza o resultado para
  `[0, n)`;
- `crt`, que combina congruências iterativamente;
- `miller_rabin`, com 91 ("primo" preferido do Luciano kkk) rodadas e bases aleatórias;
- `gerar_primo`, que força o bit mais alto e o bit menos significativo, garante
  tamanho exato e testa primalidade;
- `ordem` e `unidades`, usadas em experimentos com o grupo multiplicativo.

O TCR é implementado de forma incremental. A cada passo, mantém-se uma solução
parcial `x` válida módulo `M`, o produto dos módulos já processados. Para o novo
módulo `m`, procura-se `t` tal que

```text
x + M·t = r (mod m),
```

o que dá `t = (r - x)·M⁻¹ mod m`. A solução é atualizada para `x + M·t`, e `M`
passa a `M·m`. Ao final, `x mod M` é o representante canônico.

O teste de primalidade é probabilístico. Miller-Rabin nunca aceita um composto
com certeza absoluta, mas pode aceitar um composto com probabilidade pequena. Com
91 rodadas, a probabilidade de erro é inferior a `4⁻⁹¹`. Para os testes do
projeto, isso é suficiente; para produção, recomenda-se usar bibliotecas
auditadas e parâmetros adequados.

### 3.3 Camada criptográfica

`rsa.py` define a estrutura `Chave`, com `n`, `e`, `d`, `p` e `q`. A geração de
chaves escolhe `p` e `q` com metade dos bits cada, verifica que são distintos,
calcula `/phi(n)`, exige `mdc(e, /phi(n)) = 1` e obtém `d` por inverso modular.

O hash tem dois modos. No modo `livro`, a mensagem é interpretada como inteiro
grande e reduzida módulo `n`. No modo `fdh`, blocos de SHA-256 são concatenados
com um contador até atingir o tamanho do módulo, e o resultado é reduzido módulo
`n`. O modo `fdhl` é um alias de `fdh`, mantido por compatibilidade.

A assinatura direta é `pow(H(m), d, n)`. A assinatura CRT calcula `d_p`, `d_q`,
`s_p` e `s_q` e recombina com o inverso de `q` módulo `p`. A opção `falha=True`
corrompe `s_p`, simulando o cenário de Bellcore. Há também `sign_raw`, que assina
um inteiro sem hash; é essa função que o oráculo do ataque expõe.

A verificação checa o formato da assinatura, rejeita valores fora de `[0, n)` e
compara `sᵉ mod n` com o hash. A classe `Esquema` encapsula o modo de hash e
oferece uma interface de alto nível para a blockchain, serializando assinaturas
como bytes.

### 3.4 Transações e estado

Uma transação contém a chave pública do remetente (`de_n`, `de_e`), o endereço de
destino, o valor, um contador e a assinatura. O payload é a serialização JSON
determinística dos campos, com chaves ordenadas. A assinatura cobre exatamente
esse payload; qualquer alteração em valor, destino ou contador invalida a
assinatura.

O identificador da transação é o SHA-256 do payload junto com a assinatura. Esse
identificador é usado para impedir duplicatas na mempool. O estado mantém saldos
e contadores por endereço. Ao aplicar uma transação, o estado verifica formato,
assinatura, contador esperado e saldo suficiente; em seguida, debita o remetente,
credita o destinatário e incrementa o contador. A coinbase apenas credita a
recompensa, sem consumir contador.

O endereço é derivado da chave pública: calcula-se o SHA-256 de uma serialização
com prefixos de tamanho para `n` e `e` e tomam-se os primeiros 20 bytes. Assim, o
endereço é estável e verificável, mas não revela diretamente a chave privada.

### 3.5 Blocos e mineração

O bloco é montado com o índice seguinte, o hash do bloco anterior, o alvo, a
lista de transações válidas e os dados da recompensa. O timestamp é preenchido no
momento da criação. A mineração incrementa o nonce até que o hash do cabeçalho
seja menor que o alvo.

O hash do bloco inclui a raiz de Merkle das transações, mas não as transações
individualmente. Isso é suficiente para comprometer o conjunto: alterar uma
transação muda sua folha, muda a raiz e, portanto, muda o hash do bloco. O hash
também inclui o endereço e o valor da recompensa, o que impede que um minerador
altere a recompensa sem refazer a prova de trabalho.

A mempool é uma lista de transações pendentes. Ao receber uma transação, a cadeia
verifica formato e assinatura, rejeita duplicatas e aplica a transação sobre uma
cópia do estado, junto com as pendentes anteriores. Se qualquer etapa falhar, a
transação não entra na mempool. Na mineração, as transações são reaplicadas em
ordem; as inválidas são descartadas e as válidas entram no bloco.

### 3.6 Validação da cadeia

`validar_cadeia` reconstrói o estado desde o bloco gênese. Para cada bloco, ela
verifica:

1. índice correto e encadeamento pelo hash do anterior;
2. alvo válido e igual ao alvo esperado;
3. timestamp inteiro e não anterior ao do bloco anterior, e nonce inteiro não
   negativo;
4. raiz de Merkle igual à recalculada a partir das transações;
5. prova de trabalho, recalculando o hash;
6. validade de cada transação, na ordem;
7. valor exato da recompensa;
8. coinbase aplicável ao endereço indicado.

O gênese tem regras próprias: índice zero, hash anterior nulo, sem transações,
sem recompensa, timestamp inteiro não negativo e com prova de trabalho válida. A validação é determinística e
pode ser repetida por qualquer participante que tenha a cadeia.

---

## 4. Metodologia de avaliação

A avaliação foi empírica. O projeto não usa uma rede real nem dados de produção;
os experimentos rodam localmente, com chaves pequenas e dificuldade baixa, para
que os resultados sejam reproduzíveis em tempo aceitável.

Os testes usam chaves de 128 bits (a demonstração usa 256) e dificuldade de
mineração entre 3 e 4 bits. Por padrão, a carteira usa chaves de 1024 bits e a
blockchain usa 16 bits de dificuldade. A diferença é intencional: chaves pequenas tornam a execução rápida,
mas não oferecem segurança real.

`tests.py` reúne 15 testes de unidade e integração. Eles cobrem mdc, Euclides
estendido, inverso modular, TCR, Miller-Rabin, geração de primos, ordem e
unidades, RSA básico, FDH, RSA _textbook_, exemplo numérico do RSA, assinatura
CRT, ataque de cegamento, utilitários, blockchain e o cenário de ataque fim a
fim. `demo.py` complementa os testes com uma execução comentada, exibindo os
valores intermediários dos exemplos.

Essa abordagem mostra que o código executa e que os cenários esperados ocorrem,
mas não demonstra segurança. Ela também não substitui uma análise de segurança
mais ampla; o que se pode afirmar é que a implementação se comporta como descrito
nos casos testados.

---

## 5. Ataque à implementação

### 5.1 Modelo de ameaça

O atacante conhece a chave pública da vítima, isto é, `n` e `e`. Ele não conhece
`d`, `p` nem `q`, e não tem acesso ao armazenamento da vítima. O que ele tem é
acesso a um serviço de assinatura que, no modo _textbook_, assina qualquer
inteiro submetido. O objetivo é produzir uma transação válida em nome da vítima,
sem que ela a tenha assinado.

Esse modelo é realista em sistemas que oferecem assinatura como serviço sem
restringir o domínio das mensagens. Ele também corresponde à interface
implementada em `ServicoDeAssinatura`, que em modo `livro` chama `sign_raw`.

### 5.2 Execução do ataque de cegamento

O ataque implementado em `attack.ataque_cego` segue exatamente a derivação da
Seção 2.6:

1. calcula o representante `H(m)` da transação maliciosa;
2. sorteia `r` em `[1, n-1]` até obter `mdc(r, n) = 1`;
3. calcula `c = H(m)·rᵉ mod n`;
4. pede ao oráculo a assinatura de `c`;
5. multiplica o resultado por `r⁻¹ mod n`;
6. verifica a assinatura obtida com a chave pública.

Se a verificação falhar, o ataque levanta erro. Se passar, o atacante tem uma
assinatura válida para a transação original, sem ter pedido ao serviço que a
assinasse explicitamente.

### 5.3 Cenário fim a fim na blockchain

`attack.cenario` monta o ataque completo:

1. cria uma blockchain com dificuldade 4 e um esquema de hash;
2. cria duas carteiras, vítima e atacante;
3. a vítima minera um bloco e recebe a recompensa;
4. o atacante monta uma transação da vítima para si mesmo, com metade do saldo;
5. o atacante usa o serviço de assinatura da vítima como oráculo;
6. obtém a assinatura por cegamento e a anexa à transação;
7. a cadeia recebe a transação;
8. o atacante minera um bloco e recebe a recompensa;
9. verifica-se o saldo final e a validade da cadeia.

No modo `livro`, o ataque tem sucesso: a transação é aceita, o saldo da vítima
cai e o do atacante sobe. No modo `fdh`, o serviço recusa assinar inteiros
arbitrários e o ataque não se completa. O teste automatizado verifica exatamente
esse contraste, com valor de 25 moedas em uma recompensa de 50.

### 5.4 Ataque de Bellcore

`rsa.sign_crt` com `falha=True` corrompe `s_p` e produz uma assinatura que não
verifica. O teste `teste_sign_crt` confirma que a assinatura falha é diferente da
correta e que a verificação a rejeita. Em um cenário real, o atacante não
precisaria da assinatura válida: bastaria uma assinatura defeituosa para
calcular `mdc(sᵉ - H(m), n)` e obter um fator de `n`. O projeto não executa essa
etapa, mas a simulação deixa claro o ponto de falha.

### 5.5 Defesas discutidas

A defesa mais importante contra o cegamento é impedir que o signatário assine
inteiros arbitrários. O serviço deve aceitar apenas mensagens bem formadas e
aplicar o hash internamente, sem expor a operação crua `x ↦ xᵈ`. O modo `fdh` é
uma forma de fazer isso, mas a implementação mostra uma sutileza: se o oráculo
ainda devolver `xᵈ` para qualquer `x`, o ataque algébrico continua possível
mesmo com hash, porque o atacante calcula `H(m)·rᵉ` e cega o próprio hash. A
barreira efetiva é a restrição de domínio, não apenas a troca da função de hash.

Contra o Bellcore, as defesas usuais são verificar a assinatura antes de
liberá-la, usar redundância ou padding, e empregar contramedidas contra falhas,
como cálculo redundante e comparação. A implementação didática apenas mostra a
falha; não implementa essas contramedidas.

---

## 6. Resultados e discussão

### 6.1 Testes

A execução de `python3 tests.py` produz 15 testes aprovados:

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

No teste de integração da blockchain, Alice minera e recebe 50. Ela envia 20 para
Bob; após a mineração de Bob, Alice fica com 30 e Bob com 70. A transação
duplicada é rejeitada, uma assinatura malformada é rejeitada e a alteração da
recompensa de um bloco para 999 invalida a cadeia. Esses resultados confirmam que
as regras de estado e de integridade estão conectadas.

No cenário de ataque, o modo `livro` tem sucesso e o modo `fdh` falha. O valor
observado é 25, metade da recompensa de 50. O resultado é consistente com a
teoria: o ataque precisa de um oráculo que assine inteiros arbitrários.

### 6.2 Por que o ataque funciona

A assinatura RSA _textbook_ é um homomorfismo multiplicativo. Isso significa que
o signatário não consegue distinguir, pelo valor recebido, se está assinando uma
mensagem legítima ou um produto que contém a mensagem que o atacante deseja. O
fator `rᵉ` funciona como uma máscara: após a assinatura, a multiplicação por
`r⁻¹` remove a máscara e deixa a assinatura desejada.

O ataque não quebra a fatoração de `n` nem o problema RSA. Ele explora a
interface: o serviço entrega a função de assinatura crua a quem a consulta. Em
termos de projeto de protocolo, o erro está em confundir “saber assinar” com
“assinar apenas o que se entende”.

### 6.3 O papel do FDH

O modo `fdh` reduz a estrutura algébrica da mensagem e é a escolha adequada para
um esquema de assinatura. No entanto, o teste `teste_ataque_cego` mostra que o
ataque algébrico ainda funciona se o oráculo expuser `sign_raw` e aceitar
qualquer inteiro, independentemente do hash usado. Isso não é uma contradição: o
que o teste faz é atacar uma função crua, não um serviço FDH bem implementado. O
cenário fim a fim é mais realista, porque o serviço recusa a consulta fora do
modo `livro`.

A lição é que a segurança depende da composição entre esquema e interface. Um
hash adequado é necessário, mas não suficiente se a API permitir que o atacante
escolha o representante a ser assinado.

### 6.4 Limitações do modelo

O projeto é didático e não deve ser tratado como uma blockchain segura. Entre as
limitações:

- não há rede ponto a ponto, consenso distribuído, sincronização nem tratamento
  de reorganizações;
- não há persistência: a cadeia vive em memória durante a execução;
- a dificuldade é fixa; não há ajuste periódico;
- não há taxas de transação, limite de tamanho de bloco nem política de
  priorização;
- o timestamp é validado apenas como inteiro não decrescente ao longo da
  cadeia, sem regra de mediana ou limite de futuro;
- a geração de primos e o RSA usam a biblioteca padrão do Python, sem proteção
  contra canais laterais, e as chaves ficam em memória;
- o teste de primalidade é probabilístico;
- o hash FDH é uma construção determinística sobre SHA-256, não uma função
  aleatória ideal;
- o ataque de Bellcore é simulado, mas a fatoração resultante não é executada;
- a avaliação é empírica, baseada em testes, e não uma análise de segurança
  completa.

Essas limitações delimitam o que os resultados significam. Eles mostram que a
implementação funciona nos cenários testados e que a vulnerabilidade didática é
real, mas não autorizam concluir que o sistema é seguro em outros contextos.

---

## 7. Conclusão

A implementação de uma blockchain didática com transações autorizadas por
assinaturas RSA nos ajudou a usar essa implementação como ponto de partida para discutir a
teoria subjacente. Foram abordados aritmética modular, TCR, geração de chaves,
correção do RSA, assinaturas, hash, árvores de Merkle, prova de trabalho e
validação de estado. Em seguida, o próprio modelo foi atacado.

O ataque de cegamento mostrou que a multiplicatividade do RSA _textbook_ permite
forjar assinaturas quando o signatário aceita inteiros arbitrários. O cenário fim
a fim confirmou que a falha se propaga até a blockchain: uma transação em nome da
vítima é aceita e altera saldos. O modo `fdh`, combinado com a restrição de
domínio do serviço, impede o cenário. O ataque de Bellcore complementou a
discussão ao mostrar como uma falha em um ramo da assinatura CRT pode levar à
fatoração de `n`.

Lembrem-se, via TCR o grupo (Z/91Z) é isomorfo a (Z/13Z) x (Z/7Z)... É claro que eu teria que abordar o primo preferdo do professor.
Final do semestre, pessoal. Cada décimo a mais é uma vitória... kkkk

---

## Referências

[Entendendo o BLockChain, IBM](https://www.ibm.com/br-pt/think/topics/blockchain)
[Árvore de Mekler, Wikipédia](https://pt.wikipedia.org/wiki/%C3%81rvores_de_Merkle)

Para o Método de Miller Rabin fizemos uma pesquisa usando o L.L.M da Antropic do famoso Claude, conhecido pelos mais íntimos como Cláudio,
para entender melhor como o método funciona. A correção do relatório e matérias explicativos também passaram por uma L.L.M para corrigir erros inseridos que acabamos por não achar numa revisão mais minunciosa.

OBSERVAÇÃO: Seguem em anexos também nossas notas que usamos para rascunhar e entender bem os processos e ideias que envolvem o trabalho.

---

## Autores

Luiz Antônio Alves de Lima e João Henrique Machado Candeira Oliveira
