"""End-to-end AI observability: traces, spans, citations, OTLP export, and alert rules."""

from finsight.observability.citation_validator import validate_citations
from finsight.observability.context import (
    TraceRecorder,
    current_correlation_id,
    current_recorder,
    new_correlation_id,
    new_span_id,
    new_trace_id,
    reset_correlation_id,
    set_correlation_id,
    to_otlp_payload,
)
from finsight.observability.models import (
    ActiveAlert,
    AlertThresholds,
    SpanKind,
    TelemetrySpan,
    TelemetryStoreError,
    TelemetryTrace,
    TraceStatus,
)
from finsight.observability.postgres_store import PostgresTelemetryRepository
from finsight.observability.redaction import query_fingerprint, sanitize_telemetry_attributes
from finsight.observability.repository import InMemoryTelemetryRepository, TelemetryRepository
from finsight.observability.service import ObservabilityService

__all__ = [
    "ActiveAlert",
    "AlertThresholds",
    "InMemoryTelemetryRepository",
    "ObservabilityService",
    "PostgresTelemetryRepository",
    "SpanKind",
    "TelemetryRepository",
    "TelemetrySpan",
    "TelemetryStoreError",
    "TelemetryTrace",
    "TraceRecorder",
    "TraceStatus",
    "current_correlation_id",
    "current_recorder",
    "new_correlation_id",
    "new_span_id",
    "new_trace_id",
    "query_fingerprint",
    "reset_correlation_id",
    "sanitize_telemetry_attributes",
    "set_correlation_id",
    "to_otlp_payload",
    "validate_citations",
]
