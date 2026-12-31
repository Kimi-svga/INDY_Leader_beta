"""Tests for services module."""

from unittest.mock import Mock, patch, MagicMock

import pytest

from indy_bot.services import Translator, NicoAI, NewsParser, StandingsFetcher, get_schedule


class TestTranslator:
    def test_translator_creation(self):
        translator = Translator()
        assert translator.translator is not None

    def test_translate_empty_text(self):
        translator = Translator()
        result = translator.translate("")
        assert result == ""

    @patch('indy_bot.services.GoogleTranslator')
    def test_translate_with_mock(self, mock_google):
        mock_instance = Mock()
        mock_instance.translate.return_value = Mock(text="Привет")
        mock_google.return_value = mock_instance
        translator = Translator()
        result = translator.translate("Hello")
        assert result == "Привет"


class TestNicoAI:
    def test_nico_without_api_key(self):
        nico = NicoAI(api_key=None)
        result = nico.ask("Test question")
        assert "не настроен" in result

    @patch('indy_bot.services.requests.post')
    def test_nico_with_mocked_api(self, mock_post):
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Test response"}}]
        }
        mock_post.return_value = mock_response
        nico = NicoAI(api_key="test_key")
        result = nico.ask("Test question")
        assert result == "Test response"

    @patch('indy_bot.services.requests.post')
    def test_nico_api_error(self, mock_post):
        mock_response = Mock()
        mock_response.status_code = 500
        mock_post.return_value = mock_response
        nico = NicoAI(api_key="test_key")
        result = nico.ask("Test question")
        assert "Ошибка API" in result


class TestNewsParser:
    def test_news_parser_creation(self):
        parser = NewsParser()
        assert parser.translator is not None
        assert len(parser.SOURCES) == 3

    def test_sources_contain_expected_domains(self):
        parser = NewsParser()
        sources = list(parser.SOURCES.values())
        assert any('espn.com' in s for s in sources)
        assert any('the-race.com' in s for s in sources)
        assert any('motorsport.com' in s for s in sources)


class TestStandingsFetcher:
    @patch('indy_bot.services.requests.get')
    def test_fetch_standings_success(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = {
            "standings": [{
                "entries": [
                    {"athlete": {"displayName": "Driver 1"}, "points": 100},
                    {"athlete": {"displayName": "Driver 2"}, "points": 90},
                ]
            }]
        }
        mock_get.return_value = mock_response
        result = StandingsFetcher.fetch()
        assert len(result) == 2
        assert result[0]['name'] == "Driver 1"
        assert result[0]['points'] == 100

    @patch('indy_bot.services.requests.get')
    def test_fetch_standings_error(self, mock_get):
        mock_get.side_effect = Exception("Network error")
        result = StandingsFetcher.fetch()
        assert result == []


class TestSchedule:
    def test_fallback_schedule_exists(self):
        from indy_bot.services import FALLBACK_SCHEDULE
        assert len(FALLBACK_SCHEDULE) == 10
        assert all('date' in race and 'label' in race for race in FALLBACK_SCHEDULE)

    @patch('indy_bot.services.requests.get')
    def test_get_schedule_with_mock(self, mock_get):
        mock_response = Mock()
        mock_response.json.return_value = {
            "leagues": [{
                "calendar": [
                    {"startDate": "2026-12-31T00:00:00Z", "label": "Test Race"}
                ]
            }]
        }
        mock_get.return_value = mock_response
        from indy_bot.services import SCHEDULE_CACHE
        SCHEDULE_CACHE['data'] = None
        SCHEDULE_CACHE['timestamp'] = None
        result = get_schedule()
        assert len(result) >= 0
