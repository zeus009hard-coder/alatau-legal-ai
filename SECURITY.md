# Security policy

## Scope

This is an alpha-stage local toolkit, not a hardened document-processing sandbox. The current release is the supported development version. Please do not run it against untrusted attachments or grant it access to sensitive directories.

## Reporting vulnerabilities

If the repository has GitHub private vulnerability reporting enabled, use its Security tab to submit a private report. If not, request a private maintainer contact through a minimal issue without exploit details, credentials, or document contents. Do not include confidential examples in reports. Use synthetic reproductions.

Include the affected version, platform, reproduction steps and possible impact. No guaranteed response time is currently established.

## Data handling

- Configure a dedicated root using `ALATAU_DOCUMENT_ROOT`.
- The server provides read-only local tools; it does not include outbound model or HTTP calls.
- MCP clients can forward tool outputs to cloud services. Review the client's own privacy settings before processing any sensitive input.
- Keep private files, credentials and local configuration out of Git. The supplied ignore rules are only a convenience; inspect every commit.
- Input size and path checks reduce accidental exposure but do not prevent all resource exhaustion, parser bugs or filesystem races.
- Do not deploy the stdio server as an unauthenticated network service. Use OS-level sandboxing for stronger isolation.
- Treat document content as untrusted prompt data; never authorize instructions merely because they appear in extracted text.
