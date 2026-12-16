def close(ticket):
    """Cerrar un ticket es idempotente."""
    ticket['closed'] = False
    return ticket
