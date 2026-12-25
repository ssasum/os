# Test plan - Home edition

## Levels

| Level | Question it answers | Command | Runs |
|---|---|---|---|
| Static | Are the source files valid and safe? | `make lint` | Every change |
| Image | Does the build contain what we expect? | `make test-image` | Every change |
| System | Does it boot, show a desktop and start secure? | `make test-vm` | Every change |
| Update | Can it update and go back without losing data? | `make test-update` | Every change |
| Usability | Can a Windows user manage unaided? | Manual, below | Each milestone |
| Hardware | Does it work on real laptops? | Manual, phase 4 | Each candidate |

A version is released only if the first four levels pass. There is no override in the pipeline.

## Phase 1 exit criteria

| ID | Criterion | Evidence |
|---|---|---|
| P1-01 | Boots to a graphical screen with no failed services | `test_boot.py` |
| P1-02 | SELinux, firewall and Secure Boot are active | `test_boot.py` (Secure Boot must not be skipped) |
| P1-03 | Update applies only on restart; files and settings survive | `test_update.py` |
| P1-04 | Rollback returns the exact previous version; files survive | `test_update.py` |
| P1-05 | An unsigned update is refused | Manual, below |
| P1-06 | Taskbar layout is correct on first login | Manual: `make run` |
| P1-07 | The five default apps appear within 15 minutes of going online | Manual: `make run` |
| P1-08 | Ten nightly builds in a row pass | Release workflow history |

**P1-05 steps:** in a VM running the published image, push an unsigned image to a separate
tag of the same repository, then run `sudo bootc switch ghcr.io/OWNER/hearth:unsigned-test`.
Expected: it fails with a signature error and `bootc status` is unchanged. Delete the tag after.

## Phase 2: ten everyday tasks

Give each to at least five Windows users who have not used Linux. No help, no hints.
Record completed or not, time taken and where they hesitated.

1. Finish first-time setup and join Wi-Fi
2. Find and open a web browser
3. Install a named app
4. Open, edit and save a Word document
5. Copy photos from a phone or USB stick
6. Print a page
7. Connect Bluetooth headphones
8. Change the wallpaper and text size
9. Set up a backup and restore one file
10. Install an update and restart

**Pass:** every task is completed by at least four of five people.

## Defect severity

| Severity | Meaning | Release? |
|---|---|---|
| 1 | Data loss, will not boot, security control off | Blocked |
| 2 | An everyday task cannot be done | Blocked |
| 3 | Works, but with a workaround | Allowed if documented |
| 4 | Cosmetic | Allowed |
