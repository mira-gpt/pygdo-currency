"""ECB reference-rate parsing and explicit conversion."""
from datetime import date
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree

MAX_BYTES = 1_000_000


def parse_ecb(data):
    if len(data) > MAX_BYTES:
        raise ValueError('Exchange-rate response is too large')
    root = ElementTree.fromstring(data)
    dated = [element for element in root.iter() if 'time' in element.attrib]
    if len(dated) != 1:
        raise ValueError('Expected one dated ECB rate set')
    day = date.fromisoformat(dated[0].attrib['time']).isoformat()
    rates = {'EUR': Decimal('1')}
    for element in dated[0]:
        code = element.attrib.get('currency', '')
        if len(code) != 3 or not code.isascii() or not code.isupper() or not code.isalpha() or code in rates:
            raise ValueError('Invalid or duplicate currency')
        try:
            rate = Decimal(element.attrib['rate'])
        except (InvalidOperation, KeyError) as error:
            raise ValueError('Invalid exchange rate') from error
        if not rate.is_finite() or rate <= 0:
            raise ValueError('Exchange rate must be positive and finite')
        if rate >= Decimal('1e14') or max(0, -rate.normalize().as_tuple().exponent) > 10:
            raise ValueError('Exchange rate exceeds storage precision')
        rates[code] = rate
    if len(rates) < 2:
        raise ValueError('No exchange rates')
    return day, rates


def fetch_ecb(url):
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('Exchange-rate URL must be HTTPS without credentials')
    request = Request(url, headers={'User-Agent': 'PyGDO-Currency/1.0'})
    with urlopen(request, timeout=15) as response:
        return parse_ecb(response.read(MAX_BYTES + 1))


def convert(amount, source_rate, target_rate):
    amount, source_rate, target_rate = map(lambda value: Decimal(str(value)),
                                           (amount, source_rate, target_rate))
    if not all(value.is_finite() for value in (amount, source_rate, target_rate)) or source_rate <= 0 or target_rate <= 0:
        raise ValueError('Invalid conversion inputs')
    return amount / source_rate * target_rate
