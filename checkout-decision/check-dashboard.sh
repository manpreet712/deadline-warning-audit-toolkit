#!/bin/bash
set -eu
exec python3 -B /opt/checkout/checkout.py verify dashboard
