
# Emitter expects events obeying the following grammar:
# stream ::= STREAM-START document* STREAM-END
# document ::= DOCUMENT-START node DOCUMENT-END
# node ::= SCALAR | sequence | mapping
# sequence ::= SEQUENCE-START node* SEQUENCE-END
# mapping ::= MAPPING-START (node node)* MAPPING-END

__all__ = ['Emitter', 'EmitterError']

from .error import YAMLError
from .events import *

class EmitterError(YAMLError):
    pass

class ScalarAnalysis:
    def __init__(self, scalar, empty, multiline,
            allow_flow_plain, allow_block_plain,
            allow_single_quoted, allow_double_quoted,
            allow_block):
        self.scalar = scalar
        self.empty = empty
        self.multiline = multiline
        self.allow_flow_plain = allow_flow_plain
        self.allow_block_plain = allow_block_plain
        self.allow_single_quoted = allow_single_quoted
        self.allow_double_quoted = allow_double_quoted
        self.allow_block = allow_block

class Emitter:

    DEFAULT_TAG_PREFIXES = {
        '!' : '!',
        'tag:yaml.org,2002:' : '!!',
    }

    def __init__(self, stream, canonical=None, indent=None, width=None,
            allow_unicode=None, line_break=None):

        # The stream should have the methods `write` and possibly `flush`.
        self.stream = stream

        # Encoding can be overridden by STREAM-START.
        self.encoding = None

        # Emitter is a state machine with a stack of states to handle nested
        # structures.
        self.states = []
        self.state = self.expect_stream_start

        # Current event and the event queue.
        self.events = []
        self.event = None

        # The current indentation level and the stack of previous indents.
        self.indents = []
        self.indent = None

        # Flow level.
        self.flow_level = 0

        # Contexts.
        self.root_context = False
        self.sequence_context = False
        self.mapping_context = False
        self.simple_key_context = False

        # Characteristics of the last emitted character:
        #  - current position.
        #  - is it a whitespace?
        #  - is it an indention character
        #    (indentation space, '-', '?', or ':')?
        self.line = 0
        self.column = 0
        self.whitespace = True
        self.indention = True

        # Whether the document requires an explicit document indicator
        self.open_ended = False

        # Formatting details.
        self.canonical = canonical
        self.allow_unicode = allow_unicode
        self.best_indent = 2
        if indent and 1 < indent < 10:
            self.best_indent = indent
        self.best_width = 80
        if width and width > self.best_indent*2:
            self.best_width = width
        self.best_line_break = '\n'
        if line_break in ['\r', '\n', '\r\n']:
            self.best_line_break = line_break

        # Tag prefixes.
        self.tag_prefixes = None

        # Prepared anchor and tag.
        self.prepared_anchor = None
        self.prepared_tag = None

        # Scalar analysis and style.
        self.analysis = None
        self.style = None

    def dispose(self):
        # Reset the state attributes (to clear self-references)
        self.states = []
        self.state = None

    def emit(self, event):
        self.events.append(event)
        while not self.need_more_events():
            self.event = self.events.pop(0)
            self.state()
            self.event = None

    # In some cases, we wait for a few next events before emitting.

    def need_more_events(self):
        if not self.events:
            return True
        event = self.events[0]
        if isinstance(event, DocumentStartEvent):
            return self.need_events(1)
        elif isinstance(event, SequenceStartEvent):
            return self.need_events(2)
        elif isinstance(event, MappingStartEvent):
            return self.need_events(3)
        else:
            return False

    def need_events(self, count):
        level = 0
        for event in self.events[1:]:
            if isinstance(event, (DocumentStartEvent, CollectionStartEvent)):
                level += 1
            elif isinstance(event, (DocumentEndEvent, CollectionEndEvent)):
                level -= 1
            elif isinstance(event, StreamEndEvent):
                level = -1
            if level < 0:
                return False
        return (len(self.events) < count+1)

    def increase_indent(self, flow=False, indentless=False):
        pass

    # States.

    # Stream handlers.

    def expect_stream_start(self):
        pass

    def expect_nothing(self):
        raise EmitterError("expected nothing, but got %s" % self.event)

    # Document handlers.

    def expect_first_document_start(self):
        pass

    def expect_document_start(self, first=False):
        pass

    def expect_document_end(self):
        pass

    def expect_document_root(self):
        pass

    # Node handlers.

    def expect_node(self, root=False, sequence=False, mapping=False,
            simple_key=False):
        pass

    def expect_alias(self):
        pass

    def expect_scalar(self):
        pass

    # Flow sequence handlers.

    def expect_flow_sequence(self):
        pass

    def expect_first_flow_sequence_item(self):
        pass

    def expect_flow_sequence_item(self):
        pass

    # Flow mapping handlers.

    def expect_flow_mapping(self):
        pass

    def expect_first_flow_mapping_key(self):
        pass

    def expect_flow_mapping_key(self):
        pass

    def expect_flow_mapping_simple_value(self):
        pass

    def expect_flow_mapping_value(self):
        pass

    # Block sequence handlers.

    def expect_block_sequence(self):
        pass

    def expect_first_block_sequence_item(self):
        pass

    def expect_block_sequence_item(self, first=False):
        pass

    # Block mapping handlers.

    def expect_block_mapping(self):
        pass

    def expect_first_block_mapping_key(self):
        pass

    def expect_block_mapping_key(self, first=False):
        pass

    def expect_block_mapping_simple_value(self):
        pass

    def expect_block_mapping_value(self):
        pass

    # Checkers.

    def check_empty_sequence(self):
        pass

    def check_empty_mapping(self):
        pass

    def check_empty_document(self):
        pass

    def check_simple_key(self):
        pass

    # Anchor, Tag, and Scalar processors.

    def process_anchor(self, indicator):
        pass

    def process_tag(self):
        pass

    def choose_scalar_style(self):
        pass

    def process_scalar(self):
        pass

    # Analyzers.

    def prepare_version(self, version):
        pass

    def prepare_tag_handle(self, handle):
        pass

    def prepare_tag_prefix(self, prefix):
        pass

    def prepare_tag(self, tag):
        pass

    def prepare_anchor(self, anchor):
        pass

    def analyze_scalar(self, scalar):

        # Empty scalar is a special case.
        pass

    # Writers.

    def flush_stream(self):
        pass

    def write_stream_start(self):
        # Write BOM if needed.
        pass

    def write_stream_end(self):
        pass

    def write_indicator(self, indicator, need_whitespace,
            whitespace=False, indention=False):
        pass

    def write_indent(self):
        pass

    def write_line_break(self, data=None):
        pass

    def write_version_directive(self, version_text):
        pass

    def write_tag_directive(self, handle_text, prefix_text):
        pass

    # Scalar streams.

    def write_single_quoted(self, text, split=True):
        pass

    ESCAPE_REPLACEMENTS = {
        '\0':       '0',
        '\x07':     'a',
        '\x08':     'b',
        '\x09':     't',
        '\x0A':     'n',
        '\x0B':     'v',
        '\x0C':     'f',
        '\x0D':     'r',
        '\x1B':     'e',
        '\"':       '\"',
        '\\':       '\\',
        '\x85':     'N',
        '\xA0':     '_',
        '\u2028':   'L',
        '\u2029':   'P',
    }

    def write_double_quoted(self, text, split=True):
        pass

    def determine_block_hints(self, text):
        pass

    def write_folded(self, text):
        pass

    def write_literal(self, text):
        pass

    def write_plain(self, text, split=True):
        pass
