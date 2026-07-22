# O Circuito do Caos

## Objetivo

Encontrar o unico byte que faz a saida `LED` valer `1` no circuito descrito em
`cofre.netlist`.

O netlist informa que existem 8 entradas, `A0` ate `A7`, e que `A7` e o bit
mais significativo enquanto `A0` e o menos significativo.

## 1. Ler a condicao do circuito

O trecho final do netlist mostra que `LED` depende de `g7`:

```text
AND g7  g5  g6
XOR d1  A0  A0
OR  LED g7  d1
```

Como `d1 = A0 XOR A0`, ele sempre vale `0`. Logo, `LED` e igual a `g7`.

Expandindo os blocos anteriores:

```text
g1 = A0 AND A1
g2 = A6 AND NOT A2
g3 = NOT (A3 OR A4)
g4 = NOT (A5 OR A7)
g7 = g1 AND g2 AND g3 AND g4
```

Portanto, o LED acende quando:

```text
A0=1, A1=1, A2=0, A3=0, A4=0, A5=0, A6=1, A7=0
```

## 2. Bruteforcar as 256 entradas

Para tornar a solucao reprodutivel, criei um simulador simples do netlist em
`solve.py`.

Comando:

```bash
python3 CircuitoDoCaos/solve.py
```

Saida:

```text
byte decimal: 67
byte hex: 0x43
bits A7..A0: 01000011
ascii: 'C'
flag: donotecho{0x43}
```

## Flag

```text
donotecho{0x43}
```

## Resumo

1. `d1` e uma ofuscacao que sempre vale `0`.
2. A saida `LED` depende apenas da condicao combinacional em `g7`.
3. A unica combinacao valida e `A7..A0 = 01000011`.
4. O byte correspondente e `0x43`.
