"""FR-A3: the lock files agree with the pyproject.toml files, and this environment
was installed from them (docs/plans/infra-lock-file.md).

A dependency added or narrowed in a pyproject.toml without rerunning ``scripts/lock.sh``
fails here, in CI and in the Docker ``test`` container. So does a laptop venv that was
not updated after the lock moved. Offline: nothing is resolved, only compared."""
import importlib.metadata as md
import re
import tomllib
from pathlib import Path

import pytest
from packaging.markers import Marker
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

REPO = Path(__file__).resolve().parents[2]
LOCKS = REPO / "requirements"
PYPROJECTS = (REPO / "ml" / "pyproject.toml", REPO / "services" / "demo" / "pyproject.toml")
OURS = {"shortfall-ml", "shortfall-demo"}

PIN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([^\s;\\]+)\s*(?:;\s*([^\\]+?))?\s*\\?$")


def read_lock(name):
    """{package: (version, marker or None)} from a uv-compiled, hashed lock file."""
    pins = {}
    for line in (LOCKS / name).read_text().splitlines():
        m = PIN.match(line)
        if m:
            pins[canonicalize_name(m[1])] = (m[2], m[3])
    assert pins, f"no pins read from {name}"
    return pins


def declared(extras):
    """The requirements of both packages: runtime ones, plus their dev extras if asked."""
    reqs = []
    for path in PYPROJECTS:
        project = tomllib.loads(path.read_text())["project"]
        reqs += project["dependencies"]
        if extras:
            reqs += project.get("optional-dependencies", {}).get("dev", [])
    return [r for r in map(Requirement, reqs) if canonicalize_name(r.name) not in OURS]


@pytest.mark.parametrize("lock, extras", [("dev.lock", True), ("runtime.lock", False)])
def test_every_declared_dependency_is_locked_within_its_range(lock, extras):
    pins = read_lock(lock)
    missing = [str(r) for r in declared(extras) if canonicalize_name(r.name) not in pins]
    outside = [f"{r} (locked {pins[canonicalize_name(r.name)][0]})" for r in declared(extras)
               if canonicalize_name(r.name) in pins
               and not r.specifier.contains(pins[canonicalize_name(r.name)][0], prereleases=True)]
    assert not missing and not outside, (
        f"{lock} disagrees with the pyproject.toml files; run scripts/lock.sh. "
        f"Not locked: {missing}. Locked outside the declared range: {outside}")


def test_the_runtime_lock_is_a_subset_of_the_dev_lock_at_the_same_versions():
    dev, runtime = read_lock("dev.lock"), read_lock("runtime.lock")
    differ = {n: (v, dev.get(n, ("absent",))[0]) for n, (v, _) in runtime.items()
              if dev.get(n, (None,))[0] != v}
    assert not differ, f"runtime.lock vs dev.lock (runtime, dev): {differ}; run scripts/lock.sh"


def test_this_environment_matches_the_dev_lock():
    """The venv, CI or container running these tests has the locked versions."""
    wrong = {}
    for name, (version, marker) in read_lock("dev.lock").items():
        if marker and not Marker(marker).evaluate():
            continue
        try:
            installed = md.version(name)
        except md.PackageNotFoundError:
            installed = "not installed"
        if installed != version:
            wrong[name] = (installed, version)
    assert not wrong, (f"installed vs locked: {wrong}. Update with "
                       "`pip install --require-hashes -r requirements/dev.lock`")
