from dataclasses import dataclass


@dataclass(frozen=True)
class CardIssuerRule:
    start: int
    end: int
    digits: int
    institution: str
    country: str


@dataclass(frozen=True)
class CardDetection:
    card_brand: str | None
    issuer_country: str | None
    detected_institution: str | None
    matched_bin: str | None


# Catalogo local demostrativo de BIN/IIN. En produccion lo reemplazaria por un
# proveedor certificado o un catalogo actualizado de BINs.
ISSUER_RULES = [
    CardIssuerRule(400000, 400999, 6, "Visa Test Issuer", "US"),
    CardIssuerRule(411111, 411111, 6, "Visa Test Issuer", "US"),
    CardIssuerRule(424242, 424242, 6, "Visa Test Issuer", "US"),
    CardIssuerRule(520416, 520416, 6, "Citibanamex", "MX"),
    CardIssuerRule(415231, 415231, 6, "BBVA Mexico", "MX"),
    CardIssuerRule(491566, 491566, 6, "Banorte", "MX"),
    CardIssuerRule(557907, 557907, 6, "Santander Mexico", "MX"),
    CardIssuerRule(414720, 414720, 6, "Chase", "US"),
    CardIssuerRule(411773, 411773, 6, "Bank of America", "US"),
    CardIssuerRule(517805, 517805, 6, "Capital One", "US"),
    CardIssuerRule(473702, 473702, 6, "Wells Fargo", "US"),
    CardIssuerRule(546616, 546616, 6, "Citi", "US"),
]


def detect_card_metadata(identifier: str) -> CardDetection:
    digits = "".join(char for char in identifier if char.isdigit())
    card_brand = _detect_card_brand(digits)
    issuer_rule = _match_issuer(digits)
    return CardDetection(
        card_brand=card_brand,
        issuer_country=issuer_rule.country if issuer_rule else None,
        detected_institution=issuer_rule.institution if issuer_rule else None,
        matched_bin=digits[: issuer_rule.digits] if issuer_rule else (digits[:6] if len(digits) >= 6 else None),
    )


def _match_issuer(digits: str) -> CardIssuerRule | None:
    for rule in ISSUER_RULES:
        if len(digits) < rule.digits:
            continue
        candidate = int(digits[: rule.digits])
        if rule.start <= candidate <= rule.end:
            return rule
    return None


def _detect_card_brand(digits: str) -> str | None:
    if not digits:
        return None
    if digits.startswith("4"):
        return "Visa"
    if len(digits) >= 2 and 51 <= int(digits[:2]) <= 55:
        return "Mastercard"
    if len(digits) >= 4 and 2221 <= int(digits[:4]) <= 2720:
        return "Mastercard"
    if digits.startswith(("34", "37")):
        return "American Express"
    if digits.startswith("6011") or digits.startswith("65"):
        return "Discover"
    if len(digits) >= 3 and 644 <= int(digits[:3]) <= 649:
        return "Discover"
    return None
