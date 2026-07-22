# Crazy Corp

## Objetivo

Recuperar a propriedade intelectual exfiltrada no arquivo `crazycorp.pcap`.

Os logs em `artifacts/system_log.txt` indicam uma exfiltracao multiprotocolo a
partir da maquina `192.168.50.101`, com os seguintes indicadores:

```text
203.0.113.42 - C2 Server
198.51.100.53 - Rogue DNS
Encoding methods detected:
  - Base64 (DNS TXT)
  - XOR 0x42 (ICMP)
  - Hex (HTTP headers)
  - Plaintext (SMB file)
```

## 1. Identificar artefatos suspeitos

Comando:

```bash
strings -a 'Crazy Corp/crazycorp.pcap' | rg -i 'donotecho|shadow|8742|X-Request-ID|X-Teapot|system_backup'
```

Saida relevante:

```text
POST /api/telemetry HTTP/1.1
Host: telemetry-api.shadow-cdn.net
X-Request-ID: 5f346c72
X-Request-ID: 33344479
X-Request-ID: 5f337831
X-Request-ID: 357435
system_backup_quantum.dat
Data: _8742155}
```

O arquivo `artifacts/suspicious_cert.pem` tambem confirma a trilha: ele nao e
um certificado X.509 valido, mas um dump textual com a flag escondida no
modulus.

## 2. Extrair os fragmentos do PCAP

Criei `solve.py` para parsear o PCAP sem dependencias externas. Ele busca:

1. consultas DNS TXT para `198.51.100.53`, usando o primeiro label como base64;
2. pacotes ICMP para `203.0.113.42`, decodificando o payload com XOR `0x42`;
3. requisicoes HTTP em texto claro para `telemetry-api.shadow-cdn.net`,
   decodificando `X-Request-ID` como hex;
4. trafego SMB externo na porta `445`, lendo o campo `Data:`.

Comando:

```bash
python3 'Crazy Corp/solve.py'
```

Saida:

```text
DNS/base64: donotecho{tH3_n3Tw0rK
ICMP/XOR 0x42: _0f_tH3_FuTur3
HTTP/header hex: _4lr34Dy_3x15t5
SMB/plaintext: _8742155}
donotecho{tH3_n3Tw0rK_0f_tH3_FuTur3_4lr34Dy_3x15t5_8742155}
```

## 3. Montar a flag

Os fragmentos aparecem em ordem cronologica no trafego:

```text
donotecho{tH3_n3Tw0rK
_0f_tH3_FuTur3
_4lr34Dy_3x15t5
_8742155}
```

Concatenando:

```text
donotecho{tH3_n3Tw0rK_0f_tH3_FuTur3_4lr34Dy_3x15t5_8742155}
```

## Flag

```text
donotecho{tH3_n3Tw0rK_0f_tH3_FuTur3_4lr34Dy_3x15t5_8742155}
```

## Resumo

1. O log apontava DNS tunneling, ICMP covert channel, HTTP headers e SMB externo.
2. DNS TXT entregou o prefixo em base64.
3. ICMP entregou a parte central com XOR `0x42`.
4. HTTP entregou outro trecho em headers hexadecimais.
5. SMB entregou o sufixo em texto claro.
