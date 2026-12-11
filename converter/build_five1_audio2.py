"""Build the five 5-in-1 pronunciation sources in a Hoshi SQLite database."""

import argparse
from collections import defaultdict
from contextlib import closing
import multiprocessing as mp
from pathlib import Path
from queue import Empty
import re
import shutil
import sqlite3
import subprocess
import tempfile

from mdict_utils.reader import MDX

from build_tld_audio_db import SCHEMA
from fast_mdd import FastMDD


SOURCES = ('webster', 'cepd18', 'lpd3', 'vocab', 'collins')
AUDIO_REF = re.compile(r"""sound://([^"'>\s]+?\.spx)""", re.I)
OPUS = ['-c:a', 'libopus', '-b:a', '24k', '-compression_level', '0', '-ac', '1', '-ar', '48000']
BATCH = 40


def classify(path):
    path = path.replace('\\', '/').lower()
    name = path.rsplit('/', 1)[-1]
    if 'cepd18' in path:
        source = 'cepd18'
    elif 'lpd3' in path:
        source = 'lpd3'
    elif re.fullmatch(r'\d+\.spx', name):
        return 'collins', None, name
    elif name.endswith('_vd.spx'):
        source = 'vocab'
    else:
        source = 'webster'
    uk = '_uk.' in path or '/uk_' in path or name.startswith('uk') or '_uk_' in path
    return source, 'UK' if uk else 'US', name


def load_items(mdx, only):
    items = defaultdict(dict)
    for key, body in MDX(str(mdx)).items():
        expression = key.decode('utf-8').strip()
        if not expression:
            continue
        for path in AUDIO_REF.findall(body.decode('utf-8')):
            source, speaker, name = classify(path)
            if only is None or source == only:
                items[source, name][expression, speaker] = None
    return items


def transcode(ffmpeg, pending):
    command = [ffmpeg, '-nostdin', '-v', 'error', '-y']
    for _, _, src, _ in pending:
        command.extend(['-i', str(src)])
    for i, (_, _, _, dst) in enumerate(pending):
        command.extend(['-map', f'{i}:a', *OPUS, str(dst)])
    result = subprocess.run(command, capture_output=True)
    if result.returncode:
        for source, name, src, dst in pending:
            result = subprocess.run(
                [ffmpeg, '-nostdin', '-v', 'error', '-y', '-i', str(src), *OPUS, str(dst)],
                capture_output=True,
            )
            if result.returncode:
                error = result.stderr.decode(errors='replace').strip()
                raise RuntimeError(f'{source}/{name}: ffmpeg exited {result.returncode}: {error}')


def worker(mdd, ffmpeg, jobs, results):
    archive = FastMDD(str(mdd))
    missing = 0
    for start in range(0, len(jobs), BATCH):
        pending = []
        with tempfile.TemporaryDirectory(prefix='five1-audio-') as temp:
            directory = Path(temp)
            for i, (source, name) in enumerate(jobs[start:start + BATCH]):
                raw = archive.get(name)
                if not raw:
                    missing += 1
                    continue
                src = directory / f'{i}.spx'
                src.write_bytes(raw)
                pending.append((source, name, src, src.with_suffix('.opus')))
            if pending:
                transcode(ffmpeg, pending)
            for source, name, _, dst in pending:
                blob = dst.read_bytes()
                if not blob.startswith(b'OggS'):
                    raise RuntimeError(f'{source}/{name}: ffmpeg did not produce Ogg Opus')
                results.put((source, name.removesuffix('.spx') + '.opus', blob))
    results.put(missing)


def publish_batch(db, recordings, entries):
    with db:
        db.execute('BEGIN IMMEDIATE')
        fresh = {
            (source, file) for source, file, _ in recordings
            if db.execute('SELECT 1 FROM android WHERE source = ? AND file = ? LIMIT 1',
                          (source, file)).fetchone() is None
        }
        db.executemany('INSERT INTO android (source, file, data) VALUES (?, ?, ?)',
                       (row for row in recordings if row[:2] in fresh))
        db.executemany('INSERT INTO entries (source, file, expression, speaker) VALUES (?, ?, ?, ?)',
                       (row for row in entries if row[:2] in fresh))


def build_audio(db, mdd, ffmpeg, items, jobs, worker_count):
    spawn = mp.get_context('spawn')
    results = spawn.Queue(maxsize=400)
    count = min(worker_count, len(jobs))
    processes = [spawn.Process(target=worker, args=(mdd, ffmpeg, jobs[i::count], results))
                 for i in range(count)]
    recordings, entries = [], []
    done = missing = finished = 0
    try:
        for process in processes:
            process.start()
        while finished < count:
            try:
                result = results.get(timeout=1)
            except Empty:
                if any(process.exitcode not in (None, 0) for process in processes):
                    raise RuntimeError('A pronunciation worker exited before completing its input')
                if all(process.exitcode is not None for process in processes):
                    raise RuntimeError('Workers exited without reporting completion')
                continue
            if isinstance(result, int):
                finished += 1
                missing += result
                continue
            source, file, blob = result
            recordings.append(result)
            key = (source, file.removesuffix('.opus') + '.spx')
            entries.extend((source, file, expression, speaker) for expression, speaker in items[key])
            done += 1
            if len(recordings) == 500:
                publish_batch(db, recordings, entries)
                recordings.clear()
                entries.clear()
            if done % 5000 == 0:
                print(f'Encoded {done:,} / {len(jobs):,} recordings', flush=True)
        for process in processes:
            process.join()
            if process.exitcode:
                raise RuntimeError(f'Pronunciation worker exited with status {process.exitcode}')
        if recordings:
            publish_batch(db, recordings, entries)
    finally:
        for process in processes:
            if process.is_alive():
                process.terminate()
            if process.pid is not None:
                process.join()
        results.close()
    return done, missing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path, help='Directory containing Sound.mdx and Sound.mdd')
    parser.add_argument('--db', required=True, type=Path, help='Staging SQLite database')
    parser.add_argument('--ffmpeg', default='ffmpeg', help='ffmpeg executable with libopus support')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--apply', action='store_true', help='Write to the staging database')
    mode.add_argument('--dry-run', action='store_true', help='Read the MDX and report candidate recordings')
    parser.add_argument('--workers', type=int, default=6)
    parser.add_argument('--limit', type=int, default=0)
    parser.add_argument('--only', choices=SOURCES)
    args = parser.parse_args()
    if args.workers < 1 or args.limit < 0:
        parser.error('--workers must be positive and --limit must be nonnegative')
    mdx, mdd = (args.source / name for name in ('Sound.mdx', 'Sound.mdd'))
    try:
        for path in (mdx, mdd):
            if not path.is_file():
                raise FileNotFoundError(path)
        items = load_items(mdx, args.only)
        if not items:
            raise RuntimeError('The selected source contains no pronunciation references')
        print(f'Selected {len(items):,} unique audio files', flush=True)
        if not args.apply:
            return
        ffmpeg = shutil.which(args.ffmpeg)
        if ffmpeg is None:
            raise FileNotFoundError(f'ffmpeg executable: {args.ffmpeg}')
        args.db.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(args.db, timeout=900)) as db:
            db.executescript(SCHEMA)
            have = {(source, file) for source, file in db.execute('SELECT source, file FROM android')}
            jobs = [(source, name) for source, name in items
                    if (source, name.removesuffix('.spx') + '.opus') not in have]
            already_present = len(items) - len(jobs)
            if args.limit:
                jobs = jobs[:args.limit]
            if not jobs:
                print('Selected recordings already exist in the staging database')
                return
            done, missing = build_audio(db, mdd, ffmpeg, items, jobs, args.workers)
            if not done and not already_present:
                raise RuntimeError(f'No recordings found in {mdd} for the selected entries')
            print(f'Processed {done:,} recordings. Missing MDD files: {missing:,}')
    except (OSError, RuntimeError, sqlite3.Error) as error:
        parser.exit(1, f'Audio build failed: {error}\n')


if __name__ == '__main__':
    main()
