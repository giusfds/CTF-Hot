# A Musica Proibida - Espectrograma

## Objetivo

Encontrar a flag escondida no arquivo de audio:

```text
https://drive.google.com/file/d/1NDsLnohLxU9ZW8imL9adj0VbM6Z1cEk3/view
```

O enunciado dizia que a mensagem nao estava no que se ouve, mas no que se ve. Isso indica que a informacao provavelmente esta escondida no espectrograma do audio.

## 1. Baixar o arquivo

O arquivo do Google Drive tinha o nome `alien_signal.wav`.

## 2. Identificar o tipo do arquivo

Comando:

```bash
file alien_signal.wav
```

Saida:

```text
alien_signal.wav: RIFF (little-endian) data, WAVE audio, Microsoft PCM, 16 bit, mono 44100 Hz
```

Isso confirma que o arquivo e um audio WAV.

## 3. Gerar um espectrograma

Como a dica falava sobre "ver" a mensagem, foi necessario transformar o audio em imagem usando um espectrograma.

O espectrograma mostra frequencias no eixo vertical e tempo no eixo horizontal. Se alguem desenha uma mensagem usando tons em frequencias especificas, o texto aparece quando o audio e visualizado dessa forma.

No desafio, o espectrograma revelou letras no formato da flag.

## 4. Melhorar a leitura

O primeiro espectrograma mostrava a mensagem, mas com muito ruido visual. Observando o sinal, dava para ver que ele usava frequencias discretas, aproximadamente nestes pontos:

```text
495 Hz, 980 Hz, 1475 Hz, 1960 Hz, 2455 Hz, 2939 Hz, 3435 Hz, 3919 Hz,
4414 Hz, 4899 Hz, 5394 Hz, 5879 Hz, 6374 Hz, 6858 Hz, 7354 Hz, 7838 Hz
```

Essas 16 frequencias formavam uma especie de matriz de 16 linhas. Ao reconstruir a imagem usando apenas essas linhas, o texto ficou legivel.

## 5. Ler a flag

A mensagem visualizada no espectrograma era:

```text
donotecho{sp3ctr0gr4m_m4g1c}
```

## Flag

```text
donotecho{sp3ctr0gr4m_m4g1c}
```

## Resumo

1. Baixamos o arquivo `alien_signal.wav`.
2. Confirmamos que era um WAV mono, 16 bits, 44100 Hz.
3. Geramos um espectrograma do audio.
4. A flag apareceu como texto desenhado nas frequencias.
5. Isolando as 16 frequencias principais, a leitura ficou clara.
