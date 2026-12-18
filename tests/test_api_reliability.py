"""Failure and pagination contracts shared by both UniFi API styles."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from netbox_unifi_sync.services.unifi.device import Device
from netbox_unifi_sync.services.unifi.unifi import Unifi


@pytest.mark.parametrize("operation", ["create", "update", "delete"])
def test_transport_failure_is_never_success(operation):
    controller = SimpleNamespace(api_style="legacy", make_request=Mock(return_value={
        "statusCode": 0, "code": "request.exception", "message": "Connection lost",
    }))
    resource = Device(controller, SimpleNamespace(name="default", desc="Default"))
    resource._id = "device-1"
    result = getattr(resource, operation)(**({"data": {"name": "switch"}} if operation != "delete" else {}))
    assert result is (False if operation == "delete" else None)


@pytest.mark.parametrize("endpoint", ["sites", "devices"])
@pytest.mark.parametrize("reported_limit", [200, None, "invalid"])
def test_short_page_does_not_override_remaining_total(endpoint, reported_limit):
    pages = [
        {"data": [{"id": "one", "name": "one"}], "totalCount": 2, "limit": reported_limit},
        {"data": [{"id": "two", "name": "two"}], "totalCount": 2, "limit": reported_limit},
    ]
    controller = Unifi.__new__(Unifi)
    controller.api_style = "integration"
    controller.make_request = Mock(side_effect=pages)
    if endpoint == "sites":
        result = controller._get_sites_integration()
        assert set(result) == {"one", "two"}
    else:
        result = Device(controller, SimpleNamespace(name="default", api_id="site-1")).all()
        assert [row["id"] for row in result] == ["one", "two"]
    assert controller.make_request.call_count == 2
    assert controller.make_request.call_args.kwargs["params"]["offset"] == 1


@pytest.mark.parametrize("raw", ["nan", "inf", "-inf"])
def test_retry_delays_reject_nonfinite_configuration(monkeypatch, raw):
    monkeypatch.setenv("UNIFI_RETRY_BACKOFF_BASE", raw)
    assert Unifi._read_env_float("UNIFI_RETRY_BACKOFF_BASE", 1.0, minimum=0.1) == 1.0


@pytest.mark.parametrize("payload", [{}, {"data": {}}, {"meta": {"rc": "ok"}, "data": []}])
def test_successful_empty_delete_remains_successful(payload):
    controller = SimpleNamespace(api_style="legacy", make_request=Mock(return_value=payload))
    resource = Device(controller, SimpleNamespace(name="default"))
    assert resource.delete(item_id="one") is True


@pytest.mark.parametrize("metadata", [{}, {"limit": None}, {"limit": 0}, {"limit": "bad"}])
def test_pagination_without_total_uses_requested_limit(metadata):
    controller = SimpleNamespace(api_style="integration", make_request=Mock(side_effect=[
        {"data": [{"id": "one"}, {"id": "two"}], **metadata},
        {"data": [{"id": "three"}], **metadata},
    ]))
    result = Device(controller, SimpleNamespace(name="default")).all(limit=2)
    assert len(result) == 3
    assert controller.make_request.call_count == 2


def test_empty_page_stops_even_with_stale_total():
    controller = SimpleNamespace(api_style="integration", make_request=Mock(return_value={
        "data": [], "totalCount": 100,
    }))
    assert Device(controller, SimpleNamespace(name="default")).all() == []
    controller.make_request.assert_called_once()


@pytest.mark.parametrize("raw", ["0.1", "1.5", "20"])
def test_finite_retry_configuration_preserved(monkeypatch, raw):
    monkeypatch.setenv("UNIFI_RETRY_BACKOFF_BASE", raw)
    assert Unifi._read_env_float("UNIFI_RETRY_BACKOFF_BASE", 1.0, minimum=0.1) == float(raw)
