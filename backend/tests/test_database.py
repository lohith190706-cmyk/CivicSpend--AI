"""Tests for database connection handling and session lifecycle."""

from unittest.mock import MagicMock, patch

from sqlalchemy.exc import OperationalError

from app.database.session import check_database_health, get_db


def test_check_database_health_success() -> None:
    mock_conn = MagicMock()
    mock_engine = MagicMock()
    mock_engine.connect.return_value.__enter__.return_value = mock_conn

    result = check_database_health(target_engine=mock_engine)
    assert result["connected"] is True
    assert result["status"] == "connected"
    mock_conn.execute.assert_called_once()


def test_check_database_health_handles_sqlalchemy_error() -> None:
    mock_engine = MagicMock()
    mock_engine.connect.side_effect = OperationalError("SELECT 1", {}, Exception("down"))

    result = check_database_health(target_engine=mock_engine)
    assert result["connected"] is False
    assert result["status"] == "disconnected"
    assert "down" not in result["detail"]


def test_get_db_closes_session_after_use() -> None:
    mock_session = MagicMock()
    with patch("app.database.session.SessionLocal", return_value=mock_session):
        gen = get_db()
        yielded = next(gen)
        assert yielded is mock_session
        try:
            next(gen)
        except StopIteration:
            pass
        mock_session.close.assert_called_once()
