# Independent security audit

Scope: changed AI routing, attachment storage/history, reference retrieval, response components, PDF generation, and generated-file downloads.

- No `eval`/dynamic code execution is used for calculator or form expressions; operations are allowlisted and bounded server-side and client-side.
- Component text is inserted with `textContent`; diagrams use bounded SVG primitives. Arbitrary JSON/code fences are not interpreted.
- Uploads are normalized before storage, server-generated IDs are used, and storage paths are resolved beneath the configured private root.
- Reference images require HTTPS, reject credentials/non-443 ports/private IPs, revalidate redirects, cap bytes, validate MIME, and normalize decoded media.
- Conversation attachments, documents, and generated PDFs are owner-scoped through database lookups and path checks.
- PDF content is generated from trusted parsed primitives; no user-controlled filesystem path or executable content is accepted.
- Request idempotency uses a bounded digest/receipt cache and does not trust client-supplied storage keys.

Confirmed application defect fixed during this audit: invalid reference URL ports/DNS errors could escape as raw resolver exceptions; these now become a rejected media URL. No open application-side high-severity finding remains in the audited scope.
