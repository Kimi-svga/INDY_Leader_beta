"""Tests for logger module."""

import logging

import pytest

from indy_bot.logger import BetaLogger, log


class TestBetaLogger:
    def test_logger_creation(self):
        logger = BetaLogger("test_logger")
        assert logger.name == "test_logger"
        assert logger.logger is not None

    def test_logger_has_handlers(self):
        logger = BetaLogger("test_logger2")
        assert len(logger.logger.handlers) >= 3

    def test_color_scheme(self):
        assert "DEBUG" in BetaLogger.COLORS
        assert "INFO" in BetaLogger.COLORS
        assert "ERROR" in BetaLogger.COLORS
        assert "RESET" in BetaLogger.COLORS

    def test_emoji_scheme(self):
        assert "DEBUG" in BetaLogger.EMOJIS
        assert "INFO" in BetaLogger.EMOJIS
        assert "ERROR" in BetaLogger.EMOJIS

    def test_success_method(self, caplog):
        logger = BetaLogger("test_success")
        with caplog.at_level(logging.INFO):
            logger.success("Test success message")
        assert "Test success message" in caplog.text

    def test_event_method(self, caplog):
        logger = BetaLogger("test_event")
        with caplog.at_level(logging.INFO):
            logger.event("Test event message")
        assert "Test event message" in caplog.text

    def test_global_logger_exists(self):
        assert log is not None
        assert isinstance(log, BetaLogger)
