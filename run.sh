#!/bin/bash

PYTHONPATH=src uv run uvicorn poseidon.main:app --reload