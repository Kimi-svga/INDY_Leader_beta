"""Tests for database module."""

import os
import tempfile

import pytest

from indy_bot.database import Database


@pytest.fixture
def db():
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    database = Database(db_path)
    yield database
    os.unlink(db_path)


class TestDatabaseInit:
    def test_database_creates_tables(self, db):
        conn = db._connect()
        c = conn.cursor()
        c.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in c.fetchall()]
        conn.close()
        assert 'users' in tables
        assert 'stats' in tables
        assert 'user_states' in tables
        assert 'tickets' in tables
        assert 'beta_feedback' in tables


class TestUserManagement:
    def test_add_new_user(self, db):
        db.add_user(12345, 'testuser', 'Test')
        level = db.get_user_level(12345)
        assert level == 'novice'

    def test_update_existing_user(self, db):
        db.add_user(12345, 'testuser', 'Test')
        db.add_user(12345, 'newuser', 'NewTest')
        users = db.get_all_users()
        assert 12345 in users

    def test_set_user_level(self, db):
        db.add_user(12345, 'testuser', 'Test')
        db.set_user_level(12345, 'pro')
        level = db.get_user_level(12345)
        assert level == 'pro'

    def test_get_user_level_default(self, db):
        level = db.get_user_level(99999)
        assert level == 'novice'


class TestCommandLogging:
    def test_log_command(self, db):
        db.log_command(12345, 'start', 100)
        stats = db.get_stats()
        assert stats['commands'] == 1

    def test_get_stats(self, db):
        db.add_user(12345, 'testuser', 'Test')
        db.log_command(12345, 'start', 100)
        db.log_command(12345, 'help', 50)
        stats = db.get_stats()
        assert stats['users'] == 1
        assert stats['commands'] == 2
        assert stats['avg_duration'] == 75.0

    def test_get_command_stats(self, db):
        db.log_command(12345, 'start', 100)
        db.log_command(12345, 'start', 100)
        db.log_command(12345, 'help', 50)
        cmd_stats = db.get_command_stats()
        assert len(cmd_stats) == 2
        assert cmd_stats[0][0] == 'start'
        assert cmd_stats[0][1] == 2


class TestUserStates:
    def test_set_and_get_state(self, db):
        db.set_state(12345, 'waiting_year', '2026')
        state, data = db.get_state(12345)
        assert state == 'waiting_year'
        assert data == '2026'

    def test_clear_state(self, db):
        db.set_state(12345, 'waiting_year')
        db.clear_state(12345)
        state, data = db.get_state(12345)
        assert state is None
        assert data is None

    def test_get_state_default(self, db):
        state, data = db.get_state(99999)
        assert state is None
        assert data is None


class TestTickets:
    def test_create_ticket(self, db):
        ticket_id = db.create_ticket(12345, 'Test issue', 'test@example.com')
        assert ticket_id > 0

    def test_get_open_tickets(self, db):
        db.create_ticket(12345, 'Issue 1', 'contact1')
        db.create_ticket(12346, 'Issue 2', 'contact2')
        tickets = db.get_open_tickets()
        assert len(tickets) == 2

    def test_close_ticket(self, db):
        ticket_id = db.create_ticket(12345, 'Test issue', 'contact')
        db.close_ticket(ticket_id)
        tickets = db.get_open_tickets()
        assert len(tickets) == 0


class TestFeedback:
    def test_add_feedback(self, db):
        db.add_feedback(12345, 'Test feedback')
        feedback = db.get_feedback()
        assert len(feedback) == 1
        assert feedback[0][2] == 'Test feedback'

    def test_get_feedback_limit(self, db):
        for i in range(10):
            db.add_feedback(12345, f'Feedback {i}')
        feedback = db.get_feedback(limit=5)
        assert len(feedback) == 5
