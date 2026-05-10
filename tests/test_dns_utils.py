from unittest.mock import MagicMock, patch
import pytest
from src.core.ingestion.dns_utils import get_dns_records

def test_get_dns_records_success():
    url = "https://example.com"
    
    with patch("dns.resolver.Resolver.resolve") as mock_resolve:
        # Mocking different return values based on rtype
        def side_effect(qname, rtype):
            mock_answer = MagicMock()
            if rtype == "A":
                item = MagicMock()
                item.to_text.return_value = "1.2.3.4"
                mock_answer.__iter__.return_value = [item]
            elif rtype == "MX":
                item = MagicMock()
                item.preference = 10
                item.exchange.to_text.return_value = "mail.example.com."
                mock_answer.__iter__.return_value = [item]
            elif rtype == "TXT":
                item = MagicMock()
                item.strings = [b"v=spf1 include:_spf.google.com ~all"]
                mock_answer.__iter__.return_value = [item]
            else:
                return MagicMock() # Fallback
            return mock_answer

        mock_resolve.side_effect = side_effect

        records = get_dns_records(url)

        assert "A" in records
        assert records["A"] == ["1.2.3.4"]
        assert "MX" in records
        assert records["MX"] == ["10 mail.example.com"]
        assert "TXT" in records
        assert records["TXT"] == ["v=spf1 include:_spf.google.com ~all"]

def test_get_dns_records_invalid_url():
    assert get_dns_records("not-a-url") == {}

def test_get_dns_records_no_answer():
    import dns.resolver
    url = "https://example.com"
    with patch("dns.resolver.Resolver.resolve") as mock_resolve:
        mock_resolve.side_effect = dns.resolver.NoAnswer
        records = get_dns_records(url)
        assert records == {}
