"""Global currency helper - use in templates and routes"""
CURRENCIES = {
    'SAR': {'name': 'Saudi Riyal', 'symbol': '﷼', 'code': 'SAR'},
    'BDT': {'name': 'Bangladeshi Taka', 'symbol': '৳', 'code': 'BDT'},
    'AED': {'name': 'UAE Dirham', 'symbol': 'د.إ', 'code': 'AED'},
    'INR': {'name': 'Indian Rupee', 'symbol': '₹', 'code': 'INR'},
    'USD': {'name': 'US Dollar', 'symbol': '$', 'code': 'USD'},
    'EUR': {'name': 'Euro', 'symbol': '€', 'code': 'EUR'},
    'GBP': {'name': 'British Pound', 'symbol': '£', 'code': 'GBP'},
    'QAR': {'name': 'Qatari Riyal', 'symbol': '﷼', 'code': 'QAR'},
    'KWD': {'name': 'Kuwaiti Dinar', 'symbol': 'د.ك', 'code': 'KWD'},
    'OMR': {'name': 'Omani Rial', 'symbol': '﷼', 'code': 'OMR'},
    'BHD': {'name': 'Bahraini Dinar', 'symbol': 'د.ب', 'code': 'BHD'},
}

def get_currency():
    """Return current company currency dict"""
    try:
        from app.models import Company
        c = Company.query.first()
        code = c.currency if c and c.currency else 'SAR'
        return CURRENCIES.get(code, CURRENCIES['SAR'])
    except Exception:
        return CURRENCIES['SAR']

def format_money(amount):
    """Format amount with current currency symbol"""
    cur = get_currency()
    return f"{cur['symbol']}{float(amount or 0):,.2f}"
