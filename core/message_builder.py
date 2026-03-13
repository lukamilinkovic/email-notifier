from pathlib import Path

TEMPLATE_DIR = Path(__file__).parent.parent / "templates"


def _load_template(filename: str) -> str:
    path = TEMPLATE_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Template not found: {path}")
    return path.read_text(encoding="utf-8")


def build_missing_docs_message(name: str, missing: list) -> tuple[str, str]:
    """Returns (subject, body) for missing documents reminder."""
    template = _load_template("missing_docs.txt")
    items = "\n".join(f"  • {item}" for item in missing)
    body = template.format(name=name, missing_items=items)
    subject = "Manjkajoča dokumentacija"
    return subject, body


def build_initial_notice_message(name: str) -> tuple[str, str]:
    """Returns (subject, body) for the initial onboarding notice."""
    template = _load_template("initial_notice.txt")
    body = template.format(name=name)
    subject = "Novo: hitrejši opomniki za dostavo dokumentacije"
    return subject, body
