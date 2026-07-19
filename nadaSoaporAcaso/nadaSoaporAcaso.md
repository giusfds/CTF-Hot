# Nada Soa por Acaso

## Objetivo

Encontrar a flag escondida no arquivo de audio:

```text
output.wav
```

O desafio tambem fornece um script:

```text
desafio.py
```

O enunciado avisa que o script "cospe algo, e o algo esta errado". Entao a solucao foi analisar o script, corrigir os pontos inconsistentes e extrair os bits escondidos no LSB das amostras do WAV.

## 1. Identificar o arquivo

Comando:

```bash
file output.wav
```

Saida:

```text
output.wav: RIFF (little-endian) data, WAVE audio, Microsoft PCM, 16 bit, mono 44100 Hz
```

Isso confirma que o arquivo e um WAV PCM de 16 bits, mono, com 44100 amostras por segundo.

## 2. Testar o script fornecido

Comando:

```bash
python3 desafio.py output.wav
```

Saida:

```text
KeyError: b'data'
```

O erro acontece na funcao `C()`, que tenta separar os chunks RIFF. Depois de ler um chunk, o script faz:

```python
o = o + n
```

Mas o correto e avancar tambem os 8 bytes do cabecalho do chunk:

```python
o = o + 8 + n
```

Em chunks RIFF tambem e comum considerar padding quando o tamanho e impar:

```python
o += 8 + n + (n & 1)
```

## 3. Ler os chunks do WAV

Comando:

```bash
python3 - <<'PY'
import struct

b = open('output.wav', 'rb').read()
pos = 12

while pos + 8 <= len(b):
    name = b[pos:pos+4]
    size = struct.unpack_from('<I', b, pos+4)[0]
    print(name, size, pos)
    pos += 8 + size + (size & 1)
PY
```

Saida:

```text
b'fmt ' 16 12
b'data' 441000 36
b'hint' 150 441044
```

O chunk `hint` contem uma pista importante:

```text
registrador de 16 bits, seed 0xBEEF. polinomio x^16+x^14+x^13+x^11+1 -> expoentes 16,14,13,11 -> bits (expoente-1) do estado, contando do LSB (bit 0).
```

Isso mostra outro erro no script. Ele usa os bits `15,13,12,9`, mas o polinomio informado corresponde aos bits `15,13,12,10`.

## 4. Corrigir a extracao

O script usa estes passos:

1. Gerar indices pseudoaleatorios com um LFSR de 16 bits e seed `0xBEEF`.
2. Ler os LSBs das amostras nesses indices.
3. Usar os primeiros 16 bits como tamanho.
4. Decodificar blocos Hamming(7,4).

Alem do parser RIFF e do tap do LFSR, a correcao Hamming tambem precisava de ajuste. A sindrome correta usa `s1` como bit menos significativo:

```python
y = s1 | (s2 << 1) | (s4 << 2)
```

O script original montava a sindrome invertida:

```python
y = (s1 << 2) | (s2 << 1) | s4
```

Script usado para extrair:

```bash
python3 solve.py
```

Saida:

```text
donotecho{H4mm1ng_LFSR_W4V_St3g0}
```

## Flag

```text
donotecho{H4mm1ng_LFSR_W4V_St3g0}
```

## Resumo

1. O arquivo `output.wav` e um WAV PCM de 16 bits.
2. O script fornecido tinha o parser RIFF quebrado.
3. O chunk `hint` revelou que o tap correto do LFSR era o bit `10`, nao o bit `9`.
4. A sindrome Hamming(7,4) precisava ser montada como `s1 | (s2 << 1) | (s4 << 2)`.
5. Com essas correcoes, a mensagem extraida dos LSBs revelou a flag.
