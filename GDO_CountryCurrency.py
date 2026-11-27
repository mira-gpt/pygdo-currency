from gdo.base.GDO import GDO
from gdo.base.Application import Application
from gdo.core.GDT_Bool import GDT_Bool
from gdo.country.GDT_Country import GDT_Country
from gdo.country.GDO_Country import GDO_Country
from gdo.currency.GDT_Currency import GDT_Currency


class GDO_CountryCurrency(GDO):
    def gdo_columns(self):
        return [GDT_Country('cc_country').primary(),
                GDT_Currency('cc_currency').primary(),
                GDT_Bool('cc_is_default').not_null().initial('0')]

    @classmethod
    def set_default(cls, country_code, currency_code):
        """Select an existing supported pair, serializing changes per country."""
        country_code = str(country_code).upper()
        currency_code = str(currency_code).upper()
        db = Application.db()
        owns_transaction = not db.is_in_transaction()
        if owns_transaction:
            db.begin()
        try:
            country = (GDO_Country.table().select()
                       .where(f'country_id={GDO_Country.quote(country_code)}')
                       .for_update().first().exec().fetch_object())
            if country is None:
                raise ValueError('Unknown country')
            entries = list(cls.table().select()
                           .where(f'cc_country={cls.quote(country_code)}')
                           .for_update().exec())
            if not any(entry.gdo_val('cc_currency') == currency_code for entry in entries):
                raise ValueError('Currency is not supported in this country')
            for entry in entries:
                desired = '1' if entry.gdo_val('cc_currency') == currency_code else '0'
                if entry.gdo_val('cc_is_default') != desired:
                    entry.save_val('cc_is_default', desired)
            if owns_transaction:
                db.commit()
        except BaseException:
            if owns_transaction:
                db.rollback()
            raise
