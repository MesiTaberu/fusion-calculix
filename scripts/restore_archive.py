"""Verify archived CAD or restore selected GitHub release files to a new folder."""
from pathlib import Path
import argparse
import csv
import hashlib
import shutil
import tarfile

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / 'docs' / 'archive'


def verify(path, digest):
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
            raise ValueError(f'SHA256 mismatch: {path}')


def check_cad():
    with (INDEX / 'cad.csv').open(encoding='utf8') as stream:
        for row in csv.DictReader(stream):
            verify(ROOT / row['path'], row['sha256'])
    with (INDEX / 'jobs.csv').open(encoding='utf8') as stream:
        for row in csv.DictReader(stream):
            verify(ROOT / row['geometry'], row['geometry_sha256'])


def restore(source, target):
    import zstandard
    manifest = (INDEX / 'SHA256SUMS.txt').read_text().splitlines()
    files = []
    for line in manifest:
        digest, name = line.split('  ')
        path = source / name
        if path.is_file():
            verify(path, digest)
            files.append(path)
    if not files:
        raise ValueError('No matching release files')
    target.mkdir(parents=True, exist_ok=False)
    for path in files:
        if path.suffix != '.zst':
            shutil.copyfile(path, target / path.name)
            continue
        with path.open('rb') as fh, zstandard.ZstdDecompressor().stream_reader(fh) as reader:
            with tarfile.open(fileobj=reader, mode='r|') as archive:
                for entry in archive:
                    if not entry.isfile():
                        raise ValueError(entry.name)
                    archive.extract(entry, target, filter='data')
    print(f'{len(files)} verified assets restored to {target}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path)
    parser.add_argument('--target', type=Path)
    args = parser.parse_args()
    check_cad()
    print('CAD and calculation inputs verified')
    if args.source or args.target:
        if not (args.source and args.target):
            parser.error('Specify both --source and --target')
        restore(args.source, args.target)
