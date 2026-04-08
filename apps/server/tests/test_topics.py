from openits_server.mqtt.topics import TopicDescriptor, build_topic, parse_topic


def test_build_topic_for_intersection_status() -> None:
    topic = build_topic("seoul-demo", "ICN-0042", "status")

    assert topic == "openits/seoul-demo/ICN-0042/status"


def test_parse_topic_round_trips_descriptor() -> None:
    descriptor = parse_topic("openits/seoul-demo/ICN-0042/command")

    assert descriptor == TopicDescriptor(
        city_id="seoul-demo",
        intersection_id="ICN-0042",
        channel="command",
    )
