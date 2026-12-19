"""Nonrefundable campaign holds. Use a single private database across all runs."""
import argparse
import json
import os
from pathlib import Path
import re
from contextlib import closing
import sqlite3
import time

LIMIT_CENTS = 1000


def initialize(path):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('create table holds(id text primary key, cents integer not null, at real not null)')


def allowance(path, name=None, cents=None):
    if path.is_symlink() or path.stat().st_mode & 0o077:
        raise ValueError('Use an owner-only database')
    if name is not None and (not re.fullmatch('[a-z0-9][a-z0-9_-]{0,80}', name)
                             or type(cents) is not int or not 1 <= cents <= LIMIT_CENTS):
        raise ValueError('Invalid reservation')
    db = sqlite3.connect(path.resolve().as_uri()+'?mode=rw', uri=True, timeout=5)
    try:
        with db:
            db.execute('begin immediate')
            rows = db.execute('select id,cents from holds order by at').fetchall()
            if any(type(n) is not int or n <= 0 for _, n in rows):
                raise ValueError('Invalid hold')
            used = sum(n for _, n in rows)
            if used > LIMIT_CENTS or name is not None and used + cents > LIMIT_CENTS:
                raise ValueError('Qualification allowance exhausted')
            if name is not None:
                db.execute('insert into holds values(?,?,?)', (name, cents, time.time()))
                used += cents
                rows.append((name, cents))
            return dict(limitCents=LIMIT_CENTS, holds=dict(rows), remainingCents=LIMIT_CENTS-used)
    finally:
        db.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database', type=Path)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument('--initialize', action='store_true')
    actions.add_argument('--reserve', nargs=2, metavar=('RUN', 'CENTS'))
    args = parser.parse_args()
    if args.initialize:
        initialize(args.database)
    request = (args.reserve[0], int(args.reserve[1])) if args.reserve else ()
    print(json.dumps(allowance(args.database, *request), indent=2))
