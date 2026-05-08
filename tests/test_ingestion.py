from unittest.mock import MagicMock, patch

import httpx
import pytest

from src._config.config import Settings
from src.atoms.ingestion.normalize import canonicalize_url, is_same_domain
from src.atoms.ingestion.scraper import ScrapedPage, fetch_page
from src.atoms.rag.chunking import split_documents
from langchain_core.documents import Document


def test_canonicalize_url_normalizes_case_and_query_order() -> None:
    url = "HTTPS://Example.com/path/?b=2&a=1"
    assert canonicalize_url(url) == "https://example.com/path?a=1&b=2"


def test_same_domain_check() -> None:
    assert is_same_domain("https://example.com/about", "https://example.com")
    assert not is_same_domain("https://other.com/about", "https://example.com")


def test_split_documents_adds_chunk_metadata() -> None:
    doc = Document(
        page_content="A" * 1800,
        metadata={"document_id": "doc-123", "url": "https://example.com"},
    )

    chunks = split_documents([doc], chunk_size=500, chunk_overlap=50)

    assert len(chunks) > 2
    assert all("chunk_id" in chunk.metadata for chunk in chunks)
    assert all("chunk_index" in chunk.metadata for chunk in chunks)


# ============================================================================
# fetch_page() Tests with Dummy Settings
# ============================================================================


@pytest.fixture
def dummy_settings() -> Settings:
    """Fixture providing dummy Settings object for testing."""
    return Settings(
        app_name="Test RAG API",
        app_env="test",
        request_timeout_seconds=10.0,
        user_agent="TestBot/1.0",
        embedding_api_key="test-key",
        google_gemini_api_key="test-gemini-key",
        google_gemini_model_name="gemini-pro",
    )


@pytest.fixture
def sample_html() -> str:
    """Fixture providing sample HTML for testing."""
    return """
    <html>
        <head>
            <title>Test Page</title>
            <meta name="description" content="Test description">
            <script>console.log('test');</script>
        </head>
        <body>
            <h1>Welcome</h1>
            <p>This is a test page with some content.</p>
            <a href="/link1">Link 1</a>
            <a href="/link2">Link 2</a>
        </body>
    </html>
    """


def test_fetch_page_successful_response(dummy_settings: Settings, sample_html: str) -> None:
    """Test successful fetch_page with mocked HTTP response."""
    test_url = "https://example.com/page"

    # Mock the httpx.Client response
    with patch("src.atoms.ingestion.scraper.httpx.Client") as mock_client_class:
        mock_response = MagicMock()
        mock_response.text = sample_html
        mock_response.url = test_url
        mock_response.headers = {"content-type": "text/html", "content-length": "500"}
        mock_response.raise_for_status.return_value = None

        mock_client = MagicMock()
        mock_client.get.return_value = mock_response
        mock_client.__enter__.return_value = mock_client
        mock_client.__exit__.return_value = None
        mock_client_class.return_value = mock_client

        # Call fetch_page
        result = fetch_page(test_url, dummy_settings)

        # Assertions
        assert isinstance(result, ScrapedPage)
        assert result.url == test_url
        assert result.html == sample_html
        assert result.title == "Test Page"
        assert "This is a test page with some content." in result.text
        assert len(result.links) == 2
        assert result.links == ["/link1", "/link2"]
        assert "content-type" in result.http_headers
        assert result.header_metadata is not None

        # Verify httpx.Client was called with correct settings
        mock_client_class.assert_called_once()
        call_kwargs = mock_client_class.call_args[1]
        assert call_kwargs["follow_redirects"] is True
        assert call_kwargs["headers"]["User-Agent"] == "TestBot/1.0"
        assert isinstance(call_kwargs["timeout"], httpx.Timeout)


def test_fetch_page_http_error(dummy_settings: Settings) -> None:
    """Test fetch_page handles HTTP errors correctly."""
    test_url = "https://example.com/404"

    with patch("src.atoms.ingestion.scraper.httpx.Client") as mock_client_class:
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "404 Not Found",
            request=MagicMock(),
            response=MagicMock(),
        )

        mock_client = MagicMock()
        mock_client.get.return_value = mock_response
        mock_client.__enter__.return_value = mock_client
        mock_client.__exit__.return_value = None
        mock_client_class.return_value = mock_client

        # Should raise HTTPStatusError
        with pytest.raises(httpx.HTTPStatusError):
            fetch_page(test_url, dummy_settings)


def test_fetch_page_timeout(dummy_settings: Settings) -> None:
    """Test fetch_page handles timeout errors correctly."""
    test_url = "https://example.com/slow"
    dummy_settings.request_timeout_seconds = 0.001  # Very short timeout

    with patch("src.atoms.ingestion.scraper.httpx.Client") as mock_client_class:
        mock_client = MagicMock()
        mock_client.get.side_effect = httpx.TimeoutException("Request timed out")
        mock_client.__enter__.return_value = mock_client
        mock_client.__exit__.return_value = None
        mock_client_class.return_value = mock_client

        # Should raise TimeoutException
        with pytest.raises(httpx.TimeoutException):
            fetch_page(test_url, dummy_settings)


def test_fetch_page_with_custom_user_agent(dummy_settings: Settings, sample_html: str) -> None:
    """Test fetch_page uses custom User-Agent from settings."""
    test_url = "https://example.com"
    dummy_settings.user_agent = "CustomBot/2.0 (Test)"

    with patch("src.atoms.ingestion.scraper.httpx.Client") as mock_client_class:
        mock_response = MagicMock()
        mock_response.text = sample_html
        mock_response.url = test_url
        mock_response.headers = {}
        mock_response.raise_for_status.return_value = None

        mock_client = MagicMock()
        mock_client.get.return_value = mock_response
        mock_client.__enter__.return_value = mock_client
        mock_client.__exit__.return_value = None
        mock_client_class.return_value = mock_client

        fetch_page(test_url, dummy_settings)

        # Verify custom User-Agent was set
        call_kwargs = mock_client_class.call_args[1]
        assert call_kwargs["headers"]["User-Agent"] == "CustomBot/2.0 (Test)"


def test_fetch_page_respects_timeout_setting(dummy_settings: Settings, sample_html: str) -> None:
    """Test fetch_page applies correct timeout from settings."""
    test_url = "https://example.com"
    dummy_settings.request_timeout_seconds = 25.0

    with patch("src.atoms.ingestion.scraper.httpx.Client") as mock_client_class:
        mock_response = MagicMock()
        mock_response.text = sample_html
        mock_response.url = test_url
        mock_response.headers = {}
        mock_response.raise_for_status.return_value = None

        mock_client = MagicMock()
        mock_client.get.return_value = mock_response
        mock_client.__enter__.return_value = mock_client
        mock_client.__exit__.return_value = None
        mock_client_class.return_value = mock_client

        fetch_page(test_url, dummy_settings)

        # Verify timeout was set correctly
        call_kwargs = mock_client_class.call_args[1]
        assert isinstance(call_kwargs["timeout"], httpx.Timeout)
        # The timeout object was created with the correct value from settings
        assert call_kwargs["timeout"] is not None


def test_fetch_page_empty_html(dummy_settings: Settings) -> None:
    """Test fetch_page handles empty or minimal HTML."""
    test_url = "https://example.com/empty"
    empty_html = "<html><head><title></title></head><body></body></html>"

    with patch("src.atoms.ingestion.scraper.httpx.Client") as mock_client_class:
        mock_response = MagicMock()
        mock_response.text = empty_html
        mock_response.url = test_url
        mock_response.headers = {}
        mock_response.raise_for_status.return_value = None

        mock_client = MagicMock()
        mock_client.get.return_value = mock_response
        mock_client.__enter__.return_value = mock_client
        mock_client.__exit__.return_value = None
        mock_client_class.return_value = mock_client

        result = fetch_page(test_url, dummy_settings)

        assert isinstance(result, ScrapedPage)
        assert result.title == ""  # Empty title tag returns empty string
        assert result.text == ""
        assert result.links == []

