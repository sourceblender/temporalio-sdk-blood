# Security Policy

The Temporal SDK for Blood is a client and, later, worker library. It talks to
a Temporal server and runs with the permissions of the user account that
starts it.

## Supported versions

This project is pre-alpha. Security fixes land on `main`. There are no
supported release lines yet.

| Version | Supported |
|---|---|
| `main` | Yes |
| Any tagged pre-release, once they exist | Latest tag only |

## Reporting a vulnerability

**Do not open a public GitHub issue for a suspected vulnerability.**

Use one of these paths:

1. **Email** `eric@sourceblender.com` with the subject prefix
   `[temporalio-sdk-blood-security]`.
2. **GitHub private vulnerability reporting**, if the Security tab on this
   repository offers a draft advisory.

Please include:

- A description of the issue and its impact
- Steps to reproduce, or a proof of concept with synthetic data
- The affected commit or version
- Any known mitigations

Do not send live tokens, API keys, or private workflow payloads.
We will coordinate a fix and disclosure with you.

## In scope

- Client, worker, payload, and transport code in this repository
- Credential handling for Temporal API keys and TLS material
- Dependency issues that are reachable through this SDK

## Out of scope

- Vulnerabilities in Temporal Server, the Temporal CLI, or other Temporal SDKs
- Behavior of a Temporal server the reporter does not operate
- Reports that require prior write access to user-controlled local state
- Exposed secrets that belong to the reporter or a third party
