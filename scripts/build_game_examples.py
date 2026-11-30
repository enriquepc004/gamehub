"""Build the GameHub example CSV files from the Steam Games Dataset.

Usage: python scripts/build_game_examples.py path/to/games.csv

games.csv is the original file of the Steam Games Dataset
(https://huggingface.co/datasets/FronkonGames/steam-games-dataset).
Writes the 12 files of app/features/dataset/game_examples: 4 datasets with
3 files each, every file holding the most positively reviewed games that
match its filter.
"""

import csv
import os
import sys
from datetime import datetime

GAMES_PER_FILE = 30

COLUMNS = {
    "app_id": "AppID",
    "name": "Name",
    "release_date": "Release date",
    "price": "Price",
    "windows": "Windows",
    "mac": "Mac",
    "linux": "Linux",
    "developers": "Developers",
    "genres": "Genres",
    "publishers": "Publishers",
    "categories": "Categories",
    "tags": "Tags",
    "metacritic_score": "Metacritic score",
    "positive_reviews": "Positive",
    "negative_reviews": "Negative",
}

MANDATORY = ["app_id", "name", "release_date", "price", "windows", "mac", "linux", "developers", "genres"]

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "app", "features", "dataset", "game_examples")


def items(game, column):
    return game[column].split(",") if game[column] else []


def year(game):
    return int(game["release_date"][:4])


def is_roguelike_indie(game):
    roguelike = any("roguelike" in tag.lower().replace("-", "") for tag in items(game, "Tags"))
    return roguelike and "Indie" in items(game, "Genres")


def is_free_multiplayer(game):
    return float(game["Price"]) == 0 and "Multi-player" in items(game, "Categories")


def is_top_rated(game):
    return int(game["Metacritic score"]) >= 85


def is_strategy(game):
    return "Strategy" in items(game, "Genres")


def released_between(first, last):
    return lambda game: first <= year(game) <= last


def has_genre(genre):
    return lambda game: genre in items(game, "Genres")


def runs_on(system):
    return lambda game: game[system] == "True"


FILES = {
    "roguelikes_indie_2018_2020.csv": (is_roguelike_indie, released_between(2018, 2020)),
    "roguelikes_indie_2021_2023.csv": (is_roguelike_indie, released_between(2021, 2023)),
    "roguelikes_indie_2024_2025.csv": (is_roguelike_indie, released_between(2024, 2025)),
    "free_multiplayer_action.csv": (is_free_multiplayer, has_genre("Action")),
    "free_multiplayer_strategy.csv": (is_free_multiplayer, has_genre("Strategy")),
    "free_multiplayer_rpg.csv": (is_free_multiplayer, has_genre("RPG")),
    "top_rated_2000_2009.csv": (is_top_rated, released_between(2000, 2009)),
    "top_rated_2010_2019.csv": (is_top_rated, released_between(2010, 2019)),
    "top_rated_2020_2025.csv": (is_top_rated, released_between(2020, 2025)),
    "strategy_windows.csv": (is_strategy, runs_on("Windows")),
    "strategy_mac.csv": (is_strategy, runs_on("Mac")),
    "strategy_linux.csv": (is_strategy, runs_on("Linux")),
}


def parse_date(text):
    for date_format in ("%b %d, %Y", "%b %Y"):
        try:
            return datetime.strptime(text, date_format).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return None


def read_games(path):
    csv.field_size_limit(sys.maxsize)
    with open(path, newline="", encoding="utf-8") as source:
        reader = csv.reader(source)
        header = next(reader)
        # The header merges "Discount" and "DLC count" into one name, which
        # shifts every name after it one column to the left.
        position = header.index("DiscountDLC count")
        header[position : position + 1] = ["Discount", "DLC count"]
        for row in reader:
            game = dict(zip(header, row))
            game["release_date"] = parse_date(game["Release date"])
            if all(game["release_date"] if column == "release_date" else game[COLUMNS[column]] for column in MANDATORY):
                yield game


def main(path):
    games = sorted(read_games(path), key=lambda game: int(game["Positive"]), reverse=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for file_name, filters in FILES.items():
        selected = [game for game in games if all(matches(game) for matches in filters)][:GAMES_PER_FILE]
        with open(os.path.join(OUTPUT_DIR, file_name), "w", newline="", encoding="utf-8") as target:
            writer = csv.writer(target, lineterminator="\n")
            writer.writerow(COLUMNS)
            for game in selected:
                writer.writerow(
                    game["release_date"] if source == "Release date" else game[source] for source in COLUMNS.values()
                )
        print(f"{file_name}: {len(selected)} games")


if __name__ == "__main__":
    main(sys.argv[1])
