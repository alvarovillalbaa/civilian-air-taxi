"""Strict compact records and immutable source admission;stdlib only."""
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent; OWNER = HERE.parents[1]
VERSION = 'ae02/pack-load-history/1.0.0'


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('duplicate JSON key: '+key)
        result[key] = value
    return result


def pack(value):
    if isinstance(value, Q):
        return {'$q': str(value)}
    if isinstance(value, dict):
        return {k: pack(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [pack(v) for v in value]
    return value


def unpack(value):
    if isinstance(value, dict):
        if set(value) == {'$q'}:
            return Q(value['$q'])
        return {k: unpack(v) for k, v in value.items()}
    if isinstance(value, list):
        return [unpack(v) for v in value]
    return value


def load(path):
    def invalid(value):
        raise ValueError('nonfinite JSON: '+value)
    return unpack(json.loads(Path(path).read_bytes(), object_pairs_hook=pairs, parse_constant=invalid))


def encoded(value):
    return (json.dumps(pack(value), sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(encoded(value)).hexdigest()


def write(path, value):
    raw = encoded(value)
    if len(raw) > 4194304:
        raise ValueError('4MiB record cap')
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)


def checked(expected):
    if sha(HERE/'freeze.json') != expected:
        raise ValueError('external freeze mismatch')
    for base, files in ((HERE, load(HERE/'freeze.json')['files_sha256']), (OWNER, load(HERE/'source-binding.json')['owner_files'])):
        for name, digest_value in files.items():
            path = base/name
            if Path(name).is_absolute() or '..' in Path(name).parts or not path.resolve().is_relative_to(base):
                raise ValueError('unconfined source')
            if sha(path) != digest_value:
                raise ValueError('changed bound source: '+name)
    return load(HERE/'protocol.json')
