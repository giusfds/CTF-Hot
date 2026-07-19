# A Casa sempre vence

## Informacoes do desafio

- Categoria: Don't Cry
- Evento: CTF - Programa de Estagio 2026
- Pontuacao: 500 pts
- Servidor: `nc 32.193.244.76 32453`

## Enunciado

```text
Bem-vindo ao Cassino do Fragmentado. Diante de voce, uma fileira de
caca-niqueis identicos e um convite simples: puxe as alavancas, rodada apos
rodada, e junte o maximo que conseguir. No fim da noite a banca faz as contas.
Ela compara o que voce levou com o que teria levado se, sabendo tudo desde o
comeco, tivesse escolhido a maquina certa e ficado nela a vida inteira. Chegue
perto desse numero e a casa, a contragosto, abre o cofre. Fique para tras e ela
apenas sorri e agradece a visita. Um detalhe que a gerencia nao faz questao de
anunciar: as maquinas prestam atencao. A banca observa cada aposta sua e nao tem
nenhum compromisso em ser justa. O que funcionou ontem pode ser exatamente a
armadilha de hoje.
```

## Objetivo

Interagir com o servidor do cassino e acumular recompensa proxima da melhor
maquina fixa em hindsight. Essa comparacao e exatamente a nocao de regret em
um problema de `multi-armed bandit`: depois de todas as rodadas, o servidor
compara nossa recompensa com a recompensa que teriamos recebido se tivessemos
escolhido, desde a primeira rodada, a melhor maquina unica.

Como o enunciado diz que a banca observa as apostas e pode mudar o que funciona
de uma rodada para outra, o modelo natural nao e `UCB` estocastico, mas sim
bandit adversarial. A estrategia padrao para esse caso e `EXP3`.

## Investigacao do protocolo

O primeiro passo foi tentar abrir o servico para descobrir o protocolo exato:

```bash
nc -vz 32.193.244.76 32453
```

Resultado:

```text
Connection to 32.193.244.76 port 32453 [tcp/*] succeeded!
```

Em seguida, foi feita uma tentativa com o solver interativo. O banner do
servidor mostrou os parametros do jogo:

```txt
WELCOME
K=8
T=100000
GO
ROUND 1
```

Ao enviar a maquina `8`, o servidor respondeu `PROTOCOL ERROR`. Com `K=8`,
isso confirma que as maquinas sao numeradas de `0` a `7`.

A dica do desafio era "fazer em batch". Testando o protocolo, o servidor aceitou
varias escolhas enviadas no mesmo pacote:

```txt
0
1
2
3
4
5
6
7
0
1
```

E processou as rodadas em sequencia:

```txt
ROUND 1
PAYOFF 0.486920
ROUND 2
PAYOFF 0.508912
...
ROUND 10
PAYOFF 0.533782
ROUND 11
```

Isso remove o gargalo de latencia de fazer 100000 interacoes uma por uma.

## Estrategia

O algoritmo `EXP3` mantem um peso para cada maquina. Em cada rodada:

1. Converte os pesos em probabilidades.
2. Mistura essas probabilidades com uma taxa de exploracao `gamma`.
3. Sorteia uma maquina de acordo com essa distribuicao.
4. Usa apenas a recompensa observada daquela maquina para estimar a recompensa
   que ela teria recebido sob feedback completo.
5. Aumenta o peso da maquina escolhida proporcionalmente a essa estimativa.

Isso evita ficar preso em uma maquina que acabou de parecer boa, que e
justamente a armadilha descrita pelo enunciado.

## Solver

Foi criado um cliente em `aCasaSempreVence/solve.py`. Ele tenta inferir do
banner a quantidade de maquinas e rodadas, escolhe as apostas com `EXP3`, envia
as apostas em lotes e procura automaticamente a flag no transcript.

Comando principal:

```bash
python3 aCasaSempreVence/solve.py --no-one-based --arms 8 --rounds 100000 --batch-size 512
```

O parametro `--batch-size 512` foi suficiente para reduzir bastante a latencia
sem atrasar demais as atualizacoes do `EXP3`.

Se o banner nao for claro, os parametros podem ser informados manualmente:

```bash
python3 aCasaSempreVence/solve.py --arms 10 --rounds 1000 --batch-size 128 --verbose
```

## Execucao

Comando usado:

```bash
python3 aCasaSempreVence/solve.py --no-one-based --arms 8 --rounds 100000 --batch-size 512 --timeout 20 --seed 3
```

Saida:

```text
donotecho{a_casa_sempre_vence__bf8b4ffc}
```

## Flag

```text
donotecho{a_casa_sempre_vence__bf8b4ffc}
```
