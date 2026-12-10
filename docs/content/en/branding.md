# Branding and interface

## Customize without changing permissions

In administrative personalization configure available logo, palette and presets. Evaluate text contrast, focus, error states and readability on light/dark and mobile. Save, then open a separate session to check login and layout. Users choose allowed language/theme preferences; branding does not change ACLs. Use authorized images and respect upload limits. Never inject arbitrary HTML, CSS or JavaScript.

## Further reference


Administration > Personalization (directly above Preferences): admins may upload/reset the sidebar logo, static PNG/JPEG/WebP up to 1 MiB and 1600×600. The footer retains official xtraPEC attribution.

The shared footer shows application version 1.0.0 before sign-in and during MFA; after completed sign-in the version control opens release information. The **Developed by FDM91** text links to the [official GitHub profile](https://github.com/fdm91), opens a new tab and remains independent of administrative personalization.

Cards and advanced filters use shared spacing; label color controls are compact. The sidebar logo may be customized by an administrator; copyright, version, Developed by FDM91 and original logo remain grouped on the right.

Admin-only authenticated CSRF-protected branding writes; Pillow re-encodes allowed static raster content to PNG, strips metadata, rejects SVG/HTML/remote URLs and enforces 1 MiB/1600×600. PNG response is authenticated and nosniff. DB backup includes logo.


Single and bulk message actions use a viewport-bounded popup outside table overflow. Five dialogs/drawers share keyboard focus management, Tab, Escape and restoration, with close guards during saving/sending. Chromium fixtures measure shared primitives rather than the compiled React app. Run `python scripts/audit_ui_runtime.py --isolated-test-instance` only against a synthetic isolated test instance with Playwright installed; no passwords or browser session are saved.

## Parameters — LogoIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `image_base64` | `str` | `Required` | `min_length=4, max_length=MAX_ENCODED` | Encoded raster logo; image limits and server re-encoding; no SVG. |

## Parameters — ThemeIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `preset` | `Literal['xtrapec', 'ocean', 'forest', 'plum', 'slate', 'custom']` | `'xtrapec'` | — | Platform theme preset; xtrapec is default. |
| `login_theme` | `Literal['system', 'light', 'dark']` | `'system'` | — | System/light/dark login theme. |
| `primary` | `str` | `'#286acc'` | `pattern='^#[0-9a-fA-F]{6}$'` | Custom primary HEX color with validated contrast. |
| `accent` | `str` | `'#087e78'` | `pattern='^#[0-9a-fA-F]{6}$'` | Custom accent HEX color with validated contrast. |
| `force_theme` | `bool` | `False` | — | Enforce theme for users when true. |

## Verify administrative branding changes

Record current preset, enforced/personal mode and approved logo. Upload only image meeting form limits; avoid logos containing personal data or remote assets. Select preset and assess light/dark preview, login, sidebar, buttons, states and contrast; save and test second session and small screen. Personal theme does not affect rights; enforced theme prevails over personal choice. Do not promise PWA icon changes: UI branding and installable icon are separate. If readability suffers restore previous preset and verify login/admin menus. Do not edit container CSS to fix theme.


### Card artwork

Aurora is the default artwork for summary and mailbox cards: five static curves derived from Android geometry. Under Personalization → Personal theme choose Aurora, Bubbles, No theme (previous appearance), or Eclipse, then Save artwork. This personal choice is independent of colors and light/dark/system appearance; an enforced administrator theme uses Aurora. Preview is isolated. The preference does not change PEC data, schema or permissions. Authenticated `GET/PUT /api/v1/branding/card-motif` (PUT with `motif`: `aurora`, `bubbles`, `none`, `eclipse`; response `motif`, `forced`). CSRF-protected write, 403 when enforced, 422 for invalid values. The previous palette contract is unchanged.
