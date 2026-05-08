import dns.resolver


def query_dns(domain, record_type):
    """
        Query DNS records for a given domain and record type.
    """
    try:
        answers = dns.resolver.resolve(domain, record_type)
        return [r.to_text() for r in answers]
    except dns.resolver.NoAnswer:
        return []
    except dns.resolver.NXDOMAIN:
        return []
    except Exception as e:
        return []