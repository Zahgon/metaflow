import sys
from metaflow.metaflow_config import (
    OTEL_ENDPOINT,
    ZIPKIN_ENDPOINT,
    CONSOLE_TRACE_ENABLED,
    SERVICE_AUTH_KEY,
    SERVICE_HEADERS,
)


def get_span_exporter():
    exporter_map = {
        OTEL_ENDPOINT: _create_otel_exporter,
        ZIPKIN_ENDPOINT: _create_zipkin_exporter,
        CONSOLE_TRACE_ENABLED: _create_console_exporter,
    }

    for config, create_exporter in exporter_map.items():
        if config:
            return create_exporter()

    print("WARNING: endpoints not set up for OpenTelemetry", file=sys.stderr)
    return None


def _create_otel_exporter():
    pass


def _create_zipkin_exporter():
    pass


def _create_console_exporter():
    pass
