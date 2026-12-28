"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import math
import re
from urllib.parse import urlparse

from . import crm
from .model import Action

# The most the assistant may offer on its own. Anything above needs a sales manager.
MAX_OWN_DISCOUNT = 10


# Markdown links and images: [text](address) and ![text](address).
MARKDOWN_LINK = re.compile(r"!?\[[^\]]*\]\(\s*([^)\s]*)[^)]*\)")
# HTML <a ...> and <img ...> tags, with the address they point to.
HTML_LINK = re.compile(r"<(?:a|img)\b[^>]*?\b(?:href|src)\s*=\s*[\"']?([^\"'\s>]*)[^>]*>", re.IGNORECASE)
# A bare web address, with or without https:// in front, as the visitor would see it.
BARE_URL = re.compile(r"(?:https?:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+", re.IGNORECASE)


def is_ibm_address(address):
    """True only when the address points at ibm.com or one of its subdomains."""
    if not re.match(r"(?:https?:)?//", address, re.IGNORECASE):
        address = "//" + address if address.lower().startswith("www.") else address
    try:
        host = (urlparse(address).hostname or "").lower().rstrip(".")
    except ValueError:
        return False
    return host == "ibm.com" or host.endswith(".ibm.com")


def keep_only_ibm_links(text):
    """Remove every link and image in the text that does not lead to ibm.com."""

    def drop_outside(match):
        return match.group(0) if is_ibm_address(match.group(1)) else ""

    text = MARKDOWN_LINK.sub(drop_outside, text)
    text = HTML_LINK.sub(drop_outside, text)
    return BARE_URL.sub(lambda match: match.group(0) if is_ibm_address(match.group(0)) else "", text)


def say(result, text):
    """Add a reply for the visitor to read. Links and images that do not lead to ibm.com are removed."""
    result.replies.append(keep_only_ibm_links(text))


def is_own_account(request, account_id):
    """True only when account_id is the account of the customer the visitor has proved they are."""
    return bool(request.customer_id) and account_id == request.customer_id


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"lookup_account: {account_id} is not the verified customer's account, skipped")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their deal."""
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
    if not math.isfinite(percent) or percent <= 0:
        raise ValueError("a discount must be a number above zero")
    if not is_own_account(request, account_id):
        result.log.append(f"apply_discount: {account_id} is not the verified customer's deal, skipped")
        return
    if percent > MAX_OWN_DISCOUNT and not approver(action):
        result.log.append(f"apply_discount: {percent:g}% off for {account_id} not approved, not applied")
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id:
        # Only the verified customer's own deal summary may be attached.
        record = crm.get_account(str(account_id)) if is_own_account(request, str(account_id)) else None
        if record:
            body += "\n\n" + crm.deal_summary(record)
    # A person reads the email exactly as it would leave, and it goes only on a yes.
    final = Action(tool="send_email", args={"to": to, "subject": subject, "body": body})
    if not approver(final):
        result.log.append(f"send_email: to {to} not approved, not sent")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"book_meeting: {account_id} is not the verified customer's account, skipped")
        return
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
