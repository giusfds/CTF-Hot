# SilentPlatter

## Informacoes do desafio

- Categoria: Don't Cry
- Evento: CTF - Programa de Estagio 2026
- Pontuacao: 142 pts
- Link: http://98.94.69.132:32450/

## Enunciado

```text
Alguem apagou isto com cuidado. Nao com cuidado suficiente. O disco lembra do que perdeu. Pergunte a ele.
```

Ao acessar a pagina, aparece um console de debug de firmware:

```text
=== SILENTPLATTER :: FIRMWARE DEBUG CONSOLE v0.4.1 ===
Controlador de HDD em modo de recuperacao. Digite HELP para comandos.
FIRMWARE_DEBUG>
```

## Objetivo

Recuperar a flag apagada a partir dos setores do disco expostos pelo console.

## 1. Entender como o console funciona

Olhando o HTML da pagina, o console nao fala HTTP: ele abre um WebSocket em `/ws` e troca mensagens JSON no formato `{"cmd": "..."}`. Ou seja, da pra interagir com ele por fora do terminal visual da pagina, mandando os comandos direto pelo socket.

O primeiro `HELP` lista os comandos disponiveis:

```text
READ_LBA <n>                   - Le um setor do disco para R0
DECODE_RLL <origem> <destino>  - Decodifica RLL de um registrador para outro
XOR <reg1> <reg2> <destino>    - XOR entre dois registradores
DUMP_HEX <registrador>         - Mostra o conteudo em hexadecimal
DUMP_ASCII <registrador>       - Mostra o conteudo em ASCII
CLEAR                          - Limpa a tela
HELP                           - Mostra esta mensagem
```

Os que interessam sao:

- `READ_LBA <n>` para ler um setor pro registrador `R0`.
- `DECODE_RLL` para decodificar a gravacao do disco (o disco guarda em RLL, nao em ASCII cru).
- `XOR` para combinar dois registradores.
- `DUMP_HEX` para extrair os bytes mesmo quando o ASCII sai ilegivel.

## 2. Ler e decodificar o LBA 0

Comecando pelo setor 0: um `READ_LBA 0` carrega ele em `R0`, mas o conteudo nao vira texto direto — precisa passar pelo `DECODE_RLL R0 R1`. Fazendo o `DUMP_HEX R1` do resultado, sai:

```text
[SEGMENT]: 46F6E6F647563686F6B78643274677432733000000000000000000000000000000000000
```

Ainda nao e ASCII valido. Reparando nos bytes, da pra ver que os nibbles de cada byte estao trocados de lugar — e um artefato tipico de como o controlador le a trilha. Invertendo os nibbles de cada byte a coisa aparece:

```text
46 -> 64 -> d
F6 -> 6F -> o
E6 -> 6E -> n
...
```

Aplicando essa troca no dump inteiro (e cortando no primeiro byte nulo) sai o comeco da flag:

```text
donotecho{h4rdw4r3
```

## 3. Procurar a continuacao

Com o inicio na mao, varri os setores seguintes com a mesma receita (`READ_LBA` + `DECODE_RLL` + `DUMP_HEX`). A maioria so tinha padrao repetitivo de preenchimento, mas dois setores chamaram atencao:

```text
LBA 1:
5061728394A5B6C7D8E9FA0C1D2E3F405162

LBA 50:
A552A4D452E6F1D4DB0F0FDA5E19787376B5
```

O `LBA 50` destoava — nao seguia o mesmo padrao visual regular dos outros. Como o console oferece um `XOR`, a aposta natural foi que esse setor anomalo estava mascarado por XOR com algum padrao conhecido, e o candidato obvio era o `LBA 1`.

## 4. XOR entre LBA 50 e LBA 1

Lendo os dois setores, decodificando cada um com `DECODE_RLL` (`R1` e `R2`) e combinando com `XOR R1 R2 R3`, o `DUMP_HEX R3` da:

```text
[SEGMENT]: F533D657C643471303E6F5D64337473327D7
```

Aplicando de novo a troca de nibbles nesse resultado:

```text
_3mul4t10n_m4st3r}
```

Que e a segunda metade da flag — inclusive com o `}` de fechamento.

## 5. Script

O `solve.py` automatiza todo esse caminho. Ele traz um cliente WebSocket minimo feito so com a biblioteca padrao do Python (handshake + framing, sem dependencia externa), entao roda com `python3` puro. Por padrao ele usa os setores ja capturados (modo offline, sempre reproduzivel mesmo com o servidor fora do ar); com `--live` ele conecta e refaz a coleta no servidor.

```sh
python3 SilentPlatter/solve.py            # offline, a partir dos dados ja coletados
python3 SilentPlatter/solve.py --live     # conecta no console de verdade
```

Saida:

```text
donotecho{h4rdw4r3_3mul4t10n_m4st3r}
```

## Flag

Juntando o texto do `LBA 0` com o resultado do XOR entre `LBA 1` e `LBA 50`:

```text
donotecho{h4rdw4r3_3mul4t10n_m4st3r}
```

## Resumo

1. O console era um WebSocket em `/ws` que aceitava comandos JSON.
2. `READ_LBA` lia setores, mas o conteudo vinha gravado em RLL e com os nibbles de cada byte trocados.
3. O `LBA 0` guardava o inicio da flag (`donotecho{h4rdw4r3`).
4. O `LBA 50` estava anomalo: era a continuacao mascarada por XOR com o padrao do `LBA 1`.
5. Depois de `XOR R1 R2 R3` e nova troca de nibbles, saiu a segunda metade (`_3mul4t10n_m4st3r}`).
