import json
import logging
import os
from datetime import datetime, timezone

from agents.journalist import find_ideas
from agents.critic import review_ideas
from agents.editor import edit_ideas
from sources.news_search import collect_sources
from telegram_bot import send_telegram_message

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("shoyaksho")


def main():
    required = ["OPENROUTER_API_KEY", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"]
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise RuntimeError("Missing GitHub Secrets / environment variables: " + ", ".join(missing))

    log.info("Starting SHОЯКШО editorial board")
    sources = collect_sources()
    log.info("Collected %s source items", len(sources))

    if not sources:
        log.warning("No source items found. Nothing will be sent.")
        return

    ideas = find_ideas(sources)
    log.info("Journalist proposed %s ideas", len(ideas))
    if not ideas:
        log.info("Journalist found no usable ideas.")
        return

    reviewed = review_ideas(ideas, sources)
    approved = reviewed.get("approved", [])
    rejected = reviewed.get("rejected", [])
    log.info("Critic approved %s and rejected %s ideas", len(approved), len(rejected))

    if not approved:
        log.info("No ideas passed the critic. Telegram stays silent.")
        return

    edited = edit_ideas(approved, sources, reviewed)
    posts = edited.get("posts", [])
    sent = 0

    for post in posts:
        if post.get("approved_by_editor") is not True:
            continue
        if not post.get("title") or not post.get("body"):
            continue

        message = format_post(post, reviewed)
        send_telegram_message(message)
        sent += 1

    log.info("Finished. Sent %s approved post(s).", sent)


def format_post(post, critic_result):
    lines = [
        "🎬 ШОЯКШО | РЕДАКЦІЙНА РАДА",
        "",
        f"ІДЕЯ: {post.get('title', 'Без заголовка')}",
        "",
        post.get("body", "").strip(),
        "",
    ]

    urls = post.get("source_urls", [])
    if urls:
        lines += ["ДЖЕРЕЛА:"]
        lines += [str(url) for url in urls[:5]]
        lines.append("")

    lines += ["ПРОТОКОЛ РЕДАКЦІЙНОЇ РАДИ"]

    journalist_note = post.get("journalist_note", "")
    critic_note = post.get("critic_note", "")
    editor_note = post.get("editor_note", "")

    if journalist_note:
        lines += ["📰 Журналіст: " + journalist_note]
    if critic_note:
        lines += ["🔎 Критик: " + critic_note]
    if editor_note:
        lines += ["✍️ Редактор бренду: " + editor_note]

    lines += [
        "",
        "Створено автоматично редакційною радою.",
        datetime.now(timezone.utc).strftime("UTC: %Y-%m-%d %H:%M"),
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
