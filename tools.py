def status_ticket(ticket_id):
    tickets = {
        "101" : "aberto",
        "102" : "em andamento",
        "103" : "fechado"
    }
    if ticket_id in tickets:
        return f"O status do ticket {ticket_id} é {tickets[ticket_id]}"
    else:
        return "Ticket não encontrado"

