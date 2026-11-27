from gdo.base.GDO import GDO
from gdo.core.GDT_Bool import GDT_Bool
from gdo.core.GDT_Char import GDT_Char
from gdo.core.GDT_String import GDT_String
from gdo.core.GDT_UInt import GDT_UInt


class GDO_Currency(GDO):
    def gdo_columns(self):
        return [
            GDT_Char('currency_code').maxlen(3).ascii().case_s().primary(),
            GDT_String('currency_name').maxlen(96).not_null(),
            GDT_String('currency_symbol').maxlen(16).not_null(),
            GDT_UInt('currency_digits').max(4).not_null(),
            GDT_Bool('currency_enabled').not_null().initial('1'),
        ]

    def name_column(self):
        return self.table().column('currency_code')

    def render_name(self):
        return self.gdo_val('currency_code')
