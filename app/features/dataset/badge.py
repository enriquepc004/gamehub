import re

from flask import render_template

SHORT_TITLE_LENGTH = 40
INVALID_XML_CHARACTERS = re.compile(r"[^\x09\x0A\x0D\x20-\uD7FF\uE000-\uFFFD\U00010000-\U0010FFFF]")


def render_dataset_badge(title: str, doi: str, downloads: int) -> str:
    title = " ".join(INVALID_XML_CHARACTERS.sub("\ufffd", title).split()) or "Dataset"
    doi = INVALID_XML_CHARACTERS.sub("\ufffd", doi)
    short_title = title
    if len(title) > SHORT_TITLE_LENGTH:
        short_title = title[: SHORT_TITLE_LENGTH - 1].rstrip() + "…"

    download_label = f"{downloads} {'download' if downloads == 1 else 'downloads'}"
    sections = []
    offset = 0
    for label, color in [(short_title, "#555"), (doi, "#345268"), (download_label, "#26713b")]:
        text_width = len(label) * 7
        width = text_width + 12
        sections.append({"label": label, "color": color, "offset": offset, "width": width, "text_width": text_width})
        offset += width

    return render_template(
        "dataset/badge.svg", title=title, doi=doi, download_label=download_label, sections=sections, width=offset
    )
