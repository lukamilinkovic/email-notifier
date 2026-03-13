# Email Notifier — Manjkajoča dokumentacija

Automated email reminders for missing accounting documents.

---

## Setup

**1. Install dependencies**
```bash
pip install -r requirements.txt
```

**2. Configure credentials**
```bash
cp .env.example .env
```
Then open `.env` and fill in your SMTP credentials.

**3. Create the customer Excel file**
```bash
python create_excel.py
```
This creates `data/customers.xlsx` with the correct columns. Fill it in with real customer data.

Document columns use:
- `1` / `TRUE` → document received
- `0` / empty / blank → document missing

---

## Usage

**Send initial onboarding notice to all customers:**
```bash
python main.py --mode initial
```

**Send missing document reminders (only to customers with gaps):**
```bash
python main.py --mode reminder
```

**Preview emails without sending (dry run):**
```bash
python main.py --mode reminder --dry-run
```

**Use a different Excel file:**
```bash
python main.py --mode reminder --file data/march_customers.xlsx
```

---

## Project Structure

```
email-notifier/
├── config/
│   └── documents.py        # document column definitions
├── core/
│   ├── email_sender.py     # SMTP sending + retry logic
│   ├── excel_reader.py     # load and validate customers.xlsx
│   ├── logger.py           # txt + csv logging
│   └── message_builder.py  # loads templates and fills placeholders
├── data/
│   └── customers.xlsx      # your customer data (gitignored)
├── logs/                   # auto-created, gitignored
│   ├── notification_log.csv
│   └── notification_log.txt
├── templates/
│   ├── missing_docs.txt    # reminder email template
│   └── initial_notice.txt  # onboarding email template
├── main.py                 # entrypoint
├── create_excel.py         # utility: generate blank template
├── .env                    # your credentials (gitignored)
├── .env.example            # template for .env
├── .gitignore
└── requirements.txt
```

---

## Editing Email Templates

Templates live in `templates/`. Edit them directly — no Python needed.

Available placeholders:
- `{name}` — customer name
- `{missing_items}` — bulleted list of missing documents (reminder only)

---

## Logs

Every send attempt is logged to:
- `logs/notification_log.txt` — human-readable
- `logs/notification_log.csv` — for Excel/analysis
