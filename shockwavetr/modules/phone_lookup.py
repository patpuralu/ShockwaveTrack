"""Phone number analysis (offline, based on libphonenumber metadata)."""

import phonenumbers
from phonenumbers import carrier, geocoder, timezone

from shockwavetr.core.history import save_history
from shockwavetr.core.validation import parse_phone

NUMBER_TYPES = {
    phonenumbers.PhoneNumberType.MOBILE: "Mobile",
    phonenumbers.PhoneNumberType.FIXED_LINE: "Landline",
    phonenumbers.PhoneNumberType.FIXED_LINE_OR_MOBILE: "Fixed line or mobile",
    phonenumbers.PhoneNumberType.VOIP: "VoIP",
    phonenumbers.PhoneNumberType.TOLL_FREE: "Toll-free",
    phonenumbers.PhoneNumberType.PREMIUM_RATE: "Premium rate",
    phonenumbers.PhoneNumberType.SHARED_COST: "Shared cost",
    phonenumbers.PhoneNumberType.PERSONAL_NUMBER: "Personal number",
    phonenumbers.PhoneNumberType.PAGER: "Pager",
    phonenumbers.PhoneNumberType.UAN: "UAN",
    phonenumbers.PhoneNumberType.VOICEMAIL: "Voicemail",
    phonenumbers.PhoneNumberType.UNKNOWN: "Unknown",
}

NOTE = (
    "Location is the area the number range was assigned to, and the carrier "
    "is the original one: neither tells where the phone is or who owns it "
    "(numbers can be ported or roam)."
)


def lookup_phone(phone_number, region=None):
    """Analyse a phone number and return its numbering metadata."""
    number = parse_phone(phone_number, region)

    phone_type = phonenumbers.number_type(number)

    result = {
        "input": phone_number,
        "valid": phonenumbers.is_valid_number(number),
        "possible": phonenumbers.is_possible_number(number),
        "country_code": number.country_code,
        "national_number": str(number.national_number),
        "region_code": phonenumbers.region_code_for_number(number),
        "location": geocoder.description_for_number(number, "en"),
        "carrier": carrier.name_for_number(number, "en"),
        "timezones": list(timezone.time_zones_for_number(number)),
        "international_format": phonenumbers.format_number(
            number, phonenumbers.PhoneNumberFormat.INTERNATIONAL
        ),
        "e164_format": phonenumbers.format_number(
            number, phonenumbers.PhoneNumberFormat.E164
        ),
        "national_format": phonenumbers.format_number(
            number, phonenumbers.PhoneNumberFormat.NATIONAL
        ),
        "mobile_dialing": phonenumbers.format_number_for_mobile_dialing(
            number, phonenumbers.region_code_for_number(number), with_formatting=True
        ) or None,
        "type": NUMBER_TYPES.get(phone_type, "Unknown"),
        "note": NOTE,
    }

    save_history("phone_lookup", phone_number, result)

    return result
