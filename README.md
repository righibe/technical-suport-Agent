# Agente de Suporte Técnico (TI)

Um chatbot de suporte de TI no terminal, feito em Python com a API da OpenAI.
Ele usa **tools (function calling)** para buscar respostas no FAQ, consultar
e abrir tickets e verificar se o suporte humano está funcionando.

## Ferramentas do agente

| Ferramenta | O que faz |
|---|---|
| `buscar_faq` | Busca por palavras-chave no `faq.json` e devolve os itens mais relevantes (RAG simples) |
| `status_ticket` | Consulta um ticket pelo ID no `tickets.json` |
| `abrir_ticket` | Cria um novo ticket e salva no `tickets.json` |
| `suporte_disponivel` | Diz se o suporte está aberto (seg–sex, 8h–18h) |

## Como rodar

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

Copie `.env.example` para `.env` e coloque sua chave da OpenAI:

```
OPENAI_API_KEY=sua-chave-aqui
```

Depois:

```bash
python main.py
```

Comandos no chat: `limpar` apaga o histórico, `sair` encerra.

## Exemplo

```
>>> Usuário: meu wifi não conecta
   [usando ferramenta: buscar_faq]
Assistente: A rede corporativa é a 'Corp-Wifi'...

>>> Usuário: abre um chamado pra mim, o wifi continua sem funcionar
   [usando ferramenta: abrir_ticket]
Assistente: Pronto! Abri o ticket 104 com prioridade média.
```

## Estrutura

```
main.py          # loop do chat e chamada ao modelo
tools.py         # funções das ferramentas + descrição delas para o modelo
faq.json         # base de conhecimento
tickets.json     # "banco de dados" de tickets
history.json     # histórico da conversa (gerado automaticamente)
```

## Próximos passos

- Criar uma API (FastAPI) para usar o agente fora do terminal
- Trocar a busca por palavras-chave por embeddings (busca semântica)
