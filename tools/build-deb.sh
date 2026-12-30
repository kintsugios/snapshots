#!/usr/bin/env bash
# Builds the kintsugios-snapshots .deb into build/ (or the directory given
# as $1). Builds right here when debhelper is installed, otherwise in an
# ubuntu:26.04 container (needs Docker).
set -euo pipefail

SRC="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$(mkdir -p "${1:-$SRC/build}" && cd "${1:-$SRC/build}" && pwd)"

build() {   # $1 = source tree, $2 = output directory
    local tmp
    tmp="$(mktemp -d)"
    # Build a copy, so no debian/ leftovers stay in the checkout.
    # dpkg-buildpackage puts the .deb next to the tree, into $tmp.
    mkdir "$tmp/src"
    tar -C "$1" --exclude=./build --exclude=./.git -cf - . | tar -C "$tmp/src" -xf -
    # -A -d: only the arch "all" package, which needs no compiler
    (cd "$tmp/src" && dpkg-buildpackage -A -d -us -uc >&2)
    cp "$tmp"/kintsugios-snapshots_*_all.deb "$2/"
    rm -rf "$tmp"
}

if [[ "${INSIDE_CONTAINER:-}" == 1 ]] || command -v dh >/dev/null; then
    if ! command -v dh >/dev/null; then
        apt-get update -q >&2
        DEBIAN_FRONTEND=noninteractive apt-get install -y -q --no-install-recommends debhelper >&2
    fi
    build "$SRC" "$OUT"
else
    docker run --rm \
        -v "$SRC":/src:ro -v "$OUT":/out \
        -e INSIDE_CONTAINER=1 -e HOST_UID="$(id -u)" -e HOST_GID="$(id -g)" \
        ubuntu:26.04 \
        /bin/bash -c '/src/tools/build-deb.sh /out && chown "$HOST_UID:$HOST_GID" /out/*.deb'
fi
ls -1 "$OUT"/kintsugios-snapshots_*_all.deb
