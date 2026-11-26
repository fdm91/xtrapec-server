> **Beta.19 update:** [theme, integrations, campaigns and test limits](integrations-030b19.md). Conflicting descriptions of previous betas are historical.

# Personalization and consistent interface (beta.15)

Administration > Personalization (directly above Preferences): admins may upload/reset the sidebar logo, static PNG/JPEG/WebP up to 1 MiB and 1600×600. The footer remains official XtraPEC attribution.

Cards and advanced filters use shared spacing; label color controls are compact. The sidebar logo may be customized by an administrator; copyright, version, Developed by FDM91 and original logo remain grouped on the right.

Admin-only authenticated CSRF-protected branding writes; Pillow re-encodes allowed static raster content to PNG, strips metadata, rejects SVG/HTML/remote URLs and enforces 1 MiB/1600×600. PNG response is authenticated and nosniff. DB backup includes logo.

Canonical Design Policy v2.0 (internal reference omitted). Full React and PostgreSQL collation still required.

Single and bulk message actions use a viewport-bounded popup outside table overflow. Five dialogs/drawers share keyboard focus management, Tab, Escape and restoration, with close guards during saving/sending. Chromium fixtures measure shared primitives rather than the compiled React app. Run `python scripts/audit_ui_runtime.py --isolated-test-instance` only against a synthetic isolated test instance with Playwright installed; no passwords or browser session are saved.
