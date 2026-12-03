from unicodedata import normalize
from uuid import UUID

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from iso3166 import countries_by_alpha2

from apps.content.catalog import ServiceKey
from apps.content.routes import normalize_public_path

PROPERTIES = {
    "locale", "submissionId", "name", "email", "company", "phone", "description",
    "location", "sourcePath", "serviceKey", "capabilityRef",
}
TEXT_FIELDS = {
    "name": (120, True), "email": (254, True), "company": (160, False),
    "phone": (60, False), "description": (6000, True),
}


def submission_id(body):
    raw = body.get("submissionId")
    if not isinstance(raw, str) or len(raw) != 36:
        return None
    try:
        parsed = UUID(raw)
    except ValueError:
        return None
    return parsed if str(parsed) == raw.lower() else None


def text_value(raw, maximum, *, required=False, multiline=False):
    if raw is None:
        return None, "required" if required else None
    if not isinstance(raw, str):
        return None, "invalid_value"
    prohibited = any(
        (ord(char) < 32 and (not multiline or char not in "\r\n\t"))
        or 0xD800 <= ord(char) <= 0xDFFF
        for char in raw
    )
    if prohibited:
        return None, "invalid_value"
    value = normalize("NFC", raw).strip()
    if len(value) > maximum:
        return None, "too_long"
    if not value:
        return None, "required" if required else None
    return value, None


def project_location(raw, brand):
    if not isinstance(raw, dict):
        return None
    if brand == "automex":
        code = raw.get("countryCode")
        code = code.upper() if isinstance(code, str) and code.isascii() else None
        return {"countryCode": code} if set(raw) == {"countryCode"} and code in countries_by_alpha2 else None

    if set(raw) - {"province", "city"}:
        return None
    province, province_error = text_value(raw.get("province"), 100)
    city, city_error = text_value(raw.get("city"), 100)
    if province_error or city_error or not (province or city):
        return None
    return {"province": province, "city": city}


def normalize_quote(body, brand, locale):
    fields = {}
    payload = {"locale": locale}
    for field, (maximum, required) in TEXT_FIELDS.items():
        value, error = text_value(body.get(field), maximum, required=required, multiline=field == "description")
        if error:
            fields[field] = error
        payload[field] = value
    if payload["email"]:
        try:
            validate_email(payload["email"])
        except ValidationError:
            fields["email"] = "invalid_email"
        else:
            payload["email"] = payload["email"].lower()
    payload["location"] = project_location(body.get("location"), brand)
    if payload["location"] is None:
        fields["location"] = "invalid_location"
    payload["source_path"] = normalize_public_path(body.get("sourcePath"), locale)
    if payload["source_path"] is None:
        fields["sourcePath"] = "invalid_source"
    service = body.get("serviceKey")
    ref, ref_error = text_value(body.get("capabilityRef"), 80)
    if service is not None and (not isinstance(service, str) or service not in ServiceKey.values):
        fields["serviceKey"] = "invalid_selection"
    if ref_error or (ref and not service):
        fields["capabilityRef"] = "invalid_selection"
    payload.update(service_key=service, capability_ref=ref)
    return payload, fields
