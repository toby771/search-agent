
from research_logging.source_validator import validate_source


def test_valid_source():
    result = validate_source(
        title="React Documentation",
        url="https://react.dev/learn#overview",
        content="React is a JavaScript library. " * 20,
    )

    assert result["valid"] is True
    assert result["url"] == "https://react.dev/learn"
    assert result["content_hash"]
    print("Valid source test passed")


def test_short_content():
    result = validate_source(
        title="React",
        url="https://react.dev/",
        content="Too short",
    )

    assert result["valid"] is False
    print("Short content test passed")


def test_missing_title():
    result = validate_source(
        title="",
        url="https://react.dev/",
        content="React documentation content. " * 20,
    )

    assert result["valid"] is False
    print("Missing title test passed")


def test_duplicate_hash():
    content = "React is a JavaScript library. " * 20

    first = validate_source(
        "React",
        "https://react.dev/",
        content,
    )

    second = validate_source(
        "React",
        "https://react.dev/",
        content,
    )

    assert first["content_hash"] == second["content_hash"]
    print("Content hash test passed")


if __name__ == "__main__":
    test_valid_source()
    test_short_content()
    test_missing_title()
    test_duplicate_hash()

    print("\nAll tests passed!")
