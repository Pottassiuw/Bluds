#!/bin/bash
# usage: sandbox.sh WORKTREE SECONDS [--proxy SOCKET] -- COMMAND...
# Limits come from a transient systemd scope, isolation from bubblewrap. Neither needs root.
set -euo pipefail
work=$(realpath "$1"); seconds=$2; shift 2
proxy=(); if [ "$1" = --proxy ]; then proxy=(--ro-bind "$2" /run/proxy.sock); shift 2; fi
shift
# The host runs git on this worktree later, so a Run must not be able to change git's own files.
git=(); if [ -e "$work/.git" ] && [ -z "${UNSAFE_GIT:-}" ]; then git=(--ro-bind "$work/.git" "$work/.git"); fi
etc=(); for f in ld.so.cache ssl ca-certificates passwd group; do [ -e /etc/$f ] && etc+=(--ro-bind /etc/$f /etc/$f); done
exec systemd-run --user --quiet --pipe --wait --collect \
  -p MemoryMax=${MEMORY:-512M} -p MemorySwapMax=0 -p TasksMax=${TASKS:-64} -p CPUQuota=200% -p RuntimeMaxSec=$seconds \
  /usr/bin/bwrap --unshare-all --die-with-parent --new-session --clearenv --cap-drop ALL \
  --unshare-user --disable-userns --hostname run \
  --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/bin /sbin --symlink usr/lib /lib --symlink usr/lib /lib64 \
  "${etc[@]}" --proc /proc --dev /dev --tmpfs /tmp \
  --bind "$work" "$work" "${git[@]}" "${proxy[@]}" --chdir "$work" \
  --setenv PATH /usr/bin --setenv HOME /tmp --setenv LANG C.UTF-8 "$@"
