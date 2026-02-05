from package_sentinel.config import Rule
from package_sentinel.rules import matches_rule


def test_rule_matching() -> None:
    payload = {"entity_id": "binary_sensor.package", "event_type": "package_detected"}

    assert matches_rule(Rule(entity_id="binary_sensor.package"), payload)
    assert matches_rule(Rule(event_type="package_detected"), payload)
    assert matches_rule(Rule(entity_id="binary_sensor.package", event_type="package_detected"), payload)

    assert not matches_rule(Rule(entity_id="binary_sensor.other"), payload)
    assert not matches_rule(Rule(event_type="motion"), payload)
    assert not matches_rule(Rule(), payload)
