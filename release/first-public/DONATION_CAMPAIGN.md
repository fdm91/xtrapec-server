# Donate me — campaign proposal (not activated)

Preferred provider: GitHub Sponsors, subject to maintainer eligibility/onboarding and confirmation of the official funding URL. No beneficiary or payout account is assumed. The existing source is MIT-licensed; donations are voluntary and never unlock features.

## Campaign title

Support XtraPEC / Sostieni XtraPEC

## Italian

XtraPEC nasce per rendere la gestione della PEC più semplice, sicura e accessibile a privati e organizzazioni. È un progetto open source e self-hosted, senza funzionalità a pagamento o abbonamenti obbligatori. Una donazione volontaria contribuisce a sostenere sviluppo, manutenzione, test, documentazione e infrastruttura del progetto. Anche segnalazioni di bug, contributi al codice e feedback sono un aiuto prezioso. Grazie per il supporto!

## English

XtraPEC is an open-source, self-hosted project designed to make certified email management more accessible to individuals and organizations. All features are available without paid tiers or mandatory subscriptions. Voluntary sponsorship helps fund development, maintenance, testing, documentation and project infrastructure. Bug reports, code contributions and feedback are equally welcome. Thank you for supporting XtraPEC!

## Activation checklist (maintainer only)

1. Sign in at https://github.com/sponsors as the project maintainer and complete the actual eligibility, account and payment onboarding privately. Never include payment or identity details in the repository or chat. Confirm the public sponsorship profile and the correct beneficiary.
2. Enable Sponsorships for the repository and add `.github/FUNDING.yml` from `FUNDING.yml.example` only after confirming the exact profile `fdm91github`. If the actual profile differs, correct the template. Verify the public Sponsor button.
3. Verify the canonical official HTTPS donation link anonymously. The app currently intentionally sets `PROJECT_DONATION_URL = null` in `frontend/src/lib/projectDonation.ts`. Set that constant to the verified URL before freeze and retest the bilingual UI, footer, external link security and web build. The existing `Brand.tsx` renders `Donate me` only when the constant is non-null, with `noopener noreferrer`. No administrator-editable donation URL, no third-party payment script, no tracking, no paywall.
4. Add the donation section to the **public repository** and optionally website; not to the neutral official documentation portal. New web digest and release QA are required for the code change. No campaign URL is invented or activated by this kit.
