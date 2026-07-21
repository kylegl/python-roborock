"""Test cases for the containers module."""

import dataclasses
from dataclasses import dataclass
from typing import Any

import pytest

from roborock.data.containers import (
    HomeData,
    HomeDataDevice,
    HomeDataScene,
    RoborockBase,
    RoborockCategory,
    UserData,
    _camelize,
    _decamelize,
)
from roborock.roborock_message import RoborockDataProtocol, RoborockMessageProtocol
from tests.mock_data import (
    HOME_DATA_RAW,
    HOME_DATA_SCENES_RAW,
    K_VALUE,
    LOCAL_KEY,
    USER_DATA,
)


@dataclass
class SimpleObject(RoborockBase):
    """Simple object for testing serialization."""

    name: str | None = None
    value: int | None = None


@dataclass
class ComplexObject(RoborockBase):
    """Complex object for testing serialization."""

    simple: SimpleObject | None = None
    items: list[str] | None = None
    value: int | None = None
    nested_dict: dict[str, SimpleObject] | None = None
    nested_list: list[SimpleObject] | None = None
    any: Any | None = None
    nested_int_dict: dict[int, SimpleObject] | None = None


@dataclass
class BoolFeatures(RoborockBase):
    """Complex object for testing serialization."""

    my_flag_supported: bool | None = None
    my_flag_2_supported: bool | None = None
    is_ces_2022_supported: bool | None = None


def test_simple_object() -> None:
    """Test serialization and deserialization of a simple object."""

    obj = SimpleObject(name="Test", value=42)
    serialized = obj.as_dict()
    assert serialized == {"name": "Test", "value": 42}
    deserialized = SimpleObject.from_dict(serialized)
    assert deserialized.name == "Test"
    assert deserialized.value == 42


def test_complex_object() -> None:
    """Test serialization and deserialization of a complex object."""
    simple = SimpleObject(name="Nested", value=100)
    obj = ComplexObject(
        simple=simple,
        items=["item1", "item2"],
        value=200,
        nested_dict={
            "nested1": SimpleObject(name="Nested1", value=1),
            "nested2": SimpleObject(name="Nested2", value=2),
        },
        nested_int_dict={
            10: SimpleObject(name="IntKey1", value=10),
        },
        nested_list=[SimpleObject(name="Nested3", value=3), SimpleObject(name="Nested4", value=4)],
        any="This can be anything",
    )
    serialized = obj.as_dict()
    assert serialized == {
        "simple": {"name": "Nested", "value": 100},
        "items": ["item1", "item2"],
        "value": 200,
        "nestedDict": {
            "nested1": {"name": "Nested1", "value": 1},
            "nested2": {"name": "Nested2", "value": 2},
        },
        "nestedIntDict": {
            10: {"name": "IntKey1", "value": 10},
        },
        "nestedList": [
            {"name": "Nested3", "value": 3},
            {"name": "Nested4", "value": 4},
        ],
        "any": "This can be anything",
    }
    deserialized = ComplexObject.from_dict(serialized)
    assert deserialized.simple.name == "Nested"
    assert deserialized.simple.value == 100
    assert deserialized.items == ["item1", "item2"]
    assert deserialized.value == 200
    assert deserialized.nested_dict == {
        "nested1": SimpleObject(name="Nested1", value=1),
        "nested2": SimpleObject(name="Nested2", value=2),
    }
    assert deserialized.nested_int_dict == {
        10: SimpleObject(name="IntKey1", value=10),
    }
    assert deserialized.nested_list == [
        SimpleObject(name="Nested3", value=3),
        SimpleObject(name="Nested4", value=4),
    ]
    assert deserialized.any == "This can be anything"


@pytest.mark.parametrize(
    ("data"),
    [
        {
            "nested_int_dict": {10: {"name": "IntKey1", "value": 10}},
        },
        {
            "nested_int_dict": {"10": {"name": "IntKey1", "value": 10}},
        },
    ],
)
def test_from_dict_key_types(data: dict) -> None:
    """Test serialization and deserialization of a complex object."""
    obj = ComplexObject.from_dict(data)
    assert obj.nested_int_dict == {
        10: SimpleObject(name="IntKey1", value=10),
    }


def test_ignore_unknown_keys() -> None:
    """Test that we don't fail on unknown keys."""
    data = {
        "ignored_key": "This key should be ignored",
        "name": "named_object",
        "value": 42,
    }
    deserialized = SimpleObject.from_dict(data)
    assert deserialized.name == "named_object"
    assert deserialized.value == 42


def test_user_data():
    ud = UserData.from_dict(USER_DATA)
    assert ud.uid == 123456
    assert ud.tokentype == "token_type"
    assert ud.token == "abc123"
    assert ud.rruid == "abc123"
    assert ud.region == "us"
    assert ud.country == "US"
    assert ud.countrycode == "1"
    assert ud.nickname == "user_nickname"
    assert ud.rriot.u == "user123"
    assert ud.rriot.s == "pass123"
    assert ud.rriot.h == "unknown123"
    assert ud.rriot.k == K_VALUE
    assert ud.rriot.r.r == "US"
    assert ud.rriot.r.a == "https://api-us.roborock.com"
    assert ud.rriot.r.m == "tcp://mqtt-us.roborock.com:8883"
    assert ud.rriot.r.l == "https://wood-us.roborock.com"
    assert ud.tuya_device_state == 2
    assert ud.avatarurl == "https://files.roborock.com/iottest/default_avatar.png"


def test_scene_preserves_rich_routine_definition() -> None:
    """A scene retains the ordered, descriptive definition returned by the Web API."""
    raw_scene = HOME_DATA_SCENES_RAW[0]
    scene = HomeDataScene.from_dict(raw_scene)

    assert scene.id == 1234567
    assert scene.name == "My plan"
    assert scene.param == raw_scene["param"]
    assert scene.enabled is True
    assert scene.extra is None
    assert scene.type == "WORKFLOW"
    assert scene.raw_data == raw_scene
    assert scene.as_dict() == raw_scene

    actions = scene.actions
    assert [action["id"] for action in actions] == [5, 4]
    assert [action["finishDpIds"] for action in actions] == [[130], [130]]

    whole_home = scene.parsed_action_param(actions[0])
    assert whole_home is not None
    assert whole_home["method"] == "do_scenes_app_start"
    assert whole_home["params"] == [
        {
            "fan_power": 104,
            "water_box_mode": 200,
            "mop_mode": 300,
            "mop_template_id": 300,
            "repeat": 1,
            "auto_dustCollection": 1,
            "source": 101,
        }
    ]

    segments = scene.parsed_action_param(actions[1])
    assert segments is not None
    segment_settings = segments["params"]["data"][0]
    assert [segment["sid"] for segment in segment_settings["segs"]] == [19, 18, 22, 21, 16]
    assert segment_settings["fan_power"] == 105
    assert segment_settings["water_box_mode"] == 201
    assert segment_settings["mop_mode"] == 300
    assert segment_settings["mop_template_id"] == 300
    assert segment_settings["repeat"] == 1
    assert segment_settings["clean_order_mode"] == 1
    assert segment_settings["auto_dry"] == 1
    assert segment_settings["auto_dustCollection"] == 1


def test_scene_tolerates_malformed_and_unknown_data() -> None:
    """Firmware variants remain inspectable even when param cannot be parsed."""
    raw_scene: dict[str, Any] = {
        "id": 7,
        "name": "Variant",
        "param": "{not-json",
        "enabled": "firmware-specific",
        "regionField": {"future": True},
    }

    scene = HomeDataScene.from_dict(raw_scene)

    assert scene.parsed_param is None
    assert scene.actions == []
    assert scene.raw_data == raw_scene
    assert scene.unknown_fields == {"regionField": {"future": True}}
    assert scene.as_dict() == raw_scene
    assert scene == HomeDataScene(id=7, name="Variant")

    raw_scene["regionField"]["future"] = False
    assert scene.raw_data["regionField"] == {"future": True}


def test_scene_accepts_unknown_parsed_param_shapes() -> None:
    """Unknown JSON shapes are preserved without being treated as known actions."""
    raw_scene: dict[str, Any] = {
        "id": 8,
        "name": "Future variant",
        "param": {"firmwareShape": [1, 2, 3]},
    }
    scene = HomeDataScene.from_dict(raw_scene)

    assert scene.parsed_param == {"firmwareShape": [1, 2, 3]}
    assert scene.actions == []
    assert scene.as_dict() == raw_scene
    assert scene.parsed_action_param({"param": "not-json"}) is None
    assert scene.parsed_action_param({"param": {"future": True}}) == {"future": True}


def test_home_data():
    hd = HomeData.from_dict(HOME_DATA_RAW)
    assert hd.id == 123456
    assert hd.name == "My Home"
    assert hd.lon is None
    assert hd.lat is None
    assert hd.geo_name is None
    product = hd.products[0]
    assert product.id == "product-id-s7-maxv"
    assert product.name == "Roborock S7 MaxV"
    assert product.code == "a27"
    assert product.model == "roborock.vacuum.a27"
    assert product.icon_url is None
    assert product.attribute is None
    assert product.capability == 0
    assert product.category == RoborockCategory.VACUUM
    schema = product.schema
    assert schema[0].id == "101"
    assert schema[0].name == "rpc_request"
    assert schema[0].code == "rpc_request_code"
    assert schema[0].mode == "rw"
    assert schema[0].type == "RAW"
    assert schema[0].product_property is None
    assert schema[0].desc is None
    assert product.supported_schema_codes == {
        "additional_props",
        "battery",
        "charge_status",
        "drying_status",
        "error_code",
        "fan_power",
        "filter_life",
        "main_brush_life",
        "rpc_request_code",
        "rpc_response",
        "side_brush_life",
        "state",
        "task_cancel_in_motion",
        "task_cancel_low_power",
        "task_complete",
        "water_box_mode",
    }
    assert product.supported_schema_ids == {
        int(v)
        for v in (
            RoborockMessageProtocol.RPC_REQUEST,
            RoborockMessageProtocol.RPC_RESPONSE,
            RoborockDataProtocol.ERROR_CODE,
            RoborockDataProtocol.STATE,
            RoborockDataProtocol.BATTERY,
            RoborockDataProtocol.FAN_POWER,
            RoborockDataProtocol.WATER_BOX_MODE,
            RoborockDataProtocol.MAIN_BRUSH_WORK_TIME,
            RoborockDataProtocol.SIDE_BRUSH_WORK_TIME,
            RoborockDataProtocol.FILTER_WORK_TIME,
            RoborockDataProtocol.ADDITIONAL_PROPS,
            RoborockDataProtocol.TASK_COMPLETE,
            RoborockDataProtocol.TASK_CANCEL_LOW_POWER,
            RoborockDataProtocol.TASK_CANCEL_IN_MOTION,
            RoborockDataProtocol.CHARGE_STATUS,
            RoborockDataProtocol.DRYING_STATUS,
        )
    }

    device = hd.devices[0]
    assert device.duid == "abc123"
    assert device.name == "Roborock S7 MaxV"
    assert device.attribute is None
    assert device.active_time == 1672364449
    assert device.local_key == LOCAL_KEY
    assert device.runtime_env is None
    assert device.time_zone_id == "America/Los_Angeles"
    assert device.icon_url == "no_url"
    assert device.product_id == "product-id-s7-maxv"
    assert device.lon is None
    assert device.lat is None
    assert not device.share
    assert device.share_time is None
    assert device.online
    assert device.fv == "02.56.02"
    assert device.pv == "1.0"
    assert device.room_id == 2362003
    assert device.tuya_uuid is None
    assert not device.tuya_migrated
    assert device.extra == '{"RRPhotoPrivacyVersion": "1"}'
    assert device.sn == "abc123"
    assert device.feature_set == "2234201184108543"
    assert device.new_feature_set == "0000000000002041"
    # status = device.device_status
    # assert status.name ==
    assert device.silent_ota_switch
    assert hd.rooms[0].id == 2362048
    assert hd.rooms[0].name == "Example room 1"


def test_serialize_and_unserialize():
    ud = UserData.from_dict(USER_DATA)
    ud_dict = ud.as_dict()
    assert ud_dict == USER_DATA


def test_boolean_features() -> None:
    """Test serialization and deserialization of BoolFeatures."""
    obj = BoolFeatures(my_flag_supported=True, my_flag_2_supported=False, is_ces_2022_supported=True)
    serialized = obj.as_dict()
    assert serialized == {
        "myFlagSupported": True,
        "myFlag2Supported": False,
        "isCes2022Supported": True,
    }
    deserialized = BoolFeatures.from_dict(serialized)
    assert dataclasses.asdict(deserialized) == {
        "my_flag_supported": True,
        "my_flag_2_supported": False,
        "is_ces_2022_supported": True,
    }


@pytest.mark.parametrize(
    "input_str,expected",
    [
        ("simpleTest", "simple_test"),
        ("testValue", "test_value"),
        ("anotherExampleHere", "another_example_here"),
        ("isCes2022Supported", "is_ces_2022_supported"),
        ("isThreeDMappingInnerTestSupported", "is_three_d_mapping_inner_test_supported"),
    ],
)
def test_decamelize_function(input_str: str, expected: str) -> None:
    """Test the _decamelize function."""

    assert _decamelize(input_str) == expected
    assert _camelize(expected) == input_str


def test_offline_device() -> None:
    """Test that a HomeDataDevice response from an offline device is handled correctly."""
    data = {
        "duid": "xxxxxx",
        "name": "S6 Pure",
        "localKey": "yyyyy",
        "productId": "zzzzz",
        "activeTime": 1765277892,
        "timeZoneId": "Europe/Moscow",
        "iconUrl": "",
        "share": False,
        "online": False,
        "pv": "1.0",
        "tuyaMigrated": False,
        "extra": "{}",
        "deviceStatus": {},
        "silentOtaSwitch": False,
        "f": False,
    }
    device = HomeDataDevice.from_dict(data)
    assert device.duid == "xxxxxx"
    assert device.name == "S6 Pure"
    assert device.local_key == "yyyyy"
    assert device.product_id == "zzzzz"
    assert device.active_time == 1765277892
    assert device.time_zone_id == "Europe/Moscow"
    assert not device.online
    assert device.fv is None
