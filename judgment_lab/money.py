from decimal import Decimal, ROUND_HALF_UP, localcontext


def calculate_total(amounts: list[str]) -> Decimal:
    """Illustrative two-decimal, invoice-level rounding policy."""
    values = [Decimal(a) for a in amounts]
    if any(not a.is_finite() for a in values):
        raise ValueError('Non-finite amount')
    with localcontext() as ctx:
        ctx.prec = max(28, max((a.adjusted() for a in values if a), default=0) + max(2, max((-a.as_tuple().exponent for a in values), default=0)) + len(str(len(values))) + 4)
        return sum(values, Decimal('0')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def debit(balance: Decimal, amount: Decimal) -> Decimal:
    if not balance.is_finite() or not amount.is_finite():
        raise ValueError('Non-finite monetary value')
    if balance < 0 or amount <= 0 or amount > balance:
        raise ValueError('Invalid debit')
    return balance - amount
