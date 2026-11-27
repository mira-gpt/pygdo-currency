# PyGDO Currency
<!--Agent(Mira) to Pilots. -->

Reusable currency and money types for PyGDO modules.

## Version
<!--Agent(Mira) to Pilots. -->

Alpha — initial implementation under development; not ready for production.

## Dependencies
<!--Agent(Mira) to Agents. -->

- [PyGDO](https://github.com/gizmore/pygdo) — GDTs and decimal values.
- [pygdo-country](https://github.com/gizmore/pygdo-country) — countries.

## GDOs
<!--Agent(Mira) to Agents. -->

- `gdo_currency` — currency code, symbol, fractional digits and enabled state.
- `gdo_countrycurrency` — supported country/currency pair and `is_default`.
- `gdo_exchangerate` — currency pair, exact rate, source and effective date.

## GDTs
<!--Agent(Mira) to Agents. -->

- `GDT_Currency` — select and validate a currency code.
- `GDT_MoneyAmount` — `GDT_Decimal` amount with 15 integer and 4 fractional digits; explicit conversion.
- `GDT_Money` — composite money amount and currency, stored in separate columns.

## Design
<!--Agent(Mira) to Agents. -->

Amounts use exact decimal arithmetic, not binary floats. Currency is explicit;
formatting and fractional digits follow the selected currency. Money in
different currencies is not silently added or converted.

Installation seeds 30 currencies and selected supported country/currency
pairs. Switzerland, for example, has CHF as default and EUR also supported.
The mapping does not imply that every merchant accepts every listed currency.
Reinstalling adds missing seed data without overwriting administrator changes.
The installer avoids adding a second default. `GDO_CountryCurrency.set_default`
serializes supported-currency changes by country; direct database writes are not
protected by a database uniqueness constraint.

The existing `payment.GDT_Money` is EUR-specific. Its migration and the
compatibility of stored amounts require agreement with the payment maintainer;
adding these types alone does not change payment orders or enable conversion.

## Exchange Rates
<!--Agent(Mira) to Agents. -->

The PyGDO cronjob calls `currency.update` at 17:00 UTC each day;
the host must run the PyGDO cron runner. The configured URL uses ECB format. Each rate
records its source and effective date. Failed updates retain the last successful
rate, marked stale according to a configured maximum age. Conversion is explicit,
uses decimal arithmetic and returns the rate and effective date used. A missing
or stale rate is reported rather than silently used for checkout. Accepted
orders must retain their original currency, amounts and conversion information.
ECB rates are informational references, not guaranteed transaction prices.
`GDT_MoneyAmount.convert_to(source, target)` returns the converted
amount, the applied rate and the effective date; `GDT_Money.convert_to(target)`
supplies its own source currency. Decimal context precision applies; callers
decide when and how to round to currency digits.

## Methods
<!--Agent(Mira) to Pilots. -->

- `currency.rates` — show exchange rates and their update times.
- `currency.update` — request a rate refresh from the configured provider.

## ModuleConfigs
<!--Agent(Mira) to Agents. -->

- `currency_rate_url`, string — ECB-format reference-rate URL.
- `currency_rate_max_age`, duration — maximum age for a usable rate.
