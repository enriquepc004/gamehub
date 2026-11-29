"""Validation of the CSV files that make up a GameHub dataset.

Every GameHub CSV holds Steam games, one per row, with a fixed set of columns.
This module is pure logic (no Flask, no database) so it can be reused by the
upload flow, the seeders and the tests alike.

The public entry points return a list of human-readable error messages: an
empty list means the file is valid, mirroring ``FlamapyService.validate_uvl``.
"""

import csv
import io
import os
from datetime import datetime

GAMEHUB_COLUMNS = (
    "app_id",
    "name",
    "release_date",
    "price",
    "windows",
    "mac",
    "linux",
    "developers",
    "genres",
    "publishers",
    "categories",
    "tags",
    "metacritic_score",
    "positive_reviews",
    "negative_reviews",
)

MANDATORY_COLUMNS = (
    "app_id",
    "name",
    "release_date",
    "price",
    "windows",
    "mac",
    "linux",
    "developers",
    "genres",
)

BOOLEAN_COLUMNS = ("windows", "mac", "linux")
NON_NEGATIVE_INTEGER_COLUMNS = ("positive_reviews", "negative_reviews")

TRUE_VALUES = {"true", "1", "yes"}
FALSE_VALUES = {"false", "0", "no"}

# Stop collecting errors past this point: a broken 10k-row file would
# otherwise flood the user with thousands of identical messages.
MAX_ERRORS = 20


def is_csv_filename(filename: str) -> bool:
    return bool(filename) and filename.lower().endswith(".csv")


def validate_game_csv_file(path: str) -> list[str]:
    """Validate the GameHub CSV stored at *path*."""
    filename = os.path.basename(path)
    if not is_csv_filename(filename):
        return [f"{filename}: the file must have the .csv extension"]
    with open(path, "rb") as file:
        return validate_game_csv_bytes(file.read(), filename)


def validate_game_csv_bytes(content: bytes, filename: str) -> list[str]:
    """Validate the raw bytes of a GameHub CSV called *filename*."""
    if not is_csv_filename(filename):
        return [f"{filename}: the file must have the .csv extension"]
    try:
        # utf-8-sig drops the BOM that spreadsheet tools add on export.
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return [f"{filename}: the file is not a valid UTF-8 encoded CSV"]
    return validate_game_csv_text(text, filename)


def validate_game_csv_text(text: str, filename: str = "file.csv") -> list[str]:
    """Validate the decoded contents of a GameHub CSV."""
    if not text.strip():
        return [f"{filename}: the file is empty"]

    try:
        rows = list(csv.reader(io.StringIO(text, newline=""), strict=True))
    except csv.Error as exc:
        return [f"{filename}: the file is not a valid CSV ({exc})"]

    header = [column.strip() for column in rows[0]]
    errors = _validate_header(header, filename)
    if errors:
        return errors

    data_rows = [(number, row) for number, row in enumerate(rows[1:], start=2) if any(cell.strip() for cell in row)]
    if not data_rows:
        return [f"{filename}: the file has a header but contains no games"]

    seen_app_ids: dict[str, int] = {}
    for line, row in data_rows:
        if len(row) != len(header):
            errors.append(f"{filename}, line {line}: expected {len(header)} values but found {len(row)}")
        else:
            record = {column: value.strip() for column, value in zip(header, row)}
            errors.extend(_validate_record(record, line, filename, seen_app_ids))
        if len(errors) >= MAX_ERRORS:
            errors = errors[:MAX_ERRORS]
            errors.append(f"{filename}: too many errors, validation stopped at line {line}")
            break

    return errors


def _validate_header(header: list[str], filename: str) -> list[str]:
    errors = []

    duplicated = sorted({column for column in header if header.count(column) > 1})
    if duplicated:
        errors.append(f"{filename}: duplicated columns: {', '.join(duplicated)}")

    missing = [column for column in MANDATORY_COLUMNS if column not in header]
    if missing:
        errors.append(f"{filename}: missing mandatory columns: {', '.join(missing)}")

    unknown = [column for column in header if column not in GAMEHUB_COLUMNS]
    if unknown:
        errors.append(
            f"{filename}: unknown columns: {', '.join(unknown)}. Allowed columns are: {', '.join(GAMEHUB_COLUMNS)}"
        )

    return errors


def _validate_record(record: dict[str, str], line: int, filename: str, seen_app_ids: dict[str, int]) -> list[str]:
    errors = []

    def error(column, message):
        errors.append(f"{filename}, line {line}, column '{column}': {message}")

    for column in MANDATORY_COLUMNS:
        if not record[column]:
            error(column, "this mandatory value is empty")

    app_id = record["app_id"]
    if app_id:
        if not _is_non_negative_int(app_id) or int(app_id) == 0:
            error("app_id", f"'{app_id}' must be a positive integer")
        elif app_id in seen_app_ids:
            error("app_id", f"'{app_id}' is duplicated (already used on line {seen_app_ids[app_id]})")
        else:
            seen_app_ids[app_id] = line

    release_date = record["release_date"]
    if release_date and not _is_iso_date(release_date):
        error("release_date", f"'{release_date}' must be a valid date with the format YYYY-MM-DD")

    price = record["price"]
    if price and not _is_non_negative_number(price):
        error("price", f"'{price}' must be a non-negative number")

    for column in BOOLEAN_COLUMNS:
        value = record[column]
        if value and value.lower() not in TRUE_VALUES | FALSE_VALUES:
            error(column, f"'{value}' must be a boolean (true/false)")

    # Optional columns are only checked when the column exists and has a value.
    score = record.get("metacritic_score", "")
    if score and not (_is_non_negative_int(score) and int(score) <= 100):
        error("metacritic_score", f"'{score}' must be an integer between 0 and 100")

    for column in NON_NEGATIVE_INTEGER_COLUMNS:
        value = record.get(column, "")
        if value and not _is_non_negative_int(value):
            error(column, f"'{value}' must be a non-negative integer")

    return errors


def _is_non_negative_int(value: str) -> bool:
    return value.isascii() and value.isdigit()


def _is_non_negative_number(value: str) -> bool:
    try:
        number = float(value)
    except ValueError:
        return False
    # float() accepts "nan" and "inf", which are not prices.
    return number >= 0 and number != float("inf")


def _is_iso_date(value: str) -> bool:
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return False
    # strptime accepts single-digit months/days ("2024-1-5"); the format is strict.
    return len(value) == 10
