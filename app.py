import re
import urllib.parse
import streamlit as st
import phonenumbers
from phonenumbers import carrier, geocoder, timezone, PhoneNumberType

st.set_page_config(page_title="Number Footprint Checker", page_icon="📱", layout="centered")

st.title("📱 Number Footprint Checker")
st.caption(
    "For your own number or a number you have permission to check. "
    "This tool does not reveal live GPS location or secretly enumerate private social-media accounts."
)

consent = st.checkbox("I own this number or I have permission to check it.")

default_region = st.text_input(
    "Default country code (2-letter, e.g. IN, US, GB)",
    value="IN",
    max_chars=2
).strip().upper()

raw = st.text_input(
    "Phone number",
    placeholder="+91 98765 43210"
).strip()

TYPE_NAMES = {
    PhoneNumberType.FIXED_LINE: "Fixed line",
    PhoneNumberType.MOBILE: "Mobile",
    PhoneNumberType.FIXED_LINE_OR_MOBILE: "Fixed line or mobile",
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

def exact_search_urls(e164):
    q = urllib.parse.quote(f'"{e164}"')
    return {
        "Google exact-number search": f"https://www.google.com/search?q={q}",
        "Bing exact-number search": f"https://www.bing.com/search?q={q}",
    }

if st.button("Check number", type="primary", disabled=not consent):
    if not raw:
        st.error("Enter a phone number.")
        st.stop()

    try:
        number = phonenumbers.parse(raw, default_region or None)
    except phonenumbers.NumberParseException as e:
        st.error(f"Could not parse the number: {e}")
        st.stop()

    possible = phonenumbers.is_possible_number(number)
    valid = phonenumbers.is_valid_number(number)
    e164 = phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.E164)
    intl = phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.INTERNATIONAL)
    nat = phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.NATIONAL)

    region_code = phonenumbers.region_code_for_number(number) or "Unknown"
    region_name = geocoder.description_for_number(number, "en") or "Not available"
    operator = carrier.name_for_number(number, "en") or "Not available"
    tz = ", ".join(timezone.time_zones_for_number(number)) or "Not available"
    num_type = TYPE_NAMES.get(phonenumbers.number_type(number), "Unknown")

    st.subheader("Number details")
    c1, c2 = st.columns(2)
    c1.metric("Valid", "Yes" if valid else "No")
    c2.metric("Possible", "Yes" if possible else "No")

    st.write({
        "E.164": e164,
        "International": intl,
        "National": nat,
        "Country/region code": region_code,
        "Region from numbering plan": region_name,
        "Carrier (when available)": operator,
        "Number type": num_type,
        "Possible timezone(s)": tz,
    })

    st.info(
        "Location shown here is based on the phone-number numbering plan. "
        "It is NOT the phone's current/live location."
    )

    st.subheader("Public web footprint")
    st.write(
        "These links only search pages that are publicly indexed. "
        "They do not log in to social networks or bypass privacy settings."
    )
    for label, url in exact_search_urls(e164).items():
        st.link_button(label, url)

    st.subheader("Social-media check")
    st.write(
        "There is no reliable, privacy-safe way to automatically tell every social network "
        "where a phone number is registered. For your own number, check each app's "
        "Account / Privacy / Phone settings while logged in."
    )

st.divider()
st.caption(
    "Tip: Use an international-format number starting with +country code for the most accurate result."
)
