# IncForStartUp — plataforma de projectes vius

**IncForStartUp** és una plataforma en desenvolupament per convertir idees en projectes vius: definir una intenció, preparar proves, registrar resultats i evidències, incorporar col·laboradors i evolucionar —quan correspongui— cap a una startup o empresa. La proposta és transversal a sectors i perfils.

**Prioritat de llançament: Campus i el circuit estudiant–docent.** La [decisió de producte del 25/11/2026](https://github.com/inforstartup19/dev/issues/44#issuecomment-7172798686) situa els espais Idea, Projecte i Startup després del pilot, sense data. Es conserva el treball existent per a aquesta continuïtat voluntària.

## Estat i seguiment

| Àrea | Estat del desenvolupament |
| --- | --- |
| Campus connectat | Web Next.js i API FastAPI; flux docent–estudiant amb proves sintètiques, autorització per espai i equip |
| Pilot Quelcom | La cadena de PR del Site i Supabase conserva un recorregut propi. Integrar codi a `dev` no acredita el seu desplegament ni els seus permisos reals |
| Projectes privats | Vaults, membresies i RLS PostgreSQL; documents amb quarantena i escàner separat. L'activació real exigeix verificar configuració, identitats i emmagatzematge |
| Projecte Viu | Fitxa curta, proves, evidències i decisions integrades a `dev`; ampliacions i prototips continuen en PR |
| Inc AI i coneixement | Recuperació extractiva de fonts aprovades amb controls d'accés; el pilot Supabase té una integració separada que s'ha de validar per si mateixa |
| Infraestructura | Terraform, identitat OIDC i workflows versionats. CI i merge Git són diferents d'un desplegament autoritzat |
| BF90 / BeFirst90 | Projecte de referència per provar recorreguts amb dades sintètiques i permisos; els exemples no representen qualificacions ni certificacions reals |

[Roadmap #44](https://github.com/inforstartup19/dev/issues/44) · [Consolidació d'identitats i dades #89](https://github.com/inforstartup19/dev/issues/89) · [Reconciliació de branques #160](https://github.com/inforstartup19/dev/issues/160) · [Gate de migracions #27](https://github.com/inforstartup19/dev/issues/27) · [Revisió de PR i prioritats del 15/12/2026](docs/qa/review-2026-12-15-priorities.md).

Les suites `apps/api` i `apps/web` no validen automàticament els esquemes, les funcions i les polítiques del pilot Supabase. La correspondència entre aquests recorreguts es segueix a #89–#91.

## Estructura

| Directori | Propòsit |
| --- | --- |
| [`apps/web/`](apps/web/) | Aplicació Next.js: Campus, sessions, espais privats, demos i proves |
| [`apps/api/`](apps/api/) | API FastAPI/Python: autenticació, permisos, dades, Alembic i proves SQLite/PostgreSQL |
| [`sites/incforstartup/`](sites/incforstartup/) | Còpia versionada del portal i exploracions UX; cada PR documenta l'abast i la relació amb Sites |
| [`infra/terraform/`](infra/terraform/) | Bootstrap, infraestructura Azure dev, OIDC i mòduls |
| [`infra/ansible/`](infra/ansible/) | Preparació i validació local de configuració de laboratoris |
| [`docs/`](docs/) | Arquitectura, decisions, seguretat, producte i evidències de validació |
| [`scripts/`](scripts/) | Automatitzacions i controls del repositori |
| [`.github/workflows/`](.github/workflows/) | CI de repositori, API, web, flux connectat i infraestructura |

Les proves són a `apps/api/tests/`, `apps/web/tests/`, `sites/incforstartup/tests/` i als mòduls Terraform. Els directoris buits `src/` i `tests/` de la plantilla ja no formen part de l'estructura.

## Com començar

Les comprovacions bàsiques requereixen Git i Python 3.11 o superior:

```bash
git clone --branch dev https://github.com/inforstartup19/dev.git
cd dev
python3 scripts/check_repo.py
```

Alternativament, `make check`. Aquesta comprovació de format no substitueix les proves de les aplicacions. Consulta les instruccions de [l'API FastAPI](apps/api/README.md) i [la web Next.js](apps/web/README.md); cada aplicació conserva les seves dependències i el seu lockfile.

## Branques i integració

| Branca | Contingut | Entrada dels canvis |
| --- | --- | --- |
| `dev` | Integració del producte i còpia dels canvis ja aprovats a `main` | PR de funcionalitat, correcció o sincronització `main` → `dev` |
| `main` | Versió estable, workflows i infraestructura | PR de promoció o infraestructura, amb revisió i autorització expressa |

Les PR apilades s'integren en ordre de dependència. Després de cada merge cal revisar la base, el diff i les proves de la següent. Una branca que encara sosté PR no s'ha d'esborrar com a neteja rutinària; la llista es revisa a #160.

Els workflows amb credencials Azure mantenen el límit d'execució a `main`. Sincronitzar aquests fitxers cap a `dev` conserva el límit. No s'executen plans, applies, desplegaments ni migracions sobre dades reals pel fet que la CI sigui verda. La [promoció DEV → PREPROD → PROD](docs/architecture/environments-release-strategy.md) té comprovacions i aprovacions pròpies.

[CONTRIBUTING.md](CONTRIBUTING.md) defineix el flux. `CODEOWNERS`, Dependabot i [SECURITY.md](SECURITY.md) documenten revisió, actualitzacions i notificació de vulnerabilitats; l'exigència efectiva de revisions i checks depèn de GitHub Settings.

## Producte i privacitat

**Campus.** Espais docents, equips, projectes, lliuraments i revisió amb rúbrica. [MVP](docs/product/campus-mvp.md) · [Campus connectat](docs/product/connected-campus.md) · [Model de dades](docs/product/data-model.md).

**Continuïtat després del pilot.** Projecte Viu conserva la prova activa, els resultats i les decisions. Inc Connect, Agreements i Proof requereixen consentiment i permisos propis; una declaració o confirmació entre participants no és una acreditació professional. [Roadmap](docs/product/incforstartup-roadmap.md) · [Pilot Connect i Agreements](docs/product/inc-connect-agreements-bf-pilot.md).

**Dades privades.** [Espais privats](docs/product/private-startup-security.md) · [RLS i emmagatzematge](docs/product/rls-and-document-storage.md) · [Circuit documental](docs/product/private-document-pipeline.md) · [Validació del pilot](docs/product/private-pilot-validation.md).

**Referència.** [BF90 / BeFirst90](docs/projects/be-first.md) permet validar la UX i la separació de permisos sense publicar informació privada del projecte.

## Infraestructura

Terraform **1.13.5** defineix bootstrap, estat remot, identitat federada i configuració `dev`. Els tests simulats i la validació estàtica no demostren la connectivitat, els permisos ni la disponibilitat d'un entorn real. Abans d'aplicar migracions cal verificar l'historial real d'Alembic; una base efímera verda no substitueix aquest inventari.

[Estratègia d'entorns](docs/architecture/environments-release-strategy.md) · [Infraestructura](docs/infrastructure.md) · [OIDC](docs/github-azure.md) · [Terraform plan](docs/terraform-plan.md) · [Xarxa privada](docs/private-network.md) · [Allotjament](docs/application-hosting.md).
