#!/usr/bin/env python3
"""Read-only privileged labwc identity observer; JSONL on stdout only.

Run from the owner's terminal with sudo. No system settings or files are changed.
Redirect stdout as the ordinary user to the ignored run storage. Stop with Ctrl-C.
"""
import argparse
import json
import os
from pathlib import Path
import time

from diagnosis import is_file_code, cached_sha


def snapshot(pid):
    process = Path('/proc') / str(pid)
    if (process / 'comm').read_text().strip() != 'labwc':
        raise RuntimeError('target is not labwc')
    executable = (process / 'exe').resolve(strict=True)
    maps = (process / 'maps').read_text()
    hashes = {str(executable): cached_sha(process / 'exe')}
    for line in maps.splitlines():
        fields = line.split(maxsplit=5)
        if len(fields) != 6 or not fields[5].startswith('/'):
            continue
        name = fields[5]
        if name.endswith(' (deleted)'):
            if is_file_code(fields[1], name):
                raise RuntimeError('deleted code mapping')
            continue
        path = Path(name)
        if not path.is_file():
            continue
        info = path.stat()
        major, minor = (int(part, 16) for part in fields[3].split(':'))
        if (info.st_ino, os.major(info.st_dev), os.minor(info.st_dev)) != (int(fields[4]), major, minor):
            raise RuntimeError(f'mapped file replaced: {name}')
        value = cached_sha(path)
        if name in hashes and hashes[name] != value:
            raise RuntimeError('running executable differs from installed file')
        hashes[name] = value
    return dict(pid=pid, observerPid=os.getpid(), compositor=str(executable), maps=maps, hashes=hashes,
                startTime=(process / 'stat').read_text().rsplit(')', 1)[1].split()[19],
                monoNs=time.monotonic_ns())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pid', type=int)
    args = parser.parse_args()
    try:
        while True:
            print(json.dumps(snapshot(args.pid)), flush=True)
            time.sleep(1)
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
