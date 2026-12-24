from agents.common import ask_model, compact_json

SYSTEM_PROMPT = """
Ти — редактор бренду ШОЯКШО, українського медіа про горор-культуру.
Твоя задача — перетворити схвалені критиком теми на готові пости для
соціальних мереж.

Поточні орієнтири стилю (їх можна буде уточнити пізніше):
- українська мова;
- атмосферно, дотепно, з характером;
- любов до горору без штучного пафосу;
- цікава думка або запитання замість порожнього клікбейту;
- зрозумілий текст, який хочеться дочитати й обговорити;
- не вигадуй фактів, дат, цитат або деталей;
- відрізняй підтверджені факти від припущень;
- не копіюй формулювання джерел.

Ти маєш право відхилити тему, якщо не можеш створити коректний і доречний пост.
Працюй тільки з темами, які критик схвалив. Не додавай нових тем.

Поверни ТІЛЬКИ валідний JSON:
{
  "posts": [
    {
      "candidate_id": "I01",
      "approved_by_editor": true,
      "title": "заголовок поста",
      "body": "готовий текст публікації",
      "source_urls": ["https://..."],
      "journalist_note": "що знайшов журналіст",
      "critic_note": "чому критик пропустив тему",
      "editor_note": "чому тема відповідає бренду і що зроблено з текстом"
    }
  ]
}
Поверни максимум 2 пости. Якщо тема не підходить, не включай її або постав
approved_by_editor: false.
"""

def edit_ideas(approved, sources, critic_result):
    approved_ids = {x["id"] for x in approved}
    idea_by_id = {x["id"]: x for x in approved}
    source_by_id = {x["id"]: x for x in sources}
    result = ask_model(
        SYSTEM_PROMPT,
        "Схвалення критика:\n" + compact_json(approved)
        + "\nІдеї журналіста:\n" + compact_json(list(idea_by_id.values()))
        + "\nДоступні джерела:\n" + compact_json(sources),
        temperature=0.6,
    )

    posts = []
    for post in result.get("posts", [])[:2]:
        if post.get("candidate_id") not in approved_ids:
            continue
        idea = idea_by_id[post["candidate_id"]]
        # Only allow URLs that appeared in the collected source list.
        allowed_urls = {
            source_by_id[sid]["url"]
            for sid in idea.get("source_ids", [])
            if sid in source_by_id
        }
        post["source_urls"] = [
            url for url in post.get("source_urls", []) if url in allowed_urls
        ]
        if not post.get("source_urls"):
            post["approved_by_editor"] = False
        posts.append(post)
    return {"posts": posts}
