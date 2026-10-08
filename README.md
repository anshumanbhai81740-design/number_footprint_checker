# Number Footprint Checker

A small Streamlit tool for checking **phone-number metadata** safely.

## What it does

- Parses and validates a phone number.
- Shows country/region inferred from the numbering plan.
- Shows carrier when the metadata is available.
- Shows likely number type (mobile, fixed line, VoIP, etc.).
- Shows possible time zones.
- Generates public web-search links for the exact number.
- Includes a consent checkbox.

## What it does NOT do

- It does not show live GPS/location.
- It does not access telecom network data.
- It does not bypass account privacy.
- It does not secretly enumerate private social-media accounts.

## Run it

1. Install Python 3.10+.
2. Open a terminal in this folder.
3. Install dependencies:

   pip install -r requirements.txt

4. Run:

   streamlit run app.py

5. Open the local URL shown by Streamlit.

Use only for your own number or where you have permission.
