#!/bin/sh
set -eu
cd "$(dirname "$0")"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
ulimit -c 0
mkdir "$t/src"
cp test.cpp boundary.cpp "$t/"
for test in test boundary; do
  c++ -std=c++11 -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all "$test.cpp" -o "$t/test"
  "$t/test"
  echo "PASS clean $test"
done
sed 's/sizeof(buf)-1/sizeof(buf)/' src/protocol.h >"$t/src/protocol.h"
c++ -std=c++11 -O0 "$t/test.cpp" -o "$t/old"
"$t/old"
echo 'REFUTED initial test detects the capacity error'
c++ -std=c++11 -fsanitize=undefined -fno-sanitize-recover=all "$t/boundary.cpp" -o "$t/bad"
if "$t/bad" 2>"$t/log"; then exit 1; fi
grep -o 'index 32 out of bounds' "$t/log"
sed 's/PONG R1/PONG X1/' src/protocol.h >"$t/src/protocol.h"
c++ -std=c++11 "$t/boundary.cpp" -o "$t/wrong"
if "$t/wrong" 2>"$t/reply"; then exit 1; fi
grep -q 'expected == line' "$t/reply"
echo 'PASS both injected errors detected'
