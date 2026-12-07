from django.db import migrations

SERVICES = [
    {
        "name": "Online Coaching",
        "description": (
            "Personalised programming and weekly check-ins, wherever you train. "
            "Your plan adapts to your equipment, schedule and progress."
        ),
        "optional_questions": [
            "What is your main goal right now?",
            "How many days per week can you train?",
            "What equipment do you have access to?",
            "Any injuries or limitations we should know about?",
        ],
    },
    {
        "name": "Strength",
        "description": (
            "Barbell-first coaching built around the squat, bench, deadlift and "
            "press. Master technique and add measurable weight to the bar."
        ),
        "optional_questions": [
            "Which lifts do you want to improve?",
            "What are your current best lifts?",
            "How much training experience do you have?",
            "Any injuries or limitations we should know about?",
        ],
    },
    {
        "name": "Cupping Therapy",
        "description": (
            "Recovery-focused cupping sessions that release tension, improve "
            "mobility and help you feel looser between training days."
        ),
        "optional_questions": [
            "Which areas feel tight or painful?",
            "Have you had cupping before?",
            "Any skin conditions or medication we should know about?",
            "Preferred appointment time?",
        ],
    },
    {
        "name": "Sports Massages",
        "description": (
            "Deep tissue sports massage for athletes who want faster recovery, "
            "better range of motion and fewer nagging issues."
        ),
        "optional_questions": [
            "What is your main sport or activity?",
            "Which areas need the most work?",
            "Any injuries or medical conditions?",
            "Preferred session length?",
        ],
    },
    {
        "name": "Weight Loss Transformation",
        "description": (
            "Structured training plus simple nutrition habits for sustainable fat "
            "loss. No crash diets — just measurable progress you can keep."
        ),
        "optional_questions": [
            "What is your target weight or body composition goal?",
            "How active are you currently?",
            "How many days per week can you train?",
            "Any food allergies or medical conditions?",
        ],
    },
]


def seed_services(apps, schema_editor):
    Service = apps.get_model("api", "Service")
    for service in SERVICES:
        Service.objects.get_or_create(
            name=service["name"],
            defaults={
                "description": service["description"],
                "optional_questions": service["optional_questions"],
            },
        )


def remove_services(apps, schema_editor):
    Service = apps.get_model("api", "Service")
    Service.objects.filter(name__in=[s["name"] for s in SERVICES]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_services, remove_services),
    ]
