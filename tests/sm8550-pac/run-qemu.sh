#!/usr/bin/env bash
set -euo pipefail

source_dir=$(cd -- "$(dirname -- "$0")" && pwd)
test_build=$(mktemp -d -t sm8550-pac.XXXXXXXX)
trap 'rm -f -- "$test_build/IsolationTest.o" "$test_build/IsolationTest.elf"; rmdir -- "$test_build"' EXIT

aarch64-linux-gnu-as -march=armv8.3-a -I "$source_dir" \
    -o "$test_build/IsolationTest.o" "$source_dir/IsolationTest.S"
aarch64-linux-gnu-ld -T "$source_dir/IsolationTest.ld" \
    -o "$test_build/IsolationTest.elf" "$test_build/IsolationTest.o"

run_fixture() {
    timeout 12s qemu-system-aarch64 -M virt -cpu "$1" -nodefaults -m 64M \
        -display none -serial none -monitor none \
        -semihosting-config enable=on,target=native -kernel "$test_build/IsolationTest.elf"
}

run_fixture max,pauth-impdef=off
if unsupported_result=$(run_fixture max,pauth=off 2>&1); then
    printf '%s\n' 'PAC fixture accepted a CPU with PAC disabled' >&2
    exit 1
fi
grep -Fxq 'FAIL: CPU requires address and generic PAC' <<< "$unsupported_result"
printf '%s\n' 'PASS: a CPU without PAC is rejected before loading keys'
