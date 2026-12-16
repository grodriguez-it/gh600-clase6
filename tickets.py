def close(ticket):
    """Cerrar un ticket es idempotente."""
    ticket['closed'] = True
    return ticket
