"""Stripe payment integration for Cardit.

Makes real payments / checks card liveness via the Stripe API.
Requires the `stripe` Python package (optional dependency).

Two modes:
  * charge  - charge a card for a given amount (cents)
  * live    - $1 pre-authorisation to confirm the card is "live", then refund

Both require a Stripe secret key (sk_...).

Works with both the legacy module API (stripe v5-9) and the class-based
API (stripe v10+).
"""

import os


def _stripe():
    try:
        import stripe
    except ImportError as e:
        raise ImportError(
            "The 'stripe' package is required for payments. "
            "Install it with: pip install stripe"
        ) from e
    return stripe


def _create_payment_method(stripe, card):
    if hasattr(stripe, "PaymentMethod"):
        return stripe.PaymentMethod.create(type="card", card=card)
    return stripe.payment_methods.create(type="card", card=card)


def _create_charge(stripe, payment_method_id, amount, currency):
    if hasattr(stripe, "Charge"):
        return stripe.Charge.create(
            payment_method=payment_method_id, amount=amount, currency=currency
        )
    return stripe.charge.create(
        payment_method=payment_method_id, amount=amount, currency=currency
    )


def _refund(stripe, charge_id):
    if hasattr(stripe, "Charge"):
        return stripe.Charge.refund(charge_id)
    return stripe.charge.refund(charge_id)


def _parse_expiry(expiry):
    """Parse MM/YY (or MMYY) into (exp_month, exp_year)."""
    e = expiry.strip().replace("-", "/").replace(" ", "")
    if not e:
        raise ValueError("Expiry required, e.g. 12/28")
    if "/" in e:
        mm, yy = e.split("/")
    else:
        mm, yy = e[:2], e[2:]
    return int(mm), 2000 + int(yy)


def _build_card(number, expiry, cvv):
    exp_month, exp_year = _parse_expiry(expiry)
    digits = "".join(ch for ch in number if ch.isdigit())
    return {
        "number": digits,
        "exp_month": exp_month,
        "exp_year": exp_year,
        "cvv": cvv.strip(),
    }


def _api_key(api_key):
    if not api_key:
        api_key = os.environ.get("STRIPE_SECRET_KEY")
    if not api_key:
        raise ValueError("Stripe secret key required (--stripe-key or STRIPE_SECRET_KEY)")
    return api_key


def charge_card(number, expiry, cvv, amount_cents, currency="usd", api_key=None):
    """Charge a card for amount_cents.

    Returns a dict: {success, amount, currency, id, error}
    """
    stripe = _stripe()
    stripe.api_key = _api_key(api_key)

    card = _build_card(number, expiry, cvv)
    try:
        payment_method = _create_payment_method(stripe, card)
        charge = _create_charge(stripe, payment_method["id"], int(amount_cents), currency.lower())
        return {
            "success": True,
            "amount": int(amount_cents),
            "currency": currency.lower(),
            "id": charge["id"],
            "error": None,
        }
    except Exception as e:
        return {
            "success": False,
            "amount": int(amount_cents),
            "currency": currency.lower(),
            "id": None,
            "error": getattr(e, "message", None) or str(e),
        }


def check_card_live(number, expiry, cvv, api_key=None):
    """Confirm a card is live via a $1 pre-authorisation, then refund.

    Returns a dict: {live, error}
    """
    stripe = _stripe()
    stripe.api_key = _api_key(api_key)

    card = _build_card(number, expiry, cvv)
    try:
        payment_method = _create_payment_method(stripe, card)
        charge = _create_charge(stripe, payment_method["id"], 100, "usd")  # $1.00
        _refund(stripe, charge["id"])
        return {"live": True, "error": None}
    except Exception as e:
        return {"live": False, "error": getattr(e, "message", None) or str(e)}


def list_supported_gateways():
    return ["stripe"]
