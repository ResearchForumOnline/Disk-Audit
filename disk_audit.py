#!/usr/bin/env python3
"""Count file bytes in an explicitly selected tree, without changing files.

SPDX-License-Identifier: MIT
Copyright (c) 2026 Shafaet Brady Hussain
"""
import argparse
import json
import os
import stat
from pathlib import Path


def is_link_or_reparse(st):
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, 'st_file_attributes', 0) & 0x400)


def scan(root):
    """Return totals; skip symlinks, reparse points, other volumes and errors.

    logical_bytes counts each file entry. unique_bytes deduplicates hard links
    when the platform provides nonzero inode numbers. These are logical file
    sizes, not physical disk allocation or space recoverable by deletion.
    """
    root = Path(root)
    root_stat = root.lstat()
    if is_link_or_reparse(root_stat) or not stat.S_ISDIR(root_stat.st_mode):
        raise ValueError('root must be an existing non-link directory')
    counts = dict(files=0, directories=0, logical_bytes=0, unique_bytes=0,
                  skipped_links=0, skipped_volumes=0, errors=0,
                  inode_unavailable=0)
    seen = set()
    pending = [root]
    while pending:
        folder = pending.pop()
        counts['directories'] += 1
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    try:
                        info = os.stat(entry.path, follow_symlinks=False)
                        if is_link_or_reparse(info):
                            counts['skipped_links'] += 1
                        elif info.st_dev != root_stat.st_dev:
                            counts['skipped_volumes'] += 1
                        elif stat.S_ISDIR(info.st_mode):
                            pending.append(Path(entry.path))
                        elif stat.S_ISREG(info.st_mode):
                            counts['files'] += 1
                            counts['logical_bytes'] += info.st_size
                            if info.st_ino == 0:
                                counts['inode_unavailable'] += 1
                                counts['unique_bytes'] += info.st_size
                            else:
                                identity = (info.st_dev, info.st_ino)
                                if identity not in seen:
                                    counts['unique_bytes'] += info.st_size
                                    seen.add(identity)
                    except OSError:
                        counts['errors'] += 1
        except OSError:
            counts['errors'] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description='Read-only, aggregate tree-size report')
    parser.add_argument('directory', help='directory to examine; symbolic-link roots are refused')
    args = parser.parse_args()
    try:
        result = scan(args.directory)
    except (OSError, ValueError) as exc:
        parser.exit(2, f'Cannot scan selected directory: {exc}\n')
    print(json.dumps(result, indent=2))
    if result['errors']:
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
