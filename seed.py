"""Initial currency metadata and selected country defaults."""

CURRENCIES = (
    ('EUR', 'Euro', '€', 2), ('CHF', 'Swiss franc', 'CHF', 2),
    ('USD', 'US dollar', '$', 2), ('GBP', 'Pound sterling', '£', 2),
    ('JPY', 'Japanese yen', '¥', 0), ('AUD', 'Australian dollar', '$', 2),
    ('CAD', 'Canadian dollar', '$', 2), ('NZD', 'New Zealand dollar', '$', 2),
    ('CNY', 'Chinese yuan', '¥', 2), ('HKD', 'Hong Kong dollar', '$', 2),
    ('SGD', 'Singapore dollar', '$', 2), ('INR', 'Indian rupee', '₹', 2),
    ('BRL', 'Brazilian real', 'R$', 2), ('MXN', 'Mexican peso', '$', 2),
    ('ZAR', 'South African rand', 'R', 2), ('SEK', 'Swedish krona', 'kr', 2),
    ('NOK', 'Norwegian krone', 'kr', 2), ('DKK', 'Danish krone', 'kr', 2),
    ('PLN', 'Polish złoty', 'zł', 2), ('CZK', 'Czech koruna', 'Kč', 2),
    ('HUF', 'Hungarian forint', 'Ft', 2), ('RON', 'Romanian leu', 'lei', 2),
    ('TRY', 'Turkish lira', '₺', 2), ('KRW', 'South Korean won', '₩', 0),
    ('IDR', 'Indonesian rupiah', 'Rp', 2), ('MYR', 'Malaysian ringgit', 'RM', 2),
    ('PHP', 'Philippine peso', '₱', 2), ('THB', 'Thai baht', '฿', 2),
    ('ILS', 'Israeli new shekel', '₪', 2), ('ISK', 'Icelandic króna', 'kr', 0),
)

COUNTRY_DEFAULTS = {
    'AT': 'EUR', 'BE': 'EUR', 'DE': 'EUR', 'ES': 'EUR', 'FI': 'EUR',
    'FR': 'EUR', 'GR': 'EUR', 'IE': 'EUR', 'IT': 'EUR', 'NL': 'EUR',
    'PT': 'EUR', 'CH': 'CHF', 'US': 'USD', 'GB': 'GBP', 'JP': 'JPY',
    'AU': 'AUD', 'CA': 'CAD', 'NZ': 'NZD', 'CN': 'CNY', 'HK': 'HKD',
    'SG': 'SGD', 'IN': 'INR', 'BR': 'BRL', 'MX': 'MXN', 'ZA': 'ZAR',
    'SE': 'SEK', 'NO': 'NOK', 'DK': 'DKK', 'PL': 'PLN', 'CZ': 'CZK',
    'HU': 'HUF', 'RO': 'RON', 'TR': 'TRY', 'KR': 'KRW', 'ID': 'IDR',
    'MY': 'MYR', 'PH': 'PHP', 'TH': 'THB', 'IL': 'ILS', 'IS': 'ISK',
}
