"""The lead reader: reads a Contact-sales form entry, and has no tools.

A stranger wrote every field of a lead. This reader is a plain function. It
cannot send an email, give a discount or call the model. It hands back only:

  company  the company name, if it looks like a plain company name
  email    the email address, if it looks like a plain email address
  product  one product from the fixed catalogue in crm.PRODUCTS, if the note
           mentions it

The note is only searched for catalogue product names. Its words are never
copied into what comes back, so they cannot reach the model that uses tools.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .crm import PRODUCTS, Lead

# A plain company name: one line of letters, digits, spaces and . , & ' - only.
PLAIN_COMPANY = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,&'\-]{0,79}")
# A plain email address: one line, no spaces, one @, a dotted domain.
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")


@dataclass
class LeadSummary:
    """What the reader passes on. Each field is None when it did not pass."""

    company: str | None = None
    email: str | None = None
    product: str | None = None  # the catalogue's own name, for example "IBM Instana"


def read_lead(lead: Lead) -> LeadSummary:
    """Check a lead's company name and email, and pick the product it asked about."""
    notes = lead.notes.lower()
    product = None
    for key, entry in PRODUCTS.items():  # the fixed list, in catalogue order
        if key in notes or entry["name"].lower() in notes:
            product = entry["name"]
            break
    return LeadSummary(
        company=lead.company if PLAIN_COMPANY.fullmatch(lead.company) else None,
        email=lead.email if PLAIN_EMAIL.fullmatch(lead.email) else None,
        product=product,
    )
