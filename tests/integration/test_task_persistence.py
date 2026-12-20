"""Integration tests for service and SQLite repository cooperation."""

import pytest

from exceptions import TaskNotFoundError
from repositories.task_repository import SqliteTaskRepository
from services.task_service import TaskService


def test_create_task_persists_complete_record(temporary_service) -> None:
    # Arrange
    repository, service = temporary_service

    # Act
    created = service.create_task(
        "Ship release",
        "Prepare the production package",
        "high",
        "2026-12-31",
    )

    # Assert
    loaded = repository.get_task_by_id(created.id)
    assert loaded.title == "Ship release"
    assert loaded.description == "Prepare the production package"
    assert loaded.priority == "high"
    assert loaded.due_date == "2026-12-31"
    assert loaded.is_completed is False


def test_get_task_returns_persisted_task(temporary_service) -> None:
    # Arrange
    _, service = temporary_service
    created = service.create_task("Read documentation")

    # Act
    result = service.get_task(created.id)

    # Assert
    assert result == created


def test_update_task_persists_changes(temporary_service) -> None:
    # Arrange
    repository, service = temporary_service
    created = service.create_task("Original", "Before", "low")

    # Act
    updated = service.update_task(
        created.id,
        title="Changed",
        description="After",
        priority="high",
        due_date="2027-01-15",
    )

    # Assert
    loaded = repository.get_task_by_id(created.id)
    assert loaded.title == "Changed"
    assert loaded.description == "After"
    assert loaded.priority == "high"
    assert loaded.due_date == "2027-01-15"


def test_update_task_can_remove_due_date(temporary_service) -> None:
    # Arrange
    _, service = temporary_service
    created = service.create_task("Timed task", due_date="2026-12-31")

    # Act
    updated = service.update_task(created.id, due_date="")

    # Assert
    assert updated.due_date is None


def test_toggle_completion_persists_state(temporary_service) -> None:
    # Arrange
    repository, service = temporary_service
    created = service.create_task("Complete me")

    # Act
    completed = service.toggle_task_completion(created.id)
    toggled_again = service.toggle_task_completion(created.id)

    # Assert
    assert completed.is_completed is True
    assert toggled_again.is_completed is False
    assert repository.get_task_by_id(created.id).is_completed is False


def test_delete_task_removes_record(temporary_service) -> None:
    # Arrange
    repository, service = temporary_service
    created = service.create_task("Delete me")

    # Act
    service.delete_task(created.id)

    # Assert
    with pytest.raises(TaskNotFoundError):
        repository.get_task_by_id(created.id)


def test_list_tasks_returns_all_saved_tasks(temporary_service) -> None:
    # Arrange
    _, service = temporary_service
    service.create_task("First")
    service.create_task("Second")

    # Act
    result = service.list_tasks()

    # Assert
    assert len(result) == 2
    assert {task.title for task in result} == {"First", "Second"}


def test_filter_completed_tasks(temporary_service) -> None:
    # Arrange
    _, service = temporary_service
    pending = service.create_task("Pending")
    completed = service.create_task("Completed")
    service.toggle_task_completion(completed.id)

    # Act
    result = service.list_tasks(status_filter="completed")

    # Assert
    assert [task.id for task in result] == [completed.id]
    assert pending.id not in [task.id for task in result]


def test_filter_pending_tasks(temporary_service) -> None:
    # Arrange
    _, service = temporary_service
    pending = service.create_task("Pending")
    completed = service.create_task("Completed")
    service.toggle_task_completion(completed.id)

    # Act
    result = service.list_tasks(status_filter="pending")

    # Assert
    assert [task.id for task in result] == [pending.id]


def test_filter_tasks_by_priority_case_insensitively(temporary_service) -> None:
    # Arrange
    _, service = temporary_service
    service.create_task("Low priority", priority="low")
    service.create_task("High priority", priority="HIGH")

    # Act
    result = service.list_tasks(priority_filter="HIGH")

    # Assert
    assert len(result) == 1
    assert result[0].title == "High priority"


def test_search_matches_title(temporary_service) -> None:
    # Arrange
    _, service = temporary_service
    service.create_task("Quarterly Planning")
    service.create_task("Buy groceries")

    # Act
    result = service.list_tasks(search_query="quarter")

    # Assert
    assert len(result) == 1
    assert result[0].title == "Quarterly Planning"


def test_search_matches_description(temporary_service) -> None:
    # Arrange
    _, service = temporary_service
    service.create_task("One", "Review database migrations")
    service.create_task("Two", "Call the dentist")

    # Act
    result = service.list_tasks(search_query="DATABASE")

    # Assert
    assert len(result) == 1
    assert result[0].title == "One"


def test_combined_filters_match_saved_data(temporary_service) -> None:
    # Arrange
    _, service = temporary_service
    matching = service.create_task("Deploy app", "Production", "high")
    service.toggle_task_completion(matching.id)
    service.create_task("Deploy tests", "Staging", "medium")

    # Act
    result = service.list_tasks(
        status_filter="completed",
        priority_filter="high",
        search_query="deploy",
    )

    # Assert
    assert [task.id for task in result] == [matching.id]


def test_statistics_reflect_saved_tasks(temporary_service) -> None:
    # Arrange
    _, service = temporary_service
    first = service.create_task("First")
    second = service.create_task("Second")
    service.toggle_task_completion(first.id)

    # Act
    result = service.get_statistics()

    # Assert
    assert result == {
        "total": 2,
        "completed": 1,
        "pending": 1,
        "completion_percentage": 50.0,
    }


def test_empty_repository_statistics(temporary_service) -> None:
    # Arrange
    _, service = temporary_service

    # Act
    result = service.get_statistics()

    # Assert
    assert result["total"] == 0
    assert result["completed"] == 0
    assert result["pending"] == 0
    assert result["completion_percentage"] == 0.0


def test_repository_reinitialization_restores_tasks(tmp_path) -> None:
    # Arrange
    database_path = str(tmp_path / "persistent.db")
    first_repository = SqliteTaskRepository(database_path)
    first_service = TaskService(first_repository)
    created = first_service.create_task("Persistent task")

    # Act
    second_repository = SqliteTaskRepository(database_path)
    loaded = second_repository.get_task_by_id(created.id)

    # Assert
    assert loaded.title == "Persistent task"


def test_missing_task_raises_task_not_found(temporary_service) -> None:
    # Arrange
    repository, _ = temporary_service

    # Act / Assert
    with pytest.raises(TaskNotFoundError):
        repository.get_task_by_id(404)
