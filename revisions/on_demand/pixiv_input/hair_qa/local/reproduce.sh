#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p first
bash -x run.sh 2>commands.log
python evaluate.py >report.log
cp report.log reverse.json weights.json reverse-depth.npy first/
bash -x local.sh 2>local-commands.log
python evaluate.py >final.log
