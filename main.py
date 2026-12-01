import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from tools import FERRAMENTAS, executar_ferramenta

load_dotenv()

MODELO = "gpt-4o"
ARQUIVO_HISTORICO = Path("history.json")

PROMPT_SISTEMA = """Você é um técnico de TI prestativo e objetivo.
Regras:
- Para dúvidas técnicas, use primeiro a ferramenta buscar_faq.
- Se o FAQ não resolver, ofereça abrir um ticket com abrir_ticket.
- Para consultar um chamado, use status_ticket.
- Se perguntarem se o suporte está funcionando, use suporte_disponivel.
- Não invente informações que não vieram das ferramentas."""


def carregar_historico():
    """Lê a conversa salva. Se não existir ou estiver vazia, começa do zero."""
    if ARQUIVO_HISTORICO.exists():
        try:
            with open(ARQUIVO_HISTORICO, encoding="utf-8") as f:
                mensagens = json.load(f)
            if mensagens:
                return mensagens
        except json.JSONDecodeError:
            pass
    return [{"role": "system", "content": PROMPT_SISTEMA}]


def salvar_historico(mensagens):
    with open(ARQUIVO_HISTORICO, "w", encoding="utf-8") as f:
        json.dump(mensagens, f, ensure_ascii=False, indent=4)


def responder(cliente, mensagens):
    """
    Chama o modelo e executa as ferramentas que ele pedir.
    Repete até o modelo dar uma resposta final em texto
    (ele pode precisar de mais de uma ferramenta, uma depois da outra).
    """
    while True:
        resposta = cliente.chat.completions.create(
            model=MODELO,
            messages=mensagens,
            tools=FERRAMENTAS,
        )
        msg = resposta.choices[0].message

        if not msg.tool_calls:
            mensagens.append({"role": "assistant", "content": msg.content})
            return msg.content

        mensagens.append(msg.model_dump(exclude_none=True))

        for chamada in msg.tool_calls:
            nome = chamada.function.name
            print(f"   [usando ferramenta: {nome}]")
            resultado = executar_ferramenta(nome, chamada.function.arguments)
            mensagens.append({
                "role": "tool",
                "tool_call_id": chamada.id,
                "content": resultado,
            })


def main():
    cliente = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    mensagens = carregar_historico()

    print("Agente de suporte de TI. Digite 'limpar' para apagar o histórico ou 'sair' para encerrar.\n")

    while True:
        texto = input(">>> Usuário: ").strip()

        if not texto:
            continue
        if texto.lower() in ["sair", "exit", "quit"]:
            break
        if texto.lower() == "limpar":
            mensagens = [{"role": "system", "content": PROMPT_SISTEMA}]
            salvar_historico(mensagens)
            print("Histórico apagado.\n")
            continue

        mensagens.append({"role": "user", "content": texto})

        try:
            resposta = responder(cliente, mensagens)
        except Exception as erro:
            print(f"Erro ao falar com a API: {erro}\n")
            mensagens.pop()  # remove a pergunta que não teve resposta
            continue

        print(f"Assistente: {resposta}\n")
        salvar_historico(mensagens)


if __name__ == "__main__":
    main()
