from unittest import TestCase

from app.core.auth import _user_from_payload


def role(app=None, user=None):
    return _user_from_payload({"sub": "u", "role": "authenticated", "app_metadata": app or {}, "user_metadata": user or {}}).role


class RoleMetadataTests(TestCase):
    def test_self_edited_metadata_cannot_grant_admin(self):
        self.assertIsNone(role(user={"pease_role": "ADMIN", "role": "ADMIN"}))
        self.assertEqual(role(app={"pease_role": "ADMIN"}), "ADMIN")
        self.assertEqual(role(user={"pease_role": "CAPITAL_PM"}), "CAPITAL_PM")
