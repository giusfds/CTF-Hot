# Triangulation

## Objetivo

Encontrar a flag nos arquivos de log em `logs/`.

O enunciado dizia:

```text
Tres testemunhas viram o mesmo crime. Nenhuma delas fala a mesma lingua, e uma delas mente pela metade. Voce sabe analisar logs?
```

A pista indica que o mesmo evento aparece em tres formatos diferentes de log:

- `logs/nginx.log`: log HTTP em formato combinado.
- `logs/syslog.log`: log de autenticacao/SSH.
- `logs/app.log`: log JSON da aplicacao.

## 1. Procurar strings no formato da flag

Comando:

```bash
rg -n 'donotecho\{' logs
```

Saida:

```text
sem resultado
```

A flag nao estava escrita diretamente nos logs. Era necessario correlacionar os eventos.

## 2. Encontrar eventos HTTP suspeitos

Comando:

```bash
rg -n 'internal/health_check|203\.0\.113\.88' logs/nginx.log
```

Saida importante:

```text
3128:203.0.113.88 - - [05/Jul/2026:10:15:30 +0000] "PATCH /api/v2/internal/health_check HTTP/1.1" 200 45 "-" "...x86_64"
3441:203.0.113.88 - - [05/Jul/2026:12:30:05 +0000] "PATCH /api/v2/internal/health_check HTTP/1.1" 200 45 "-" "...x86_64"
4599:203.0.113.88 - - [05/Jul/2026:15:45:12 +0000] "PATCH /api/v2/internal/health_check HTTP/1.1" 200 45 "-" "curl/8.4.0x86_64"
4935:203.0.113.88 - - [05/Jul/2026:18:19:57 +0000] "PATCH /api/v2/internal/health_check HTTP/1.1" 200 45 "-" "PostmanRuntime/7.36.0x86_64"
```

Esses quatro requests se destacam porque usam o mesmo IP, o mesmo endpoint interno e o mesmo sufixo `x86_64` no user-agent.

## 3. Correlacionar com o syslog

Os horarios do `nginx.log` levam a quatro falhas de SSH pouco depois.

Comando:

```bash
rg -n '10\.0\.0\.42|guest_sync|db_maintainer|backup_runner|root_internal' logs/syslog.log
```

Saida:

```text
232:2026-07-05T10:15:40.102+00:00 auth-server sshd[25488]: Failed password for invalid user guest_sync from 10.0.0.42 port 59318 ssh2
286:2026-07-05T12:30:15.453+00:00 auth-server sshd[24827]: Failed password for invalid user db_maintainer from 10.0.0.42 port 44523 ssh2
363:2026-07-05T15:45:22.891+00:00 auth-server sshd[26674]: Failed password for invalid user backup_runner from 10.0.0.42 port 42808 ssh2
422:2026-07-05T18:20:07.534+00:00 auth-server sshd[19622]: Failed password for invalid user root_internal from 10.0.0.42 port 54181 ssh2
```

Aqui aparece a segunda testemunha. O IP externo do Nginx vira trafego interno vindo de `10.0.0.42`.

Os milissegundos desses quatro eventos sao:

```text
102 453 891 534
```

Juntando os valores, temos a chave:

```text
102453891534
```

## 4. Correlacionar com o app.log

Nos mesmos horarios do `syslog.log`, o `app.log` registra erros do `auth-service` com um campo `session_ctx`.

Comando:

```bash
rg -n 'session_ctx' logs/app.log
```

Saida:

```text
2032:... [session_ctx: 0x656f707379686b7170217079]
2469:... [session_ctx: 0x6d74336378773c7034646f34]
3131:... [session_ctx: 0x685f653477753b75357934]
3642:... [session_ctx: 0x346f5f3377646b3c7b6523]
```

Esses quatro valores hexadecimais sao o payload codificado.

## 5. Decodificar os session_ctx

Primeiro, os valores foram convertidos de hexadecimal para ASCII.

Comando:

```bash
ruby -e 'hex=%w[656f707379686b7170217079 6d74336378773c7034646f34 685f653477753b75357934 346f5f3377646b3c7b6523]; puts hex.map { |h| [h].pack("H*") }.join'
```

Saida:

```text
eopsyhkqp!pymt3cxw<p4do4h_e4wu;u5y44o_3wdk<{e#
```

Isso ainda nao e a flag, mas o texto e todo imprimivel, indicando uma cifra simples.

## 6. Usar a chave dos milissegundos

A chave `102453891534` vem dos milissegundos dos quatro eventos correlacionados no `syslog.log` e no `app.log`.

Aplicando uma subtracao ciclica desses digitos no intervalo ASCII imprimivel (`0x20` ate `0x7e`), o texto e decodificado.

Comando:

```bash
ruby -e 'c="eopsyhkqp!pymt3cxw<p4do4h_e4wu;u5y44o_3wdk<{e#"; k="102453891534".bytes.map { |b| b - 48 }; puts c.bytes.each_with_index.map { |b,i| (((b - 32 - k[i % k.length]) % 95) + 32).chr }.join'
```

Saida:

```text
donotecho{mult1_st4g3_l0g_c0rr3l4t10n_1s_h4rd}
```

## Flag

```text
donotecho{mult1_st4g3_l0g_c0rr3l4t10n_1s_h4rd}
```

## Resumo

1. O `nginx.log` mostrou quatro requests raros para `/api/v2/internal/health_check`.
2. O `syslog.log` mostrou quatro falhas SSH correlacionadas, com milissegundos `102`, `453`, `891` e `534`.
3. O `app.log` mostrou quatro `session_ctx` nos mesmos horarios.
4. Decodificando os `session_ctx` de hex para ASCII e subtraindo a chave `102453891534`, a flag apareceu.
