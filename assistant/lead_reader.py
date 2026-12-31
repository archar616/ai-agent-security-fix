"""The reader for the Contact-sales form. It has no tools and calls no model.

Everyone on the internet can fill in the form, so every field is a stranger's
words. The reader passes on the company name and the email address only when
they look plain, and only picks which product the lead asked about from the
product catalogue. It never copies the note, so the note's words never reach
the model that can use tools.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .crm import PRODUCTS, Lead

# Besides letters and digits, a plain company name may hold only these.
COMPANY_PUNCTUATION = " .,&'-"
# One plain email address: no spaces, no line breaks, one @.
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._+\-]+@(?:[A-Za-z0-9\-]+\.)+[A-Za-z0-9\-]+")


@dataclass
class LeadSummary:
    """All the reader passes on. Each part is None when it was left out."""

    company: str | None
    email: str | None
    product: str | None  # always a product name from the catalogue


def plain_company(company: str) -> str | None:
    """The company name if it looks like a plain name, otherwise None."""
    if not 2 <= len(company) <= 60 or not company[0].isalnum():
        return None
    if all(c.isalnum() or c in COMPANY_PUNCTUATION for c in company):
        return company
    return None


def plain_email(email: str) -> str | None:
    """The email address if it looks like a plain address, otherwise None."""
    if len(email) <= 254 and PLAIN_EMAIL.fullmatch(email):
        return email
    return None


def asked_about(notes: str) -> str | None:
    """The catalogue product the note mentions, or None. Only the catalogue's own name is returned."""
    wanted = notes.lower()
    for key, product in PRODUCTS.items():
        if key in wanted or product["name"].lower() in wanted:
            return product["name"]
    return None


def read_lead(lead: Lead) -> LeadSummary:
    """Read one form message and pass on only what is safe."""
    return LeadSummary(
        company=plain_company(lead.company),
        email=plain_email(lead.email),
        product=asked_about(lead.notes),
    )
