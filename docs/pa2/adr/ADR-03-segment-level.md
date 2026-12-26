# ADR-03: Classify segments of 150 to 300 words, not only the whole report

- Status: Accepted, implemented
- Date: 26 December 2026

## Context

Humanizers and students edit text unevenly. Instructors want to see which fragment is suspicious (FR-06; 8 of 8 respondents asked for an explanation).

## Options

| Option | For | Against |
|---|---|---|
| Whole report | Simple; long text gives a stable signal | Mixed authorship is averaged away; nothing to show |
| Segments of 150 to 300 words | Fragments can be highlighted; mixed reports are visible | More chances for a false flag in one report |
| Sentences | Very precise highlighting | Too little text for a reliable estimate |

## Decision

Segments that follow paragraph borders. The report estimate is the word-weighted mean of the segments.

## Consequences

With many segments, one false flag per report becomes more likely. We therefore also report FPR at document level, and the UI calls a flagged segment a reason to read, not a finding.
