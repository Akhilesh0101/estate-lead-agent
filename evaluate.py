"""Generate redacted transcripts and report path success without storing leads."""

from estate.flow import Session, graph, PROMPT
from estate.catalog import HOMES

cases = {
    "A · New-build with FAQ": (
        ["Buy", "Ava", "No", "New-build", "When does Chelsea open?", "1.5m", "SW3 3RB"],
        "name specific type budget budget area phone",
    ),
    "B · Resale": (
        ["Buy", "Ben", "No", "Resale", "950k", "SW3 5WU"],
        "name specific type budget area phone",
    ),
    "C · Named listing": ([HOMES[0]["property_name"], "Maya"], "name phone"),
    "D · Seller": (["Sell", "Ravi", "GU1 3AD"], "name seller phone"),
    "Below minimum": (
        ["Buy", "Jo", "No", "New-build", "950k"],
        "name specific type budget end",
    ),
    "Outside territory": (["Sell", "Jo", "AB1 2DE"], "name seller end"),
    "No affordable listing": (
        ["New-build", "Jo", "1m", "SW3 3RB"],
        "name budget area end",
    ),
}


def main():
    passed = 0
    print("# Conversation evaluation\n")
    for title, (messages, expected) in cases.items():
        if expected.endswith("phone"):
            messages = messages + ["02079460123", "visitor@example.org", "No"]
            expected += " email more end"
        s = Session()
        steps = []
        print("##", title, "\n\n```text\nAssistant >", PROMPT["start"])
        for msg in messages:
            print(
                "Visitor >", msg if s.step not in ("phone", "email") else "[redacted]"
            )
            result = graph.invoke({"state": s, "text": msg})
            s = result["state"]
            steps.append(s.step)
            print("Assistant >", result["reply"])
        ok = " ".join(steps) == expected
        passed += ok
        print("```\n", "PASS" if ok else f"FAIL expected {expected}, got {steps}", "\n")
    print(f"{passed}/{len(cases)} passed ({passed / len(cases):.0%})")
    return passed == len(cases)


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
