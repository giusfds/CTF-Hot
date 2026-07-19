# Warmup - Robots.txt

## Objetivo

Encontrar a flag no servidor:

```text
http://98.94.69.132:32448/
```

O enunciado da dica falava sobre `robots.txt`, entao o primeiro passo foi verificar esse arquivo.

## 1. Acessar o robots.txt

Comando:

```bash
curl -sS http://98.94.69.132:32448/robots.txt
```

Saida:

```text
User-agent: *
Disallow: /admin_old_panel/
```

Isso indica que os robos de busca foram orientados a nao acessar o caminho:

```text
/admin_old_panel/
```

Em CTFs, caminhos bloqueados no `robots.txt` costumam ser pistas importantes.

## 2. Acessar o caminho proibido

Comando:

```bash
curl -sS http://98.94.69.132:32448/admin_old_panel/
```

Saida:

```html
<h1>403 Forbidden</h1><p>Painel desativado. Acesso proibido.</p>
```

A pagina retorna `403 Forbidden`, mas isso nao significa que nao exista nada interessante. O conteudo pode estar em headers HTTP.

## 3. Ver os headers da resposta

Para mostrar os headers, usamos `-i` no `curl`.

Comando:

```bash
curl -sS -i http://98.94.69.132:32448/admin_old_panel/
```

Parte importante da resposta:

```text
HTTP/1.1 403 FORBIDDEN
Server: gunicorn
Content-Type: text/html; charset=utf-8
X-Admin-Secret: donotecho{r0b0ts_n0t_all0w3d}
```

O header `X-Admin-Secret` continha a flag.

## Flag

```text
donotecho{r0b0ts_n0t_all0w3d}
```

## Resumo

1. O `robots.txt` revelou o caminho `/admin_old_panel/`.
2. O caminho retornou `403 Forbidden`.
3. Ao consultar os headers com `curl -i`, a flag apareceu no header `X-Admin-Secret`.
