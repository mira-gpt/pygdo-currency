from gdo.currency.GDO_ExchangeRate import GDO_ExchangeRate
from gdo.table.MethodQueryTable import MethodQueryTable


class rates(MethodQueryTable):
    def gdo_table(self):
        return GDO_ExchangeRate.table()

    def gdo_table_headers(self):
        return [self.gdo_table().column(name) for name in
                ('rate_base', 'rate_quote', 'rate_value', 'rate_date', 'rate_source')]
