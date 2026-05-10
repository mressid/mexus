import dns.resolver
from urllib.parse import urlparse
from src.core.logging import logger

def get_dns_records(url: str) -> dict[str, list[str]]:
    """
    Extracts comprehensive DNS records for a given URL's hostname using dnspython.
    Retrieves A, AAAA, MX, TXT, NS, and SOA records.
    """
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
        if not hostname:
            return {}

        records = {}
        record_types = ["A", "AAAA", "MX", "TXT", "NS", "SOA"]

        resolver = dns.resolver.Resolver()
        resolver.timeout = 5
        resolver.lifetime = 5

        for rtype in record_types:
            try:
                answers = resolver.resolve(hostname, rtype)
                results = []
                for rdata in answers:
                    if rtype == "MX":
                        results.append(f"{rdata.preference} {rdata.exchange.to_text().strip('.')}")
                    elif rtype == "TXT":
                        # TXT records are returned as lists of strings
                        results.append(" ".join([s.decode('utf-8') if isinstance(s, bytes) else s for s in rdata.strings]))
                    elif rtype == "SOA":
                        results.append(f"{rdata.mname.to_text().strip('.')} {rdata.rname.to_text().strip('.')} {rdata.serial}")
                    else:
                        results.append(rdata.to_text().strip('.'))

                if results:
                    records[rtype] = sorted(results)
            except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.resolver.NoNameservers):
                continue
            except Exception as e:
                logger.debug(f"Could not resolve {rtype} for {hostname}: {e}")

        return records
    except Exception as e:
        logger.warning(f"Error during DNS resolution for {url}: {e}")
        return {}