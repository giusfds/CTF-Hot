# Sotaque Dev - Decode em Camadas

## Objetivo

Encontrar a flag no arquivo `sotaquedev.py`.

O enunciado dizia que o dev gostava de "empilhar camadas", indicando que a flag provavelmente estava codificada mais de uma vez.

## 1. Ver o conteudo do arquivo

Comando:

```bash
sed -n '1,240p' sotaquedev.py
```

Conteudo importante:

```text
41386340284643657271446750714d4628493c673f5351562f4660285f4745634f2159314c746e
```

Essa string usa apenas caracteres hexadecimais, entao a primeira camada parecia ser hexadecimal.

## 2. Decodificar hexadecimal

Comando:

```bash
printf '41386340284643657271446750714d4628493c673f5351562f4660285f4745634f2159314c746e' | xxd -r -p
```

Saida:

```text
A8c@(FCerqDgPqMF(I<g?SQV/F`(_GEcO!Y1Ltn
```

Depois do decode hexadecimal, saiu uma string com caracteres imprimiveis. Pelo formato, ela parecia estar em ASCII85/Base85.

## 3. Testar ASCII85

Foi usado Python para testar a decodificacao ASCII85.

Comando:

```bash
python3 -c 'import base64; h="41386340284643657271446750714d4628493c673f5351562f4660285f4745634f2159314c746e"; s=bytes.fromhex(h); print(base64.a85decode(s))'
```

Saida:

```text
b'donotecho{b4se85_1s_und3rr4t3d}'
```

O resultado ja estava no formato esperado da flag.

## Flag

```text
donotecho{b4se85_1s_und3rr4t3d}
```

## Resumo

1. O arquivo continha uma string hexadecimal.
2. Decodificando o hex, apareceu uma string em ASCII85.
3. Decodificando o ASCII85, a flag foi revelada.
