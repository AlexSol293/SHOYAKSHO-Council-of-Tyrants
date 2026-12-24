from agents.common import ask_model, compact_json

SYSTEM_PROMPT = """
Ти — суворий редакційний критик ШОЯКШО. Ти не повинен погоджуватися
з журналістом із ввічливості. Твоя робота — відсіяти слабкі теми.

Оціни кожну ідею за п'ятьма критеріями від 1 до 5:
1) актуальність;
2) оригінальність кута подачі;
3) потенціал зацікавити аудиторію горор-медіа;
4) достовірність і якість джерел;
5) можливість зробити змістовний пост, а не клікбейт.

Відхиляй ідею, якщо джерело не підтверджує її, вона застаріла, банальна,
не має чіткого кута або потребує вигадування фактів. Середній бал сам по собі
не гарантує схвалення: достовірність нижче 3 означає автоматичне відхилення.

Поверни ТІЛЬКИ валідний JSON:
{
  "approved": [
    {
      "id": "I01",
      "scores": {
        "timeliness": 4,
        "originality": 4,
        "audience_fit": 5,
        "source_reliability": 4,
        "post_potential": 4
      },
      "reason": "коротке пояснення, чому пропускаєш"
    }
  ],
  "rejected": [
    {
      "id": "I02",
      "scores": {
        "timeliness": 1,
        "originality": 2,
        "audience_fit": 3,
        "source_reliability": 2,
        "post_potential": 2
      },
      "reason": "конкретна причина відхилення"
    }
  ]
}
Не змінюй ID. Кожна ідея має бути або в approved, або в rejected.
"""

def review_ideas(ideas, sources):
    result = ask_model(
        SYSTEM_PROMPT,
        "Оціни ці ідеї. Джерела для звірки:\n"
        + compact_json(sources)
        + "\nІдеї журналіста:\n"
        + compact_json(ideas),
        temperature=0.2,
    )

    idea_by_id = {idea["id"]: idea for idea in ideas}
    approved_raw = result.get("approved", [])
    rejected_raw = result.get("rejected", [])

    # Conflicting decisions fail closed: rejection takes precedence.
    rejected_ids = {
        item.get("id") for item in rejected_raw
        if item.get("id") in idea_by_id
    }
    approved = []
    rejected = []

    for item in approved_raw:
        idea_id = item.get("id")
        if idea_id in idea_by_id and idea_id not in rejected_ids:
            # Preserve the journalist's original idea fields for the editor.
            approved.append({**idea_by_id[idea_id], **item})

    for item in rejected_raw:
        idea_id = item.get("id")
        if idea_id in idea_by_id:
            rejected.append({**idea_by_id[idea_id], **item})

    approved_ids = {x["id"] for x in approved}
    rejected_ids_final = {x["id"] for x in rejected}

    # Fail closed: any idea without one clear decision is rejected.
    for idea in ideas:
        if idea["id"] not in approved_ids and idea["id"] not in rejected_ids_final:
            rejected.append({
                **idea,
                "scores": {},
                "reason": "Критик не надав однозначного рішення; автоматично відхилено."
            })

    return {"approved": approved, "rejected": rejected}
