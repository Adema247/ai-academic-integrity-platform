# ADR-01: Run the detector inside the API behind a small interface

- Status: Accepted, implemented
- Date: 26 December 2026

## Context

Two developers work on the backend and on the models. The API must not break when a model changes, and it must work when no model is installed (NFR-04, NFR-09).

## Options

| Option | For | Against |
|---|---|---|
| In-process adapter with `predict_proba(texts, langs)` | One container, simple tests, no network calls | Model and API share memory; no GPU scaling |
| Separate inference service | Independent scaling and releases | Second service to deploy, secure and monitor |
| Commercial detector API | No training | Student texts leave the country; no control over errors in RU and KZ |

## Decision

In-process adapter in `services/detection.py`. Without a model the report says `model_not_configured`; no score is invented.

## Consequences

The CPU model processed a 3,000-word text in about 0.2 s on a 4-core machine, so sharing the process is acceptable. If the encoder needs a GPU online, the same interface can be moved behind HTTP.
