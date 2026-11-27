from gdo.base.Application import Application
from gdo.base.Method import Method
from gdo.core.GDT_String import GDT_String
from gdo.currency.GDO_ExchangeRate import GDO_ExchangeRate
from gdo.currency.module_currency import module_currency
from gdo.currency.rates import fetch_ecb


class update(Method):
    def gdo_user_permission(self):
        return 'admin'

    def gdo_execute(self):
        day, count = self.refresh(module_currency.instance().get_config_val('currency_rate_url'))
        return GDT_String('result').val(f'Updated {count} ECB reference rates dated {day}.')

    @staticmethod
    def rate_for_update(code):
        table = GDO_ExchangeRate.table()
        return (table.select().where(f"rate_base='EUR' AND rate_quote={GDO_ExchangeRate.quote(code)}")
                .for_update().first().exec().fetch_object())

    def refresh(self, url):
        day, rates = fetch_ecb(url)
        db = Application.db()
        owns_transaction = not db.is_in_transaction()
        if owns_transaction:
            db.begin()
        updated = 0
        try:
            for code, value in sorted(rates.items()):
                if code == 'EUR':
                    continue
                row = self.rate_for_update(code)
                if row and row.gdo_val('rate_date') > day:
                    continue
                values = {'rate_value': str(value), 'rate_date': day, 'rate_source': url}
                if row:
                    row.save_vals(values)
                else:
                    GDO_ExchangeRate.blank({'rate_base': 'EUR', 'rate_quote': code, **values}).insert()
                updated += 1
            if owns_transaction:
                db.commit()
        except BaseException:
            if owns_transaction:
                db.rollback()
            raise
        return day, updated
