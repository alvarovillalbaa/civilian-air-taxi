"""Strict portable records and in-place predecessor bindings."""
from fractions import Fraction as Q
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
VERSION = 'ae02/continuous-pack-loss/1.0.0'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    def unique(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError('duplicate JSON key')
            out[key] = value
        return out
    return json.loads(Path(path).read_bytes(), object_pairs_hook=unique,
                      parse_constant=lambda v: (_ for _ in ()).throw(ValueError(v)))


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def digest(value):
    return hashlib.sha256(encoded(value)).hexdigest()


def write(path, value):
    raw = encoded(value)
    assert len(raw) <= 12582912
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)


def module(label, path):
    spec = importlib.util.spec_from_file_location(label, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def inherited():
    return module('_cpl_parent_solver', OWNER/'successors/continuous-pack-v1/solver.py')


def checked(pin):
    assert sha(HERE/'freeze.json') == pin
    for base, bindings in [(HERE, load(HERE/'freeze.json')['files_sha256']),
                           (OWNER, load(HERE/'source-binding.json')['owner_files'])]:
        for name, digest_value in bindings.items():
            path = base/name
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            assert not path.is_symlink() and path.resolve().is_relative_to(base) and sha(path) == digest_value, name
    return load(HERE/'protocol.json')
