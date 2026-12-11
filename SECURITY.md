# Política de seguretat

## Com informar d’una vulnerabilitat

No obris una issue pública. Utilitza **Security → Report a vulnerability** d’aquest repositori (avís privat de GitHub) o escriu a `hello@incforstartup.es` amb:

- una descripció del problema i del seu impacte;
- els passos per reproduir-lo;
- la branca o el commit afectat.

Et respondrem tan aviat com sigui possible i et mantindrem informat fins a la correcció.

## Abast

- Codi d’aquest repositori: `apps/api`, `apps/web`, `infra/` i workflows de GitHub Actions.
- Les dades del pilot no són dades reals; tot i així, qualsevol exposició de dades personals es tracta com a prioritària.

## Bones pràctiques per contribuir

- No publiquis secrets, tokens, estats ni plans de Terraform, ni fitxers `.env` reals.
- Les credencials d’Azure s’obtenen per OIDC; no s’han de crear secrets de client.
- Els canvis a `.github/`, `infra/` i migracions requereixen revisió del propietari (`CODEOWNERS`).
