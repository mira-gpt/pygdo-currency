from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock, patch

from gdo.base.Application import Application
from gdo.base.Cache import Cache
from gdo.base.Render import Mode
from gdo.currency.GDT_Currency import GDT_Currency
from gdo.currency.GDT_Money import GDT_Money
from gdo.currency.GDT_MoneyAmount import GDT_MoneyAmount
from gdo.currency.module_currency import module_currency
from gdo.currency.method.cronjob import cronjob
from gdo.currency.method.update import update
from gdo.currency.rates import convert, parse_ecb
from gdo.currency.seed import COUNTRY_DEFAULTS, CURRENCIES
from gdotest.TestUtil import GDOTestCase


XML = b'''<Envelope xmlns="http://example.org"><Cube><Cube time="2026-11-27">
<Cube currency="CHF" rate="0.9301"/><Cube currency="USD" rate="1.2345"/>
</Cube></Cube></Envelope>'''


class CurrencyTest(GDOTestCase):
    def setUp(self):
        Application.mode(Mode.render_cli)
        Cache.init()

    def test_money_is_composite_and_uses_decimal(self):
        field = GDT_Money('price')
        self.assertEqual(['price', 'price_amount', 'price_currency'],
                         [component.get_name() for component in field.gdo_components()])
        values = {}
        model = SimpleNamespace(set_val=lambda key, value: values.update({key: value}),
                                gdo_val=lambda key: values.get(key))
        field._gdo = model
        field.set('123456789.1234', 'chf')
        self.assertEqual((Decimal('123456789.1234'), 'CHF'), field.get_value())
        with self.assertRaises(ValueError):
            field.set('NaN', 'CHF')

    def test_currency_exact_lookup(self):
        field = GDT_Currency('currency')
        currency = Mock()
        currency.gdo_value.return_value = True
        field._table = Mock()
        field._table.get_by_id.return_value = currency
        self.assertEqual([currency], field.query_gdos('chf'))
        field._table.get_by_id.assert_called_once_with('CHF')
        self.assertEqual([], field.query_gdos('CHF;'))

    def test_money_amount_conversion_is_explicit_and_exact(self):
        field = GDT_MoneyAmount('amount').val('12.3400')
        self.assertIn('DECIMAL(19,4)', field.gdo_column_define())
        self.assertIsInstance(field.get_value(), Decimal)
        converter = Mock(return_value=(Decimal('11.4770'), Decimal('0.93'), '2026-11-27'))
        self.assertEqual((Decimal('11.4770'), Decimal('0.93'), '2026-11-27'),
                         field.convert_to('EUR', 'CHF', converter))
        converter.assert_called_once_with(Decimal('12.3400'), 'EUR', 'CHF')

    def test_currency_digits_limit_fraction_without_float_rounding(self):
        field = GDT_Money('price')
        values = {'price_amount': '1.234', 'price_currency': 'CHF'}
        field._gdo = SimpleNamespace(gdo_val=lambda key: values.get(key))
        currency = Mock()
        currency.gdo_val.return_value = '2'
        table = Mock()
        table.get_by_id.return_value = currency
        with patch('gdo.currency.GDT_Money.GDT_Composite.validate', return_value=True), \
             patch('gdo.currency.GDT_Money.GDO_Currency.table', return_value=table):
            self.assertFalse(field.validate(None))
            values['price_amount'] = '1.2300'
            self.assertTrue(field.validate(None))

    def test_seed_includes_swiss_default(self):
        self.assertEqual('CHF', COUNTRY_DEFAULTS['CH'])
        self.assertIn('EUR', {item[0] for item in CURRENCIES})
        self.assertGreaterEqual(len(CURRENCIES), 30)

    def test_parse_and_convert_exactly(self):
        day, rates = parse_ecb(XML)
        self.assertEqual('2026-11-27', day)
        self.assertEqual(Decimal('0.9301'), rates['CHF'])
        self.assertEqual(Decimal('2.4690'), convert('2', rates['EUR'], rates['USD']))
        with self.assertRaises(ValueError):
            parse_ecb(XML.replace(b'0.9301', b'NaN'))
        with self.assertRaises(ValueError):
            convert('1', '0', '1')

    def test_fetch_failure_does_not_start_a_database_transaction(self):
        method = update()
        with patch('gdo.currency.method.update.fetch_ecb', side_effect=ValueError('bad feed')), \
             patch.object(Application, 'db') as db:
            with self.assertRaises(ValueError):
                method.refresh('https://example.test/rates')
        db.assert_not_called()

    def test_write_failure_rolls_back_the_rate_batch(self):
        method = update()
        database = Mock()
        database.is_in_transaction.return_value = False
        with patch('gdo.currency.method.update.fetch_ecb', return_value=parse_ecb(XML)), \
             patch.object(method, 'rate_for_update', side_effect=RuntimeError('database error')), \
             patch.object(Application, 'db', return_value=database):
            with self.assertRaises(RuntimeError):
                method.refresh('https://example.test/rates')
        database.begin.assert_called_once()
        database.rollback.assert_called_once()
        database.commit.assert_not_called()

    def test_existing_transaction_is_left_to_its_owner(self):
        method = update()
        database = Mock()
        database.is_in_transaction.return_value = True
        with patch('gdo.currency.method.update.fetch_ecb', return_value=parse_ecb(XML)), \
             patch.object(method, 'rate_for_update', side_effect=RuntimeError('database error')), \
             patch.object(Application, 'db', return_value=database):
            with self.assertRaises(RuntimeError):
                method.refresh('https://example.test/rates')
        database.begin.assert_not_called()
        database.rollback.assert_not_called()
        database.commit.assert_not_called()

    def test_reference_conversion_rejects_old_or_mismatched_rates(self):
        module = module_currency()
        table = Mock()
        chf = Mock()
        usd = Mock()
        chf.gdo_val.side_effect = lambda name: {'rate_date': '2026-11-27', 'rate_value': '0.9301'}[name]
        usd.gdo_val.side_effect = lambda name: {'rate_date': '2026-11-26', 'rate_value': '1.2345'}[name]
        table.get_by_id.side_effect = lambda base, code: {'CHF': chf, 'USD': usd}.get(code)
        with patch('gdo.currency.module_currency.GDO_ExchangeRate.table', return_value=table), \
             patch.object(module, 'get_config_value', return_value=4 * 86400), \
             patch.object(Application, 'TIME', 1795737600):
            with self.assertRaisesRegex(ValueError, 'different effective dates'):
                module.convert_reference('10', 'CHF', 'USD')
            Application.TIME += 10 * 86400
            with self.assertRaisesRegex(ValueError, 'Stale'):
                module.convert_reference('10', 'EUR', 'CHF')

    def test_cron_calls_the_update_method(self):
        job = cronjob()
        with patch('gdo.currency.method.cronjob.update') as method:
            self.assertIs(job.gdo_execute(), method.return_value.gdo_execute.return_value)
        method.return_value.gdo_execute.assert_called_once_with()
        self.assertEqual('0 17 * * *', job.gdo_run_at())
