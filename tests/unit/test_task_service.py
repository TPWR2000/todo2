"""Unit tests for task business logic using a mocked repository."""

from unittest.mock import Mock

import pytest

from exceptions import TaskNotFoundError, TaskValidationError
from models.task import Task
from services.task_service import TaskService


def test_create_task_normalizes_input(task_service: TaskService, mock_repository: Mock) -> None:
    # Arrange
    created_task = Task(10, "Buy milk", "Low fat", "medium", None, False)
    mock_repository.create_task.return_value = created_task

    # Act
    result = task_service.create_task("  Buy milk  ", "  Low fat  ", "MEDIUM", "")

    # Assert
    assert result == created_task
    submitted_task = mock_repository.create_task.call_args.args[0]
    assert submitted_task.title == "Buy milk"
    assert submitted_task.description == "Low fat"
    assert submitted_task.priority == "medium"
    assert submitted_task.due_date is None


@pytest.mark.parametrize("title", ["", "   ", None])
def test_create_task_rejects_empty_title(
    task_service: TaskService, mock_repository: Mock, title
) -> None:
    # Arrange
    mock_repository.create_task.reset_mock()

    # Act / Assert
    with pytest.raises(TaskValidationError, match="Title cannot be empty"):
        task_service.create_task(title)
    mock_repository.create_task.assert_not_called()


@pytest.mark.parametrize("priority", ["urgent", "", None, 5])
def test_create_task_rejects_invalid_priority(
    task_service: TaskService, mock_repository: Mock, priority
) -> None:
    # Arrange
    mock_repository.create_task.reset_mock()

    # Act / Assert
    with pytest.raises(TaskValidationError, match="Priority must be"):
        task_service.create_task("Valid title", priority=priority)
    mock_repository.create_task.assert_not_called()


@pytest.mark.parametrize("due_date", ["2026-02-30", "31-12-2026", 20261231])
def test_create_task_rejects_invalid_due_date(
    task_service: TaskService, mock_repository: Mock, due_date
) -> None:
    # Arrange
    mock_repository.create_task.reset_mock()

    # Act / Assert
    with pytest.raises(TaskValidationError, match="Due date must use"):
        task_service.create_task("Valid title", due_date=due_date)
    mock_repository.create_task.assert_not_called()


def test_update_task_changes_only_supplied_fields(
    task_service: TaskService, mock_repository: Mock, sample_task: Task
) -> None:
    # Arrange
    mock_repository.get_task_by_id.return_value = sample_task
    mock_repository.update_task.return_value = sample_task

    # Act
    result = task_service.update_task(sample_task.id, title="  Updated title  ")

    # Assert
    assert result is sample_task
    assert sample_task.title == "Updated title"
    assert sample_task.description == "Cover service and repository behavior"
    mock_repository.update_task.assert_called_once_with(sample_task)


def test_update_task_propagates_missing_task(
    task_service: TaskService, mock_repository: Mock
) -> None:
    # Arrange
    mock_repository.get_task_by_id.side_effect = TaskNotFoundError("missing")

    # Act / Assert
    with pytest.raises(TaskNotFoundError, match="missing"):
        task_service.update_task(999, title="New title")


def test_toggle_task_completion_inverts_state(
    task_service: TaskService, mock_repository: Mock, sample_task: Task
) -> None:
    # Arrange
    mock_repository.get_task_by_id.return_value = sample_task
    mock_repository.update_task.return_value = sample_task

    # Act
    result = task_service.toggle_task_completion(sample_task.id)

    # Assert
    assert result.is_completed is True
    mock_repository.update_task.assert_called_once_with(sample_task)


@pytest.mark.parametrize("task_id", [None, "3", True, 2.5])
def test_delete_task_rejects_invalid_identifier(
    task_service: TaskService, mock_repository: Mock, task_id
) -> None:
    # Arrange
    mock_repository.get_task_by_id.reset_mock()
    mock_repository.delete_task.reset_mock()

    # Act / Assert
    with pytest.raises(TaskValidationError, match="Task identifier"):
        task_service.delete_task(task_id)
    mock_repository.get_task_by_id.assert_not_called()
    mock_repository.delete_task.assert_not_called()


def test_delete_task_checks_existence_before_delete(
    task_service: TaskService, mock_repository: Mock, sample_task: Task
) -> None:
    # Arrange
    mock_repository.get_task_by_id.return_value = sample_task

    # Act
    task_service.delete_task(sample_task.id)

    # Assert
    mock_repository.get_task_by_id.assert_called_once_with(sample_task.id)
    mock_repository.delete_task.assert_called_once_with(sample_task.id)


@pytest.mark.parametrize("status_filter", ["finished", "", None, 1])
def test_list_tasks_rejects_invalid_status(
    task_service: TaskService, mock_repository: Mock, status_filter
) -> None:
    # Arrange
    mock_repository.list_tasks.reset_mock()

    # Act / Assert
    with pytest.raises(TaskValidationError, match="Status filter"):
        task_service.list_tasks(status_filter=status_filter)
    mock_repository.list_tasks.assert_not_called()


def test_list_tasks_rejects_invalid_priority_filter(
    task_service: TaskService, mock_repository: Mock
) -> None:
    # Arrange
    mock_repository.list_tasks.reset_mock()

    # Act / Assert
    with pytest.raises(TaskValidationError, match="Priority must be"):
        task_service.list_tasks(priority_filter="critical")
    mock_repository.list_tasks.assert_not_called()


def test_list_tasks_passes_valid_filters_to_repository(
    task_service: TaskService, mock_repository: Mock
) -> None:
    # Arrange
    mock_repository.list_tasks.return_value = []

    # Act
    result = task_service.list_tasks("pending", "HIGH", "test")

    # Assert
    assert result == []
    mock_repository.list_tasks.assert_called_once_with("pending", "high", "test")


def test_get_statistics_uses_repository_statistics(
    task_service: TaskService, mock_repository: Mock
) -> None:
    # Arrange
    expected = {
        "total": 4,
        "completed": 3,
        "pending": 1,
        "completion_percentage": 75.0,
    }
    mock_repository.get_statistics.return_value = expected

    # Act
    result = task_service.get_statistics()

    # Assert
    assert result == expected
