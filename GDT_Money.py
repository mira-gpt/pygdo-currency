from decimal import Decimal, InvalidOperation
from functools import lru_cache

from gdo.core.GDT_Composite import GDT_Composite
from gdo.currency.GDT_Currency import GDT_Currency
from gdo.currency.GDT_MoneyAmount import GDT_MoneyAmount


class GDT_Money(GDT_Composite):
    def amount_key(self):
        return f'{self._name}_amount'

    def currency_key(self):
        return f'{self._name}_currency'

    @lru_cache
    def gdo_components(self):
        return [self,
                GDT_MoneyAmount(self.amount_key()).not_null(self.is_not_null()),
                GDT_Currency(self.currency_key()).not_null(self.is_not_null())]

    def not_null(self, not_null=True):
        super().not_null(not_null)
        self.gdo_components.cache_clear()
        return self

    def get_value(self):
        amount = self._gdo.gdo_val(self.amount_key())
        currency = self._gdo.gdo_val(self.currency_key())
        return (Decimal(amount) if amount is not None else None, currency)

    def set(self, amount, currency):
        value = Decimal(str(amount))
        if not value.is_finite():
            raise ValueError('Money amount must be finite')
        self._gdo.set_val(self.amount_key(), str(value))
        self._gdo.set_val(self.currency_key(), str(currency).upper())
        for component in self.gdo_components()[1:]:
            component.val(self._gdo.gdo_val(component.get_name()))
        return self

    def convert_to(self, target_currency, converter=None):
        amount, source = self.get_value()
        if amount is None or not source:
            raise ValueError('Money amount or currency is missing')
        return GDT_MoneyAmount(self.amount_key()).val(str(amount)).convert_to(source, target_currency, converter)

    def validate(self, value):
        raw = self._gdo.gdo_val(self.amount_key())
        code = self._gdo.gdo_val(self.currency_key())
        try:
            amount = Decimal(raw) if raw is not None else None
            if amount is not None and not amount.is_finite():
                return self.error('err_invalid_choice_no_suggestions')
        except (InvalidOperation, ValueError):
            return self.error('err_invalid_choice_no_suggestions')
        if not super().validate(value):
            return False
        if raw is None or code is None:
            return raw is None and code is None or self.error('err_invalid_choice_no_suggestions')
        currency = GDO_Currency.table().get_by_id(code)
        if currency is None:
            return self.error('err_invalid_choice_no_suggestions')
        digits = int(currency.gdo_val('currency_digits'))
        if max(0, -amount.normalize().as_tuple().exponent) > digits:
            return self.error('err_invalid_choice_no_suggestions')
        return True

    def render_txt(self):
        amount, code = self.get_value()
        if amount is None or not code:
            return ''
        currency = GDO_Currency.table().get_by_id(code)
        if currency is None:
            return f'{amount} {code}'
        digits = int(currency.gdo_val('currency_digits'))
        return f'{amount:.{digits}f} {code}'


from gdo.currency.GDO_Currency import GDO_Currency
