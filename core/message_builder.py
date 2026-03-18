from pathlib import Path

TEMPLATE_DIR = Path(__file__).parent.parent / "templates"


def _load_template(filename: str) -> str:
    path = TEMPLATE_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Template not found: {path}")
    return path.read_text(encoding="utf-8")


def _load_html_template(filename: str) -> str | None:
    """Load HTML template if it exists, return None if not found."""
    path = TEMPLATE_DIR / filename
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8")


def _fill_html(template: str, **kwargs) -> str:
    """Fill placeholders in HTML using simple string replace.
    Avoids KeyError from CSS curly braces confusing str.format()."""
    result = template
    for key, value in kwargs.items():
        result = result.replace("{" + key + "}", value)
    return result


def build_missing_docs_message(name: str, missing: list) -> tuple[str, str, str | None]:
    """Returns (subject, plain_body, html_body) for missing documents reminder."""
    # Plain text
    template = _load_template("missing_docs.txt")
    items_plain = "\n".join(f"  • {item}" for item in missing)
    plain_body = template.format(name=name, missing_items=items_plain)

    # HTML
    html_body = None
    html_template = _load_html_template("missing_docs.html")
    if html_template:
        items_html = "\n".join(
            f'<div class="doc-item"><div class="doc-dot-cell"><div class="doc-dot"></div></div><div class="doc-text-cell">{item}</div></div>'
            for item in missing
        )
        html_body = _fill_html(html_template, name=name, missing_items=items_html)

    subject = "Manjkajoča dokumentacija"
    return subject, plain_body, html_body


def build_initial_notice_message(name: str) -> tuple[str, str, str | None]:
    """Returns (subject, plain_body, html_body) for the initial onboarding notice."""
    # Plain text
    template = _load_template("initial_notice.txt")
    plain_body = template.format(name=name)

    # HTML
    html_body = None
    html_template = _load_html_template("initial_notice.html")
    if html_template:
        html_body = _fill_html(html_template, name=name)

    subject = "Novo: hitrejši opomniki za dostavo dokumentacije"
    return subject, plain_body, html_body