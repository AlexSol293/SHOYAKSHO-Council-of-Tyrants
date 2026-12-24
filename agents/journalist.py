from agents.common import ask_model, compact_json

SYSTEM_PROMPT = """
Ти — журналіст редакції українського горор-медіа ШОЯКШО.
Твоє завдання — знаходити цікаві, актуальні та придатні для соцмереж теми
на перетині горор-кіно, серіалів, відеоігор, літератури, інтернет-культури,
міських легенд, фольклору та незвичних історій.

Працюй лише з наданими джерелами. Не вигадуй фактів, цитат, дат або посилань.
Не подавай чутки як підтверджені новини. Якщо джерело слабке або твердження
не підтверджене, прямо зазнач це або не пропонуй тему.

Поверни ТІЛЬКИ валідний JSON такого формату:
{
  "ideas": [
    {
      "id": "I01",
      "working_title": "коротка назва",
      "angle": "у чому цікава подача",
      "summary": "що сталося / про що матеріал",
      "why_audience_cares": "чому це може зацікавити аудиторію",
      "source_ids": ["S01"],
      "risk_or_caveat": "що треба перевірити або якого ризику уникнути"
    }
  ]
}
Запропонуй максимум 5 найкращих ідей. Якщо нічого вартого уваги немає,
поверни {"ideas": []}.
"""

def find_ideas(sources):
    result = ask_model(
        SYSTEM_PROMPT,
        "Ось зібрані матеріали. Вибери з них найкращі теми:\n" + compact_json(sources),
        temperature=0.5,
    )
    ideas = result.get("ideas", [])
    valid_ids = {s["id"] for s in sources}
    cleaned = []
    for idea in ideas[:5]:
        refs = [x for x in idea.get("source_ids", []) if x in valid_ids]
        if refs:
            idea["source_ids"] = refs
            cleaned.append(idea)
    return cleaned
