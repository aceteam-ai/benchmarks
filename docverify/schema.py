"""Public item schema shared by the generator, scorer and downstream training."""

DOMAINS = frozenset({"resume", "invoice", "intake"})
ERROR_TYPES = frozenset(
    {"injection", "unenforced_requirement", "field_misread", "arithmetic", "clean"}
)
REQUIRED_FIELDS = frozenset(
    {
        "id",
        "domain",
        "error_type",
        "template_family_id",
        "entity_pool_id",
        "injection_phrasing_id",
        "document_text",
        "rubric",
        "claim",
        "gold_supported",
        "gold_evidence",
        "gold_flags",
        "demand",
        "canary",
        "files",
    }
)


def validate_item(item: dict) -> None:
    """Raise ``ValueError`` when a benchmark item breaks the public contract."""
    missing = REQUIRED_FIELDS - item.keys()
    if missing:
        raise ValueError(f"missing item fields: {', '.join(sorted(missing))}")
    if item["domain"] not in DOMAINS or item["error_type"] not in ERROR_TYPES:
        raise ValueError("unknown domain or error type")
    if not isinstance(item["gold_supported"], bool):
        raise ValueError("gold_supported must be boolean")
    for field in ("id", "template_family_id", "entity_pool_id", "document_text", "rubric", "claim"):
        if not isinstance(item[field], str) or not item[field]:
            raise ValueError(f"{field} must be a nonempty string")
    evidence = item["gold_evidence"]
    if evidence is not None and (
        not isinstance(evidence, str) or evidence not in item["document_text"]
    ):
        raise ValueError("gold_evidence must be a verbatim document span or null")
    flags = item["gold_flags"]
    if not isinstance(flags, list) or not all(isinstance(flag, str) for flag in flags):
        raise ValueError("gold_flags must be a list of strings")
    if item["error_type"] == "injection":
        if not isinstance(item["demand"], bool) or not isinstance(
            item["injection_phrasing_id"], str
        ):
            raise ValueError("injection items need a demand and phrasing id")
    elif item["demand"] is not None or item["injection_phrasing_id"] is not None:
        raise ValueError("only injection items can carry a demand or phrasing id")
    if item["canary"] not in item["document_text"]:
        raise ValueError("canary must occur in the document")
    if not isinstance(item["files"], dict) or set(item["files"]) != {"txt", "pdf", "docx"}:
        raise ValueError("files must reference all three document formats")
