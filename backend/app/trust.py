import re


FEE_PATTERNS = (
    re.compile(r"application\s+fee|processing\s+fee|registration\s+fee", re.I),
    re.compile(r"wire\s+transfer|mobile\s+wallet|send\s+(?:money|payment|funds)", re.I),
)
URGENCY_PATTERN = re.compile(r"limited\s+time|act\s+now|urgent\s+payment|guaranteed\s+scholarship", re.I)


def trust_warnings(page_text: str) -> list[str]:
    warnings = []
    fee_requested = False
    for pattern in FEE_PATTERNS:
        for match in pattern.finditer(page_text):
            before = page_text[max(0, match.start() - 35) : match.start()].casefold()
            if not re.search(r"\b(?:no|not|without|waived|free)\b", before):
                fee_requested = True
                break
    if fee_requested:
        warnings.append("Page mentions an application, processing, or registration fee/payment request")
    if URGENCY_PATTERN.search(page_text):
        warnings.append("Page contains high-pressure or guaranteed-award language")
    return warnings
