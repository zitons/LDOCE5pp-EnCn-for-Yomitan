"""Build the distribution Hoshi database from a staging SQLite database."""

import argparse
from contextlib import closing
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile

from build_tld_audio_db import SCHEMA


KEEP = ('ode2024', 'cepd18', 'lpd3', 'webster', 'vocab', 'collins')
PLACEHOLDERS = ','.join('?' for _ in KEEP)
SQLITE_SIDECAR_SUFFIXES = ('-wal', '-shm', '-journal')


def readonly(path):
    return closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=600))


def source_counts(db, table='android'):
    counts = dict(db.execute(
        f'SELECT source, COUNT(*) FROM {table} WHERE source IN ({PLACEHOLDERS}) GROUP BY source', KEEP
    ))
    missing = set(KEEP) - counts.keys()
    if missing:
        raise ValueError(f'Staging database lacks audio for: {", ".join(sorted(missing))}')
    return counts


def compact(source, candidate):
    with closing(sqlite3.connect(candidate.as_uri(), uri=True)) as target:
        target.executescript(SCHEMA)
        target.executescript('DROP INDEX expr_idx; DROP INDEX src_idx; DROP INDEX file_idx;')
        target.execute('ATTACH DATABASE ? AS staging', (source.as_uri() + '?mode=ro',))
        with target:
            # Both copies must read the same snapshot of staging.
            target.execute('BEGIN')
            counts = source_counts(target, 'staging.android')
            target.execute(
                'INSERT INTO android (file, source, data) '
                f'SELECT file, source, data FROM staging.android WHERE source IN ({PLACEHOLDERS})', KEEP,
            )
            target.execute(
                'INSERT INTO entries (id, expression, reading, source, speaker, display, file) '
                'SELECT id, expression, reading, source, speaker, display, file '
                f'FROM staging.entries WHERE source IN ({PLACEHOLDERS}) ORDER BY id', KEEP,
            )
            target.execute('CREATE INDEX expr_idx ON entries(expression)')
            target.execute('CREATE INDEX file_idx ON android(file)')
            source_counts(target, 'entries')
            missing_blobs = target.execute(
                'SELECT EXISTS(SELECT 1 FROM entries AS e WHERE NOT EXISTS ('
                'SELECT 1 FROM android AS a WHERE a.file = e.file AND a.source = e.source))'
            ).fetchone()[0]
            if missing_blobs:
                raise ValueError('The staging database has entries without matching audio')
        if target.execute('PRAGMA main.quick_check').fetchall() != [('ok',)]:
            raise ValueError('The compact database failed SQLite quick_check')
        entries = target.execute('SELECT COUNT(*) FROM entries').fetchone()[0]
    print(f'Built {entries:,} entries and {sum(counts.values()):,} recordings')


def sqlite_sidecars(path):
    for suffix in SQLITE_SIDECAR_SUFFIXES:
        sidecar = path.with_name(path.name + suffix)
        if sidecar.is_symlink() or sidecar.exists():
            yield sidecar


def offline_signature(path):
    if next(sqlite_sidecars(path), None) is not None:
        raise ValueError('Close applications and finish SQLite writes before replacing the staging database')
    stamp = path.stat()
    return stamp.st_ino, stamp.st_size, stamp.st_mtime_ns


def prepare_replacement(path):
    # Let SQLite checkpoint any WAL and remove stale sidecars before copying.
    with closing(sqlite3.connect(path.as_uri() + '?mode=rw', uri=True, timeout=0)) as db:
        if db.execute('PRAGMA journal_mode=DELETE').fetchone() != ('delete',):
            raise ValueError('Close other SQLite connections before replacing the staging database')
    return offline_signature(path)


def require_no_sidecars(output):
    sidecar = next(sqlite_sidecars(output), None)
    if sidecar is not None:
        raise FileExistsError(f'SQLite sidecar already exists at {sidecar}. Choose a fresh output path')


def publish_new(candidate, output):
    require_no_sidecars(output)
    if os.name == 'nt':
        # Windows rename refuses an existing destination, including on exFAT.
        os.rename(candidate, output)
        return
    # POSIX rename would overwrite an existing file. Reserve the name first.
    with output.open('xb'):
        pass
    try:
        require_no_sidecars(output)
        os.replace(candidate, output)
    except BaseException:
        output.unlink(missing_ok=True)
        raise


def replace_database(source, candidate, signature):
    if offline_signature(source) != signature:
        raise ValueError('The staging database changed while the compact copy was being built')
    backup = source.with_name(f'{source.stem}.backup-{candidate.parent.name}{source.suffix}')
    previous = candidate.with_name('previous.db')
    shutil.copyfile(source, previous)
    with previous.open('r+b') as file:
        os.fsync(file.fileno())
    if offline_signature(source) != signature:
        raise ValueError('The staging database changed while its backup was being copied')
    publish_new(previous, backup)
    os.replace(candidate, source)
    print(f'Replaced {source}. Previous database at {backup}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=Path('yomitan_audio/tld.db'),
                        help='Staging SQLite database')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--output', type=Path, help='Publish the compact copy at a new path')
    mode.add_argument('--apply', action='store_true', help='Replace an offline staging database and keep its backup')
    mode.add_argument('--dry-run', action='store_true', help='List source counts without writing a database')
    args = parser.parse_args()
    source = args.db.resolve()
    try:
        if not args.output and not args.apply:
            with readonly(source) as db:
                for name, count in source_counts(db).items():
                    print(f'{name}: {count:,} recordings')
            return
        output = source if args.apply else args.output.absolute()
        if not args.apply:
            if output.exists() or output.is_symlink():
                raise FileExistsError(output)
            require_no_sidecars(output)
        signature = prepare_replacement(source) if args.apply else None
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='compact-', dir=output.parent) as scratch:
            candidate = Path(scratch) / 'audio.db'
            compact(source, candidate)
            if args.apply:
                replace_database(source, candidate, signature)
            else:
                publish_new(candidate, output)
                print(f'Saved {output}')
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f'Audio compaction failed: {error}\n')


if __name__ == '__main__':
    main()
