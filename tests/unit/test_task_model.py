"""Unit tests for the task domain model."""

from datetime import datetime

from models.task import Task, current_timestamp


def test_task_stores_all_domain_fields() -> None:
    # Arrange
    task = Task(
        id=1,
        title="Review",
        description="Review changes",
        priority="medium",
        due_date="2026-12-31",
        is_completed=False,
    )

    # Act
    result = task

    # Assert
    assert result.id == 1
    assert result.title == "Review"
    assert result.description == "Review changes"
    assert result.priority == "medium"
    assert result.due_date == "2026-12-31"
    assert result.is_completed is False


def test_current_timestamp_is_valid_iso_utc_timestamp() -> None:
    # Arrange
    timestamp = current_timestamp()

    # Act
    parsed_timestamp = datetime.fromisoformat(timestamp)

    # Assert
    assert parsed_timestamp.tzinfo is not None
    assert timestamp.endswith("+00:00")
