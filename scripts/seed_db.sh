#!/usr/bin/env bash
# Seed the SQLite database with sample syllabuses, units, activities, students.
set -euo pipefail
cd "$(dirname "$0")/.."
exec poetry run python -m src.database.seed
