"""Regression tests for the staging, transcode, and replacement workflow."""

from contextlib import closing
import io
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

from mdict_utils.writer import MDICT_OBJ, MDictWriter

from rebuild_compact import offline_signature, publish_new, replace_database


HERE = Path(__file__).resolve().parent


def write_dictionary(path, values, is_mdd=False):
    records = []
    for index, (key, value) in enumerate(values.items()):
        part = path.with_name(f'{path.name}-{index}.data')
        part.write_bytes(value)
        records.append({'key': key, 'path': str(part), 'pos': 0, 'size': len(value) + int(not is_mdd)})
    try:
        with path.open('wb') as stream:
            MDictWriter(records, 'Fixture', 'Audio build test', is_mdd=is_mdd).write(stream)
    finally:
        for record in records:
            handle = MDICT_OBJ.pop(record['path'], None)
            if handle is not None:
                handle.close()


def call(name, *args, check=True):
    result = subprocess.run([sys.executable, str(HERE / name), *map(str, args)],
                            capture_output=True, text=True, encoding='utf-8')
    if check and result.returncode:
        raise AssertionError(result.stdout + result.stderr)
    return result


class AudioBuildTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('ffmpeg'), 'ffmpeg is required')
    def test_six_sources_from_scratch_and_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = ('four.spx', 'uk_four_CEPD18.spx', 'uk_four_LPD3.spx', 'four_VD.spx', '123.spx')
            links = ''.join(f'<a href="sound://{name}">Audio</a>' for name in (*files, 'absent.spx'))
            write_dictionary(root / 'Sound.mdx', {'four': links.encode()})
            sample = io.BytesIO()
            with wave.open(sample, 'wb') as audio:
                audio.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
                audio.writeframes(b'\0\0' * 1600)
            write_dictionary(root / 'Sound.mdd', {'\\' + name: sample.getvalue() for name in files}, True)
            staging = root / 'staging.db'
            output = root / 'compact.db'
            args = ('--source', root, '--db', staging)
            call('build_five1_audio2.py', *args, '--dry-run')
            self.assertFalse(staging.exists())
            first = call('build_five1_audio2.py', *args, '--apply', '--workers', '2')
            self.assertIn('Processed 5 recordings. Missing MDD files: 1', first.stdout)
            retry = call('build_five1_audio2.py', *args, '--apply', '--workers', '2')
            self.assertIn('Processed 0 recordings. Missing MDD files: 1', retry.stdout)
            with closing(sqlite3.connect(staging)) as db:
                opus = db.execute("SELECT data FROM android WHERE source='webster'").fetchone()[0]
                self.assertTrue(opus.startswith(b'OggS'))
            write_dictionary(root / 'Oxford Dictionary of English 2024.mdx',
                             {'four': b'<a href="four_gb_3.opus">Audio</a>'})
            write_dictionary(root / 'Oxford Dictionary of English 2024.1.mdd',
                             {'\\four_gb_3.opus': opus}, True)
            call('build_ode_audio.py', '--ode', root, '--out', staging)
            call('rebuild_compact.py', '--db', staging, '--output', output)
            subprocess.run([sys.executable, '-S', str(HERE / 'validate_audio_db.py'),
                            '--db', str(output), '--words', 'four'],
                           check=True, capture_output=True)
            with closing(sqlite3.connect(output)) as db:
                self.assertEqual(db.execute('SELECT count(*), count(distinct source) FROM entries').fetchone(),
                                 (6, 6))
                self.assertEqual(db.execute('SELECT count(*) FROM android').fetchone(), (6,))
                self.assertEqual(db.execute("SELECT speaker FROM entries WHERE source='collins'").fetchone(),
                                 (None,))
            failed = call('rebuild_compact.py', '--db', staging, '--output', output, check=False)
            self.assertNotEqual(failed.returncode, 0)
            call('rebuild_compact.py', '--db', staging, '--apply')
            self.assertEqual(len(list(root.glob('staging.backup-*.db'))), 1)
            with closing(sqlite3.connect(staging)) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM android').fetchone(), (6,))

    @unittest.skipUnless(shutil.which('ffmpeg'), 'ffmpeg is required')
    def test_fresh_build_with_only_missing_clips_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_dictionary(root / 'Sound.mdx', {'four': b'<a href="sound://absent.spx">Audio</a>'})
            write_dictionary(root / 'Sound.mdd', {'\\four.spx': b'unreferenced audio'}, True)
            result = call('build_five1_audio2.py', '--source', root, '--db', root / 'staging.db',
                          '--apply', '--workers', '1', check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('No recordings found', result.stderr)

    @unittest.skipUnless(shutil.which('ffmpeg'), 'ffmpeg is required')
    def test_worker_failure_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            staging = root / 'staging.db'
            write_dictionary(root / 'Sound.mdx', {'four': b'<a href="sound://four.spx">Audio</a>'})
            write_dictionary(root / 'Sound.mdd', {'\\four.spx': b'invalid audio'}, True)
            result = call('build_five1_audio2.py', '--source', root, '--db', staging,
                          '--apply', '--workers', '1', check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('ffmpeg exited', result.stderr)
            with closing(sqlite3.connect(staging)) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM android').fetchone(), (0,))

    def test_publish_without_hard_links_preserves_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            candidate, output = root / 'candidate.db', root / 'output.db'
            candidate.write_bytes(b'candidate')
            output.write_bytes(b'existing')
            with patch('rebuild_compact.os.link', side_effect=OSError('unsupported')):
                with self.assertRaises(FileExistsError):
                    publish_new(candidate, output)
                self.assertEqual(output.read_bytes(), b'existing')
                self.assertEqual(candidate.read_bytes(), b'candidate')
                output.unlink()
                publish_new(candidate, output)
            self.assertEqual(output.read_bytes(), b'candidate')

    def test_failed_final_replace_preserves_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = root / 'tld.db'
            original.write_bytes(b'original')
            scratch = root / 'work'
            scratch.mkdir()
            candidate = scratch / 'audio.db'
            candidate.write_bytes(b'candidate')
            signature = offline_signature(original)
            real_replace = os.replace

            def fail_final_replace(src, dst):
                if dst == original:
                    raise PermissionError('locked')
                return real_replace(src, dst)

            with (patch('rebuild_compact.os.replace', side_effect=fail_final_replace),
                  patch('rebuild_compact.os.link', side_effect=OSError('unsupported'))):
                with self.assertRaises(PermissionError):
                    replace_database(original, candidate, signature)
            self.assertEqual(original.read_bytes(), b'original')
            self.assertEqual((root / 'tld.backup-work.db').read_bytes(), b'original')

    def test_output_rejects_each_sqlite_sidecar_before_copy_and_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            candidate, output = root / 'candidate.db', root / 'output.db'
            candidate.write_bytes(b'compact candidate')
            for suffix in ('-wal', '-shm', '-journal'):
                with self.subTest(suffix=suffix):
                    sidecar = output.with_name(output.name + suffix)
                    sidecar.write_bytes(b'stale data')
                    result = call('rebuild_compact.py', '--db', root / 'absent.db',
                                  '--output', output, check=False)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('Choose a fresh output path', result.stderr)
                    with self.assertRaisesRegex(FileExistsError, 'Choose a fresh output path'):
                        publish_new(candidate, output)
                    self.assertFalse(output.exists())
                    self.assertEqual(candidate.read_bytes(), b'compact candidate')
                    self.assertEqual(sidecar.read_bytes(), b'stale data')
                    sidecar.unlink()

    def test_failed_publish_releases_reserved_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            candidate, output = root / 'candidate.db', root / 'output.db'
            candidate.write_bytes(b'candidate')
            with (patch('rebuild_compact.os.name', 'posix'),
                  patch('rebuild_compact.os.replace', side_effect=PermissionError('locked'))):
                with self.assertRaises(PermissionError):
                    publish_new(candidate, output)
            self.assertFalse(output.exists())
            self.assertEqual(candidate.read_bytes(), b'candidate')


if __name__ == '__main__':
    unittest.main()
