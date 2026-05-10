# Mexus Project — Extracted System Structure

## Overview

Mexus is an asynchronous web analysis and extraction platform.

The system:

* receives a target URL
* crawls the website
* extracts HTML/network/context data
* performs analysis on extracted resources
* builds context objects
* stores results
* exposes asynchronous job-based processing

---

# High Level Architecture

```text
Client
  ↓
Scraping Analyzer SP
  ↓
Crawler Layer
  ↓
Extraction Layer
  ↓
Analyze Layer
  ↓
Context Objects Storage
  ↓
Final Analysis Results
```

---

# Main Components

## 1. Scraping Analyzer SP

Entry point of the system.

Responsibilities:

* receive target URL
* validate request
* launch crawling process
* return async job response
* manage worker communication
* handle logging/errors

Inputs:

* Target URL

Outputs:

* Job ID
* HTTP responses
* Error responses

---

# Request Flow

```text
Target URL
  ↓
Crawl(URL)
  ↓
Response Status Code
```

## Status Handling

### Success

```text
200 + HTML Content
  ↓
Submit Job → Extraction Layer
  ↓
Worker Response
  ↓
Success Response + Job ID
  ↓
Return Job ID + HTTP 200
```

### Failure

```text
Not 200
  ↓
Return Authorization Error
  ↓
End Flow
```

### Internal Errors

```text
Error Data
  ↓
Submit Logging
  ↓
Return 500 ISE
  ↓
End Flow
```

---

# Async Worker Architecture

```text
Web Interface
  ↓
Workers Queue
  ↓
Background Processing
```

Characteristics:

* fully asynchronous
* non-blocking web interface
* worker-based execution
* job-oriented processing

---

# RAG Job / Main Processing Pipeline

## Responsibilities

The RAG job performs server-side rendering and data extraction.

### Extraction Targets

* HTML content
* scripts
* URLs
* headers
* body
* DNS records
* organizations name

### Analysis Targets

* target schemas
* API URLs/endpoints
* technologies used
* pagination data
* tokens
* SSL provider

---

# Extraction Layer

## Inputs

```text
HTML Content + URL
```

## Internal Operations

```text
Extract Headers
Extract URLs
Extract Body
Extract DNS Records
Extract Script Text
Extract Link Tags
```

## Generated Context

### Context Object #1

Contains:

* Body Text
* Links (A tags)
* Script Text
* HTML Header Metadata
* HTTP Headers
* DNS Records

## Persistence

```text
Store Context Object #1
  ↓
Return Success State
```

---

# Analyze Layer

## Input

```text
Context Object #1
```

## Analysis Operations

### Schema Extraction

Input:

* HTML content

Output:

* structured schemas

---

### Endpoint Extraction

Input:

* scripts text

Output:

* API endpoints

---

### Technologies Detection

Output:

* technologies used

---

### SSL Provider Detection

Output:

* SSL provider

---

# Generated Context

## Context Object #2

Contains:

* Schema
* Endpoints
* Technologies Used
* SSL Provider

## Persistence

```text
Store Context Object #2
```

---

# Core Data Objects

## Context Object #1

```json
{
  "body_text": "...",
  "links": [],
  "script_text": [],
  "html_metadata": {},
  "http_headers": {},
  "dns_records": {}
}
```

---

## Context Object #2

```json
{
  "schemas": [],
  "endpoints": [],
  "technologies": [],
  "ssl_provider": ""
}
```

---

# Functional Layers

## API Layer

Responsibilities:

* request reception
* response formatting
* async job dispatch
* status handling

---

## Crawling Layer

Responsibilities:

* crawl target URL
* collect HTML response
* validate status codes

---

## Extraction Layer

Responsibilities:

* extract raw structured data
* normalize website resources
* build context object #1

---

## Analysis Layer

Responsibilities:

* infer technologies
* discover endpoints
* extract schemas
* security/SSL analysis
* build context object #2

---

## Storage Layer

Responsibilities:

* persist context objects
* persist analysis results
* store job states
* logging

---

# Processing Graph

```text
Target URL
  ↓
Crawler
  ↓
HTML Content
  ↓
Extraction Layer
  ↓
Context Object #1
  ↓
Analyze Layer
  ↓
Context Object #2
  ↓
Storage
```

---

# System Characteristics

## Architecture Style

* asynchronous
* pipeline-oriented
* worker-based
* context-driven
* layered architecture

---

# Important Entities

## Inputs

* URL
* HTML content
* headers
* DNS records
* scripts

---

## Outputs

* extracted schemas
* API endpoints
* technologies used
* SSL provider
* analysis contexts

---

# Suggested Future Modules

Potential future extensions inferred from the design:

* Queue manager
* Retry manager
* Rate limiter
* Cache layer
* Distributed workers
* AI summarization layer
* Threat intelligence layer
* Search indexing
* Vector database
* Monitoring dashboard
* Metrics pipeline
* Job orchestration service
