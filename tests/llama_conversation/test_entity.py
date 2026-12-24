"""Tests for LocalLLMClient helpers in entity.py."""

import inspect
import json
import pytest

from homeassistant.helpers import entity_registry as er, template

from custom_components.llama_conversation.config_flow import build_prompt_template

from custom_components.llama_conversation.entity import LocalLLMClient
from custom_components.llama_conversation.const import (
    BACKEND_TYPE_LLAMA_CPP,
    BACKEND_TYPE_LLAMA_CPP_SERVER,
    CONF_EXTRA_ATTRIBUTES_TO_EXPOSE,
    CONF_PROMPT,
    CONF_TOOL_RESPONSE_AS_STRING,
    CONF_USE_IN_CONTEXT_LEARNING_EXAMPLES,
    DEFAULT_TOOL_CALL_PREFIX,
    DEFAULT_TOOL_CALL_SUFFIX,
    DEFAULT_THINKING_PREFIX,
    DEFAULT_THINKING_SUFFIX,
    option_overrides,
)
from custom_components.llama_conversation.utils import (
    MalformedToolCallException,
    parse_raw_tool_call,
    parse_tool_arguments_with_repair_fallback,
)


class DummyLocalClient(LocalLLMClient):
    @staticmethod
    def get_name(_client_options):
        return "dummy"


class DummyLLMApi:
    def __init__(self):
        self.tools = []


@pytest.fixture
def client(hass):
    # Disable ICL loading during tests to avoid filesystem access.
    return DummyLocalClient(hass, {CONF_USE_IN_CONTEXT_LEARNING_EXAMPLES: False})


def test_parse_raw_tool_call_rejects_non_object_arguments():
    raw_tool = '{"name":"light.turn_on","arguments":[]}'

    with pytest.raises(MalformedToolCallException):
        parse_raw_tool_call(raw_tool, "agent-id")


@pytest.mark.parametrize(
    ("raw_value", "expected"),
    [
        ("0.5", 127),
        ("50%", 127),
        ("128", 128),
        (0.25, 63),
        ("200", 200),
    ],
)
def test_parse_raw_tool_call_coerces_brightness(raw_value, expected):
    raw_tool = json.dumps({"name": "HassService", "arguments": {"brightness": raw_value}})

    tool_input, _ = parse_raw_tool_call(raw_tool, "agent-id")

    assert tool_input.tool_args["brightness"] == expected


def test_parse_raw_tool_call_leaves_unparseable_brightness_untouched():
    raw_tool = json.dumps({"name": "HassService", "arguments": {"brightness": "bright"}})

    tool_input, _ = parse_raw_tool_call(raw_tool, "agent-id")

    assert tool_input.tool_args["brightness"] == "bright"


def test_parse_tool_arguments_with_repair_fallback_rejects_non_object_json():
    with pytest.raises(MalformedToolCallException):
        parse_tool_arguments_with_repair_fallback("[]", "agent-id", "light.turn_on")


@pytest.mark.asyncio
async def test_async_stream_parse_completion_handles_streamed_tool_call(client):
    async def token_generator():
        yield ("Hi", None)
        yield (
            None,
            [
                {
                    "function": {
                        "name": "light.turn_on",
                        "arguments": {"brightness": 0.25, "to_say": " ok"},
                    }
                }
            ],
        )

    stream = client._async_stream_parse_completion(
        DummyLLMApi(), "agent-id", {}, anext_token=token_generator()
    )

    results = [chunk async for chunk in stream]

    assert results[0].response == "Hi"
    assert results[1].response.strip() == "ok"
    assert results[1].tool_calls[0].tool_args["brightness"] == 63


@pytest.mark.asyncio
async def test_async_stream_parse_completion_malformed_tool_raises(client):
    async def token_generator():
        yield ("Hi", None)
        yield (None, ["{not-json"])

    with pytest.raises(MalformedToolCallException):
        async for _chunk in client._async_stream_parse_completion(
            DummyLLMApi(), "agent-id", {}, anext_token=token_generator()
        ):
            pass


@pytest.mark.asyncio
async def test_async_stream_parse_completion_ignores_tools_without_llm_api(client):
    async def token_generator():
        yield ("Hi", None)
        yield (None, ["{}"])

    results = [chunk async for chunk in client._async_stream_parse_completion(
        None, "agent-id", {}, anext_token=token_generator()
    )]

    assert results[0].response == "Hi"
    assert results[1].tool_calls is None


@pytest.mark.asyncio
async def test_async_get_exposed_entities_respects_exposure(monkeypatch, client, hass):
    hass.states.async_set("light.exposed", "on", {"friendly_name": "Lamp"})
    hass.states.async_set("switch.hidden", "off", {"friendly_name": "Hidden"})

    monkeypatch.setattr(
        "custom_components.llama_conversation.entity.async_should_expose",
        lambda _hass, _domain, entity_id: not entity_id.endswith("hidden"),
    )

    exposed = client._async_get_exposed_entities()

    assert "light.exposed" in exposed
    assert "switch.hidden" not in exposed
    assert exposed["light.exposed"]["friendly_name"] == "Lamp"
    assert exposed["light.exposed"]["state"] == "on"


@pytest.mark.asyncio
async def test_generate_system_prompt_renders(monkeypatch, client, hass):
    hass.states.async_set("light.kitchen", "on", {"friendly_name": "Kitchen"})
    monkeypatch.setattr(
        "custom_components.llama_conversation.entity.async_should_expose",
        lambda _hass, _domain, _entity_id: True,
    )

    rendered = client._generate_system_prompt(
        "Devices:\n{{ formatted_devices }}",
        llm_api=None,
        entity_options={CONF_EXTRA_ATTRIBUTES_TO_EXPOSE: []},
    )
    if inspect.iscoroutine(rendered):
        rendered = await rendered

    assert isinstance(rendered, str)
    assert "light.kitchen" in rendered


@pytest.mark.asyncio
async def test_generate_system_prompt_lists_each_name_once(monkeypatch, client, hass):
    registry = er.async_get(hass)
    entry = registry.async_get_or_create(
        "light", "test", "lamp", suggested_object_id="lamp", original_name="Lamp"
    )
    # keeps whatever Home Assistant puts there by default, which may include the entity's own name
    registry.async_update_entity(entry.entity_id, aliases=[*entry.aliases, "LAMP", "Reading light"])
    hass.states.async_set("light.lamp", "on", {"friendly_name": "Lamp"})
    monkeypatch.setattr(
        "custom_components.llama_conversation.entity.async_should_expose",
        lambda _hass, _domain, _entity_id: True,
    )

    rendered = client._generate_system_prompt(
        "{{ formatted_devices }}", llm_api=None, entity_options={CONF_EXTRA_ATTRIBUTES_TO_EXPOSE: []}
    )

    assert [line for line in rendered.splitlines() if line] == ["light.lamp 'Lamp' = on", "light.lamp 'Reading light' = on"]


def test_functiongemma_tool_responses_match_what_each_backend_accepts():
    assert option_overrides(BACKEND_TYPE_LLAMA_CPP)["home-functiongemma"][CONF_TOOL_RESPONSE_AS_STRING] is False
    assert option_overrides(BACKEND_TYPE_LLAMA_CPP_SERVER)["home-functiongemma"][CONF_TOOL_RESPONSE_AS_STRING] is True


@pytest.mark.asyncio
async def test_states_last_prompt_keeps_its_first_part_when_a_state_changes(monkeypatch, client, hass):
    def device(entity_id, name, state, area=None, attributes=(), is_alias=False):
        return {
            "entity_id": entity_id, "name": name, "state": state, "attributes": list(attributes),
            "area_name": area, "area_id": area and area.lower(), "is_alias": is_alias,
        }

    prompt = build_prompt_template("en", option_overrides(BACKEND_TYPE_LLAMA_CPP_SERVER)["home-functiongemma-270m-pl"][CONF_PROMPT])

    def render(lamp_state):
        return template.Template(prompt, hass).async_render({"devices": [
            device("lock.front", "Front door", "locked"),
            device("scene.movie", "Movie", "2026-12-24T20:00:00"),
            device("light.lamp", "Lamp", lamp_state, "Kitchen"),
            device("light.lamp", "Reading light", lamp_state, "Kitchen", is_alias=True),
            device("cover.blind", "Blind", "closed", "Kitchen"),
            device("climate.heater", "Heater", "off", "Kitchen", ["21 C"]),
        ]}, parse_result=False)

    fixed, states = render("off").split("State now (anything not listed is off or closed):")
    assert fixed.splitlines()[2:] == [
        "lock 'Front door'", "scene 'Movie'", "## Area: Kitchen",
        "light 'Lamp' / 'Reading light'", "cover 'Blind'", "climate 'Heater'",
    ]
    *states, date, instruction = states.split("\n")
    assert states == ["", "'Front door' = locked", "## Area: Kitchen", "'Heater' = off;21 C"]
    assert date.startswith("The current time and date is ") and instruction == "User instruction:"

    fixed_on, states_on = render("on").split("State now (anything not listed is off or closed):")
    assert fixed_on == fixed
    assert "'Lamp' = on" in states_on and "Reading light" not in states_on
