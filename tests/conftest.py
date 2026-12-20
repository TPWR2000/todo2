"""Shared fixtures for unit and integration tests."""

from unittest.mock import Mock

import pytest

from models.task import Task
from repositories.task_repository import SqliteTaskRepository, TaskRepository
from services.task_service import TaskService


@pytest.fixture
def mock_repository() -> Mock:
    """Return a strict mock implementing the repository contract."""
    return Mock(spec=TaskRepository)


@pytest.fixture
def task_service(mock_repository: Mock) -> TaskService:
    """Return a service wired to the mocked repository."""
    return TaskService(mock_repository)


@pytest.fixture
def sample_task() -> Task:
    """Return a reusable domain task."""
    return Task(
        id=7,
        title="Write tests",
        description="Cover service and repository behavior",
        priority="high",
        due_date="2026-12-31",
        is_completed=False,
        created_at="2026-12-20T20:00:00+00:00",
    )


@pytest.fixture
def temporary_service(tmp_path) -> tuple[SqliteTaskRepository, TaskService]:
    """Return real SQLite repository and service backed by a temporary file."""
    repository = SqliteTaskRepository(str(tmp_path / "task_manager.db"))
    return repository, TaskService(repository)
