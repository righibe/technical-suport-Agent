"""
Ferramentas (tools) que o agente pode usar.

Cada ferramenta tem duas partes:
  1. A função Python que faz o trabalho de verdade.
  2. O "schema" (em FERRAMENTAS) que descreve a função para o modelo,
     assim ele sabe quando e como chamá-la.
"""

import json
import unicodedata
from datetime import datetime
from pathlib import Path

ARQUIVO_TICKETS = Path("tickets.json")
ARQUIVO_FAQ = Path("faq.json")

HORA_ABERTURA = 8
HORA_FECHAMENTO = 18

# Palavras muito comuns que não ajudam a encontrar a resposta certa
PALAVRAS_IGNORADAS = {
    "meu", "minha", "nao", "com", "para", "que", "como", "uma", "uns",
    "esta", "estou", "tem", "por", "qual", "quando", "dos", "das", "seu", "sua",
}


# ---------------------------------------------------------------------------
# Funções auxiliares (começam com _ porque são de uso interno)
# ---------------------------------------------------------------------------

def _carregar_tickets():
    """Lê os tickets do arquivo JSON. Se o arquivo não existir, retorna vazio."""
    if not ARQUIVO_TICKETS.exists():
        return {}
    with open(ARQUIVO_TICKETS, encoding="utf-8") as f:
        return json.load(f)


def _salvar_tickets(tickets):
    with open(ARQUIVO_TICKETS, "w", encoding="utf-8") as f:
        json.dump(tickets, f, ensure_ascii=False, indent=4)


def _normalizar(texto):
    """Deixa o texto em minúsculas e sem acentos. Ex: 'Conexão' -> 'conexao'."""
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def _palavras(texto):
    """Quebra o texto em palavras, ignorando pontuação e palavras muito curtas."""
    limpo = "".join(c if c.isalnum() else " " for c in _normalizar(texto))
    return {p for p in limpo.split() if len(p) > 2 and p not in PALAVRAS_IGNORADAS}


# ---------------------------------------------------------------------------
# Ferramentas
# ---------------------------------------------------------------------------

def status_ticket(ticket_id):
    tickets = _carregar_tickets()
    ticket = tickets.get(ticket_id)
    if ticket is None:
        return f"Ticket {ticket_id} não encontrado."
    return (
        f"Ticket {ticket_id} - '{ticket['titulo']}' | "
        f"status: {ticket['status']} | prioridade: {ticket['prioridade']}"
    )


def abrir_ticket(titulo, descricao, prioridade="media"):
    tickets = _carregar_tickets()

    # O novo ID é o maior ID existente + 1 (ou 101 se não houver nenhum)
    novo_id = str(max((int(i) for i in tickets), default=100) + 1)

    tickets[novo_id] = {
        "titulo": titulo,
        "descricao": descricao,
        "prioridade": prioridade,
        "status": "aberto",
        "criado_em": datetime.now().strftime("%d/%m/%Y %H:%M"),
    }
    _salvar_tickets(tickets)
    return f"Ticket {novo_id} aberto com sucesso (prioridade {prioridade})."


def buscar_faq(pergunta, max_resultados=2):
    """
    Busca simples por palavras-chave no FAQ (a parte "R" do RAG: Retrieval).
    Dá uma pontuação para cada item com base em quantas palavras ele tem
    em comum com a pergunta e devolve os mais relevantes.
    """
    with open(ARQUIVO_FAQ, encoding="utf-8") as f:
        faq = json.load(f)

    palavras_pergunta = _palavras(pergunta)
    resultados = []
    for item in faq:
        palavras_item = _palavras(item["pergunta"] + " " + item["resposta"])
        pontuacao = len(palavras_pergunta & palavras_item)
        if pontuacao > 0:
            resultados.append((pontuacao, item))

    if not resultados:
        return "Nenhum resultado encontrado no FAQ."

    resultados.sort(key=lambda r: r[0], reverse=True)
    melhores = resultados[:max_resultados]
    return "\n\n".join(
        f"Pergunta: {item['pergunta']}\nResposta: {item['resposta']}"
        for _, item in melhores
    )


def suporte_disponivel():
    agora = datetime.now()
    dia_util = agora.weekday() < 5  # 0 = segunda ... 4 = sexta
    no_horario = HORA_ABERTURA <= agora.hour < HORA_FECHAMENTO

    if dia_util and no_horario:
        return f"O suporte está ABERTO agora ({agora:%H:%M})."
    return (
        f"O suporte está FECHADO agora ({agora:%d/%m %H:%M}). "
        f"Funciona de segunda a sexta, das {HORA_ABERTURA}h às {HORA_FECHAMENTO}h."
    )


# ---------------------------------------------------------------------------
# Descrição das ferramentas para o modelo (formato da API da OpenAI)
# ---------------------------------------------------------------------------

FERRAMENTAS = [
    {
        "type": "function",
        "function": {
            "name": "status_ticket",
            "description": "Verifica o status de um ticket de TI a partir do seu ID numérico.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id": {
                        "type": "string",
                        "description": "O ID numérico do ticket (exemplo: '101', '102').",
                    }
                },
                "required": ["ticket_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "abrir_ticket",
            "description": (
                "Abre um novo ticket de suporte. Use quando o problema do usuário "
                "não for resolvido pelo FAQ ou quando ele pedir para abrir um chamado."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "titulo": {
                        "type": "string",
                        "description": "Resumo curto do problema.",
                    },
                    "descricao": {
                        "type": "string",
                        "description": "Descrição detalhada do problema.",
                    },
                    "prioridade": {
                        "type": "string",
                        "enum": ["baixa", "media", "alta"],
                        "description": "Urgência do problema.",
                    },
                },
                "required": ["titulo", "descricao", "prioridade"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "buscar_faq",
            "description": (
                "Busca na base de conhecimento (FAQ) de TI. Use antes de responder "
                "qualquer dúvida técnica do usuário."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "pergunta": {
                        "type": "string",
                        "description": "A dúvida do usuário ou palavras-chave dela.",
                    }
                },
                "required": ["pergunta"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "suporte_disponivel",
            "description": "Informa se o suporte técnico humano está funcionando neste momento.",
            "parameters": {
                "type": "object",
                "properties": {},
                "additionalProperties": False,
            },
        },
    },
]

# Liga o nome da ferramenta (que o modelo envia) à função Python correspondente
FUNCOES = {
    "status_ticket": status_ticket,
    "abrir_ticket": abrir_ticket,
    "buscar_faq": buscar_faq,
    "suporte_disponivel": suporte_disponivel,
}


def executar_ferramenta(nome, argumentos_json):
    """Executa a ferramenta pedida pelo modelo e sempre devolve um texto."""
    funcao = FUNCOES.get(nome)
    if funcao is None:
        return f"Erro: ferramenta '{nome}' não existe."

    try:
        argumentos = json.loads(argumentos_json or "{}")
        return funcao(**argumentos)
    except Exception as erro:
        # Devolvemos o erro como texto para o modelo poder explicar ao usuário
        return f"Erro ao executar '{nome}': {erro}"
