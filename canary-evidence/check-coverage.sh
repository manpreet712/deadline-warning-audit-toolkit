#!/bin/bash
set -eu
cd /opt/canary
exec python3 -B lab.py verify coverage
