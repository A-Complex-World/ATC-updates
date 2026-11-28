"""Build the immutable public snapshot; no GitHub credentials required."""
import hashlib
import json
from pathlib import Path
import re
import urllib.request

REPOSITORY = 'A-Complex-World/ATC-updates'
NAME = re.compile(r'Around-the-Clock-([0-9]+\.[0-9]+\.[0-9]+)-([0-9]+)-([a-f0-9]{16})-Apple-Silicon\.dmg')
LIMIT = 768 * 1024 * 1024


def validate(entries, manifest):
    seen = set()
    for entry in entries:
        if set(entry) != {'name', 'url', 'sha256'}:
            raise ValueError('Unexpected artifact metadata')
        name, checksum = entry['name'], entry['sha256']
        match = NAME.fullmatch(name)
        if not match or name in seen or not re.fullmatch('[a-f0-9]{64}', checksum):
            raise ValueError('Invalid or duplicate artifact')
        version, build, prefix = match.groups()
        expected = f'https://github.com/{REPOSITORY}/releases/download/v{version}-build{build}/{name}'
        if entry['url'] != expected or prefix != checksum[:16]:
            raise ValueError('Unexpected artifact origin or checksum')
        seen.add(name)
    current = manifest['downloadURL'].removeprefix('https://atc-updates.d0mains.xyz/releases/')
    if not any(e['name'] == current and e['sha256'] == manifest['sha256'] for e in entries):
        raise ValueError('Current release missing from inventory')


def fetch(root):
    entries = json.loads((root / 'artifacts.json').read_text())
    manifest = json.loads((root / 'public/latest.json').read_text())
    validate(entries, manifest)
    destination = root / 'public/releases'
    destination.mkdir(parents=True, exist_ok=True)
    for entry in entries:
        target = destination / entry['name']
        temporary = target.with_suffix('.part')
        digest, size = hashlib.sha256(), 0
        try:
            with urllib.request.urlopen(entry['url'], timeout=120) as response, temporary.open('wb') as out:
                for chunk in iter(lambda: response.read(1024 * 1024), b''):
                    size += len(chunk)
                    if size > LIMIT:
                        raise ValueError('Artifact exceeds download limit')
                    digest.update(chunk)
                    out.write(chunk)
            if not size or digest.hexdigest() != entry['sha256']:
                raise ValueError('Artifact checksum mismatch: ' + entry['name'])
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)


if __name__ == '__main__':
    fetch(Path('.'))
