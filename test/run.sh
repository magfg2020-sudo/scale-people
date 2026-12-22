#!/bin/bash
# Builds the zip and runs ops.py in both Blender versions.
cd "$(dirname "$0")/.."; Z=release/scale_people-1.0.0.zip
"/e/programs 3/blender.exe" --command extension build --source-dir scale_people --output-dir release 2>&1 | grep -i "created\|error"
for b in /e/blender42test/*/blender.exe "/e/programs 3/blender.exe"; do "$b" -b --factory-startup --python-exit-code 1 -P test/ops.py -- "$(cygpath -m "$PWD/$Z")" 2>&1 | grep -v "^Info\|^$" | tail -${1:-14}; done
