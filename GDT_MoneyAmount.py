from decimal import Decimal

from gdo.core.GDT_Decimal import GDT_Decimal


class GDT_MoneyAmount(GDT_Decimal):
    """A decimal amount that can be explicitly converted using dated rates."""

    def __init__(self, name):
        super().__init__(name)
        self.digits(15, 4)

    def to_value(self, value):
        return Decimal(value) if value is not None else None

    def convert_to(self, source_currency, target_currency, converter=None):
        raw = self.get_val()
        if raw is None:
            raise ValueError('Money amount is missing')
        amount = Decimal(raw)
        if not amount.is_finite():
            raise ValueError('Money amount must be finite')
        if converter is None:
            from gdo.currency.module_currency import module_currency
            converter = module_currency.instance().convert_reference
        return converter(amount, source_currency, target_currency)
