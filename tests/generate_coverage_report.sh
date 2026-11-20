#!/usr/bin/env bash
# Run a Code Coverage Report using coverage.py

coverage erase
coverage run --branch --source=src --omit='*/tests/*' -m pytest src/tests
coverage report -m
coverage html
