from gdo.core.GDT_Char import GDT_Char
from gdo.core.GDT_ObjectSelect import GDT_ObjectSelect
from gdo.currency.GDO_Currency import GDO_Currency


class GDT_Currency(GDT_Char, GDT_ObjectSelect):
    def __init__(self, name):
        super().__init__(name)
        self.table(GDO_Currency.table())
        self.maxlen(3).ascii().case_s()

    def gdo_column_define(self):
        return GDT_Char.gdo_column_define(self)

    def query_gdos(self, value):
        code = str(value or '').strip().upper()
        if len(code) != 3 or not code.isascii() or not code.isalpha():
            return []
        currency = self._table.get_by_id(code)
        return [currency] if currency else []

    def validate(self, value):
        if not super().validate(value):
            return False
        currency = self.get_value()
        if currency is not None and not currency.gdo_value('currency_enabled'):
            return self.error('err_invalid_choice_no_suggestions')
        return True
