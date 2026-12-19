#!/bin/bash
set -eu
cd /opt/caiaf
exec python3 -B lab.py verify coverage
