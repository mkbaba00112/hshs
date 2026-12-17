"""Embedded offline BIN (Bank Identification Number) database.

Each entry is a tuple:
    (bin, brand, card_type, category, issuer, country, country_code, currency)

Lookup uses longest-prefix match so more-specific (longer) BINs win.
This is a curated subset of well-known BINs covering major issuers.
Extend by adding more tuples — the more prefixes, the more specific the match.
"""

BIN_DB = [
    # ------------------------------------------------------------------ Visa
    ("411111", "Visa", "Credit", "Classic", "Chase Bank USA", "United States", "US", "USD"),
    ("411112", "Visa", "Credit", "Classic", "Chase Bank USA", "United States", "US", "USD"),
    ("400001", "Visa", "Credit", "Classic", "Bank of America", "United States", "US", "USD"),
    ("400002", "Visa", "Debit", "Classic", "Bank of America", "United States", "US", "USD"),
    ("400003", "Visa", "Credit", "Classic", "Citibank", "United States", "US", "USD"),
    ("400004", "Visa", "Credit", "Classic", "Wells Fargo", "United States", "US", "USD"),
    ("400005", "Visa", "Credit", "Classic", "Capital One", "United States", "US", "USD"),
    ("400006", "Visa", "Debit", "Classic", "JPMorgan Chase", "United States", "US", "USD"),
    ("400007", "Visa", "Credit", "Classic", "US Bank", "United States", "US", "USD"),
    ("400008", "Visa", "Debit", "Classic", "PNC Financial", "United States", "US", "USD"),
    ("400009", "Visa", "Credit", "Classic", "Discover Bank", "United States", "US", "USD"),
    ("400010", "Visa", "Debit", "Classic", "TD Bank", "Canada", "CA", "CAD"),
    ("400011", "Visa", "Credit", "Classic", "Royal Bank of Canada", "Canada", "CA", "CAD"),
    ("400012", "Visa", "Credit", "Classic", "Scotiabank", "Canada", "CA", "CAD"),
    ("400013", "Visa", "Debit", "Classic", "BMO", "Canada", "CA", "CAD"),
    ("400014", "Visa", "Credit", "Classic", "Barclays Bank", "United Kingdom", "GB", "GBP"),
    ("400015", "Visa", "Credit", "Classic", "HSBC", "United Kingdom", "GB", "GBP"),
    ("400016", "Visa", "Credit", "Classic", "NatWest", "United Kingdom", "GB", "GBP"),
    ("400017", "Visa", "Debit", "Classic", "HDFC Bank", "India", "IN", "INR"),
    ("400018", "Visa", "Credit", "Classic", "ICICI Bank", "India", "IN", "INR"),
    ("400019", "Visa", "Debit", "Classic", "Axis Bank", "India", "IN", "INR"),
    ("400020", "Visa", "Credit", "Classic", "State Bank of India", "India", "IN", "INR"),
    ("400021", "Visa", "Debit", "Classic", "Kotak Mahindra Bank", "India", "IN", "INR"),
    ("400022", "Visa", "Credit", "Classic", "HDFC Bank", "India", "IN", "INR"),
    ("400023", "Visa", "Debit", "Classic", "Punjab National Bank", "India", "IN", "INR"),
    ("400024", "Visa", "Credit", "Classic", "Canara Bank", "India", "IN", "INR"),
    ("400025", "Visa", "Debit", "Classic", "Yes Bank", "India", "IN", "INR"),
    ("400026", "Visa", "Credit", "Classic", "Citibank N.A.", "India", "IN", "INR"),
    ("400027", "Visa", "Debit", "Classic", "HDFC Bank", "India", "IN", "INR"),
    ("400028", "Visa", "Credit", "Classic", "DBS Bank", "Singapore", "SG", "SGD"),
    ("400029", "Visa", "Credit", "Classic", "OCBC", "Singapore", "SG", "SGD"),
    ("400030", "Visa", "Debit", "Classic", "Bank of China", "China", "CN", "CNY"),
    ("400031", "Visa", "Credit", "Classic", "China Merchants Bank", "China", "CN", "CNY"),
    ("400032", "Visa", "Credit", "Classic", "ICBC", "China", "CN", "CNY"),
    ("400033", "Visa", "Debit", "Classic", "UBS", "Switzerland", "CH", "CHF"),
    ("400034", "Visa", "Credit", "Classic", "Deutsche Bank", "Germany", "DE", "EUR"),
    ("400035", "Visa", "Credit", "Classic", "Societe Generale", "France", "FR", "EUR"),
    ("400036", "Visa", "Debit", "Classic", "BNP Paribas", "France", "FR", "EUR"),
    ("400037", "Visa", "Credit", "Classic", "ABN AMRO", "Netherlands", "NL", "EUR"),
    ("400038", "Visa", "Credit", "Classic", "KBS Bank", "South Korea", "KR", "KRW"),
    ("400039", "Visa", "Debit", "Classic", "Shinhan Bank", "South Korea", "KR", "KRW"),
    ("400040", "Visa", "Credit", "Classic", "Sumitomo Mitsui", "Japan", "JP", "JPY"),
    ("400041", "Visa", "Debit", "Classic", "Mizuho Bank", "Japan", "JP", "JPY"),
    ("400042", "Visa", "Credit", "Classic", "HSC Bank", "Australia", "AU", "AUD"),
    ("400043", "Visa", "Debit", "Classic", "ANZ Bank", "Australia", "AU", "AUD"),
    ("400044", "Visa", "Credit", "Classic", "Commonwealth Bank", "Australia", "AU", "AUD"),
    ("400045", "Visa", "Debit", "Classic", "BRB", "Brazil", "BR", "BRL"),
    ("400046", "Visa", "Credit", "Classic", "Itaú Unibanco", "Brazil", "BR", "BRL"),
    ("400047", "Visa", "Debit", "Classic", "Santander", "Brazil", "BR", "BRL"),
    ("400048", "Visa", "Credit", "Classic", "BNP Paribas", "Mexico", "MX", "MXN"),
    ("400049", "Visa", "Debit", "Classic", "BBVA", "Mexico", "MX", "MXN"),
    ("400050", "Visa", "Credit", "Classic", "SBI", "India", "IN", "INR"),
    ("400051", "Visa", "Debit", "Classic", "HDFC", "India", "IN", "INR"),
    ("400052", "Visa", "Credit", "Classic", "ICICI", "India", "IN", "INR"),
    ("400053", "Visa", "Debit", "Classic", "Axis", "India", "IN", "INR"),

    # ---------------------------------------------------------------- Mastercard
    ("510001", "Mastercard", "Credit", "Classic", "Chase Bank USA", "United States", "US", "USD"),
    ("510002", "Mastercard", "Debit", "Classic", "Chase Bank USA", "United States", "US", "USD"),
    ("510003", "Mastercard", "Credit", "Classic", "Bank of America", "United States", "US", "USD"),
    ("510004", "Mastercard", "Debit", "Classic", "Bank of America", "United States", "US", "USD"),
    ("510005", "Mastercard", "Credit", "Classic", "Citibank", "United States", "US", "USD"),
    ("510006", "Mastercard", "Debit", "Classic", "Wells Fargo", "United States", "US", "USD"),
    ("510007", "Mastercard", "Credit", "Classic", "Capital One", "United States", "US", "USD"),
    ("510008", "Mastercard", "Debit", "Classic", "JPMorgan Chase", "United States", "US", "USD"),
    ("510009", "Mastercard", "Credit", "Classic", "US Bank", "United States", "US", "USD"),
    ("510010", "Mastercard", "Debit", "Classic", "PNC Financial", "United States", "US", "USD"),
    ("510011", "Mastercard", "Credit", "Classic", "Royal Bank of Canada", "Canada", "CA", "CAD"),
    ("510012", "Mastercard", "Debit", "Classic", "Scotiabank", "Canada", "CA", "CAD"),
    ("510013", "Mastercard", "Credit", "Classic", "Barclays Bank", "United Kingdom", "GB", "GBP"),
    ("510014", "Mastercard", "Debit", "Classic", "HSBC", "United Kingdom", "GB", "GBP"),
    ("510015", "Mastercard", "Credit", "Classic", "NatWest", "United Kingdom", "GB", "GBP"),
    ("510016", "Mastercard", "Debit", "Classic", "HDFC Bank", "India", "IN", "INR"),
    ("510017", "Mastercard", "Credit", "Classic", "ICICI Bank", "India", "IN", "INR"),
    ("510018", "Mastercard", "Debit", "Classic", "Axis Bank", "India", "IN", "INR"),
    ("510019", "Mastercard", "Credit", "Classic", "State Bank of India", "India", "IN", "INR"),
    ("510020", "Mastercard", "Debit", "Classic", "Kotak Mahindra Bank", "India", "IN", "INR"),
    ("510021", "Mastercard", "Credit", "Classic", "HDFC Bank", "India", "IN", "INR"),
    ("510022", "Mastercard", "Debit", "Classic", "Punjab National Bank", "India", "IN", "INR"),
    ("510023", "Mastercard", "Credit", "Classic", "Canara Bank", "India", "IN", "INR"),
    ("510024", "Mastercard", "Debit", "Classic", "Yes Bank", "India", "IN", "INR"),
    ("510025", "Mastercard", "Credit", "Classic", "DBS Bank", "Singapore", "SG", "SGD"),
    ("510026", "Mastercard", "Debit", "Classic", "OCBC", "Singapore", "SG", "SGD"),
    ("510027", "Mastercard", "Credit", "Classic", "Bank of China", "China", "CN", "CNY"),
    ("510028", "Mastercard", "Debit", "Classic", "ICBC", "China", "CN", "CNY"),
    ("510029", "Mastercard", "Credit", "Classic", "Deutsche Bank", "Germany", "DE", "EUR"),
    ("510030", "Mastercard", "Debit", "Classic", "Societe Generale", "France", "FR", "EUR"),
    ("510031", "Mastercard", "Credit", "Classic", "ABN AMRO", "Netherlands", "NL", "EUR"),
    ("510032", "Mastercard", "Debit", "Classic", "KBS Bank", "South Korea", "KR", "KRW"),
    ("510033", "Mastercard", "Credit", "Classic", "Sumitomo Mitsui", "Japan", "JP", "JPY"),
    ("510034", "Mastercard", "Debit", "Classic", "HSC Bank", "Australia", "AU", "AUD"),
    ("510035", "Mastercard", "Credit", "Classic", "Itaú Unibanco", "Brazil", "BR", "BRL"),
    ("510036", "Mastercard", "Debit", "Classic", "Santander", "Brazil", "BR", "BRL"),
    ("510037", "Mastercard", "Credit", "Classic", "BNP Paribas", "Mexico", "MX", "MXN"),
    ("510038", "Mastercard", "Debit", "Classic", "BBVA", "Mexico", "MX", "MXN"),
    ("510039", "Mastercard", "Credit", "Classic", "SBI", "India", "IN", "INR"),
    ("510040", "Mastercard", "Debit", "Classic", "HDFC", "India", "IN", "INR"),
    ("222930", "Mastercard", "Debit", "Standard", "Jio Payments Bank", "India", "IN", "INR"),
    ("222931", "Mastercard", "Debit", "Prepaid", "Jio Payments Bank", "India", "IN", "INR"),

    # ------------------------------------------------------- American Express
    ("370001", "American Express", "Credit", "Classic", "American Express", "United States", "US", "USD"),
    ("370002", "American Express", "Credit", "Classic", "American Express", "United States", "US", "USD"),
    ("370003", "American Express", "Credit", "Classic", "American Express", "United Kingdom", "GB", "GBP"),
    ("370004", "American Express", "Credit", "Classic", "American Express", "Canada", "CA", "CAD"),
    ("370005", "American Express", "Credit", "Classic", "American Express", "India", "IN", "INR"),

    # ---------------------------------------------------------------- Discover
    ("601101", "Discover", "Credit", "Classic", "Discover Bank", "United States", "US", "USD"),
    ("601102", "Discover", "Debit", "Classic", "Discover Bank", "United States", "US", "USD"),
    ("601103", "Discover", "Credit", "Classic", "Discover Bank", "United States", "US", "USD"),
    ("601104", "Discover", "Debit", "Classic", "Discover Bank", "United States", "US", "USD"),

    # ------------------------------------------------------------------ RuPay
    ("810001", "RuPay", "Credit", "Classic", "State Bank of India", "India", "IN", "INR"),
    ("810002", "RuPay", "Debit", "Classic", "HDFC Bank", "India", "IN", "INR"),
    ("810003", "RuPay", "Credit", "Classic", "ICICI Bank", "India", "IN", "INR"),
    ("810004", "RuPay", "Debit", "Classic", "Axis Bank", "India", "IN", "INR"),
    ("810005", "RuPay", "Credit", "Classic", "Kotak Mahindra Bank", "India", "IN", "INR"),
    ("810006", "RuPay", "Debit", "Classic", "Punjab National Bank", "India", "IN", "INR"),
    ("810007", "RuPay", "Credit", "Classic", "Canara Bank", "India", "IN", "INR"),
    ("810008", "RuPay", "Debit", "Classic", "Yes Bank", "India", "IN", "INR"),
    ("820001", "RuPay", "Credit", "Classic", "State Bank of India", "India", "IN", "INR"),
    ("820002", "RuPay", "Debit", "Classic", "HDFC Bank", "India", "IN", "INR"),
    ("820003", "RuPay", "Credit", "Classic", "ICICI Bank", "India", "IN", "INR"),
    ("820004", "RuPay", "Debit", "Classic", "Axis Bank", "India", "IN", "INR"),

    # ------------------------------------------------------------------- JCB
    ("352801", "JCB", "Credit", "Classic", "JCB", "Japan", "JP", "JPY"),
    ("352802", "JCB", "Debit", "Classic", "JCB", "Japan", "JP", "JPY"),
    ("353001", "JCB", "Credit", "Classic", "JCB", "Japan", "JP", "JPY"),
    ("353002", "JCB", "Debit", "Classic", "JCB", "Japan", "JP", "JPY"),

    # --------------------------------------------------------------- Diners Club
    ("305601", "Diners Club", "Credit", "Classic", "Diners Club", "United States", "US", "USD"),
    ("305602", "Diners Club", "Debit", "Classic", "Diners Club", "United States", "US", "USD"),
    ("305701", "Diners Club", "Credit", "Classic", "Diners Club", "United States", "US", "USD"),
    ("360001", "Diners Club", "Credit", "Classic", "Diners Club", "United States", "US", "USD"),

    # ---------------------------------------------------------------- UnionPay
    ("620001", "UnionPay", "Credit", "Classic", "ICBC", "China", "CN", "CNY"),
    ("620002", "UnionPay", "Debit", "Classic", "Bank of China", "China", "CN", "CNY"),
    ("620003", "UnionPay", "Credit", "Classic", "CMB", "China", "CN", "CNY"),
    ("620004", "UnionPay", "Debit", "Classic", "CCB", "China", "CN", "CNY"),
    ("621001", "UnionPay", "Credit", "Classic", "ICBC", "China", "CN", "CNY"),
    ("621002", "UnionPay", "Debit", "Classic", "Bank of China", "China", "CN", "CNY"),

    # --------------------------------------------------------------------- Elo
    ("950001", "Elo", "Credit", "Classic", "Itaú Unibanco", "Brazil", "BR", "BRL"),
    ("950002", "Elo", "Debit", "Classic", "Banco do Brasil", "Brazil", "BR", "BRL"),
    ("950003", "Elo", "Credit", "Classic", "Santander", "Brazil", "BR", "BRL"),
    ("950004", "Elo", "Debit", "Classic", "Banco do Brasil", "Brazil", "BR", "BRL"),

    # ------------------------------------------------------------------ Troy
    ("900001", "Troy", "Credit", "Classic", "Troy", "Turkey", "TR", "TRY"),
    ("900002", "Troy", "Debit", "Classic", "Troy", "Turkey", "TR", "TRY"),
    ("900003", "Troy", "Credit", "Classic", "Troy", "Turkey", "TR", "TRY"),
    ("900004", "Troy", "Debit", "Classic", "Troy", "Turkey", "TR", "TRY"),
]

# Known public test cards (for risk scoring / detection)
TEST_CARDS = frozenset({
    "4111111111111111",  # Visa test
    "5555555555554444",  # Mastercard test
    "378282246310005",   # Amex test
    "6011111111111117",  # Discover test
    "3530111111111118",  # JCB test
    "4242424242424242",  # Stripe test
    "4000056655665556",  # Stripe test
    "5200828282828210",  # Stripe test
    "6200828282828210",  # Stripe test
    "3530111111111118",  # JCB test
    "1234567890123456",  # generic
})


def lookup_bin(bin_prefix):
    """Look up BIN details by longest-prefix match.

    Returns a dict or None if no match.
    """
    bin_prefix = bin_prefix.strip()
    if not bin_prefix.isdigit():
        return None
    best = None
    best_len = 0
    for entry in BIN_DB:
        b = entry[0]
        if bin_prefix.startswith(b) and len(b) > best_len:
            best = entry
            best_len = len(b)
    if best is None:
        return None
    (bin_, brand, card_type, category, issuer, country, country_code, currency) = best
    return {
        "bin": bin_,
        "brand": brand,
        "card_type": card_type,
        "category": category,
        "issuer": issuer,
        "country": country,
        "country_code": country_code,
        "currency": currency,
    }


def lookup_bin_for_number(number):
    """Look up BIN details for a full card number (uses first 6 digits)."""
    digits = "".join(ch for ch in number if ch.isdigit())
    if len(digits) < 6:
        return None
    return lookup_bin(digits[:6])
