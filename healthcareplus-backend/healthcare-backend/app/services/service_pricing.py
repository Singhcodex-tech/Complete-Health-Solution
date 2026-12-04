"""Booking amounts for the general services (home nursing, procedures, visits...).

These are the "From Rs.X" starting prices shown on the website (frontend
lib/data.ts), kept here so the SERVER decides what a booking costs and a
browser can never name its own price. Services not listed (custom quotes,
free consultations) take no payment at booking time.

An admin can change the amount of an unpaid booking payment afterwards
(POST /payments/{id}/adjust-amount) when the final bill differs from the
starting price, e.g. nursing for several days.
"""

# slug -> starting price in rupees
SERVICE_PRICES_RUPEES: dict[str, int] = {
    "blood-test-booking": 299,
    "home-nursing-care": 1299,  # per day
    "foleys-catheterization": 499,
    "ryles-tube-insertion": 549,
    "iv-cannulation": 399,
    "iv-medication": 449,
    "im-injection": 149,
    "sc-injection": 149,
    "wound-dressing": 299,
    "bed-sore-care": 399,
    "diabetic-foot-care": 349,
    "stoma-dressing": 399,
    "suture-removal": 249,
    "pop-removal": 399,
    "portable-xray": 899,
    "ecg-at-home": 499,
    "physiotherapy": 599,  # per session
    "nutrition-diet-consultation": 499,
    "online-doctor-consultation": 399,
    "ambulance-services": 799,
    "doctor-home-visit": 999,
    "female-patient-attendant": 999,  # per day
    "oxygen-cylinder-supply": 1199,
}


def price_rupees_for(service_slug: str) -> int | None:
    """Starting price for a service, or None when it has no fixed price."""
    return SERVICE_PRICES_RUPEES.get(service_slug)
