import pytest
from unittest.mock import patch, MagicMock
from src.discord_notifier import DiscordNotifier


@pytest.fixture
def mock_env_vars():
    with patch('src.discord_notifier.load_dotenv'), \
         patch.dict('os.environ', {'DISCORD_WEBHOOK_URL': 'https://discord.webhook.test'}, clear=True):
        yield


@pytest.fixture
def notifier(mock_env_vars):
    return DiscordNotifier()


def test_init_with_webhook_url(mock_env_vars):
    notifier = DiscordNotifier()
    assert notifier.webhook_url == 'https://discord.webhook.test'


def test_init_with_missing_webhook_url():
    with patch('src.discord_notifier.load_dotenv'), \
         patch.dict('os.environ', {}, clear=True):
        notifier = DiscordNotifier()
        assert notifier.webhook_url is None


@patch('discord_webhook.DiscordWebhook.execute')
def test_send_message(mock_execute, notifier):
    mock_execute.return_value = None
    notifier.send_message("Test message")
    mock_execute.assert_called_once()


@patch('src.discord_notifier.DiscordWebhook')
def test_send_message_content(mock_webhook, notifier):
    mock_webhook_instance = MagicMock()
    mock_webhook.return_value = mock_webhook_instance

    notifier.send_message("Test message")

    mock_webhook.assert_called_with(
        url='https://discord.webhook.test',
        content="Test message"
    )
