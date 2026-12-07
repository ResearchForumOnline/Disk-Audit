# Disk Audit

Disk Audit is a small read-only Python tool for counting files and logical bytes in a directory you select. It reports aggregate numbers as JSON; it does not delete files or list their names in the normal report. No third-party Python packages are required.

```sh
python disk_audit.py /path/to/directory
python -m unittest test_disk_audit.py
```

It skips symbolic links, Windows reparse points and entries on another reported device. `logical_bytes` counts each file entry; `unique_bytes` counts hard-linked files once when stable inode identifiers are available. `inode_unavailable` reports cases where deduplication may be incomplete. Reported bytes are logical file lengths, not physical allocation or guaranteed recoverable space.

A nonzero error count returns exit code 1; an invalid root returns 2. Permission changes, unstable filesystem identifiers, concurrent file changes and replaced entries can make a scan incomplete. This utility is not a security boundary and does not make cleanup decisions.

Created from a fresh review of local inventory-script needs, with AI assistance. MIT-licensed; see [LICENSE](LICENSE).
