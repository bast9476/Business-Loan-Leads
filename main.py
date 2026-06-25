#!/usr/bin/env py -3
"""Business Loan Leads — UCC filing monitor for MCA lenders."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

from src.export import export_csv
from src.pipeline import fetch_leads, merge_leads
from src.states import active_states, nationwide_info, parse_state_list, planned_states


def _configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    active = active_states()
    parser = argparse.ArgumentParser(
        description="Fetch MCA lender UCC filings and export client lead CSV.",
    )
    parser.add_argument(
        "--state",
        default="ALL",
        help=f"Comma-separated state codes or ALL for active states (now: {', '.join(active)}).",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=None,
        help="Only include filings from the last N calendar days (overrides --hours). Use 0 for no limit.",
    )
    parser.add_argument(
        "--hours",
        type=int,
        default=48,
        help="Only include filings from the last N hours (default: 48). Ignored when --days is set.",
    )
    parser.add_argument(
        "--no-enrich",
        action="store_true",
        help="Skip registry, phone, and email enrichment.",
    )
    parser.add_argument(
        "--no-phone",
        action="store_true",
        help="Skip Google Places phone enrichment only.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="CSV output path (default: output/leads_<states>_YYYYMMDD.csv).",
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)

    _configure_logging(args.verbose)

    try:
        states = parse_state_list(args.state)
    except ValueError as exc:
        parser.error(str(exc))

    if args.days is not None:
        if args.days == 0:
            max_age_days = None
            max_age_hours = None
        else:
            max_age_days = args.days
            max_age_hours = None
    elif args.hours and args.hours > 0:
        max_age_hours = args.hours
        max_age_days = None
    else:
        max_age_days = None
        max_age_hours = None

    app_token = os.getenv("SOCRATA_APP_TOKEN")
    google_key = None if args.no_phone else os.getenv("GOOGLE_PLACES_API_KEY")
    hunter_key = None if args.no_enrich else os.getenv("HUNTER_API_KEY")

    if args.no_enrich:
        logging.warning("--no-enrich: Name, Phone, and Email columns will be left blank.")

    if max_age_hours:
        window_label = f"last {max_age_hours} hours"
    elif max_age_days:
        window_label = f"last {max_age_days} days"
    else:
        window_label = "all time"

    coverage = nationwide_info()
    if not coverage.get("free_single_step_api", True):
        logging.info(
            "Nationwide: no free single-step UCC API — searching %s active state(s), %s planned",
            len(active),
            len(planned_states()),
        )
    logging.info("Searching %s (%s)", ", ".join(states), window_label)
    if max_age_days and max_age_days >= 180 and len(states) > 1:
        logging.info(
            "Wide window + multiple states: each state is exported separately as it "
            "finishes (output/leads_<state>_*.csv), then merged into the final US file."
        )

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    states_label = "us" if args.state.strip().upper() == "ALL" else "-".join(states).lower()

    if len(states) == 1:
        leads = fetch_leads(
            states,
            max_age_days=max_age_days,
            max_age_hours=max_age_hours,
            enrich=not args.no_enrich,
            app_token=app_token,
            google_places_api_key=google_key,
            hunter_api_key=hunter_key,
        )
    else:
        all_leads: list = []
        for state in states:
            logging.info("--- Starting %s ---", state)
            batch = fetch_leads(
                [state],
                max_age_days=max_age_days,
                max_age_hours=max_age_hours,
                enrich=not args.no_enrich,
                app_token=app_token,
                google_places_api_key=google_key,
                hunter_api_key=hunter_key,
            )
            state_out = Path("output") / f"leads_{state.lower()}_{stamp}.csv"
            state_out.parent.mkdir(parents=True, exist_ok=True)
            export_csv(batch, state_out)
            logging.info("Saved %s: %s leads -> %s", state, len(batch), state_out)
            all_leads.extend(batch)
        leads = merge_leads(all_leads)

    out = args.output
    if out is None:
        out = Path("output") / f"leads_{states_label}_{stamp}.csv"

    export_csv(leads, out)

    with_email = sum(1 for lead in leads if lead.email)
    with_phone = sum(1 for lead in leads if lead.phone)
    with_contact = sum(1 for lead in leads if lead.contact_name)
    lenders_found = sorted({lead.lender for lead in leads})
    by_state = {}
    for lead in leads:
        by_state[lead.source_state] = by_state.get(lead.source_state, 0) + 1

    print()
    print(f"Wrote {len(leads)} leads -> {out}")
    print(f"  CSV columns:   Name, Phone, Email, Business Name")
    print(f"  Time window:   {window_label}")
    print(f"  States:        {', '.join(states)}")
    print(f"  By state:      {by_state if by_state else '(none)'}")
    print(f"  With email:    {with_email}")
    print(f"  With phone:    {with_phone}")
    print(f"  With name:     {with_contact}")
    print(f"  Lenders found: {', '.join(lenders_found) if lenders_found else '(none)'}")
    print()
    if len(leads) == 0:
        print(
            "No leads in this window. Try a wider window: py -3 main.py --state ALL --days 7"
        )
    elif args.no_enrich:
        print("Re-run without --no-enrich to populate Name / Phone / Email.")
    elif not google_key and not args.no_phone:
        print("Tip: set GOOGLE_PLACES_API_KEY in .env for extra phone numbers (website scrape also runs).")
    if not args.no_enrich and with_contact == 0 and len(leads) > 0:
        print("Note: Name/Phone/Email depend on state registry + website matches — not every UCC debtor has public contact data.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
