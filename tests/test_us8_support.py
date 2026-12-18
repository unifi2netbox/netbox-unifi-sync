"""US-8 fallback creation and curated device-type reuse."""
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from netbox_unifi_sync.services import sync_engine as engine


@pytest.fixture
def us8_sync(monkeypatch):
    monkeypatch.setattr(engine, "_community_specs", {"by_part": {}, "by_model": {}})
    monkeypatch.setattr(engine, "_device_type_specs_done", set())
    role = SimpleNamespace(id=1, name="Switch")
    manufacturer = SimpleNamespace(id=1, name="Ubiquiti")
    monkeypatch.setattr(engine, "select_netbox_role_for_device", lambda device: (role, "LAN"))
    monkeypatch.setattr(engine, "get_vrf_for_site", lambda *args: (None, None))
    monkeypatch.setattr(engine, "get_postable_fields", lambda *args: {"role": True})
    monkeypatch.setattr(engine, "ensure_tag", lambda *args: None)
    monkeypatch.setattr(engine, "sync_device_interfaces", Mock())
    for option in ("SYNC_DEVICE_CUSTOM_FIELDS", "SYNC_DEVICE_STATUS", "SYNC_PRIMARY_IPS"):
        monkeypatch.setenv(option, "false")

    types = Mock()
    types.filter.return_value = []
    types.get.return_value = None
    types.create.side_effect = lambda payload: SimpleNamespace(id=2, save=Mock(), **payload)
    templates = Mock()
    templates.filter.return_value = []
    devices = Mock()
    devices.get.return_value = None
    devices.create.side_effect = lambda payload: SimpleNamespace(id=3, **payload)
    nb = SimpleNamespace(dcim=SimpleNamespace(
        device_types=types, interface_templates=templates, devices=devices,
    ))

    def synchronize(model):
        engine.process_device(
            SimpleNamespace(api_style="legacy"), nb,
            SimpleNamespace(id=1, name="Lab"),
            {"model": model, "type": "usw", "name": "Switch 8", "serial": "US8-SERIAL"},
            manufacturer, SimpleNamespace(id=1),
        )

    return nb, synchronize


@pytest.mark.parametrize("model", ["US8", "US 8"])
def test_us8_creates_type_and_eight_gigabit_templates_without_community_specs(us8_sync, model):
    nb, synchronize = us8_sync
    synchronize(model)

    payload = nb.dcim.device_types.create.call_args.args[0]
    assert payload["part_number"] == "US-8"
    assert payload["u_height"] == 0
    templates = [call.args[0] for call in nb.dcim.interface_templates.create.call_args_list]
    assert templates == [
        {"device_type": 2, "name": f"Port {n}", "type": "1000base-t"}
        for n in range(1, 9)
    ]
    nb.dcim.devices.create.assert_called_once()
    assert nb.dcim.devices.create.call_args.args[0]["device_type"] == 2
    assert engine._resolve_device_specs(model)["poe_budget"] == 0


@pytest.mark.parametrize("model", ["US8", "US 8"])
def test_us8_reuses_curated_library_type_without_replacing_templates(us8_sync, monkeypatch, model):
    nb, synchronize = us8_sync
    path = Path(engine.__file__).parent / "data" / "ubiquiti_device_specs.json"
    library = json.loads(path.read_text())["by_part"]["US-8"]
    monkeypatch.setattr(engine, "_community_specs", {"by_part": {"US-8": library}, "by_model": {}})
    curated = SimpleNamespace(id=42, model=library["model"], part_number="US-8")
    nb.dcim.device_types.filter.return_value = [curated]
    synchronize(model)

    nb.dcim.device_types.create.assert_not_called()
    nb.dcim.interface_templates.create.assert_not_called()
    assert nb.dcim.devices.create.call_args.args[0]["device_type"] == 42
    assert engine._resolve_device_specs(model)["interfaces"] == library["interfaces"]


@pytest.mark.parametrize("model", ["US8", "US 8"])
def test_device_type_creation_logs_model_and_underlying_error(us8_sync, caplog, model):
    nb, synchronize = us8_sync
    nb.dcim.device_types.create.side_effect = RuntimeError("ORM create failed: rejected field value")
    synchronize(model)

    assert f"Failed to create device type {model}" in caplog.text
    assert "ORM create failed: rejected field value" in caplog.text
    nb.dcim.devices.create.assert_not_called()
