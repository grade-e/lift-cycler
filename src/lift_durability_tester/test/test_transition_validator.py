from lift_durability_tester.common.config import DEFAULT_CONFIG
from lift_durability_tester.cycle.transition_validator import TransitionValidator


def test_up_allows_middle_and_direct_paths():
    validator = TransitionValidator(DEFAULT_CONFIG["lift"])

    assert validator.validate_initial("up", "down")[0]
    assert validator.validate_observed_path("up", ["down", "middle"])[0]
    assert validator.validate_observed_path("up", ["down", "middle", "up"])[0]
    assert validator.validate_observed_path("up", ["down", "up"])[0]


def test_down_rejects_reverse_transition():
    validator = TransitionValidator(DEFAULT_CONFIG["lift"])

    valid, error_code, _ = validator.validate_observed_path("down", ["up", "middle", "up"])

    assert not valid
    assert error_code == "reverse_transition"


def test_middle_required_rejects_direct_path():
    config = DEFAULT_CONFIG["lift"].copy()
    config["commands"] = dict(DEFAULT_CONFIG["lift"]["commands"])
    config["commands"]["up"] = dict(DEFAULT_CONFIG["lift"]["commands"]["up"])
    config["commands"]["up"]["middle_required"] = True
    validator = TransitionValidator(config)

    valid, error_code, _ = validator.validate_observed_path("up", ["down", "up"])

    assert not valid
    assert error_code == "unexpected_transition"
