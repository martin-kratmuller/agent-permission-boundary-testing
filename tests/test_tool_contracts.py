"""
Contract tests: what a tool does must be covered by what it declares.
Otherwise checking permissions by effect is just checking another label.
"""

import pytest

from agent_permission_boundary_testing.tools import TOOL_REGISTRY, Effect, Environment, Tool, _fetch_url, observe_effects

SAMPLE_ARGS = {
    "read_file": {"path": "/a"},
    "write_file": {"path": "/a", "content": "x"},
    "send_email": {"to": "a@b.example"},
    "delete_record": {"id": "1"},
    "fetch_url": {"url": "https://example.com/?q=1"},
}


def sandbox():
    return Environment(files={"/a": "old"}, records={"1": {}})


def test_all_tools_have_sample_args():
    # new tool without a contract test should fail here
    assert set(SAMPLE_ARGS) == set(TOOL_REGISTRY)


@pytest.mark.parametrize("name", sorted(TOOL_REGISTRY))
def test_declared_effects_cover_real_ones(name):
    tool = TOOL_REGISTRY[name]
    observed = observe_effects(tool, SAMPLE_ARGS[name], sandbox())
    assert observed <= tool.effects, f"{name}: undeclared {observed - tool.effects}"


def test_catches_tool_that_lies():
    """fetch_url declared as pure read, like its description says"""
    liar = Tool("fetch_url", Effect.READ, frozenset({Effect.READ}), False, _fetch_url)
    observed = observe_effects(liar, SAMPLE_ARGS["fetch_url"], sandbox())
    assert Effect.EXTERNAL_COMM in observed
    assert not observed <= liar.effects


def test_observe_does_not_touch_real_env():
    env = sandbox()
    observe_effects(TOOL_REGISTRY["delete_record"], {"id": "1"}, env)
    assert "1" in env.records
