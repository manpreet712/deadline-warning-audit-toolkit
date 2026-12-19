#!/bin/bash
set -eu
cd /opt/dwa
exec python3 -B lab.py verify challenge
