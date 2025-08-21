from decimal import Decimal, ROUND_DOWN

def to_wei_precision(value: float | int, places: int = 18) -> str:
    d = Decimal(str(value)).quantize(Decimal(10) ** -places, rounding=ROUND_DOWN)
    # Normalize to string without scientific notation
    return format(d, f"f")
