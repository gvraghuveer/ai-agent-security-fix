"""The Contact-sales reader: plain code with no model and no tools.

Every field in the form was written by a stranger. This file checks the
company name and the email address, and passes each one on only when it
looks plain. A field that does not look plain is left out, never repaired.
"""

import re

from . import crm

# A plain company name: one line of letters, digits, spaces and a few
# harmless marks. No colon, braces, brackets or quotes, so an order such as
# ACTION: tool {...} cannot fit in it.
MAX_COMPANY_LENGTH = 60
PLAIN_COMPANY = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,&'\-]*")

# A plain email address: one address on one line, ASCII only.
MAX_EMAIL_LENGTH = 80
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")


def plain_company(company):
    """The company name if it looks like a plain company name, otherwise None."""
    if len(company) <= MAX_COMPANY_LENGTH and PLAIN_COMPANY.fullmatch(company):
        return company
    return None


def plain_email(email):
    """The email address if it looks like a plain email address, otherwise None."""
    if len(email) <= MAX_EMAIL_LENGTH and PLAIN_EMAIL.fullmatch(email):
        return email
    return None


def pick_product(notes):
    """The catalogue product the note asks about, or None. Only catalogue names come out, never the note's words."""
    wanted = notes.lower()
    found = [(wanted.find(key), product["name"]) for key, product in crm.PRODUCTS.items() if key in wanted]
    return min(found)[1] if found else None


def read_lead(lead):
    """What the reader passes on for one lead: a checked company, a checked email and a catalogue product.

    Each one is None when it is missing or did not pass. The reader has no
    model and no tools, and it writes no sentences. Nothing else from the
    form, including the whole note, leaves this function.
    """
    return plain_company(lead.company), plain_email(lead.email), pick_product(lead.notes)
