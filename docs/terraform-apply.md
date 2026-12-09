# Terraform apply dev

El workflow manual **Terraform apply dev** només s’executa des de `main`, amb l’entorn protegit `dev`, autenticació OIDC i la concurrència `terraform-dev` compartida amb el workflow de plan.

Genera un pla nou i mostra el seu resum. La comprovació prèvia (`scripts/check_dev_apply.py`) només permet els canvis llistats a `infra/terraform/environments/dev/apply-policy.json`, separats per creació, actualització, destrucció i substitució, o un pla sense canvis. Qualsevol altre canvi atura el job. Per ampliar l’abast, actualitza la política a la mateixa PR que canvia Terraform, perquè es revisin junts.

Aplica exactament el pla desat dins del mateix job i verifica després que un nou pla no mostri canvis. No publica plans ni estats com a artifacts. Aquest workflow sí que crea recursos facturables.

No registra proveïdors de subscripció: si Azure indica `MissingSubscriptionRegistration`, un operador de la subscripció ha de registrar `Microsoft.Network` (xarxa), `Microsoft.KeyVault` i `Microsoft.OperationalInsights` abans de repetir l’execució. La identitat GitHub conserva els permisos limitats existents.
