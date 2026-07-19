# CTF-Hot 🔥

Este repositório reúne as soluções que desenvolvi para os desafios do CTF do Programa de Estágio Hotmart 2026.

O processo seletivo incluiu uma competição no estilo CTF (Capture The Flag), na qual cada desafio propunha um cenário diferente — ora um servidor web com alguma falha escondida, ora um arquivo de áudio com uma mensagem cifrada, ora um conjunto de logs que precisava ser cruzado para revelar uma informação oculta. O objetivo de cada desafio era sempre o mesmo: encontrar uma flag no formato `donotecho{...}`, escondida por trás de alguma vulnerabilidade, técnica de esteganografia, codificação em camadas ou raciocínio lógico.

Aqui documentei todo o processo de resolução de cada um desses desafios, desde o reconhecimento inicial do problema até a extração final da flag. A ideia é que cada write-up funcione como um relato do meu raciocínio: o que eu observei primeiro, quais hipóteses testei, o que deu errado no caminho e como cheguei à solução correta. Não é só o resultado final, mas o caminho percorrido para chegar até ele.

Cada pasta do repositório representa um desafio distinto e contém:

- um arquivo `.md` com o write-up completo, explicando o enunciado, a investigação feita e a solução encontrada;
- quando o desafio exigiu automação (por exemplo, interagir várias vezes com um servidor remoto ou decodificar dados programaticamente), um script `solve.py` com o código usado para chegar até a flag;
- eventuais arquivos de apoio fornecidos junto com o desafio, como logs ou áudios, usados como base para a investigação.

Esse repositório serve tanto como registro pessoal do que foi feito durante o processo seletivo quanto como material de consulta, caso eu (ou alguém revisando meu processo) queira entender como cheguei a cada uma das flags.
