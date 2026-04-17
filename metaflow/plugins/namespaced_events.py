from collections import namedtuple
import functools
import re

from metaflow.metaflow_config import NAMESPACED_EVENTS_PREFIX
from metaflow.util import is_stringish

ParsedEvent = namedtuple(
    "ParsedEvent",
    ["full_name", "project", "branch", "logical_name", "is_namespaced"],
)


def namespaced_event_name(event_name):
    """
    Creates a project-namespaced event name based on @project settings.

    Use this to automatically prefix event names with your @project
    namespace, ensuring events are isolated per project and branch.

    The resolved name follows the format:
        mfns.<project>.<branch>.<event_name>

    If no @project decorator is present, resolves to:
        mfns.<event_name>

    Parameters
    ----------
    event_name : str
        The logical event name (e.g., 'data_ready')

    Returns
    -------
    Callable[..., str]
        A callable that returns the fully namespaced event name (str) when invoked

    Examples
    --------
    With @trigger decorator:

        ```
        from metaflow import namespaced_event_name, project

        @project(name="foo")
        @trigger(event=namespaced_event_name('data_ready'))
        class MyFlow(FlowSpec):
            ...

        @project(name="foo")
        @trigger(event={'name': namespaced_event_name('data_ready'), 'parameters': {'x': 'y'}})
        class MyFlow(FlowSpec):
        ```

    With ArgoEvent:

        ```
        from metaflow import namespaced_event_name
        from metaflow.integrations import ArgoEvent

        ArgoEvent(namespaced_event_name('data_ready')).publish()
        ```
    """
    pass


def _make_namespaced_event_name(logical_name, project=None, branch=None):
    """
    Construct a namespaced event name from components.

    Parameters
    ----------
    logical_name : str
        The base event name
    project : str, optional
        Project name from @project decorator
    branch : str, optional
        Branch name from @project decorator

    Returns
    -------
    str
        Namespaced event name in format mfns.<project>.<branch>.<logical_name>
        or mfns.<logical_name> if no project/branch
    """
    pass
