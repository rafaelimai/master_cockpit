#!/usr/bin/env python3
"""Executes llama-server using the model selected by Master Cockpit."""
import os
import shlex
import sys

binary = os.environ.get("LLAMA_SERVER_BIN", "/usr/local/bin/llama-server")
model = os.environ.get("LLAMA_MODEL_PATH")
if not model:
    print("LLAMA_MODEL_PATH is required", file=sys.stderr)
    raise SystemExit(2)
args = [binary, "--model", model]
args.extend(shlex.split(os.environ.get("LLAMA_RUNTIME_ARGS", "")))
os.execv(binary, args)
