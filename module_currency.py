from datetime import datetime, timezone
from decimal import Decimal

from gdo.base.Application import Application
from gdo.base.GDO_Module import GDO_Module
from gdo.core.GDT_String import GDT_String
from gdo.country.GDO_Country import GDO_Country
from gdo.currency.GDO_CountryCurrency import GDO_CountryCurrency
from gdo.currency.GDO_Currency import GDO_Currency
from gdo.currency.GDO_ExchangeRate import GDO_ExchangeRate
from gdo.currency.rates import convert
from gdo.currency.seed import CURRENCIES, COUNTRY_DEFAULTS
from gdo.date.GDT_Duration import GDT_Duration

ECB_URL = 'https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml'


class module_currency(GDO_Module):
    def gdo_dependencies(self):
        return ['country']

    def gdo_classes(self):
        return [GDO_Currency, GDO_CountryCurrency, GDO_ExchangeRate]

    def gdo_module_config(self):
        return [GDT_String('currency_rate_url').maxlen(512).not_null().initial(ECB_URL),
                GDT_Duration('currency_rate_max_age').not_null().initial('4d')]

    def convert_reference(self, amount, source, target):
        source, target = str(source).upper(), str(target).upper()
        if any(len(code) != 3 or not code.isascii() or not code.isalpha() for code in (source, target)):
            raise ValueError('Currency codes must have three ASCII letters')
        if source == target:
            value = Decimal(str(amount))
            if not value.is_finite():
                raise ValueError('Amount must be finite')
            return value, Decimal('1'), None
        values = {}
        dates = set()
        now = datetime.fromtimestamp(Application.TIME, timezone.utc)
        max_age = int(self.get_config_value('currency_rate_max_age'))
        for code in (source, target):
            if code == 'EUR':
                values[code] = Decimal('1')
                continue
            row = GDO_ExchangeRate.table().get_by_id('EUR', code)
            if row is None:
                raise ValueError(f'Missing reference rate for {code}')
            day = row.gdo_val('rate_date')
            when = datetime.fromisoformat(day).replace(tzinfo=timezone.utc)
            age = (now - when).total_seconds()
            if age < 0 or age > max_age:
                raise ValueError(f'Stale reference rate for {code}')
            dates.add(day)
            values[code] = Decimal(row.gdo_val('rate_value'))
        if len(dates) != 1:
            raise ValueError('Reference rates have different effective dates')
        rate = values[target] / values[source]
        return convert(amount, values[source], values[target]), rate, dates.pop()

    async def gdo_install(self):
        for code, name, symbol, digits in CURRENCIES:
            if GDO_Currency.table().get_by_id(code) is None:
                GDO_Currency.blank({'currency_code': code, 'currency_name': name,
                                    'currency_symbol': symbol, 'currency_digits': str(digits),
                                    'currency_enabled': '1'}).insert()
        for country, code in COUNTRY_DEFAULTS.items():
            if GDO_Country.table().get_by_id(country) and GDO_CountryCurrency.table().get_by_id(country, code) is None:
                default = GDO_CountryCurrency.table().get_by_vals({'cc_country': country, 'cc_is_default': '1'})
                GDO_CountryCurrency.blank({'cc_country': country, 'cc_currency': code,
                                           'cc_is_default': '0' if default else '1'}).insert()
        if GDO_Country.table().get_by_id('CH') and GDO_CountryCurrency.table().get_by_id('CH', 'EUR') is None:
            GDO_CountryCurrency.blank({'cc_country': 'CH', 'cc_currency': 'EUR',
                                       'cc_is_default': '0'}).insert()
