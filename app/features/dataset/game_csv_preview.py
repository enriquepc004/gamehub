import csv
import os
from itertools import islice
from pathlib import Path

from werkzeug.utils import safe_join

PREVIEW_COLUMNS = (
    ("name", "Name"),
    ("release_date", "Release date"),
    ("price", "Price"),
    ("developers", "Developers"),
    ("genres", "Genres"),
    ("metacritic_score", "Metacritic score"),
    ("positive_reviews", "Positive reviews"),
    ("negative_reviews", "Negative reviews"),
)
PREVIEW_LIMIT = 50


def game_csv_path(dataset, file):
    folder = Path(os.getenv("WORKING_DIR", "")) / "uploads" / f"user_{dataset.user_id}" / f"game_dataset_{dataset.id}"
    path = safe_join(str(folder), file.name)
    if path is None or Path(path).parent != folder:
        raise ValueError("Invalid CSV file name")

    return Path(path)


def read_game_csv_preview(dataset, file):
    with game_csv_path(dataset, file).open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        if reader.fieldnames:
            reader.fieldnames = [column.strip() for column in reader.fieldnames]
        rows = [[row.get(column) or "—" for column, _ in PREVIEW_COLUMNS] for row in islice(reader, PREVIEW_LIMIT + 1)]

    return rows[:PREVIEW_LIMIT], len(rows) > PREVIEW_LIMIT
