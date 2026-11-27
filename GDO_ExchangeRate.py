from gdo.base.GDO import GDO
from gdo.core.GDT_Char import GDT_Char
from gdo.core.GDT_Decimal import GDT_Decimal
from gdo.core.GDT_String import GDT_String


class GDO_ExchangeRate(GDO):
    def gdo_cached(self):
        return False

    def gdo_columns(self):
        return [GDT_Char('rate_base').maxlen(3).ascii().case_s().primary(),
                GDT_Char('rate_quote').maxlen(3).ascii().case_s().primary(),
                GDT_Decimal('rate_value').digits(14, 10).not_null(),
                GDT_String('rate_date').maxlen(10).not_null(),
                GDT_String('rate_source').maxlen(512).not_null()]
