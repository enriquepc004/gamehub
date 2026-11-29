"""Unit tests for the GameHub CSV validator — pure logic, no app context and no database."""

import csv

import pytest

from app.features.dataset.game_csv_validator import (
    GAMEHUB_COLUMNS,
    MANDATORY_COLUMNS,
    MAX_ERRORS,
    validate_game_csv_bytes,
    validate_game_csv_file,
    validate_game_csv_text,
)

pytestmark = pytest.mark.unit

FULL_HEADER = ",".join(GAMEHUB_COLUMNS)
MANDATORY_HEADER = ",".join(MANDATORY_COLUMNS)

VALID_ROW = (
    '730,Counter-Strike 2,2012-08-21,0.0,true,false,true,Valve,"Action,Free To Play",Valve,'
    "Multi-player,FPS,83,7000000,1000000"
)
SECOND_VALID_ROW = "570,Dota 2,2013-07-09,0,True,True,True,Valve,Strategy,Valve,Multi-player,MOBA,90,1500000,300000"


def build_csv(*rows, header=FULL_HEADER):
    return "\n".join((header,) + rows) + "\n"


def test_valid_csv_with_all_columns_is_accepted():
    assert validate_game_csv_text(build_csv(VALID_ROW, SECOND_VALID_ROW), "games.csv") == []


def test_valid_csv_with_only_mandatory_columns_is_accepted():
    row = "10,Counter-Strike,2000-11-01,9.99,1,0,0,Valve,Action"

    assert validate_game_csv_text(build_csv(row, header=MANDATORY_HEADER)) == []


def test_optional_columns_may_be_left_empty():
    row = "10,Counter-Strike,2000-11-01,9.99,true,false,false,Valve,Action,,,,,,"

    assert validate_game_csv_text(build_csv(row)) == []


def test_columns_may_appear_in_any_order():
    header = "name,app_id,genres,developers,linux,mac,windows,price,release_date"
    row = "Portal,400,Puzzle,Valve,true,true,true,9.75,2007-10-10"

    assert validate_game_csv_text(build_csv(row, header=header)) == []


def test_utf8_bom_from_spreadsheet_exports_is_accepted():
    content = ("﻿" + build_csv(VALID_ROW)).encode("utf-8")

    assert validate_game_csv_bytes(content, "games.csv") == []


@pytest.mark.parametrize("filename", ["games.txt", "games.uvl", "games", "games.csv.exe"])
def test_files_without_csv_extension_are_rejected(filename):
    errors = validate_game_csv_bytes(build_csv(VALID_ROW).encode(), filename)

    assert errors == [f"{filename}: the file must have the .csv extension"]


def test_non_utf8_content_is_rejected():
    errors = validate_game_csv_bytes(b"\xff\xfe\x00\x01binary", "games.csv")

    assert errors == ["games.csv: the file is not a valid UTF-8 encoded CSV"]


@pytest.mark.parametrize("text", ["", "   \n\n"])
def test_empty_file_is_rejected(text):
    assert validate_game_csv_text(text, "games.csv") == ["games.csv: the file is empty"]


def test_malformed_csv_is_rejected():
    text = build_csv('10,"Unclosed quote,2000-11-01,9.99,true,false,false,Valve,Action')

    errors = validate_game_csv_text(text, "games.csv")

    assert len(errors) == 1
    assert errors[0].startswith("games.csv: the file is not a valid CSV")


def test_header_only_file_is_rejected():
    assert validate_game_csv_text(build_csv(), "games.csv") == [
        "games.csv: the file has a header but contains no games"
    ]


@pytest.mark.parametrize("missing", MANDATORY_COLUMNS)
def test_each_missing_mandatory_column_is_reported(missing):
    header = ",".join(column for column in GAMEHUB_COLUMNS if column != missing)

    errors = validate_game_csv_text(build_csv(header=header), "games.csv")

    assert errors == [f"games.csv: missing mandatory columns: {missing}"]


def test_unknown_columns_are_rejected():
    errors = validate_game_csv_text(build_csv(header=MANDATORY_HEADER + ",rating"), "games.csv")

    assert len(errors) == 1
    assert errors[0].startswith("games.csv: unknown columns: rating.")


def test_duplicated_columns_are_rejected():
    errors = validate_game_csv_text(build_csv(header=MANDATORY_HEADER + ",name"), "games.csv")

    assert errors == ["games.csv: duplicated columns: name"]


def test_header_whitespace_is_ignored():
    header = ", ".join(GAMEHUB_COLUMNS)

    assert validate_game_csv_text(build_csv(VALID_ROW, header=header)) == []


@pytest.mark.parametrize(
    "column, value, message",
    [
        ("app_id", "abc", "'abc' must be a positive integer"),
        ("app_id", "-5", "'-5' must be a positive integer"),
        ("app_id", "0", "'0' must be a positive integer"),
        ("release_date", "21/08/2012", "'21/08/2012' must be a valid date with the format YYYY-MM-DD"),
        ("release_date", "2012-13-01", "'2012-13-01' must be a valid date with the format YYYY-MM-DD"),
        ("release_date", "2012-8-21", "'2012-8-21' must be a valid date with the format YYYY-MM-DD"),
        ("price", "free", "'free' must be a non-negative number"),
        ("price", "-1.5", "'-1.5' must be a non-negative number"),
        ("price", "nan", "'nan' must be a non-negative number"),
        ("windows", "maybe", "'maybe' must be a boolean (true/false)"),
        ("mac", "2", "'2' must be a boolean (true/false)"),
        ("linux", "si", "'si' must be a boolean (true/false)"),
        ("metacritic_score", "101", "'101' must be an integer between 0 and 100"),
        ("metacritic_score", "8.5", "'8.5' must be an integer between 0 and 100"),
        ("positive_reviews", "-3", "'-3' must be a non-negative integer"),
        ("negative_reviews", "many", "'many' must be a non-negative integer"),
    ],
)
def test_invalid_values_are_reported_with_line_and_column(column, value, message):
    values = dict(zip(GAMEHUB_COLUMNS, next(csv.reader([VALID_ROW]))))
    values[column] = value
    row = ",".join(f'"{v}"' for v in values.values())

    errors = validate_game_csv_text(build_csv(row), "games.csv")

    assert errors == [f"games.csv, line 2, column '{column}': {message}"]


@pytest.mark.parametrize("column", MANDATORY_COLUMNS)
def test_empty_mandatory_values_are_reported(column):
    values = dict(zip(MANDATORY_COLUMNS, "10,Counter-Strike,2000-11-01,9.99,true,false,false,Valve,Action".split(",")))
    values[column] = ""

    errors = validate_game_csv_text(build_csv(",".join(values.values()), header=MANDATORY_HEADER), "games.csv")

    assert errors == [f"games.csv, line 2, column '{column}': this mandatory value is empty"]


def test_rows_with_wrong_number_of_values_are_reported():
    errors = validate_game_csv_text(build_csv("10,Counter-Strike", header=MANDATORY_HEADER), "games.csv")

    assert errors == ["games.csv, line 2: expected 9 values but found 2"]


def test_duplicated_app_ids_are_reported():
    errors = validate_game_csv_text(build_csv(VALID_ROW, VALID_ROW), "games.csv")

    assert errors == ["games.csv, line 3, column 'app_id': '730' is duplicated (already used on line 2)"]


def test_blank_lines_between_games_are_ignored():
    assert validate_game_csv_text(build_csv(VALID_ROW, "", SECOND_VALID_ROW)) == []


def test_error_list_is_capped_for_very_broken_files():
    rows = [f"{i},Game {i},not-a-date,9.99,true,false,false,Valve,Action" for i in range(1, 100)]

    errors = validate_game_csv_text(build_csv(*rows, header=MANDATORY_HEADER), "games.csv")

    assert len(errors) == MAX_ERRORS + 1
    assert errors[-1].startswith("games.csv: too many errors, validation stopped")


def test_validate_game_csv_file_reads_from_disk(tmp_path):
    valid = tmp_path / "games.csv"
    valid.write_text(build_csv(VALID_ROW), encoding="utf-8")
    invalid = tmp_path / "broken.csv"
    invalid.write_text(build_csv(header="app_id,name"), encoding="utf-8")

    assert validate_game_csv_file(str(valid)) == []
    assert validate_game_csv_file(str(invalid))[0].startswith("broken.csv: missing mandatory columns:")
