"""Allow only the changes listed in the dev apply policy, or an unchanged plan.

The policy lives next to the Terraform code
(infra/terraform/environments/dev/apply-policy.json) so that widening what the
apply workflow may change is reviewed in the same pull request as the change.
"""

import json
import sys
from pathlib import Path

POLICY = (
    Path(__file__).resolve().parents[1]
    / "infra"
    / "terraform"
    / "environments"
    / "dev"
    / "apply-policy.json"
)
KINDS = {
    ("create",): "create",
    ("update",): "update",
    ("delete",): "delete",
    ("delete", "create"): "replace",
    ("create", "delete"): "replace",
}


def load_policy(path=POLICY):
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return {kind: set(raw.get(kind, [])) for kind in ("create", "update", "delete", "replace")}


def violations(plan, policy):
    if plan.get("errored") or plan.get("complete") is False:
        return ["The Terraform plan is incomplete or errored."]
    found = []
    for resource in plan.get("resource_changes", []):
        actions = tuple(resource["change"]["actions"])
        if actions == ("no-op",):
            continue
        if resource.get("mode") == "data" and actions == ("read",):
            continue
        kind = KINDS.get(actions)
        if kind is None or resource["address"] not in policy[kind]:
            found.append(f"Unexpected change: {resource['address']} {list(actions)}")
    return found


def main():
    problems = violations(json.load(sys.stdin), load_policy())
    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1
    print("Plan matches the dev apply policy.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
