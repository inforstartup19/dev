# Revisió de PR i prioritats — 15/12/2026

## Decisió vigent

El primer llançament de Quelcom se centra en **Campus i el circuit estudiant–docent**, segons la [decisió del 25/11 a #44](https://github.com/inforstartup19/dev/issues/44#issuecomment-7172798686). Idea, Projecte i Startup queden després del pilot, sense data. Proof ja té codi preparat a #79–#80; no s'ha de recrear ni avançar-lo per davant del pilot a partir del checkpoint antic de novembre.

A l'inici d'aquesta revisió hi havia **95 issues, 92 obertes, i 78 PR, 54 obertes**. Aquest és un inventari de partida; els estats actuals s'han de consultar a GitHub. Les PR #154, #155 i #156 ja estaven fusionades. El recompte de 39 PR del cos de #160 era anterior.

## Treball immediat i dependències

| Bloc | Revisió i següent gate |
| --- | --- |
| #159 / PR #173 | Primera separació dels components Campus integrada el 15/12. Càrrega de dades, adaptador demo/API i CSS Modules continuen pendents |
| PR #166 | Actualitzacions minor/patch de web integrades després de Repository checks, Campus web i Campus connected flow |
| PR #169 | Actualitzacions d'API integrades després del reintent correcte de PostgreSQL. L'error original era un HTTP 504 de Docker Hub abans del checkout; SQLite, PostgreSQL i E2E han passat |
| #157 / PR #171 | Increment documental corregit i integrat: bloqueig compartit entre pujada, escaneig i esborrat; política restrictiva del worker. La supressió completa de dades d'usuari continua pendent |
| #158 / PR #172 | Correcció de permisos residuals integrada a `dev` (`c5b3547`) després de la CI remota verda a `3899cb3`. Conjunt validat: 150 proves PostgreSQL 16.2; 134 SQLite correctes i 16 omeses |
| #160 / PR #174 | Sincronització dels canvis aprovats de `main` cap a `dev`, README/CONTRIBUTING reconciliats i ascendència Git preservada. La promoció cap a `main`, les proteccions i la neteja són passos separats |
| PR #152 → #153 | Cadena d'infraestructura independent. Revisió estàtica i correccions preparades; variables, identitat Reader, preflight i pla real s'han de validar abans de la integració o l'activació corresponent |

Els tests SQLite/PostgreSQL del backend es fan sobre dades sintètiques o bases efímeres. No acrediten una migració segura de les bases reals: es manté el gate #27 abans d'un desplegament persistent.

## Mapa de les 54 PR obertes al començament

La fletxa indica la dependència de la PR següent sobre la branca de l'anterior; no és una instrucció de fusionar tota la cadena de cop.

| Grup | PR | Criteri de continuïtat |
| --- | --- | --- |
| Seguretat i estructura noves | #171 → #172; #173 independent | Corregir els casos adversos i integrar només amb proves del codi final |
| Dependències | #161–#170 | #166/#169 integrades. Separar salts majors i errors de codi dels problemes d'infraestructura de CI |
| Infraestructura | #148, #149, #152 → #153 | #148 apunta a `Dev` majúscula; reconciliar amb el flux `main`/`dev`. #149 tancada com a superada: el canvi funcional ja és a `main`; es conserva la branca |
| Site i Campus | #78; #82; #85 → #88 → #106 → #107 → #117 → #120 → #121 → #122 → #127 → #128 → #129 → #137 → #139 → #140 → #141 → #142 → #145 → #146 → #147 → #150 → #151 | Conservar el recorregut del pilot i les dependències; no integrar les pantalles postpilot només perquè són avantpassats de la branca més recent |
| Integració React | #81; #130 → #138 | Reconciliar amb la navegació del pilot i les seves sessions, sense crear un tercer model d'autorització |
| Identitats | #116 → #118 → #119 | #116 parteix de #107. Validar correspondències i sessions segons #89–#90 abans d'unificar les dades |
| Proof | #79, #80 | Codi ja preparat. Continuïtat posterior al pilot, amb revisió privada A/B/C |
| Proves de concepte | #26, #36, #46 | Conservar com a referència; no confondre demos amb funcions integrades |
| PR històriques | #1, #3, #4 | Comparar el valor que encara falta i els solapaments abans de retarget, merge o tancament |

## Resultats de la revisió tècnica

### Documents (#171)

La primera proposta esborrava blobs abans d'agafar el bloqueig del document, mentre l'escàner podia promoure una còpia en paral·lel. El tancament de la petició ha de quedar coordinat amb els escriptors, de manera que una pujada o un escaneig tardà no pugui recrear contingut després de completar l'esborrat.

La nova política d'esborrat també s'ha de provar juntament amb les polítiques permissives existents, especialment en documents ja alliberats o bloquejats. Una prova només amb un document en quarantena no demostra que el worker necessiti sempre una petició.

La soft delete d'Storage conserva la retenció configurada; l'esborrat lògic de l'aplicació, l'esborrat de versions i la purga final són estats diferents. #157 continua oberta per al procediment complet de supressió de dades d'usuari i la validació operacional.

### Campus RLS (#172)

`access.py` comprova la pertinença actual a l'espai abans de donar drets sobre equips. Les polítiques proposades només comprovaven `team_memberships` en alguns camins. La regressió ha de revocar `space_memberships` mantenint deliberadament la fila d'equip i verificar que no queda accés a equips, projectes, lliuraments ni revisions alienes.

El canvi d'alumne a docent ha de conservar la lectura docent però retirar les escriptures reservades a estudiants. L'accés als propis esdeveniments d'auditoria manté la regla declarada; es revoca la lectura docent dels esdeveniments d'altres actors en sortir de l'espai.

`users`, `space_memberships`, `team_memberships` i `invitations` continuen fora d'aquesta primera protecció RLS. #158 no es pot presentar com una cobertura universal de tota l'estructura acadèmica. Els índexs de memberships per `user_id` ja existeixen a la migració 0001.

### Infraestructura i dependències

La PR #153 associava un NSG als endpoints privats mantenint `private_endpoint_network_policies = "Disabled"`. La correcció activa `NetworkSecurityGroupEnabled`, sense activar UDR. En l'entorn extern de Container Apps, el trànsit públic evita la subxarxa; la regla de ports del NSG no garanteix el filtratge de l'ingrés públic. Fonts: [Private Link](https://learn.microsoft.com/en-us/azure/private-link/disable-private-endpoint-network-policy) i [Container Apps](https://learn.microsoft.com/en-us/azure/container-apps/firewall-integration).

La política d'apply continua bloquejant les actualitzacions de recursos existents. Cal revisar un pla concret abans d'autoritzar un canvi sobre una subxarxa real. El preflight encara té constants de subscripció antigues i l'entorn `dev-readonly` necessita la seva configuració completa; cap correcció de codi acredita l'estat real d'Azure.

Els salts AzureRM 5 de #162–#164 fallen amb l'esquema actual: canvi dels camps DNS, canvi de referència de la identitat federada i eliminació d'un camp de Service Bus. No s'han de fusionar com a simples actualitzacions de lockfile. #167 proposa tipus Node 26 amb CI Node 24, i #168 un salt TypeScript 5 → 7: necessiten una decisió de compatibilitat. #165 combina un error de descàrrega de PostgreSQL i un timeout del flux connectat.

Dependabot ha actualitzat les PR de web durant aquesta revisió. A la comprovació final, #167 (`5b75ba3`), #168 (`4b939b9`) i #170 (`8206b59`, Lucide 1.91.0) tenen Repository checks, Campus web i Campus connected flow correctes. L'error E2E inicial de #170 ja no es reprodueix al nou head. Continuen obertes com a salts majors pendents de revisar i integrar; no es mantenen com a bloquejades per aquell error històric.

## Dos recorreguts de dades

| Recorregut | Evidència pròpia necessària |
| --- | --- |
| FastAPI / Alembic / vaults / Azure Blob | Autorització API, RLS de PostgreSQL, quarantena, escàner, retenció i esborrat; #157/#158 i #171/#172 |
| Site / Supabase del pilot | Sessions i RLS pròpies, Storage, funcions de revisió, permisos de tutor/estudiant i revocació; #89–#91, #103 i cadena #140–#151 |

Els límits també són diferents: la descripció vigent de #140 separa **50 MiB de pujada** i **10 MiB d'anàlisi IA**. L'API de documents FastAPI encara documenta PDF/TXT fins a 10 MiB. No s'ha de traslladar un límit o una garantia entre recorreguts sense implementar i provar aquesta unificació.

La revisió local del head de #151 (`aa1779b`) ha passat **246 proves Node** del Site i del handler d'anàlisi. El seu workflow no executa `supabase/tests/*.sql`; aquesta revisió no ha revalidat aquelles polítiques SQL ni cap entorn real. La fusió simulada amb `dev` després de #173 detecta conflictes als dos components Campus: cal adaptar els camps obligatoris i textos de #142 als mòduls extrets, preservant el refactor.

El següent increment concret és incorporar els esquemes i les seves proves SQL en ordre, amb instal·lació i actualització sobre PostgreSQL efímer, abans d'absorbir tota la interfície de #151. Després es poden integrar els blocs #140, #141–#142, #145, #146, #147 i #150–#151 amb les seves comprovacions pròpies.

## Ordre després d'aquesta integració

1. Completar el seguiment parcial de #157/#158: supressió de dades del compte, autorització d'invitacions/memberships i validació operacional.
2. Reconciliar la cadena del pilot amb la base actual de `dev`, començant per identitats/dades #89 i sessions #90; comprovar el circuit amb estudiant, docent i una persona externa.
3. Validar lliurament, recepció docent, revisió, permís d'avaluació i assaig en #87/#91/#103, sense obrir els espais postpilot.
4. Completar QA física Safari/iOS, teclat virtual i VoiceOver (#55, #123–#126); l'emulació Chromium no cobreix aquesta acceptació.
5. Reprendre continuïtat voluntària, dipòsit/tribunal i nous espais segons #135, #143/#144 i la decisió posterior al pilot.

No s'han d'esborrar branques que encara sostenen altres PR. No es tanquen èpics per haver integrat només un increment. La promoció a `main`, els desplegaments i les migracions reals mantenen les seves aprovacions.
