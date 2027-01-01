"""tools/try_app.py, the shortcut on the Desktop: it opens with the controller that was chosen in the app."""
import json

import pytest

from tools.try_app import controller_in_use


@pytest.mark.parametrize("patch, address", [
    (None, "127.0.0.2"), ({"controller_ip": "10.0.0.20"}, "10.0.0.20"), ("broken", "127.0.0.2"), ([], "127.0.0.2"),
])
def test_the_controller_in_use(tmp_path, patch, address):
    (tmp_path / "light_guard.json").write_text(json.dumps({"controller_ip": "127.0.0.2"}))
    if patch is not None:
        (tmp_path / "patch.json").write_text(patch if patch == "broken" else json.dumps(patch))
    assert controller_in_use(tmp_path) == address
