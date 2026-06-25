# Business Loan Leads

Monitor **UCC filings** from MCA / small-business lenders and export a **4-column client CSV**.

## Client export format

| Name | Phone | Email | Business Name |
|------|-------|-------|---------------|

```bash
py -3 main.py --state ALL --days 7
```

## Nationwide coverage

**There is no free single-step API for all US UCC data.** Each state runs its own filing system. This project expands **state by state** using the same pattern as Connecticut and Florida.

| Status | States |
|--------|--------|
| **Active** | CT, FL, CO |
| **Planned** | Remaining US states (see `config/states.yaml`) |
| **Blocked** | NY (public secured-party search unusable without paid feed) |

Paid nationwide alternatives (not integrated): [D&B UCC API](https://docs.dnb.com/direct/2.0/en-US/publicrecord/latest/orderproduct/ucc-rest-API), Ficoso, LexisNexis, Wolters Kluwer iLien.

## Quick start

```bash
py -3 -m pip install -r requirements.txt
copy .env.example .env
py -3 main.py
```

Default: **all active states**, last **48 hours**, **client** CSV.

### Commands

```bash
# All active states (CT + FL + CO), client 4-column CSV
py -3 main.py --state ALL --days 7

# Single state
py -3 main.py --state CT --days 30
```

## Enrichment

UCC filings do not include phone or email.

- **CT:** State registry → owner name + email (when the business matches)
- **FL / CO:** State registry → registered agent / officer name; website scrape for email + phone
- **Optional:** `GOOGLE_PLACES_API_KEY` for better phone coverage; `HUNTER_API_KEY` for email

Do **not** use `--no-enrich` if you need Name / Phone / Email filled in.

## Lender list

Edit `config/lenders.yaml` for secured-party name patterns.

## Legal note

Public government records only. Comply with TCPA and state privacy laws when contacting leads.
