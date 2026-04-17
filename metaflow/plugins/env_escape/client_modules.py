import atexit
import importlib
import importlib.util
import itertools
import pickle
import re
import sys

from .consts import OP_CALLFUNC, OP_GETVAL, OP_SETVAL
from .client import Client
from .utils import get_canonical_name


def _clean_client(client):
    pass


class _WrappedModule(object):
    def __init__(self, loader, prefix, exports, client):
        self._loader = loader
        self._prefix = prefix
        self._client = client
        is_match = re.compile(
            r"^%s\.([a-zA-Z_][a-zA-Z0-9_]*)$" % prefix.replace(".", r"\.")  # noqa W605
        )
        self._exports = {}
        self._aliases = exports.get("aliases", [])
        for k in ("classes", "functions", "values"):
            result = []
            for item in exports.get(k, []):
                m = is_match.match(item)
                if m:
                    result.append(m.group(1))
            self._exports[k] = result
        result = []
        for item, _ in exports.get("exceptions", []):
            m = is_match.match(item)
            if m:
                result.append(m.group(1))
        self._exports["exceptions"] = result

    def __getattr__(self, name):
        if name == "__loader__":
            return self._loader
        if name == "__spec__":
            return importlib.util.spec_from_loader(self._prefix, self._loader)
        if name in ("__name__", "__package__"):
            return self._prefix
        if name in ("__file__", "__path__"):
            return self._client.name

        # Make the name canonical because the prefix is also canonical.
        name = get_canonical_name(self._prefix + "." + name, self._aliases)[
            len(self._prefix) + 1 :
        ]
        if name in self._exports["classes"] or name in self._exports["exceptions"]:
            # We load classes and exceptions lazily
            return self._client.get_local_class("%s.%s" % (self._prefix, name))
        elif name in self._exports["functions"]:
            # TODO: Grab doc back from the remote side like in _make_method
            def func(*args, **kwargs):
                return self._client.stub_request(
                    None, OP_CALLFUNC, "%s.%s" % (self._prefix, name), *args, **kwargs
                )

            func.__name__ = name
            func.__doc__ = "Unknown (TODO)"
            return func
        elif name in self._exports["values"]:
            return self._client.stub_request(
                None, OP_GETVAL, "%s.%s" % (self._prefix, name)
            )
        else:
            # Try to see if this is a submodule that we can load
            m = None
            try:
                submodule_name = ".".join([self._prefix, name])
                m = importlib.import_module(submodule_name)
            except ImportError:
                pass
            if m is None:
                raise AttributeError(
                    "module '%s' has no attribute '%s' -- contact the author of the "
                    "configuration if this is something "
                    "you expect to work (support may be added if it exists in the "
                    "original library)" % (self._prefix, name)
                )
            return m

    def __setattr__(self, name, value):
        if name in (
            "package",
            "__spec__",
            "_loader",
            "_prefix",
            "_client",
            "_exports",
            "_exception_classes",
            "_aliases",
        ):
            object.__setattr__(self, name, value)
            return
        if isinstance(value, _WrappedModule):
            # This is when a module sets itself as an attribute of another
            # module when loading
            object.__setattr__(self, name, value)
            return

        # Make the name canonical because the prefix is also canonical.
        name = get_canonical_name(self._prefix + "." + name, self._aliases)[
            len(self._prefix) + 1 :
        ]
        if name in self._exports["values"]:
            self._client.stub_request(
                None, OP_SETVAL, "%s.%s" % (self._prefix, name), value
            )
        elif name in self._exports["classes"] or name in self._exports["functions"]:
            raise ValueError
        else:
            raise AttributeError(name)


class ModuleImporter(object):
    """
    A custom import hook that proxies module imports to a different Python environment.

    This class implements the MetaPathFinder and Loader protocols (PEP 451) to enable
    "environment escape" - allowing the current Python process to import and use modules
    from a different Python interpreter with potentially different versions or packages.

    When a module is imported through this importer:
    1. A client spawns a server process in the target Python environment
    2. The module is loaded in the remote environment
    3. A _WrappedModule proxy is returned that forwards all operations (function calls,
       attribute access, etc.) to the remote environment via RPC
    4. Data is serialized/deserialized using pickle for cross-environment communication

    Args:
        python_executable: Path to the Python interpreter for the remote environment
        pythonpath: Python path to use in the remote environment
        max_pickle_version: Maximum pickle protocol version supported by remote interpreter
        config_dir: Directory containing configuration for the environment escape
        module_prefixes: List of module name prefixes to handle
    """

    def __init__(
        self,
        python_executable,
        pythonpath,
        max_pickle_version,
        config_dir,
        module_prefixes,
    ):
        self._module_prefixes = module_prefixes
        self._python_executable = python_executable
        self._pythonpath = pythonpath
        self._config_dir = config_dir
        self._client = None
        self._max_pickle_version = max_pickle_version
        self._handled_modules = None
        self._aliases = {}

    def find_spec(self, fullname, path=None, target=None):
        if self._handled_modules is not None:
            if get_canonical_name(fullname, self._aliases) in self._handled_modules:
                return importlib.util.spec_from_loader(fullname, self)
            return None
        if any([fullname.startswith(prefix) for prefix in self._module_prefixes]):
            # We potentially handle this
            return importlib.util.spec_from_loader(fullname, self)
        return None

    def create_module(self, spec):
        # Return the pre-created wrapped module for this spec
        pass

    def exec_module(self, module):
        # No initialization needed since the wrapped module returned by
        # create_module() is fully initialized
        pass

    def _initialize_client(self):
        pass


def create_modules(python_executable, pythonpath, max_pickle_version, path, prefixes):
    # This is an extra verification to make sure we are not trying to use the
    # environment escape for something that is in the system
    for prefix in prefixes:
        try:
            importlib.import_module(prefix)
        except ImportError:
            pass
        else:
            # pass
            raise RuntimeError(
                "Trying to override %s when module exists in system" % prefix
            )

    # The first version forces the use of the environment escape even if the module
    # exists in the system. This is useful for testing to make sure that the
    # environment escape is used. The second version is more production friendly and
    # will only use the environment escape if the module cannot be found

    # sys.meta_path.insert(0, ModuleImporter(python_path, path, prefixes))
    sys.meta_path.append(
        ModuleImporter(
            python_executable, pythonpath, max_pickle_version, path, prefixes
        )
    )
