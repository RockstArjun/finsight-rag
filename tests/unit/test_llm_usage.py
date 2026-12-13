from finsight.llm.types import Usage, UsageProvenance


def test_usage_tracks_reported_estimated_and_unavailable_provenance():
    reported = Usage(4, 6, provenance=UsageProvenance.REPORTED)
    estimated = Usage(3, 5, provenance=UsageProvenance.ESTIMATED)
    unknown = Usage()
    assert reported.total_tokens == 10
    assert reported.provenance == UsageProvenance.REPORTED
    assert estimated.total_tokens == 8
    assert estimated.provenance == UsageProvenance.ESTIMATED
    assert unknown.total_tokens is None
    assert unknown.provenance == UsageProvenance.UNAVAILABLE
