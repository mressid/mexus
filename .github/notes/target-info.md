
**LEVEL 1 — URL parsing & normalization**

* Extract host, domain, path, params, scheme, canonical URL…

**LEVEL 2 — Network / infrastructure enrichment**

* DNS, IP, ASN, hosting, SSL, geo…

**LEVEL 3 — Website / content intelligence**

* Crawl, fetch HTML, detect tech stack, sitemap, robots, metadata…

This is basically a **URL enrichment pipeline**.

---

# LEVEL 1 — URL parsing & normalization

These libraries are the best combo.

### urllib.parse (built-in)

Core URL decomposition.

```python
from urllib.parse import urlparse

urlparse("https://blog.example.co.uk/product?id=3")
```

Gives:

* scheme
* netloc
* path
* query
* fragment

---

### tldextract (must-have)

Extracts **real domain + subdomain + suffix** correctly.

Why needed? Because `example.co.uk` is tricky.

```python
import tldextract
tldextract.extract("https://blog.example.co.uk")

# subdomain='blog'
# domain='example'
# suffix='co.uk'
```

You get:

* FQDN
* root domain
* public suffix

This is essential for deduplicating URLs.

---

### w3lib.url (from Scrapy)

Best normalization utilities.

```python
from w3lib.url import canonicalize_url
```

Gives:

* remove tracking params
* normalize query order
* lowercase host
* remove fragments

This is perfect for **unique identifier = URL** logic.

---

# LEVEL 2 — DNS / IP / Infra enrichment

This is the fun part.

---

### dnspython

Get DNS records.

```python
import dns.resolver
dns.resolver.resolve("example.com", "A")
```

You can fetch:

| Record   | Meaning           |
| -------- | ----------------- |
| A / AAAA | IP address        |
| MX       | mail servers      |
| NS       | name servers      |
| TXT      | SPF, verification |
| CNAME    | aliases           |

---

### socket (built-in)

Simple hostname → IP.

```python
import socket
socket.gethostbyname("example.com")
```

---

### ipwhois

IP → ASN / organization / network owner.

```python
from ipwhois import IPWhois
IPWhois("8.8.8.8").lookup_rdap()
```

You get:

* ASN
* ISP
* Organization
* Country
* Network range

Very useful for **company/infra detection**.

---

### geoip2

IP → geolocation.

Needs MaxMind database.

```python
import geoip2.database
```

Gives:

* country
* city
* lat/long

---

### ssl + cryptography

Extract SSL certificate info.

```python
import ssl, socket
```

You can get:

* issuer
* expiration date
* SAN domains

This helps detect:

* multi-domain sites
* hosting providers
* expiration monitoring

---

# 🕷️ LEVEL 3 — Website intelligence

This is the scraping/crawling/tech detection layer.

---

### requests

HTTP fetching.

```python
import requests
requests.get(url)
```

---

### BeautifulSoup (bs4)

HTML parsing.

Extract:

* meta tags
* links
* images
* headings
* JSON-LD
* OpenGraph
* structured schema

---

### 1 extruct (SUPER IMPORTANT)

Extract **structured data from HTML automatically**.

```python
import extruct
```

Extracts:

* JSON-LD
* Microdata
* RDFa
* OpenGraph
* Schema.org

This is HUGE for schema extraction goal.

---

### 1 builtwith

Detect tech stack.

```python
import builtwith
builtwith.parse(url)
```

Detects:

* CMS
* analytics
* frameworks
* CDNs
* ads
* payment providers

Perfect for enrichment.

---

### 1 python-Wappalyzer

More advanced tech detection (browser-like).

---

### 1 advertools

SEO / crawling / sitemap tools.

```python
import advertools as adv
```

Can:

* parse robots.txt
* parse sitemap.xml
* crawl entire site

Extremely useful for discovering URLs.

---

# How they map to architecture

Here’s the final recommended stack

| Level | Goal                 | Libraries                                                   |
| ----- | -------------------- | ----------------------------------------------------------- |
| 1     | URL canonicalization | urllib.parse + tldextract + w3lib                           |
| 2     | Infra enrichment     | dnspython + socket + ipwhois + geoip2 + ssl                 |
| 3     | Site intelligence    | requests + BeautifulSoup + extruct + builtwith + advertools |

This stack is **production-grade** and used in crawlers, SEO tools, and threat-intel systems.

---

# What this gives pipeline

From ONE URL you can produce a full document:

```
URL → Domain → DNS → IP → ASN → Geo → SSL
    → Robots → Sitemap → HTML → Schema → Tech stack
```

Which fits perfectly in:

* Mongo → structured metadata
* Vector DB → semantic content

