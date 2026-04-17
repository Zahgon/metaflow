import bz2
import concurrent.futures
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time
import platform
from urllib.error import URLError
from urllib.request import urlopen
from metaflow.metaflow_config import DATASTORE_LOCAL_DIR, CONDA_USE_FAST_INIT
from metaflow.packaging_sys import MetaflowCodeContent, ContentType
from metaflow.plugins import DATASTORES
from metaflow.plugins.pypi.utils import MICROMAMBA_MIRROR_URL, MICROMAMBA_URL
from metaflow.util import which
from urllib.request import Request
import warnings

from . import MAGIC_FILE, _datastore_packageroot

FAST_INIT_BIN_URL = "https://fast-flow-init.outerbounds.sh/{platform}/latest"

# Bootstraps a valid conda virtual environment composed of conda and pypi packages


def timer(func):
    pass


if __name__ == "__main__":

    def run_cmd(cmd, stdin_str=None):
        result = subprocess.run(
            cmd,
            shell=True,
            input=stdin_str,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if result.returncode != 0:
            print(f"Bootstrap failed while executing: {cmd}")
            print("Stdout:", result.stdout)
            print("Stderr:", result.stderr)
            sys.exit(1)

    @timer
    def install_fast_initializer(architecture):
        pass

    @timer
    def install_micromamba(architecture):
        pass

    @timer
    def download_conda_packages(storage, packages, dest_dir):
        pass

    @timer
    def download_pypi_packages(storage, packages, dest_dir):
        pass

    @timer
    def create_conda_environment(prefix, conda_pkgs_dir):
        pass

    @timer
    def install_pypi_packages(prefix, pypi_pkgs_dir):
        pass

    @timer
    def setup_environment(
        architecture, storage, env, prefix, conda_pkgs_dir, pypi_pkgs_dir
    ):
        pass

    @timer
    def fast_setup_environment(architecture, storage, env, prefix, pkgs_dir):
        pass

    if len(sys.argv) != 4:
        print("Usage: bootstrap.py <flow_name> <id> <datastore_type>")
        sys.exit(1)

    try:
        _, flow_name, id_, datastore_type = sys.argv

        system = platform.system().lower()
        arch_machine = platform.machine().lower()

        if system == "darwin" and arch_machine == "arm64":
            architecture = "osx-arm64"
        elif system == "darwin":
            architecture = "osx-64"
        elif system == "linux" and arch_machine == "aarch64":
            architecture = "linux-aarch64"
        else:
            # default fallback
            architecture = "linux-64"

        prefix = os.path.join(os.getcwd(), architecture, id_)
        pkgs_dir = os.path.join(os.getcwd(), ".pkgs")
        conda_pkgs_dir = os.path.join(pkgs_dir, "conda")
        pypi_pkgs_dir = os.path.join(pkgs_dir, "pypi")
        manifest_dir = os.path.join(os.getcwd(), DATASTORE_LOCAL_DIR, flow_name)

        datastores = [d for d in DATASTORES if d.TYPE == datastore_type]
        if not datastores:
            print(f"No datastore found for type: {datastore_type}")
            sys.exit(1)

        storage = datastores[0](
            _datastore_packageroot(datastores[0], lambda *args, **kwargs: None)
        )

        # Move MAGIC_FILE inside local datastore.
        os.makedirs(manifest_dir, exist_ok=True)
        path_to_manifest = MetaflowCodeContent.get_filename(
            MAGIC_FILE, ContentType.OTHER_CONTENT
        )
        if path_to_manifest is None:
            raise RuntimeError(f"Cannot find {MAGIC_FILE} in the package")
        shutil.move(
            path_to_manifest,
            os.path.join(manifest_dir, MAGIC_FILE),
        )
        with open(os.path.join(manifest_dir, MAGIC_FILE)) as f:
            env = json.load(f)[id_][architecture]

        if CONDA_USE_FAST_INIT:
            fast_setup_environment(architecture, storage, env, prefix, pkgs_dir)
        else:
            setup_environment(
                architecture, storage, env, prefix, conda_pkgs_dir, pypi_pkgs_dir
            )

    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)
