import os

from metaflow._vendor import click

from metaflow.extension_support.cmd import process_cmds, resolve_cmds
from metaflow.plugins.datastores.local_storage import LocalStorage
from metaflow.metaflow_config import DATASTORE_LOCAL_DIR, CONTACT_INFO
from metaflow.metaflow_version import get_version

from .util import echo_always
import metaflow.tracing as tracing


@click.group()
@tracing.cli("cli/main")
def main():
    pass


@main.command(help="Show all available commands.")
@click.pass_context
def help(ctx):
    pass


@main.command(help="Show flows accessible from the current working tree.")
def status():
    pass


CMDS_DESC = [
    ("configure", ".configure_cmd.cli"),
    ("tutorials", ".tutorials_cmd.cli"),
    ("develop", ".develop.cli"),
    ("code", ".code.cli"),
]

process_cmds(globals())


@click.command(
    cls=click.CommandCollection,
    sources=[main] + resolve_cmds(),
    invoke_without_command=True,
)
@click.pass_context
def start(ctx):
    global echo
    echo = echo_always

    import metaflow

    version = get_version()
    echo("Metaflow ", fg="magenta", bold=True, nl=False)

    if ctx.invoked_subcommand is None:
        echo("(%s): " % version, fg="magenta", bold=False, nl=False)
    else:
        echo("(%s)\n" % version, fg="magenta", bold=False)

    if ctx.invoked_subcommand is None:
        echo("More AI, less engineering\n", fg="magenta")

        lnk_sz = max(len(lnk) for lnk in CONTACT_INFO.values()) + 1
        for what, lnk in CONTACT_INFO.items():
            echo("%s%s" % (lnk, " " * (lnk_sz - len(lnk))), fg="cyan", nl=False)
            echo("- %s" % what)
        echo("")

        print(ctx.get_help())


if __name__ == "__main__":
    start()
