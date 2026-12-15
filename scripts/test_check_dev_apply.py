"""Unit tests for the dev apply guard (stdlib only: python3 -m unittest)."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_dev_apply as guard  # noqa: E402


def change(address, *actions, mode="managed"):
    return {"address": address, "mode": mode, "change": {"actions": list(actions)}}


class ApplyGuardTest(unittest.TestCase):
    def setUp(self):
        self.policy = guard.load_policy()

    def test_policy_file_is_valid(self):
        raw = json.loads(guard.POLICY.read_text(encoding="utf-8"))
        self.assertTrue(raw["create"])
        self.assertEqual(len(raw["create"]), len(set(raw["create"])))

    def test_listed_creations_and_reads_pass(self):
        plan = {
            "resource_changes": [
                change("azurerm_container_registry.dev", "create"),
                change("data.azurerm_client_config.current", "read", mode="data"),
                change("azurerm_key_vault.dev", "no-op"),
            ]
        }
        self.assertEqual(guard.violations(plan, self.policy), [])

    def test_unlisted_replacement_is_blocked(self):
        plan = {"resource_changes": [change("azurerm_key_vault.dev", "delete", "create")]}
        self.assertEqual(len(guard.violations(plan, self.policy)), 1)

    def test_unlisted_creation_is_blocked(self):
        plan = {"resource_changes": [change("azurerm_storage_account.other", "create")]}
        self.assertTrue(guard.violations(plan, self.policy))

    def test_existing_subnet_policy_update_requires_plan_approval(self):
        plan = {"resource_changes": [change("azurerm_subnet.private_endpoints", "update")]}
        self.assertTrue(guard.violations(plan, self.policy))

    def test_errored_plan_is_blocked(self):
        self.assertTrue(guard.violations({"errored": True}, self.policy))
        self.assertTrue(guard.violations({"complete": False}, self.policy))


if __name__ == "__main__":
    unittest.main()
