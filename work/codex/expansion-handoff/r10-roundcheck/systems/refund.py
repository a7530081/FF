"""Calculate the relocation component only from a verified current old-plot value and actual fee."""


def relocation_refund(current_value, paid, *, enabled=False):
    if not enabled:
        raise ValueError("disabled")
    if any(type(n) is not int or n <= 0 for n in (current_value, paid)):
        raise ValueError("positive host-verified current value and fee required")
    numerator = current_value * 3
    if numerator >= 20 * paid:
        return paid
    amount, remainder = divmod(numerator, 20)
    if remainder:
        raise ValueError("OPEN fractional-Gil rounding")
    return amount
