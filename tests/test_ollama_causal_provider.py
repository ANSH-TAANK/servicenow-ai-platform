import json
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import httpx
import pytest
from google.genai import errors

from app.application.problem.causal_pattern_detector import (
    CausalIncidentPatternDetector,
)
from app.infrastructure.ai.causal_factory import CausalPatternDetectorWithFallback
from app.infrastructure.ai.providers import ollama_causal

# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def provider(monkeypatch):

    monkeypatch.setattr(
        ollama_causal,
        "settings",
        SimpleNamespace(
            ai=SimpleNamespace(
                ollama_base_url="http://localhost:11434",
                ollama_model="qwen2.5:3b",
            )
        ),
    )

    return ollama_causal.OllamaCausalProvider()


@pytest.fixture
def incidents():

    return [
        {
            "sys_id": f"{index:032x}",
            "short_description": "Inventory synchronization failure",
            "description": "Stale DNS cache retained the retired endpoint.",
            "close_notes": "Flushed DNS cache.",
        }
        for index in range(1, 6)
    ]


def build_response(incidents):

    return json.dumps(
        {
            "incidents": [
                {
                    "incident_sys_id": incident["sys_id"],
                    "status": "explicit_cause",
                    "cause_statement": (
                        "Stale DNS cache retained the retired endpoint."
                    ),
                    "cause_signature": "stale DNS cache",
                    "cause_evidence": [
                        {
                            "field": "description",
                            "quote": ("Stale DNS cache retained the retired endpoint."),
                        }
                    ],
                    "resolution_action": "Flushed DNS cache.",
                    "resolution_evidence": [
                        {
                            "field": "close_notes",
                            "quote": "Flushed DNS cache.",
                        }
                    ],
                }
                for incident in incidents
            ]
        }
    )


# ============================================================
# Ollama Extraction Tests
# ============================================================


def test_provider_metadata(provider):

    assert provider.provider_name == "ollama"

    assert provider.model_name == "qwen2.5:3b"


def test_batched_extraction(provider, incidents, monkeypatch):

    generate = Mock(
        side_effect=[
            build_response(incidents[:2][::-1]),
            build_response(incidents[2:4][::-1]),
            build_response(incidents[4:]),
        ]
    )

    monkeypatch.setattr(
        provider,
        "_generate_json",
        generate,
    )

    evidence = provider.extract(incidents)

    assert len(evidence) == 5
    assert generate.call_count == 3

    assert all(
        call.kwargs["response_schema"] == ollama_causal.CAUSAL_EVIDENCE_RESPONSE_SCHEMA
        for call in generate.call_args_list
    )

    assert [item.incident_sys_id for item in evidence] == [
        incident["sys_id"] for incident in incidents
    ]

    assert all(item.has_explicit_cause for item in evidence)


def test_duplicate_incident_rejected(
    provider,
    incidents,
    monkeypatch,
):

    generate = Mock()

    monkeypatch.setattr(
        provider,
        "_generate_json",
        generate,
    )

    with pytest.raises(ValueError):

        provider.extract([incidents[0], incidents[0]])

    generate.assert_not_called()


def test_invalid_evidence_rejected(
    provider,
    incidents,
    monkeypatch,
):

    payload = json.loads(build_response(incidents[:2]))

    payload["incidents"][0]["cause_evidence"][0][
        "quote"
    ] = "Invented supporting quotation."

    monkeypatch.setattr(
        provider,
        "_generate_json",
        Mock(return_value=json.dumps(payload)),
    )

    with pytest.raises(ValueError):

        provider.extract(incidents[:2])


def test_later_batch_failure(
    provider,
    incidents,
    monkeypatch,
):

    monkeypatch.setattr(
        provider,
        "_generate_json",
        Mock(
            side_effect=[
                build_response(incidents[:2]),
                ValueError("Invalid second batch"),
            ]
        ),
    )

    with pytest.raises(ValueError):

        provider.extract(incidents)


# ============================================================
# Ollama Grouping Tests
# ============================================================


def test_grouping_reuses_shared_prompt(
    provider,
    incidents,
    monkeypatch,
):

    monkeypatch.setattr(
        provider,
        "_generate_json",
        Mock(
            side_effect=[
                build_response(incidents[:2]),
                build_response(incidents[2:4]),
                build_response(incidents[4:]),
            ]
        ),
    )

    evidence = provider.extract(incidents)

    expected = json.dumps(
        {
            "groups": [
                {
                    "cause_signature": "stale DNS cache",
                    "incident_sys_ids": [incident["sys_id"] for incident in incidents],
                }
            ],
            "unassigned_incident_sys_ids": [],
        }
    )

    generate = Mock(return_value=expected)

    monkeypatch.setattr(
        provider,
        "_generate_json",
        generate,
    )

    result = provider.group(
        incidents=incidents,
        evidence=evidence,
    )

    assert result == expected

    prompt = generate.call_args.args[0]

    assert (
        generate.call_args.kwargs["response_schema"]
        == ollama_causal.CAUSAL_GROUPING_RESPONSE_SCHEMA
    )

    assert "CAUSAL EVIDENCE:" in prompt

    assert "stale DNS cache" in prompt


# ============================================================
# HTTP Generation Tests
# ============================================================


def test_extraction_schema_requires_valid_status():

    schema = ollama_causal.CAUSAL_EVIDENCE_RESPONSE_SCHEMA

    incident_ref = schema["properties"]["incidents"]["items"]["$ref"]
    incident_schema = schema["$defs"][incident_ref.rsplit("/", 1)[-1]]

    assert "status" in incident_schema["required"]

    status_ref = incident_schema["properties"]["status"]["$ref"]
    status_schema = schema["$defs"][status_ref.rsplit("/", 1)[-1]]

    assert status_schema["type"] == "string"
    assert set(status_schema["enum"]) == {
        "explicit_cause",
        "insufficient_evidence",
    }


def test_grouping_schema_requires_group_membership():

    schema = ollama_causal.CAUSAL_GROUPING_RESPONSE_SCHEMA

    assert set(schema["required"]) == {
        "groups",
        "unassigned_incident_sys_ids",
    }

    group_ref = schema["properties"]["groups"]["items"]["$ref"]
    group_schema = schema["$defs"][group_ref.rsplit("/", 1)[-1]]

    assert set(group_schema["required"]) == {
        "cause_signature",
        "incident_sys_ids",
    }


def mock_http_response(monkeypatch, payload):

    client = MagicMock()

    client.__enter__.return_value = client

    client.post.return_value.json.return_value = payload

    monkeypatch.setattr(
        ollama_causal.httpx,
        "Client",
        Mock(return_value=client),
    )

    return client


def test_generate_json(provider, monkeypatch):

    client = mock_http_response(
        monkeypatch,
        {
            "done": True,
            "done_reason": "stop",
            "response": '{"success": true}',
        },
    )

    result = provider._generate_json(
        "Synthetic prompt",
        response_schema=ollama_causal.CAUSAL_EVIDENCE_RESPONSE_SCHEMA,
    )

    assert result == '{"success": true}'

    request = client.post.call_args

    assert request.args[0] == ("http://localhost:11434/api/generate")

    payload = request.kwargs["json"]

    assert payload["model"] == "qwen2.5:3b"

    assert payload["format"] == ollama_causal.CAUSAL_EVIDENCE_RESPONSE_SCHEMA

    assert payload["stream"] is False


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        {},
        {
            "done": False,
            "response": "{}",
        },
        {
            "done": True,
            "done_reason": "length",
            "response": "{}",
        },
        {
            "done": True,
            "response": None,
        },
        {
            "done": True,
            "response": "   ",
        },
    ],
)
def test_invalid_generation_response(
    provider,
    monkeypatch,
    payload,
):

    mock_http_response(
        monkeypatch,
        payload,
    )

    with pytest.raises(ValueError):

        provider._generate_json(
            "Synthetic prompt",
            response_schema=ollama_causal.CAUSAL_EVIDENCE_RESPONSE_SCHEMA,
        )


# ============================================================
# Automatic Fallback Tests
# ============================================================


@pytest.fixture
def detectors():

    primary = Mock(spec=CausalIncidentPatternDetector)

    fallback = Mock(spec=CausalIncidentPatternDetector)

    detector = CausalPatternDetectorWithFallback(
        primary=primary,
        fallback=fallback,
    )

    return detector, primary, fallback


def make_api_error(code):

    return errors.APIError(
        code,
        {
            "error": {
                "code": code,
                "message": "Synthetic API failure",
            }
        },
    )


def test_primary_success(detectors, incidents):

    detector, primary, fallback = detectors

    primary.detect_patterns.return_value = [incidents]

    result = detector.detect_patterns(incidents)

    assert result == [incidents]

    fallback.detect_patterns.assert_not_called()


def test_empty_result_does_not_trigger_fallback(
    detectors,
    incidents,
):

    detector, primary, fallback = detectors

    primary.detect_patterns.return_value = []

    assert detector.detect_patterns(incidents) == []

    fallback.detect_patterns.assert_not_called()


@pytest.mark.parametrize(
    "code",
    [429, 500, 502, 503, 504],
)
def test_retryable_error_triggers_fallback(
    detectors,
    incidents,
    code,
):

    detector, primary, fallback = detectors

    primary.detect_patterns.side_effect = make_api_error(code)

    fallback.detect_patterns.return_value = [incidents]

    assert detector.detect_patterns(incidents) == [incidents]

    fallback.detect_patterns.assert_called_once_with(
        incidents=incidents,
        minimum_incidents=5,
    )


@pytest.mark.parametrize(
    "code",
    [400, 401, 403, 404, 422],
)
def test_permanent_error_does_not_trigger_fallback(
    detectors,
    incidents,
    code,
):

    detector, primary, fallback = detectors

    primary.detect_patterns.side_effect = make_api_error(code)

    with pytest.raises(errors.APIError):

        detector.detect_patterns(incidents)

    fallback.detect_patterns.assert_not_called()


@pytest.mark.parametrize(
    "exception",
    [
        httpx.ConnectError("Connection failed"),
        httpx.ReadTimeout("Request timed out"),
    ],
)
def test_transport_failure_triggers_fallback(
    detectors,
    incidents,
    exception,
):

    detector, primary, fallback = detectors

    primary.detect_patterns.side_effect = exception

    fallback.detect_patterns.return_value = [incidents]

    assert detector.detect_patterns(incidents) == [incidents]

    fallback.detect_patterns.assert_called_once()


def test_validation_failure_does_not_trigger_fallback(
    detectors,
    incidents,
):

    detector, primary, fallback = detectors

    primary.detect_patterns.side_effect = ValueError("Invalid causal evidence")

    with pytest.raises(ValueError):

        detector.detect_patterns(incidents)

    fallback.detect_patterns.assert_not_called()


def test_fallback_failure_propagates(
    detectors,
    incidents,
):

    detector, primary, fallback = detectors

    primary.detect_patterns.side_effect = make_api_error(429)

    fallback.detect_patterns.side_effect = ValueError("Invalid Ollama response")

    with pytest.raises(ValueError):

        detector.detect_patterns(incidents)
