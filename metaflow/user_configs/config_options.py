import importlib
import json
import os
from collections.abc import Mapping
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from metaflow._vendor import click
from metaflow.debug import debug

from .config_parameters import ConfigValue
from ..exception import MetaflowException, MetaflowInternalError
from ..packaging_sys import MetaflowCodeContent
from ..parameters import DeployTimeField, ParameterContext, current_flow
from ..util import get_username


_CONVERT_PREFIX = "@!c!@:"
_DEFAULT_PREFIX = "@!d!@:"
_NO_FILE = "@!n!@:"

_CONVERTED_DEFAULT = _CONVERT_PREFIX + _DEFAULT_PREFIX
_CONVERTED_NO_FILE = _CONVERT_PREFIX + _NO_FILE
_CONVERTED_DEFAULT_NO_FILE = _CONVERTED_DEFAULT + _NO_FILE


def _load_config_values(info_file: Optional[str] = None) -> Optional[Dict[Any, Any]]:
    pass


class ConvertPath(click.Path):
    name = "ConvertPath"

    def convert(self, value, param, ctx):
        if isinstance(value, str) and value.startswith(_CONVERT_PREFIX):
            return value
        is_default = False
        if value and value.startswith(_DEFAULT_PREFIX):
            is_default = True
            value = value[len(_DEFAULT_PREFIX) :]
        value = super().convert(value, param, ctx)
        return self.convert_value(value, is_default)

    @staticmethod
    def mark_as_default(value):
        if value is None:
            return None
        return _DEFAULT_PREFIX + str(value)

    @staticmethod
    def convert_value(value, is_default):
        default_str = _DEFAULT_PREFIX if is_default else ""
        if value is None:
            return None
        try:
            with open(value, "r", encoding="utf-8") as f:
                content = f.read()
        except OSError:
            return _CONVERT_PREFIX + default_str + _NO_FILE + value
        return _CONVERT_PREFIX + default_str + content


class ConvertDictOrStr(click.ParamType):
    name = "ConvertDictOrStr"

    def convert(self, value, param, ctx):
        is_default = False
        if isinstance(value, str):
            if value.startswith(_CONVERT_PREFIX):
                return value
            if value.startswith(_DEFAULT_PREFIX):
                is_default = True
                value = value[len(_DEFAULT_PREFIX) :]

        return self.convert_value(value, is_default)

    @staticmethod
    def convert_value(value, is_default):
        default_str = _DEFAULT_PREFIX if is_default else ""
        if value is None:
            return None

        if isinstance(value, dict):
            return _CONVERT_PREFIX + default_str + json.dumps(value)

        if value.startswith(_CONVERT_PREFIX):
            return value

        return _CONVERT_PREFIX + default_str + value

    @staticmethod
    def mark_as_default(value):
        if value is None:
            return None
        if isinstance(value, dict):
            return _DEFAULT_PREFIX + json.dumps(value)
        return _DEFAULT_PREFIX + str(value)


class MultipleTuple(click.Tuple):
    # Small wrapper around a click.Tuple to allow the environment variable for
    # configurations to be a JSON string. Otherwise the default behavior is splitting
    # by whitespace which is totally not what we want
    # You can now pass multiple configuration options through an environment variable
    # using something like:
    # METAFLOW_FLOW_CONFIG_VALUE='{"config1": {"key0": "value0"}, "config2": {"key1": "value1"}}'
    # or METAFLOW_FLOW_CONFIG='{"config1": "file1", "config2": "file2"}'

    def split_envvar_value(self, rv):
        loaded = json.loads(rv)
        return list(
            item if isinstance(item, str) else json.dumps(item)
            for pair in loaded.items()
            for item in pair
        )


class ConfigInput:
    # ConfigInput is an internal class responsible for processing all the --config and
    # --config-value options.
    # It gathers information from the --local-config-file (to figure out
    # where options are stored) and is also responsible for processing any `--config` or
    # `--config-value` options. Note that the process_configs function will be called
    # *twice* (once for the configs and another for the config-values). This makes
    # this function a little bit more tricky. We need to wait for both calls before
    # being able to process anything.

    # It will then store this information in the flow spec for use later in processing.
    # It is stored in the flow spec to avoid being global to support the Runner.

    loaded_configs = None  # type: Optional[Dict[str, Dict[Any, Any]]]
    config_file = None  # type: Optional[str]

    def __init__(
        self,
        req_configs: List[str],
        defaults: Dict[str, Tuple[Union[str, Dict[Any, Any]], bool]],
        parsers: Dict[str, Tuple[Union[str, Callable[[str], Dict[Any, Any]]], bool]],
    ):
        self._req_configs = set(req_configs)
        self._defaults = defaults
        self._parsers = parsers
        self._path_values = None
        self._value_values = None

    @staticmethod
    def make_key_name(name: str) -> str:
        # Special mark to indicate that the configuration value is not content or a file
        # name but a value that should be read in the config file (effectively where
        # the value has already been materialized).
        return "kv." + name

    @classmethod
    def set_config_file(cls, config_file: str):
        cls.config_file = config_file

    @classmethod
    def get_config(cls, config_name: str) -> Optional[Dict[Any, Any]]:
        pass

    def process_configs(
        self,
        flow_name: str,
        param_name: str,
        param_value: Dict[str, Optional[str]],
        quiet: bool,
        datastore: str,
        click_obj: Optional[Any] = None,
    ):
        pass

    def process_configs_click(self, ctx, param, value):
        pass

    def __str__(self):
        return repr(self)

    def __repr__(self):
        return "ConfigInput"

    @staticmethod
    def _call_parser(parser, val, is_plain):
        if isinstance(parser, str):
            if len(parser) and parser[0] == ".":
                parser = "metaflow" + parser
            path, func = parser.rsplit(".", 1)
            try:
                func_module = importlib.import_module(path)
            except ImportError as e:
                raise ValueError("Cannot locate parser %s" % parser) from e
            parser = getattr(func_module, func, None)
            if parser is None or not callable(parser):
                raise ValueError(
                    "Parser %s is either not part of %s or not a callable"
                    % (func, path)
                )
        return_value = parser(val)
        if not is_plain and not isinstance(return_value, Mapping):
            raise ValueError(
                "Parser %s returned a value that is not a mapping (got type %s): %s"
                % (str(parser), type(return_value), return_value)
            )
        return return_value


class LocalFileInput(click.Path):
    # Small wrapper around click.Path to set the value from which to read configuration
    # values. This is set immediately upon processing the --local-config-file
    # option and will therefore then be available when processing any of the other
    # --config options (which will call ConfigInput.process_configs)
    name = "LocalFileInput"

    def convert(self, value, param, ctx):
        v = super().convert(value, param, ctx)
        ConfigInput.set_config_file(value)
        return v

    def __str__(self):
        return repr(self)

    def __repr__(self):
        return "LocalFileInput"


def config_options_with_config_input(cmd):
    help_strs = []
    required_names = []
    defaults = {}
    config_seen = set()
    parsers = {}
    flow_cls = getattr(current_flow, "flow_cls", None)
    if flow_cls is None:
        return cmd, None

    parameters = [p for _, p in flow_cls._get_parameters() if p.IS_CONFIG_PARAMETER]
    # List all the configuration options
    for arg in parameters[::-1]:
        kwargs = arg.option_kwargs(False)
        if arg.name in config_seen:
            msg = (
                "Multiple configurations use the same name '%s'. Please change the "
                "names of some of your configurations" % arg.name
            )
            raise MetaflowException(msg)
        config_seen.add(arg.name)
        if kwargs["required"]:
            required_names.append(arg.name)

        defaults[arg.name] = (
            arg.kwargs.get("default", None),
            arg._default_is_file,
        )
        help_strs.append("  - %s: %s" % (arg.name, kwargs.get("help", "")))
        parsers[arg.name] = (arg.parser, arg.kwargs["plain"])

    if not config_seen:
        # No configurations -- don't add anything; we set it to False so that it
        # can be checked whether or not we called this.
        return cmd, False

    help_str = (
        "Configuration options for the flow. "
        "Multiple configurations can be specified. Cannot be used with resume."
    )
    help_str = "\n\n".join([help_str] + help_strs)
    config_input = ConfigInput(required_names, defaults, parsers)
    cb_func = config_input.process_configs_click

    cmd.params.insert(
        0,
        click.Option(
            ["--config-value", "config_value"],
            nargs=2,
            multiple=True,
            type=MultipleTuple([click.Choice(config_seen), ConvertDictOrStr()]),
            callback=cb_func,
            help=help_str,
            envvar="METAFLOW_FLOW_CONFIG_VALUE",
            show_default=False,
            default=[
                (
                    k,
                    (
                        ConvertDictOrStr.mark_as_default(v[0])
                        if not callable(v[0]) and not v[1]
                        else None
                    ),
                )
                for k, v in defaults.items()
            ],
            required=False,
        ),
    )
    cmd.params.insert(
        0,
        click.Option(
            ["--config", "config"],
            nargs=2,
            multiple=True,
            type=MultipleTuple([click.Choice(config_seen), ConvertPath()]),
            callback=cb_func,
            help=help_str,
            envvar="METAFLOW_FLOW_CONFIG",
            show_default=False,
            default=[
                (
                    k,
                    (
                        ConvertPath.mark_as_default(v[0])
                        if not callable(v[0]) and v[1]
                        else None
                    ),
                )
                for k, v in defaults.items()
            ],
            required=False,
        ),
    )
    return cmd, config_input


def config_options(cmd):
    cmd, _ = config_options_with_config_input(cmd)
    return cmd
