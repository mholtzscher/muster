#!/bin/sh
set -eu

cd "$(dirname "$0")/../.."
unset BLOOD_DB BLOOD_DAEMON
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM

failed=0
check() {
    name=$1
    shift
    root=$tmp/$name
    mkdir -p "$root/pkg" "$root/examples/settings-cli" "$root/.blood"
    cp ./*.blood package.lock "$root/"
    cp -R pkg/settings "$root/pkg/"
    cp -R .blood/pkgs "$root/.blood/"
    cp examples/settings-cli/package.blood "$root/examples/settings-cli/"
    cp "fixtures/settings-invalid/$name.txt" "$root/examples/settings-cli/main.blood"
    if (cd "$root" && blood --no-color check examples/settings-cli/main.blood) >"$root/log" 2>&1; then
        echo "$name: unexpectedly compiled" >&2
        failed=1
        return
    fi
    for pattern do
        if ! grep -Eq "$pattern" "$root/log"; then
            echo "$name: missing diagnostic /$pattern/" >&2
            cat "$root/log" >&2
            failed=1
            return
        fi
    done
}

check duplicate "flat field collision 'a_b': a_b and a[.]b"
check negative "flag collision '--no-cache': cache and no_cache"
check unsupported 'count: .*expected str, bool, u64'
check computed 'count: .*expected a literal default' 'computed default'
check missing 'count: expected a literal default; default is missing'
check child 'child: .*nested settings struct requires @derive'
check cycle 'recursive settings schema|holds itself by value, so its size is infinite'
check cli "cache: the long name 'cache' is already used on this command"
check cli-negative "cache: \`alias\` 'no-cache' is already used on this command"
exit "$failed"
