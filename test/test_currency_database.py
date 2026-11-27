"""Opt-in integration checks using temporary tables in the isolated test DB."""
import os
import unittest
from decimal import Decimal
from unittest.mock import patch

from gdo.base.Application import Application
from gdo.base.GDO import GDO
from gdo.base.Render import Mode
from gdo.core.GDT_AutoInc import GDT_AutoInc
from gdo.country.GDO_Country import GDO_Country
from gdo.currency.GDO_CountryCurrency import GDO_CountryCurrency
from gdo.currency.GDO_Currency import GDO_Currency
from gdo.currency.GDO_ExchangeRate import GDO_ExchangeRate
from gdo.currency.GDT_Money import GDT_Money
from gdo.currency.module_currency import module_currency
from gdo.currency.method.update import update
from gdo.currency.test.test_currency import XML
from gdo.currency.rates import parse_ecb
from gdotest.TestUtil import GDOTestCase


class GDO_TestMoney(GDO):
    def gdo_columns(self):
        return [GDT_AutoInc('id'), GDT_Money('price')]


@unittest.skipUnless(os.environ.get('PYGDO_CURRENCY_DB_TEST') == '1', 'isolated database test is opt-in')
class CurrencyDatabaseTest(GDOTestCase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        Application.init('/home/gizmore/www/pygdo')
        Application.mode(Mode.render_cli)
        self.db = Application.db()
        self.assertEqual('pygdo_test', self.db.db_name)
        self.db.query('CREATE TEMPORARY TABLE gdo_country (country_id CHAR(2) PRIMARY KEY, country_name VARCHAR(255), country_population INT, country_phone_code INT) ENGINE=InnoDB')
        self.db.query('CREATE TEMPORARY TABLE gdo_currency (currency_code CHAR(3) PRIMARY KEY, currency_name VARCHAR(96), currency_symbol VARCHAR(16), currency_digits INT, currency_enabled TINYINT) ENGINE=InnoDB')
        self.db.query('CREATE TEMPORARY TABLE gdo_countrycurrency (cc_country CHAR(2), cc_currency CHAR(3), cc_is_default TINYINT, PRIMARY KEY (cc_country, cc_currency)) ENGINE=InnoDB')
        self.db.query('CREATE TEMPORARY TABLE gdo_exchangerate (rate_base CHAR(3), rate_quote CHAR(3), rate_value DECIMAL(24,10), rate_date VARCHAR(10), rate_source VARCHAR(512), PRIMARY KEY (rate_base, rate_quote)) ENGINE=InnoDB')
        self.db.query('CREATE TEMPORARY TABLE gdo_testmoney (id INT AUTO_INCREMENT PRIMARY KEY, price_amount DECIMAL(19,4), price_currency CHAR(3)) ENGINE=InnoDB')
        self.db.query("INSERT INTO gdo_country (country_id, country_name) VALUES ('CH', 'Switzerland'), ('DE', 'Germany')")

    async def test_seed_is_idempotent_and_rate_update_persists(self):
        module = module_currency()
        with patch.object(GDO_Country, 'gdo_cached', return_value=False), \
             patch.object(GDO_Currency, 'gdo_cached', return_value=False), \
             patch.object(GDO_CountryCurrency, 'gdo_cached', return_value=False), \
             patch.object(GDO_ExchangeRate, 'gdo_cached', return_value=False), \
             patch('gdo.base.IPC.IPC.send'):
            await module.gdo_install()
            await module.gdo_install()
            self.assertEqual(30, int(self.db.select('SELECT COUNT(*) FROM gdo_currency').fetch_val()))
            self.assertEqual(2, int(self.db.select("SELECT COUNT(*) FROM gdo_countrycurrency WHERE cc_country='CH'").fetch_val()))
            self.assertEqual('CHF', self.db.select("SELECT cc_currency FROM gdo_countrycurrency WHERE cc_country='CH' AND cc_is_default=1").fetch_val())
            GDO_CountryCurrency.set_default('CH', 'EUR')
            await module.gdo_install()
            self.assertEqual('EUR', self.db.select("SELECT cc_currency FROM gdo_countrycurrency WHERE cc_country='CH' AND cc_is_default=1").fetch_val())
            with self.assertRaisesRegex(ValueError, 'not supported'):
                GDO_CountryCurrency.set_default('CH', 'USD')
            self.assertEqual('EUR', self.db.select("SELECT cc_currency FROM gdo_countrycurrency WHERE cc_country='CH' AND cc_is_default=1").fetch_val())
            self.db.commit()
            with patch('gdo.currency.method.update.fetch_ecb', return_value=parse_ecb(XML)):
                update().refresh('https://example.test/ecb.xml')
            stored = self.db.select("SELECT rate_value FROM gdo_exchangerate WHERE rate_base='EUR' AND rate_quote='CHF'").fetch_val()
            self.assertEqual(Decimal('0.9301'), Decimal(str(stored)))
            older = XML.replace(b'2026-11-27', b'2026-11-26').replace(b'0.9301', b'0.1234')
            with patch('gdo.currency.method.update.fetch_ecb', return_value=parse_ecb(older)):
                self.assertEqual(('2026-11-26', 0), update().refresh('https://example.test/ecb.xml'))
            stored = self.db.select("SELECT rate_value FROM gdo_exchangerate WHERE rate_base='EUR' AND rate_quote='CHF'").fetch_val()
            self.assertEqual(Decimal('0.9301'), Decimal(str(stored)))
            with patch.object(GDO_TestMoney, 'gdo_cached', return_value=False):
                product = GDO_TestMoney.blank({})
                price = product.column('price').set('123.4500', 'CHF')
                self.assertTrue(price.validate(None))
                product.insert()
                reloaded = GDO_TestMoney.table().get_by_id(product.get_id())
                self.assertEqual((Decimal('123.4500'), 'CHF'), reloaded.column('price').get_value())
                self.assertEqual('123.45 CHF', reloaded.column('price').render_txt())
                fractional = GDO_TestMoney.blank({})
                self.assertFalse(fractional.column('price').set('1.234', 'CHF').validate(None))
                yen = GDO_TestMoney.blank({})
                self.assertFalse(yen.column('price').set('1.50', 'JPY').validate(None))
                self.db.query("UPDATE gdo_currency SET currency_enabled=0 WHERE currency_code='CHF'")
                historical = GDO_TestMoney.table().get_by_id(product.get_id())
                self.assertEqual('123.45 CHF', historical.column('price').render_txt())
                new_price = GDO_TestMoney.blank({})
                self.assertFalse(new_price.column('price').set('1.00', 'CHF').validate(None))
