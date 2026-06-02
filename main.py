import json
import os
from dotenv import load_dotenv
from openai import OpenAI
from tools import status_ticket

load_dotenv()

try:
    with open("faq.json", encoding="utf-8") as f:
        faq_data = json.load(f)
    faq_context = "Base de conhecimento (FAQ):\n"
    for item in faq_data:
        faq_context += f"- Pergunta: {item.get('pergunta', '')}\n  Resposta: {item.get('resposta', '')}\n"
except FileNotFoundError:
    faq_context = ""

with open("history.json") as f:
    try:
        messages = json.load(f)
    except json.JSONDecodeError:
        messages = []

if not messages:
    messages.append({
        "role": "system",
        "content": f"Você é um técnico de TI. Use o seguinte FAQ para responder perguntas se aplicável:\n\n{faq_context}"
    })

OPENAI_API_KEY = os.getenv("OPEN_API_KEY")
cliente = OpenAI(api_key=OPENAI_API_KEY)


ferramentas = [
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
                        "description": "O ID numérico do ticket (exemplo: '101', '102')."
                    }
                },
                "required": ["ticket_id"],
                "additionalProperties": False
            }
        }
    }
]

while True:
    user = input(">>> Usuário: ")
    
    if user.lower() in ['sair', 'exit', 'quit']:
        break

    messages.append({
        "role": "user",
        "content": user
    })


    response = cliente.chat.completions.create(
        model="gpt-4o",
        messages=messages,
        tools=ferramentas
    )
    
    msg = response.choices[0].message

    
    if msg.tool_calls:
        messages.append(msg.model_dump(exclude_none=True))
        
        for tool_call in msg.tool_calls:
            if tool_call.function.name == "status_ticket":
                args = json.loads(tool_call.function.arguments)
                
                resultado = status_ticket(args["ticket_id"])
                
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": "status_ticket",
                    "content": resultado
                })
                
        
        response = cliente.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            tools=ferramentas
        )
        msg = response.choices[0].message

    answer = msg.content
    print(f"Assistente: {answer}\n")

    messages.append({
        "role": "assistant",
        "content": answer
    })

    with open("history.json", "w", encoding="utf-8") as f:
        json.dump(messages, f, ensure_ascii=False, indent=4)