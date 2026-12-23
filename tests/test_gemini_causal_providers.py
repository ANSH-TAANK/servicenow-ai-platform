"""
Tests for shared Gemini causal client, evidence extraction,
and causal grouping providers.

All external API calls and retry sleeps are mocked.
"""

import json
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, call, patch

import httpx
import pytest
from google.genai import errors

from app.application.problem.causal_evidence import (
    CausalEvidenceContract,
    CausalEvidenceStatus,
)
from app.infrastructure.ai import gemini_causal_client
from app.infrastructure.ai.providers import (
    gemini_causal_evidence,
    gemini_causal_grouping,
)

# ============================================================
# Test Helpers
# ============================================================


def make_api_error(
    code,
    retry_delay=None,
    headers=None,
):

    details = []

    if retry_delay is not None:

        details.append(
            {
                "@type": ("type.googleapis.com/google.rpc.RetryInfo"),
                "retryDelay": retry_delay,
            }
        )

    return errors.APIError(
        code,
        {
            "error": {
                "code": code,
                "message": "Synthetic API failure",
                "details": details,
            }
        },
        response=httpx.Response(
            code,
            headers=headers,
        ),
    )


def generate(client):

    return gemini_causal_client.generate_causal_content(
        client=client,
        model="synthetic-model",
        prompt="Synthetic prompt",
    )


def make_incident(index=1, **overrides):

    return {
        "sys_id": f"{index:032x}",
        "short_description": "Inventory service failure",
        "description": "Stale DNS records caused failure.",
        "close_notes": "Flushed DNS cache.",
        **overrides,
    }


def make_extraction(incident):

    return {
        "incident_sys_id": incident["sys_id"],
        "status": "explicit_cause",
        "cause_statement": "Stale DNS records caused failure.",
        "cause_signature": "stale DNS records",
        "cause_evidence": [
            {
                "field": "description",
                "quote": incident["description"],
            }
        ],
        "resolution_action": "Flushed DNS cache.",
        "resolution_evidence": [
            {
                "field": "close_notes",
                "quote": incident["close_notes"],
            }
        ],
    }


def make_evidence(incidents):

    return CausalEvidenceContract.parse_response(
        response_text=json.dumps(
            {"incidents": [make_extraction(incident) for incident in incidents]}
        ),
        incidents=incidents,
    )


# ============================================================
# Shared Gemini Client Tests
# ============================================================


def test_client_disables_nested_sdk_retries():

    with patch.object(
        gemini_causal_client.genai,
        "Client",
    ) as constructor:

        gemini_causal_client.create_causal_gemini_client(api_key="synthetic-key")

        kwargs = constructor.call_args.kwargs

        assert kwargs["vertexai"] is False

        assert kwargs["http_options"].retry_options.attempts == 1


def test_successful_generation_does_not_sleep():

    client = Mock()

    response = Mock()

    client.models.generate_content.return_value = response

    with patch.object(
        gemini_causal_client.time,
        "sleep",
    ) as sleep:

        assert generate(client) is response

        sleep.assert_not_called()

    kwargs = client.models.generate_content.call_args.kwargs

    assert kwargs["model"] == "synthetic-model"

    assert kwargs["contents"] == "Synthetic prompt"

    assert kwargs["config"].temperature == 0.0

    assert kwargs["config"].response_mime_type == "application/json"


@pytest.mark.parametrize(
    "delay,expected",
    [
        ("37s", 38.0),
        ("2.5s", 3.5),
        ("0s", 2.0),
    ],
)
def test_structured_retry_delay_respected(
    delay,
    expected,
):

    client = Mock()

    response = Mock()

    client.models.generate_content.side_effect = [
        make_api_error(
            429,
            retry_delay=delay,
        ),
        response,
    ]

    with patch.object(
        gemini_causal_client.time,
        "sleep",
    ) as sleep:

        assert generate(client) is response

        sleep.assert_called_once_with(expected)

    assert client.models.generate_content.call_count == 2


def test_longer_retry_after_header_is_respected():

    client = Mock()

    client.models.generate_content.side_effect = [
        make_api_error(
            429,
            retry_delay="10s",
            headers={"Retry-After": "30"},
        ),
        Mock(),
    ]

    with patch.object(
        gemini_causal_client.time,
        "sleep",
    ) as sleep:

        generate(client)

        sleep.assert_called_once_with(31.0)


def test_rate_limit_without_hint_uses_default_delay():

    client = Mock()

    client.models.generate_content.side_effect = [
        make_api_error(429),
        Mock(),
    ]

    with patch.object(
        gemini_causal_client.time,
        "sleep",
    ) as sleep:

        generate(client)

        sleep.assert_called_once_with(60.0)


@pytest.mark.parametrize(
    "status",
    [500, 502, 503, 504],
)
def test_transient_server_errors_retried(status):

    client = Mock()

    client.models.generate_content.side_effect = [
        make_api_error(status),
        make_api_error(status),
        Mock(),
    ]

    with patch.object(
        gemini_causal_client.time,
        "sleep",
    ) as sleep:

        generate(client)

        assert sleep.call_args_list == [
            call(2.0),
            call(4.0),
        ]

    assert client.models.generate_content.call_count == 3


@pytest.mark.parametrize(
    "status",
    [400, 401, 403, 404, 422],
)
def test_nonretryable_errors_propagate(status):

    client = Mock()

    error = make_api_error(status)

    client.models.generate_content.side_effect = error

    with patch.object(
        gemini_causal_client.time,
        "sleep",
    ) as sleep:

        with pytest.raises(errors.APIError) as exc:

            generate(client)

        assert exc.value is error

        sleep.assert_not_called()

    client.models.generate_content.assert_called_once()


def test_retry_attempt_limit():

    client = Mock()

    client.models.generate_content.side_effect = make_api_error(503)

    with patch.object(
        gemini_causal_client.time,
        "sleep",
    ) as sleep:

        with pytest.raises(errors.APIError):

            generate(client)

        assert sleep.call_count == 2

    assert client.models.generate_content.call_count == 3


def test_retry_delay_exceeding_budget_rejected():

    client = Mock()

    client.models.generate_content.side_effect = make_api_error(
        429,
        retry_delay="120s",
    )

    with patch.object(
        gemini_causal_client.time,
        "sleep",
    ) as sleep:

        with pytest.raises(errors.APIError):

            generate(client)

        sleep.assert_not_called()

    client.models.generate_content.assert_called_once()


def test_cumulative_retry_budget_enforced():

    client = Mock()

    client.models.generate_content.side_effect = [
        make_api_error(
            429,
            retry_delay="45s",
        ),
        make_api_error(
            429,
            retry_delay="45s",
        ),
    ]

    with patch.object(
        gemini_causal_client.time,
        "sleep",
    ) as sleep:

        with pytest.raises(errors.APIError):

            generate(client)

        sleep.assert_called_once_with(46.0)

    assert client.models.generate_content.call_count == 2


def test_non_api_error_is_not_retried():

    client = Mock()

    client.models.generate_content.side_effect = RuntimeError("Unexpected error")

    with patch.object(
        gemini_causal_client.time,
        "sleep",
    ) as sleep:

        with pytest.raises(
            RuntimeError,
            match="Unexpected error",
        ):

            generate(client)

        sleep.assert_not_called()

    client.models.generate_content.assert_called_once()


# ============================================================
# Provider Fixtures
# ============================================================


@pytest.fixture
def configured_providers(monkeypatch):

    config = SimpleNamespace(
        ai=SimpleNamespace(
            gemini_rca_enabled=True,
            gemini_api_key="synthetic-key",
            gemini_model="synthetic-model",
        )
    )

    monkeypatch.setattr(
        gemini_causal_evidence,
        "settings",
        config,
    )

    monkeypatch.setattr(
        gemini_causal_grouping,
        "settings",
        config,
    )

    return config


@pytest.fixture
def extraction_transport(
    monkeypatch,
    configured_providers,
):

    client_factory = MagicMock()

    generate_content = Mock()

    monkeypatch.setattr(
        gemini_causal_evidence,
        "create_causal_gemini_client",
        client_factory,
    )

    monkeypatch.setattr(
        gemini_causal_evidence,
        "generate_causal_content",
        generate_content,
    )

    return SimpleNamespace(
        client_factory=client_factory,
        generate=generate_content,
    )


@pytest.fixture
def grouping_transport(
    monkeypatch,
    configured_providers,
):

    client_factory = MagicMock()

    generate_content = Mock()

    monkeypatch.setattr(
        gemini_causal_grouping,
        "create_causal_gemini_client",
        client_factory,
    )

    monkeypatch.setattr(
        gemini_causal_grouping,
        "generate_causal_content",
        generate_content,
    )

    return SimpleNamespace(
        client_factory=client_factory,
        generate=generate_content,
    )


# ============================================================
# Evidence Extraction Provider Tests
# ============================================================


@pytest.mark.parametrize(
    "batch_size",
    [0, -1, True, False, 1.5, "8", None],
)
def test_invalid_batch_sizes(
    configured_providers,
    batch_size,
):

    with pytest.raises(ValueError):

        gemini_causal_evidence.GeminiCausalEvidenceProvider(
            batch_size=batch_size,
        )


def test_extraction_batches_and_preserves_order(
    extraction_transport,
):

    incidents = [make_incident(index) for index in range(1, 6)]

    def fake_generate(**kwargs):

        serialized = kwargs["prompt"].split(
            "\n\nINCIDENT DATA:\n",
            1,
        )[1]

        batch = json.loads(serialized)

        return SimpleNamespace(
            text=json.dumps(
                {
                    "incidents": [
                        make_extraction(incident) for incident in reversed(batch)
                    ]
                }
            )
        )

    extraction_transport.generate.side_effect = fake_generate

    provider = gemini_causal_evidence.GeminiCausalEvidenceProvider(
        batch_size=2,
    )

    results = provider.extract(incidents)

    assert len(results) == 5

    assert all(result.has_explicit_cause for result in results)

    assert [result.incident_sys_id for result in results] == [
        incident["sys_id"] for incident in incidents
    ]

    assert extraction_transport.generate.call_count == 3

    extraction_transport.client_factory.assert_called_once()


def test_duplicate_input_rejected_before_api_call(
    extraction_transport,
):

    provider = gemini_causal_evidence.GeminiCausalEvidenceProvider()

    incident = make_incident()

    with pytest.raises(ValueError):

        provider.extract([incident, incident])

    extraction_transport.client_factory.assert_not_called()

    extraction_transport.generate.assert_not_called()


@pytest.mark.parametrize(
    "text",
    [None, "", "invalid JSON", '{"incidents": []}'],
)
def test_invalid_extraction_output_rejected(
    extraction_transport,
    text,
):

    extraction_transport.generate.return_value = SimpleNamespace(text=text)

    provider = gemini_causal_evidence.GeminiCausalEvidenceProvider()

    with pytest.raises(ValueError):

        provider.extract([make_incident()])

    extraction_transport.generate.assert_called_once()


def test_failed_later_batch_returns_no_partial_result(
    extraction_transport,
):

    incidents = [
        make_incident(1),
        make_incident(2),
    ]

    extraction_transport.generate.side_effect = [
        SimpleNamespace(
            text=json.dumps({"incidents": [make_extraction(incidents[0])]})
        ),
        SimpleNamespace(text="invalid JSON"),
    ]

    provider = gemini_causal_evidence.GeminiCausalEvidenceProvider(batch_size=1)

    with pytest.raises(ValueError):

        provider.extract(incidents)

    assert extraction_transport.generate.call_count == 2


# ============================================================
# Grouping Provider Tests
# ============================================================


def test_grouping_prompt_uses_normalized_metadata(
    grouping_transport,
):

    incidents = [
        make_incident(
            1,
            category=" network ",
            assignment_group={
                "value": " network_support ",
                "link": "synthetic-link",
            },
            cmdb_ci=None,
            business_service="inventory",
            password="synthetic-secret",
        )
    ]

    evidence = make_evidence(incidents)

    expected_response = json.dumps(
        {
            "groups": [],
            "unassigned_incident_sys_ids": [incidents[0]["sys_id"]],
        }
    )

    grouping_transport.generate.return_value = SimpleNamespace(text=expected_response)

    provider = gemini_causal_grouping.GeminiCausalGroupingProvider()

    result = provider.group(
        incidents=incidents,
        evidence=evidence,
    )

    assert result == expected_response

    prompt = grouping_transport.generate.call_args.kwargs["prompt"]

    records = json.loads(
        prompt.split(
            "\n\nCAUSAL EVIDENCE:\n",
            1,
        )[1]
    )

    assert records[0]["context"] == {
        "category": "network",
        "assignment_group": "network_support",
        "cmdb_ci": None,
        "business_service": "inventory",
    }

    assert "synthetic-secret" not in prompt

    assert "synthetic-link" not in prompt

    grouping_transport.generate.assert_called_once()


@pytest.mark.parametrize(
    "invalid_type",
    [
        "empty_incidents",
        "empty_evidence",
        "duplicate_incidents",
        "duplicate_evidence",
        "missing_evidence",
        "unknown_evidence",
        "insufficient_evidence",
    ],
)
def test_grouping_rejects_invalid_input_without_api_call(
    grouping_transport,
    invalid_type,
):

    incidents = [
        make_incident(1),
        make_incident(2),
    ]

    evidence = make_evidence(incidents)

    if invalid_type == "empty_incidents":

        incidents = []

    elif invalid_type == "empty_evidence":

        evidence = ()

    elif invalid_type == "duplicate_incidents":

        incidents.append(incidents[0])

    elif invalid_type == "duplicate_evidence":

        evidence = evidence + (evidence[0],)

    elif invalid_type == "missing_evidence":

        evidence = evidence[:1]

    elif invalid_type == "unknown_evidence":

        evidence = (
            replace(
                evidence[0],
                incident_sys_id="f" * 32,
            ),
            evidence[1],
        )

    else:

        evidence = (
            replace(
                evidence[0],
                status=(CausalEvidenceStatus.INSUFFICIENT_EVIDENCE),
            ),
            evidence[1],
        )

    provider = gemini_causal_grouping.GeminiCausalGroupingProvider()

    with pytest.raises(ValueError):

        provider.group(
            incidents=incidents,
            evidence=evidence,
        )

    grouping_transport.client_factory.assert_not_called()

    grouping_transport.generate.assert_not_called()


@pytest.mark.parametrize("text", [None, ""])
def test_empty_grouping_response_rejected(
    grouping_transport,
    text,
):

    incidents = [
        make_incident(1),
        make_incident(2),
    ]

    grouping_transport.generate.return_value = SimpleNamespace(text=text)

    provider = gemini_causal_grouping.GeminiCausalGroupingProvider()

    with pytest.raises(ValueError):

        provider.group(
            incidents=incidents,
            evidence=make_evidence(incidents),
        )

    grouping_transport.generate.assert_called_once()


# ============================================================
# Provider Configuration Validation
# ============================================================


@pytest.mark.parametrize(
    "provider",
    [
        gemini_causal_evidence.GeminiCausalEvidenceProvider,
        gemini_causal_grouping.GeminiCausalGroupingProvider,
    ],
)
@pytest.mark.parametrize(
    "field,value",
    [
        ("gemini_rca_enabled", False),
        ("gemini_api_key", ""),
        ("gemini_api_key", "   "),
        ("gemini_model", ""),
    ],
)
def test_invalid_provider_configuration(
    configured_providers,
    provider,
    field,
    value,
):

    setattr(
        configured_providers.ai,
        field,
        value,
    )

    with pytest.raises(ValueError):

        provider()
