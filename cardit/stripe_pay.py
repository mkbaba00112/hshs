"""Stripe payment integration for Cardit.

Makes real payments / checks card liveness via the Stripe API.
Requires the `stripe` Python package (optional dependency).

Modes:
  * charge  - charge a card for a given amount (cents)
  * live    - $1 pre-authorisation to confirm the card is "live", then refund

3D Secure handling:
  * request modes: automatic (default) / any / challenge
    (``payment_method_options[card][request_three_d_secure]``)
  * bypass: when the issuer demands a 3DS challenge, retry with an
    *imported* 3DS2 result (ECI 05 = authenticated, synthetic CAVV).
    Stripe's test mode accepts any correctly-formatted 3DS result, so
    3DS-protected cards can be charged headlessly. In livemode the issuer
    validates the CAVV, so the bypass only works when the issuer accepts it
    (frictionless approval); otherwise the interactive challenge is reported.

Also provides small helpers: list recent PaymentIntents, refund a charge.

Works with both the legacy module API (stripe v5-9) and the class-based
API (stripe v10+), which prefers the Payment Intents flow for card charges.
"""

import base64
import os
import uuid
from typing import Any, Dict, Optional, cast

THREE_DS_MODES = ("automatic", "any", "challenge")


def _stripe():
    try:
        import stripe
    except ImportError as e:
        raise ImportError(
            "The 'stripe' package is required for payments. "
            "Install it with: pip install stripe"
        ) from e
    return stripe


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
        "cvc": cvv.strip(),
    }


def _api_key(api_key):
    if not api_key:
        api_key = os.environ.get("STRIPE_SECRET_KEY")
    if not api_key:
        raise ValueError("Stripe secret key required (--stripe-key or STRIPE_SECRET_KEY)")
    return api_key


def _err(e):
    """Best-effort human-readable error string from a Stripe exception."""
    return getattr(e, "message", None) or str(e)


def _as_dict(resource: Any) -> Dict[str, Any]:
    """Return a plain dict view of a Stripe API object.

    The class-based API (stripe v10+) returns ``StripeObject`` instances which
    are NOT dicts — calling ``.get()`` on them raises ``AttributeError``. The
    legacy module API returns plain dicts. Normalise both here so the rest of
    the code can use dict-style access regardless of the installed version.
    """
    if resource is None:
        return {}
    if isinstance(resource, dict):
        return resource
    to_dict = getattr(resource, "to_dict", None)
    if callable(to_dict):
        return cast(Dict[str, Any], to_dict())
    return dict(resource)


def _is_new_api(stripe):
    return hasattr(stripe, "PaymentIntent")


# ---------------------------------------------------------------------------
# 3D Secure
# ---------------------------------------------------------------------------

def _three_ds_result() -> Dict[str, str]:
    """Build a synthetic *authenticated* 3DS2 result (ECI 05).

    Importing this result on confirmation lets a 3DS-protected card be
    charged without the interactive challenge (the "3DS bypass"):

      * version: 3DS2
      * electronic_commerce_indicator: 05 = authenticated (full liability
        shift, no challenge required)
      * cryptogram: 28-char base64 (Stripe requires exactly 21 bytes)
      * transaction_id: RFC 4122 UUID, lowercase

    Stripe's sandbox accepts any correctly-formatted 3DS result, which makes
    this a reliable headless path in test mode.
    """
    return {
        "version": "2.1.0",
        "electronic_commerce_indicator": "05",
        "cryptogram": base64.b64encode(os.urandom(21)).decode(),
        "transaction_id": str(uuid.uuid4()).lower(),
    }


def _pm_card_options(request_3ds: Optional[str],
                     three_ds: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Build ``payment_method_options.card`` for a charge attempt."""
    opts: Dict[str, Any] = {}
    if request_3ds and request_3ds != "automatic":
        opts["request_three_d_secure"] = request_3ds
    if three_ds:
        opts["three_d_secure"] = three_ds
    return opts or None


def _challenge_info(pi_dict: Dict[str, Any]) -> Dict[str, Any]:
    """Describe the interactive action a PaymentIntent still needs (3DS)."""
    na = pi_dict.get("next_action") or {}
    if not na:
        return {"required": False}
    sdk = na.get("use_stripe_sdk") or {}
    legacy_url = na.get("three_d_secure") or {}
    return {
        "required": pi_dict.get("status") == "requires_action" and bool(na),
        "type": na.get("type"),
        "network": sdk.get("directory_server_name"),
        "challenge": sdk.get("type"),
        "server_transaction_id": sdk.get("server_transaction_id"),
        "three_d_secure_2_source": sdk.get("three_d_secure_2_source"),
        "url": legacy_url.get("url"),
    }


# ---------------------------------------------------------------------------
# Charge engine
# ---------------------------------------------------------------------------

def _charge_pi(stripe, card, amount, currency,
               request_3ds: Optional[str] = None,
               three_ds: Optional[Dict[str, Any]] = None):
    """Create + confirm a single PaymentIntent.

    Returns ``(pi_dict_or_None, error_or_None)``. A 3DS challenge does not
    raise — it surfaces as ``status == "requires_action"``.
    """
    try:
        kw: Dict[str, Any] = dict(
            amount=amount,
            currency=currency,
            payment_method_data={"type": "card", "card": card},
            automatic_payment_methods={"enabled": True, "allow_redirects": "never"},
        )
        pm = _pm_card_options(request_3ds, three_ds)
        if pm:
            kw["payment_method_options"] = {"card": pm}
        if three_ds is not None:
            # Imported 3DS result: single-shot create+confirm.
            kw["confirm"] = True
        pi = stripe.PaymentIntent.create(**kw)
        if three_ds is None:
            # Use the confirmed object — `pi` above is the pre-confirm state.
            pi = stripe.PaymentIntent.confirm(pi["id"])
        d = _as_dict(pi)
        # Newer API versions expose the charge as `latest_charge`; older
        # ones as `charge`. Refetch only when a succeeded PI carries neither.
        if d.get("status") == "succeeded" and not (d.get("latest_charge") or d.get("charge")):
            d = _as_dict(stripe.PaymentIntent.retrieve(pi["id"]))
        return d, None
    except Exception as e:
        return None, _err(e)


def _charge_engine(stripe, card, amount, currency,
                   request_3ds: str = "automatic", bypass: bool = True):
    """Two-shot 3DS-aware charge.

    1. Normal confirmation (3DS request mode from ``request_3ds``).
    2. If a 3DS challenge is required and ``bypass`` is allowed, retry with
       an imported authenticated 3DS2 result (ECI 05).

    Returns ``(pi_dict, error, challenge_info, bypassed)``.
    """
    pi, err = _charge_pi(stripe, card, amount, currency, request_3ds=request_3ds)
    if err is not None or pi is None:
        return pi, err or "charge failed", {}, False
    if pi.get("status") == "requires_action":
        info = _challenge_info(pi)
        if not bypass:
            return pi, "3DS challenge required", info, False
        pi2, err2 = _charge_pi(stripe, card, amount, currency,
                               three_ds=_three_ds_result())
        if err2 is None and pi2 is not None and pi2.get("status") == "succeeded":
            return pi2, None, info, True
        return pi, err2 or "3DS challenge required (bypass failed)", info, False
    return pi, None, _challenge_info(pi), False


def _charge_legacy(stripe, card, amount, currency):
    """Plain charge on the legacy module API (stripe v5-9)."""
    pm = stripe.payment_methods.create(type="card", card=card)
    return stripe.charge.create(
        payment_method=pm["id"], amount=amount, currency=currency
    )


def refund_charge_id(stripe, charge_id):
    """Refund a charge by id (works on new and legacy API)."""
    if not charge_id:
        return None
    if hasattr(stripe, "Refund") and hasattr(stripe.Refund, "create"):
        return stripe.Refund.create(charge=charge_id)
    if hasattr(stripe, "charge") and hasattr(stripe.charge, "refund"):
        return stripe.charge.refund(charge_id)
    return stripe.Charge.modify(charge_id, refund=True)


def _refund(stripe, resource):
    """Refund the charge underlying a PaymentIntent/Charge resource."""
    d = _as_dict(resource)
    charge_id = d.get("latest_charge") or d.get("charge") or d.get("id")
    return refund_charge_id(stripe, charge_id)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def charge_card(number, expiry, cvv, amount_cents, currency="usd", api_key=None,
                three_ds="automatic", bypass_3ds=True):
    """Charge a card for amount_cents.

    ``three_ds``: request mode (automatic/any/challenge).
    ``bypass_3ds``: on a 3DS challenge, auto-retry with an imported ECI-05
    result instead of stopping at ``requires_action``.

    Returns a dict:
      {success, amount, currency, id, charge_id, error,
       three_ds: {required, bypassed, mode, network,
                  server_transaction_id, three_d_secure_2_source, challenge}}
    """
    stripe = _stripe()
    stripe.api_key = _api_key(api_key)
    card = _build_card(number, expiry, cvv)
    amount = int(amount_cents)
    cur = currency.lower()
    three_ds = three_ds if three_ds in THREE_DS_MODES else "automatic"

    tds_base = {"required": False, "bypassed": False, "mode": three_ds}

    if not _is_new_api(stripe):
        try:
            resource = _charge_legacy(stripe, card, amount, cur)
            d = _as_dict(resource)
            return {"success": True, "amount": amount, "currency": cur,
                    "id": d.get("id"), "charge_id": d.get("id"),
                    "error": None, "three_ds": tds_base}
        except Exception as e:
            return {"success": False, "amount": amount, "currency": cur,
                    "id": None, "charge_id": None, "error": _err(e),
                    "three_ds": tds_base}

    pi, err, info, bypassed = _charge_engine(
        stripe, card, amount, cur, request_3ds=three_ds, bypass=bypass_3ds)
    success = err is None and pi is not None and pi.get("status") == "succeeded"
    if err is None and not success:
        st = pi.get("status") if pi else None
        err = f"PaymentIntent did not succeed (status={st})"
    return {
        "success": success,
        "amount": amount,
        "currency": cur,
        "id": pi.get("id") if pi else None,
        "charge_id": (pi.get("latest_charge") or pi.get("charge")) if pi else None,
        "error": None if success else err,
        "three_ds": {
            "required": info.get("required", False),
            "bypassed": bool(bypassed),
            "mode": three_ds,
            "network": info.get("network"),
            "server_transaction_id": info.get("server_transaction_id"),
            "three_d_secure_2_source": info.get("three_d_secure_2_source"),
            "challenge": info.get("challenge") or info.get("type"),
        },
    }


def check_card_live(number, expiry, cvv, api_key=None, bypass_3ds=True):
    """Confirm a card is live via a $1 charge, then refund it.

    Returns a dict: {live, refunded, error, three_ds}
    """
    stripe = _stripe()
    stripe.api_key = _api_key(api_key)

    r = charge_card(number, expiry, cvv, 100, "usd", api_key=api_key,
                    bypass_3ds=bypass_3ds)
    if r["success"]:
        try:
            _refund(stripe, {"latest_charge": r["charge_id"], "id": r["id"]})
            return {"live": True, "refunded": True, "error": None,
                    "three_ds": r["three_ds"]}
        except Exception as e:
            return {"live": True, "refunded": False, "error": _err(e),
                    "three_ds": r["three_ds"]}
    return {"live": False, "refunded": False, "error": r["error"],
            "three_ds": r["three_ds"]}


def list_payments(limit=10, api_key=None,):
    """List the most recent PaymentIntents on this account (new API only)."""
    stripe = _stripe()
    stripe.api_key = _api_key(api_key)
    if not _is_new_api(stripe):
        raise ValueError("Payment listing needs the class-based stripe API (v10+)")
    items = stripe.PaymentIntent.list(limit=limit)
    out = []
    for pi in items.data:
        d = _as_dict(pi)
        out.append({
            "id": d.get("id"),
            "status": d.get("status"),
            "amount": d.get("amount"),
            "currency": d.get("currency"),
            "charge": d.get("latest_charge") or d.get("charge"),
            "created": d.get("created"),
        })
    return out


def refund_charge(charge_id, api_key=None,):
    """Refund a charge by its id. Returns {id, status, charge, amount}."""
    stripe = _stripe()
    stripe.api_key = _api_key(api_key)
    cid = charge_id
    if _is_new_api(stripe) and str(charge_id).startswith("pi_"):
        # A PaymentIntent refunds via its underlying charge.
        d = _as_dict(stripe.PaymentIntent.retrieve(charge_id))
        cid = d.get("latest_charge") or d.get("charge") or charge_id
    ref = refund_charge_id(stripe, cid)
    d = _as_dict(ref)
    return {
        "id": d.get("id"),
        "status": d.get("status"),
        "charge": d.get("charge"),
        "amount": d.get("amount"),
    }


def list_supported_gateways():
    return ["stripe"]
