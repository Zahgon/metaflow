import re
from .exception import MetaflowException
from .util import all_equal


class LintWarn(MetaflowException):
    headline = "Validity checker found an issue"


class FlowLinter(object):
    def __init__(self):
        self.require_static_graph = True
        self.require_fundamentals = True
        self.require_acyclicity = True
        self.require_non_nested_foreach = False
        self._checks = []

    def _decorate(self, setting, f):
        pass

    def ensure_static_graph(self, f):
        pass

    def ensure_fundamentals(self, f):
        pass

    def ensure_acyclicity(self, f):
        pass

    def ensure_non_nested_foreach(self, f):
        pass

    def check(self, f):
        self._checks.append(f)
        f.attrs = []
        return f

    def run_checks(self, graph, **kwargs):
        for check in self._checks:
            if any(getattr(self, attr) or kwargs.get(attr) for attr in check.attrs):
                check(graph)


linter = FlowLinter()


@linter.ensure_fundamentals
@linter.check
def check_reserved_words(graph):
    pass


@linter.ensure_fundamentals
@linter.check
def check_basic_steps(graph):
    pass


@linter.ensure_static_graph
@linter.check
def check_that_end_is_end(graph):
    pass


@linter.ensure_fundamentals
@linter.check
def check_step_names(graph):
    pass


@linter.ensure_fundamentals
@linter.check
def check_num_args(graph):
    pass


@linter.ensure_static_graph
@linter.check
def check_static_transitions(graph):
    pass


@linter.ensure_static_graph
@linter.check
def check_valid_transitions(graph):
    pass


@linter.ensure_static_graph
@linter.check
def check_unknown_transitions(graph):
    pass


@linter.ensure_acyclicity
@linter.ensure_static_graph
@linter.check
def check_for_acyclicity(graph):
    pass


@linter.ensure_static_graph
@linter.check
def check_for_orphans(graph):
    pass


@linter.ensure_static_graph
@linter.check
def check_split_join_balance(graph):
    pass


@linter.ensure_static_graph
@linter.check
def check_switch_splits(graph):
    """Check conditional split constraints"""
    pass


@linter.ensure_static_graph
@linter.check
def check_empty_foreaches(graph):
    pass


@linter.ensure_static_graph
@linter.check
def check_parallel_step_after_next(graph):
    pass


@linter.ensure_static_graph
@linter.check
def check_join_followed_by_parallel_step(graph):
    pass


@linter.ensure_static_graph
@linter.check
def check_parallel_foreach_calls_parallel_step(graph):
    pass


@linter.ensure_non_nested_foreach
@linter.check
def check_nested_foreach(graph):
    pass


@linter.ensure_static_graph
@linter.check
def check_ambiguous_joins(graph):
    pass
