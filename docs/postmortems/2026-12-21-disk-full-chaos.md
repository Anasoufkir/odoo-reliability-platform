# Post-mortem: the disk-full chaos scenario filled the shared VPS to 100 %

- **Date:** 2026-12-21
- **Authors:** Anas Oufkir
- **Status:** reviewed
- **Severity:** SEV3 (demo VPS, other services exposed)

Blameless: the goal is to improve the system, not to find a culprit.

## Summary

`make chaos-disk-full` filled the root filesystem of the VPS to 100 %. The
scenario relied on the ext4 root reserve to keep space for root services, but
this filesystem has none. The start failed with the disk still full; the
filler was removed by hand about 5 minutes later. The scenario now stops at a
margin free for every user.

## Impact

- Duration: from the start (14:55:46) to the manual cleanup (about 15:01).
- The VPS also hosts other services; they were checked afterwards and were
  still running.
- Data loss: none observed.
- The disk-full measurement of the chaos benchmark is invalid and must be
  redone.

## Timeline (UTC)

| Time | Event | Source |
|---|---|---|
| 14:55:46 | `make chaos-disk-full` | operator |
| ~14:56 | play ends with `failed=1`; `df -h /` shows 72G used of 72G, 0 available | operator |
| ~15:01 | filler `/var/lib/postgresql/chaos-fill` removed by hand | operator |
| ~15:05 | fix `40252ed` pushed | git |

## Root cause

The filler wrote, as the `postgres` user, every block available to non-root
users, on the assumption that the 5 % ext4 root reserve would stay free for
sshd, journald and the stop command. On this VPS `Used` equalled `Size`
(72G / 72G): there was no usable reserve, so the disk was full for root too.
The next write of the chaos log failed and, under `set -e`, aborted the
start, leaving the disk full.

## Detection

Manual, by the operator reading the play recap and `df`.

## Resolution

Filler removed by hand. `chaos/disk-full.sh` now leaves 3 % of the
filesystem (at least 1 GiB) free for every user, refuses to start when that
margin is not available, and a failed log write can no longer abort a start
or a stop.

## What went well / what went badly / where we were lucky

- Well: the scenario was run with the operator watching; cleanup was quick.
- Badly: a safety assumption (root reserve) was not checked before filling a
  shared machine.
- Lucky: the other services on the VPS survived the full disk.

## Actions

| Action | Type (prevent / detect / mitigate) | Owner | Due | Ticket |
|---|---|---|---|---|
| Stop the filler at a margin free for every user (`40252ed`) | prevent | Anas | 2026-12-21 | done |
| Redo the disk-full measurement with the new script | detect | Anas | | |
