"""Synthetic display content. Never presented as research results."""

from backend.schemas import DemoDistribution, DemoPoint, DemoProfile

NOTICE = (
    "SYNTHETIC DEMO DATA — values below are illustrative interface content, "
    "not measurements, findings, or statistics from the research dataset."
)

DISTRIBUTIONS = [
    DemoDistribution(
        key="context_mix",
        title="A field can hold more than one story",
        description="Illustrative distribution for demonstrating interactive chart controls.",
        points=[
            DemoPoint(label="Example A", value=24),
            DemoPoint(label="Example B", value=38),
            DemoPoint(label="Example C", value=19),
            DemoPoint(label="Example D", value=31),
            DemoPoint(label="Example E", value=14),
        ],
    ),
    DemoDistribution(
        key="semester_preview",
        title="A sample field preview",
        description="Synthetic values only. Connect approved analysis outputs when ready.",
        points=[
            DemoPoint(label="Stage 1", value=11),
            DemoPoint(label="Stage 2", value=22),
            DemoPoint(label="Stage 3", value=17),
            DemoPoint(label="Stage 4", value=28),
            DemoPoint(label="Stage 5", value=16),
        ],
    ),
]

PROFILES = [
    DemoProfile(
        id="raka_gray_zone",
        name="Raka · Moderate / Gray Zone example",
        subtitle="Profil campuran: tinggal bersama keluarga & punya friend circle, namun berstatus Single dengan CGPA menengah.",
        context={
            "Gender / Age": "Male · 22",
            "Social context": "Single · Has friend circle",
            "Academic / Living": "Sem 5 · CGPA 3.45 · With family",
            "Cost / Background": "9,500 · Middle class",
        },
        features={
            "Gender": "Male",
            "Age": 22,
            "Family_background": "Middle class",
            "Relationship_status": "Single",
            "Marital_status": "Unmarried",
            "Living_style": "Family",
            "Current_semester": 5,
            "CGPA": 3.45,
            "friend_circle": "Yes",
            "Cost_without_study": 9500,
        },
    ),
    DemoProfile(
        id="tari_elevated",
        name="Tari · Elevated Context Risk example",
        subtitle="Tekanan berganda: Single, belum memiliki friend circle, tinggal Bachelor, CGPA 2.85, dan biaya hidup cukup tinggi.",
        context={
            "Gender / Age": "Female · 22",
            "Social context": "Single · No friend circle",
            "Academic / Living": "Sem 5 · CGPA 2.85 · Bachelor living",
            "Cost / Background": "14,500 · Lower Middle class",
        },
        features={
            "Gender": "Female",
            "Age": 22,
            "Family_background": "Lower Middle class",
            "Relationship_status": "Single",
            "Marital_status": "Unmarried",
            "Living_style": "Bachelor",
            "Current_semester": 5,
            "CGPA": 2.85,
            "friend_circle": "No",
            "Cost_without_study": 14500,
        },
    ),
    DemoProfile(
        id="amira_lower_rel",
        name="Amira · Lower Relative Risk example (with Subgroup Caveat)",
        subtitle="Faktor protektif eksternal lengkap, sekaligus mengilustrasikan mengapa hasil rendah pada kategori In a Relationship tetap butuh kehati-hatian.",
        context={
            "Gender / Age": "Female · 24",
            "Social context": "In a Relationship · Has friend circle",
            "Academic / Living": "Sem 7 · CGPA 3.75 · With family",
            "Cost / Background": "8,000 · Rich class",
        },
        features={
            "Gender": "Female",
            "Age": 24,
            "Family_background": "Rich class",
            "Relationship_status": "In a Relationship",
            "Marital_status": "Married",
            "Living_style": "Family",
            "Current_semester": 7,
            "CGPA": 3.75,
            "friend_circle": "Yes",
            "Cost_without_study": 8000,
        },
    ),
]


def get_distributions() -> list[DemoDistribution]:
    return DISTRIBUTIONS


def get_profiles() -> list[DemoProfile]:
    return PROFILES


def get_profile(profile_id: str) -> DemoProfile | None:
    return next((profile for profile in PROFILES if profile.id == profile_id), None)
