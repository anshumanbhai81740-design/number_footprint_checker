#!/usr/bin/env python3

import argparse
import csv
import json
import re
from pathlib import Path
from urllib.parse import quote_plus

import phonenumbers
from phonenumbers import (
    carrier,
    geocoder,
    timezone,
    PhoneNumberFormat,
    PhoneNumberType,
)


TYPE_NAMES = {
    PhoneNumberType.FIXED_LINE: "Landline",
    PhoneNumberType.MOBILE: "Mobile",
    PhoneNumberType.FIXED_LINE_OR_MOBILE: "Fixed line / Mobile",
    PhoneNumberType.TOLL_FREE: "Toll-free",
    PhoneNumberType.PREMIUM_RATE: "Premium-rate",
    PhoneNumberType.SHARED_COST: "Shared-cost",
    PhoneNumberType.VOIP: "VoIP",
    PhoneNumberType.PERSONAL_NUMBER: "Personal number",
    PhoneNumberType.PAGER: "Pager",
    PhoneNumberType.UAN: "UAN",
    PhoneNumberType.VOICEMAIL: "Voicemail",
    PhoneNumberType.UNKNOWN: "Unknown",
}

REGION_TO_TLD = {
    "IN": "in",
    "US": "us",
    "GB": "gb",
    "AE": "ae",
    "CA": "ca",
    "AU": "au",
}


def clean_number(value: str) -> str:
    """Remove common visual separators without destroying leading +."""
    value = value.strip()

    if value.startswith("00"):
        value = "+" + value[2:]

    if value.startswith("+"):
        return "+" + re.sub(r"\D", "", value[1:])

    return re.sub(r"\D", "", value)


def safe_format(number, fmt):
    try:
        return phonenumbers.format_number(number, fmt)
    except Exception:
        return None


def analyse_number(raw: str, default_region: str = "IN") -> dict:
    cleaned = clean_number(raw)

    result = {
        "input": raw,
        "cleaned": cleaned,
        "parsed": False,
        "possible": False,
        "valid": False,
    }

    try:
        number = phonenumbers.parse(
            cleaned,
            None if cleaned.startswith("+") else default_region
        )
    except phonenumbers.NumberParseException as exc:
        result["error"] = str(exc)
        return result

    result["parsed"] = True

    possible = phonenumbers.is_possible_number(number)
    valid = phonenumbers.is_valid_number(number)

    region = phonenumbers.region_code_for_number(number)
    number_type = phonenumbers.number_type(number)

    e164 = safe_format(number, PhoneNumberFormat.E164)
    international = safe_format(number, PhoneNumberFormat.INTERNATIONAL)
    national = safe_format(number, PhoneNumberFormat.NATIONAL)
    rfc3966 = safe_format(number, PhoneNumberFormat.RFC3966)

    result.update({
        "possible": possible,
        "valid": valid,

        "country_code": number.country_code,
        "national_number": str(number.national_number),

        "region": region,
        "location_description":
            geocoder.description_for_number(number, "en") or None,

        # libphonenumber carrier data generally describes numbering allocation.
        # It should NOT be treated as guaranteed current SIM/network carrier.
        "original_carrier":
            carrier.name_for_number(number, "en") or None,

        "number_type":
            TYPE_NAMES.get(number_type, "Unknown"),

        "timezones":
            list(timezone.time_zones_for_number(number)),

        "formats": {
            "e164": e164,
            "international": international,
            "national": national,
            "rfc3966": rfc3966,
        }
    })

    digits = e164.lstrip("+") if e164 else None

    if digits:
        search_query = quote_plus(f'"{e164}"')
        tc_region = REGION_TO_TLD.get(region, "international")

        result["links"] = {
            # Opens a normal public web search.
            "google_search":
                f"https://www.google.com/search?q={search_query}",

            "bing_search":
                f"https://www.bing.com/search?q={search_query}",

            # Opens WhatsApp's standard click-to-chat URL.
            # This does NOT prove that the number has a WhatsApp account.
            "whatsapp":
                f"https://wa.me/{digits}",

            # Opens Truecaller search page for manual user interaction.
            # No scraping/account enumeration is performed.
            "truecaller":
                f"https://www.truecaller.com/search/{tc_region}/{digits}",
        }

    warnings = []

    if not possible:
        warnings.append("Number structure is not considered possible.")

    if possible and not valid:
        warnings.append("Number is possible but not currently valid according to metadata.")

    if result.get("original_carrier"):
        warnings.append(
            "Carrier is numbering-plan metadata and may not reflect the current "
            "network after mobile-number portability."
        )

    warnings.extend([
        "This tool cannot determine a person's live/current location.",
        "It does not verify ownership of the number.",
        "WhatsApp URL generation does not prove WhatsApp registration.",
        "A person's name should not be inferred solely from phone-number metadata."
    ])

    result["warnings"] = warnings
    return result


def analyse_many(values, default_region="IN"):
    results = []
    seen = set()

    for value in values:
        value = value.strip()

        if not value:
            continue

        normalized = clean_number(value)

        if normalized in seen:
            continue

        seen.add(normalized)
        results.append(analyse_number(value, default_region))

    return results


def read_numbers(path: str):
    p = Path(path)

    if not p.exists():
        raise FileNotFoundError(path)

    if p.suffix.lower() == ".csv":
        numbers = []

        with p.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f)

            for row in reader:
                for cell in row:
                    cell = cell.strip()
                    if cell:
                        numbers.append(cell)

        return numbers

    return [
        line.strip()
        for line in p.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def save_json(results, path):
    Path(path).write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


def save_csv(results, path):
    fields = [
        "input",
        "cleaned",
        "possible",
        "valid",
        "country_code",
        "region",
        "location_description",
        "original_carrier",
        "number_type",
        "e164",
        "international",
        "national",
        "timezones",
    ]

    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()

        for item in results:
            formats = item.get("formats", {})

            writer.writerow({
                "input": item.get("input"),
                "cleaned": item.get("cleaned"),
                "possible": item.get("possible"),
                "valid": item.get("valid"),
                "country_code": item.get("country_code"),
                "region": item.get("region"),
                "location_description":
                    item.get("location_description"),
                "original_carrier":
                    item.get("original_carrier"),
                "number_type":
                    item.get("number_type"),
                "e164":
                    formats.get("e164"),
                "international":
                    formats.get("international"),
                "national":
                    formats.get("national"),
                "timezones":
                    ", ".join(item.get("timezones", [])),
            })


def main():
    parser = argparse.ArgumentParser(
        description="Safe phone-number metadata analyser"
    )

    parser.add_argument(
        "numbers",
        nargs="*",
        help="Phone numbers to analyse"
    )

    parser.add_argument(
        "--file",
        help="TXT/CSV file containing numbers"
    )

    parser.add_argument(
        "--region",
        default="IN",
        help="Default ISO region for numbers without country code (default: IN)"
    )

    parser.add_argument(
        "--json",
        dest="json_output",
        help="Save results as JSON"
    )

    parser.add_argument(
        "--csv",
        dest="csv_output",
        help="Save results as CSV"
    )

    args = parser.parse_args()

    inputs = list(args.numbers)

    if args.file:
        inputs.extend(read_numbers(args.file))

    if not inputs:
        parser.error("At least one phone number or --file is required.")

    results = analyse_many(inputs, args.region.upper())

    print(json.dumps(results, ensure_ascii=False, indent=2))

    if args.json_output:
        save_json(results, args.json_output)

    if args.csv_output:
        save_csv(results, args.csv_output)


if __name__ == "__main__":
    main()
