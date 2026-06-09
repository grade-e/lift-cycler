from lift_durability_tester.common.config import DEFAULT_CONFIG
from lift_durability_tester.common.config import deep_merge
from lift_durability_tester.common.config import load_config


def test_load_config_returns_deepcopy_of_defaults():
    config = load_config(None)

    config["test"]["timing"]["poll_interval_sec"] = 123.0
    config["lift"]["commands"]["up"]["expected_paths"][0][0] = "mutated"

    assert DEFAULT_CONFIG["test"]["timing"]["poll_interval_sec"] == 0.05
    assert DEFAULT_CONFIG["lift"]["commands"]["up"]["expected_paths"][0][0] == "down"


def test_deep_merge_does_not_alias_defaults():
    config = deep_merge(DEFAULT_CONFIG, {"test": {"repeat_count": 1}})

    config["lift"]["commands"]["down"]["valid_start_states"].append("mutated")

    assert "mutated" not in DEFAULT_CONFIG["lift"]["commands"]["down"]["valid_start_states"]
