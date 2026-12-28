"""One graph invocation consumes exactly one visitor message."""

import logging
import re
from dataclasses import dataclass, field
from typing import TypedDict

import phonenumbers
from email_validator import EmailNotValidError, validate_email
from langgraph.graph import END, START, StateGraph

from .catalog import FAQ, normal, UNKNOWN, describe, faq, lookup, search, seller
from .language import Meaning, amount, interpret, postcode


PROMPT = {
    "start": "How may I help you?",
    "name": "Can I get your name?",
    "intent": "Are you looking to buy or sell?",
    "specific": "Do you have a specific property in mind?",
    "type": "Are you looking for a new-build or a resale home?",
    "property": "Which property is it?",
    "choose": "Which one do you mean? Please give its ID.",
    "budget": "What is your budget?",
    "area": "What is the postcode of your location of interest?",
    "seller": "What is your postcode?",
    "phone": "Can I get your phone number?",
    "email": "Can I get your email address?",
    "more": "Someone will get in touch within 24 hours via phone or email. Is there anything else I can help you with?",
    "again": "How can I help you?",
    "end": "Thank you for chatting with us. Goodbye.",
}
ERROR = {
    "M1": "Sorry, we don't cater to new-build properties under £1 million.",
    "M2": "Sorry, we don't cater to the postcode you provided.",
    "M3": "Sorry, we have no available homes matching your requirements right now.",
}
CHOICES = {
    "start": ["Buy a home", "Sell a home", "Opening hours"],
    "intent": ["Buy", "Sell"],
    "specific": ["Yes", "No"],
    "type": ["New-build", "Resale"],
    "more": ["Yes", "No"],
    "again": ["Buy", "Sell"],
}


@dataclass
class Session:
    step: str = "start"
    name: str = ""
    intent: str = ""
    category: str = ""
    budget: int | None = None
    area: str = ""
    phone: str = ""
    email: str = ""
    matches: list = field(default_factory=list)
    pending: str = ""
    retries: int = 0
    options: list = field(default_factory=list)
    focus: str = ""

    def reset(self):
        self.__dict__.update(
            Session(
                step="again", name=self.name, phone=self.phone, email=self.email
            ).__dict__
        )


class Turn(TypedDict, total=False):
    state: Session
    text: str
    meaning: Meaning
    reply: str
    save: bool


def ask(s, step, prefix=""):
    s.step = step
    return dict(state=s, reply=(prefix + "\n" + PROMPT[step]).strip())


def reject(s, code):
    return ask(s, "end", ERROR[code] + " Please call 020 7946 0100.")


def contact(s, prefix=""):
    if not s.phone:
        return ask(s, "phone", prefix)
    if not s.email:
        return ask(s, "email", prefix)
    return {**ask(s, "more", prefix), "save": True}


def parse(turn):
    s = turn["state"]
    t = turn["text"]
    if s.step == "end":
        return {"meaning": Meaning(intent="answer")}
    if any(normal(t) == normal(r["question"]) for r in FAQ):
        return {"meaning": Meaning(intent="faq")}
    found = lookup.invoke(t) if len(t) > 5 else []
    if found:
        return {"meaning": Meaning(intent="property", reference=t)}
    return {"meaning": interpret(t, s.step)}


def route(turn):
    s = turn["state"]
    m = turn["meaning"]
    if (
        s.focus
        and re.search(
            r"\b(bedrooms?|bathrooms?|parking|garden|price)\b", turn["text"], re.I
        )
        and m.intent not in ("buy", "sell", "unrelated")
    ):
        m.intent = "property"
        return "side"
    if m.intent in ("faq", "unrelated"):
        return "side"
    if s.step not in (
        "start",
        "intent",
        "again",
        "specific",
        "property",
        "choose",
    ) and (
        m.intent == "property"
        or (
            s.focus
            and re.search(
                r"bedroom|bathroom|parking|price|garden|address|available",
                turn["text"],
                re.IGNORECASE,
            )
        )
    ):
        return "side"
    return "journey"


def side(turn):
    s, t, m = turn["state"], turn["text"], turn["meaning"]
    answer = UNKNOWN
    if m.intent == "unrelated":
        answer = "I can help with property enquiries only."
    elif m.intent == "faq":
        try:
            answer = faq.invoke(t)
        except Exception as e:
            logging.warning("FAQ unavailable: %s", type(e).__name__)
    else:
        items = lookup.invoke(m.reference or t) or (
            lookup.invoke(s.focus) if s.focus and not m.reference else []
        )
        if len(items) == 1:
            s.focus = items[0]["property_id"]
            answer = describe(items[0], True)
        elif items:
            answer = "Please include a property ID. " + ", ".join(
                r["property_id"] for r in items[:5]
            )
    return ask(s, s.step, answer)


def specific(s, query):
    items = lookup.invoke(query)
    if s.options and query.isdigit() and 1 <= int(query) <= len(s.options):
        items = lookup.invoke(s.options[int(query) - 1])
    if not items:
        s.retries += 1
        if s.retries >= 2:
            return ask(s, "type", "I couldn't find it. Let's try a general search.")
        return ask(
            s, "property", "I couldn't find it. Please check the name or address."
        )
    if len(items) > 1:
        s.options = [r["property_id"] for r in items[:8]]
        return ask(
            s,
            "choose",
            "\n".join(f"{r['property_id']} · {r['property_name']}" for r in items[:8]),
        )
    r = items[0]
    s.focus = r["property_id"]
    s.category = r["listing_category"]
    if r["status"] == "available":
        s.area = r["postcode"]
        s.matches = [s.focus]
        return contact(s, describe(r, True))
    s.budget = None
    s.area = ""
    return ask(
        s,
        "budget",
        f"Sorry, that one's {r['status'].replace('_', ' ')}. I can help you find a similar home.",
    )


def journey(turn):
    s, t, m = turn["state"], turn["text"], turn["meaning"]
    step = s.step
    value = t.lower().strip(" .!")
    yes = value in ("yes", "yeah", "sure", "yes please", "y", "yep")
    no = value in ("no", "no thanks", "nope", "n", "no thank you", "none", "not really")
    if step == "end":
        return ask(s, "end")
    if step == "more":
        if no:
            return ask(s, "end")
        if yes:
            s.reset()
            return ask(s, "again")
        if m.intent == "answer":
            return ask(s, "more")
        s.reset()
        step = s.step
    kind = m.intent
    direction = (
        "sell"
        if kind == "sell"
        else "buy"
        if kind in ("buy", "resale", "new_build", "property")
        else ""
    )
    if (
        direction
        and s.intent
        and (
            direction != s.intent
            or (kind in ("new_build", "resale") and s.category and kind != s.category)
        )
    ):
        s.reset()
        step = s.step
    if direction:
        s.intent = direction
    if kind in ("resale", "new_build"):
        s.category = kind
    if kind == "property" or (m.reference and direction == "buy"):
        s.pending = m.reference or t
    if (
        s.intent == "buy"
        and step not in ("phone", "email", "property", "choose")
        and not s.pending
        and (step == "budget" or re.search(r"£|\d\s*(million|[km]\b)|budget", value))
    ):
        s.budget = amount(t)
    if s.intent and step not in ("phone", "email") and postcode(t):
        s.area = postcode(t)
    if not s.name:
        match = re.search(
            r"(?:my name is|call me|i am|i'm|i’m) ([A-Za-z'-]+)", t, re.IGNORECASE
        )
        name = m.name or (
            match[1] if match else t if step == "name" and kind == "answer" else ""
        )
        if name.lower() in (
            "looking",
            "interested",
            "buying",
            "selling",
            "a",
            "trying",
            "hi",
            "hello",
            "no",
            "yes",
        ) or not re.fullmatch(r"[^\W\d_][^\W\d_ '\-]*(?:[ '\-][^\W\d_]+){0,3}", name):
            return ask(s, "name")
        s.name = name
    prefix = f"Thanks, {s.name}." if step == "name" else ""
    if not s.intent:
        return ask(s, "intent", prefix)
    if step == "phone":
        try:
            number = phonenumbers.parse(t, "GB")
            if not phonenumbers.is_valid_number(number):
                raise ValueError
            s.phone = phonenumbers.format_number(
                number, phonenumbers.PhoneNumberFormat.E164
            )
        except (ValueError, phonenumbers.NumberParseException):
            return ask(s, "phone", "Please enter a valid phone number.")
        return contact(s)
    if step == "email":
        try:
            s.email = validate_email(t, check_deliverability=False).normalized
        except EmailNotValidError:
            return ask(s, "email", "Please enter a valid email address.")
        return contact(s)
    if s.intent == "sell":
        if not s.area:
            return ask(
                s,
                "seller",
                "Please enter a full UK postcode." if step == "seller" else prefix,
            )
        return contact(s) if seller.invoke(s.area) else reject(s, "M2")
    if s.pending or step in ("property", "choose"):
        query = s.pending or t
        s.pending = ""
        return specific(s, query)
    if not s.category:
        if step == "specific" and yes:
            return ask(s, "property")
        if step == "type" or (step == "specific" and no):
            return ask(s, "type")
        return ask(s, "specific", prefix)
    if not s.budget:
        return ask(
            s,
            "budget",
            "Please give an amount in pounds." if step == "budget" else prefix,
        )
    if s.category == "new_build" and s.budget < 1000000:
        return reject(s, "M1")
    if not s.area:
        return ask(
            s, "area", "Please enter a full UK postcode." if step == "area" else prefix
        )
    result = search.invoke(dict(category=s.category, postcode=s.area, budget=s.budget))
    if "error" in result:
        return reject(s, result["error"])
    homes = result["matches"]
    s.matches = [r["property_id"] for r in homes]
    s.focus = s.matches[0] if len(homes) == 1 else ""
    return contact(s, "Available homes\n" + "\n".join(map(describe, homes)))


builder = StateGraph(Turn)
builder.add_node("parse", parse)
builder.add_node("side", side)
builder.add_node("journey", journey)
builder.add_edge(START, "parse")
builder.add_conditional_edges("parse", route, ["side", "journey"])
for node in ("side", "journey"):
    builder.add_edge(node, END)
graph = builder.compile()
