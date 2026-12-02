from importlib import import_module
from secrets import token_urlsafe
from types import SimpleNamespace

from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import Client, TestCase

from action_plans import test_api
from action_plans.models import ImprovementPlan
from sellers.models import Seller, SellerAssignment


class WorkspaceTests(TestCase):
    setUpTestData = classmethod(test_api.PlanApiTests.setUpTestData.__func__)
    payload = test_api.PlanApiTests.payload
    post = test_api.PlanApiTests.post
    patch = test_api.PlanApiTests.patch

    def setUp(self):
        test_api.PlanApiTests.setUp(self)
        self.password = token_urlsafe(30)
        self.agent.username = "evaluador"
        self.agent.set_password(self.password)
        self.agent.save()
        self.admin.username = "platform-root"
        self.admin.save()
        self.other_password = token_urlsafe(30)
        self.other.set_password(self.other_password)
        self.other.save()
        self.other_hash = self.other.password
        self.old_hash = self.agent.password
        self.agent_id = self.agent.pk
        self.migrate_identity()

    def migrate_identity(self):
        migrate = import_module("sellers.migrations.0002_workspace_accounts").promote_evaluator
        migrate(apps, SimpleNamespace(connection=connection))

    def login(self, username, password):
        result = self.client.post("/accounts/login/", {"username": username, "password": password, "next": "/"})
        self.assertRedirects(result, "/dashboard/", fetch_redirect_response=False)

    def create_account(self, **changes):
        data = {"first_name": "Mar", "last_name": "Pérez", "email": "mar@example.invalid", "password": token_urlsafe(30)}
        data.update(changes)
        result = self.post("/api/users/", data)
        self.assertEqual(result.status_code, 201, result.content)
        return result.json(), data["password"]

    def test_migrated_account_and_unchanged_agent(self):
        self.migrate_identity()
        self.agent.refresh_from_db()
        self.assertEqual((self.agent.pk, self.agent.username, self.agent.password), (self.agent_id, "admin", self.old_hash))
        self.assertEqual(self.seller.owner_id, self.agent.pk)
        self.assertFalse(get_user_model().objects.filter(username="evaluador").exists())
        self.login("admin", self.password)
        profile = self.client.get("/api/workspace/").json()
        self.assertEqual(profile["role"], "ADMIN")
        self.assertFalse(profile["onboarding_pending"])
        self.assertEqual(self.client.get("/admin/login/")["Location"], "/dashboard/")
        self.assertEqual(self.client.get("/api/sellers/").json()["count"], 2)
        self.assertEqual(self.client.get("/api/users/").json()["sellers"][0]["owner_id"], self.other.pk)
        self.client.logout()
        self.other.refresh_from_db()
        self.assertEqual(self.other.password, self.other_hash)
        self.assertEqual(self.hidden.owner_id, self.other.pk)
        self.login(self.other.username, self.other_password)
        self.assertEqual(self.client.get("/api/workspace/").json()["role"], "AGENT")

    def test_admin_can_create_and_edit_user_and_initial_password_change_is_enforced(self):
        self.login("admin", self.password)
        account, password = self.create_account()
        self.assertNotIn("password", account)
        self.assertEqual(account["seller_count"], 0)
        user = get_user_model().objects.get(pk=account["id"])
        self.assertTrue(user.check_password(password))
        self.assertFalse(user.is_staff or user.is_superuser)

        updated = self.patch(f"/api/users/{user.pk}/", {"first_name": "María", "email": "maria@example.invalid"})
        self.assertEqual(updated.status_code, 200)
        self.assertEqual((updated.json()["first_name"], updated.json()["email"]), ("María", "maria@example.invalid"))
        self.assertEqual(updated.json()["username"], user.username)
        self.client.logout()

        change_url = "/accounts/password-change/"
        result = self.client.post("/accounts/login/", {"username": user.username, "password": password})
        self.assertRedirects(result, change_url, fetch_redirect_response=False)
        for path in ("/dashboard/", "/portal/", "/admin/"):
            self.assertRedirects(self.client.get(path), change_url, fetch_redirect_response=False)
        for path in ("/api/workspace/", f"/api/sellers/{self.seller.pk}/", "/api/plans/"):
            self.assertEqual(self.client.get(path)["X-SAP-Session"], "password-change-required")
        self.assertEqual(self.post("/api/onboarding/complete/", {}).status_code, 403)
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(user)
        self.assertEqual(csrf_client.post(change_url, {}).status_code, 403)

        result = self.client.post(change_url, {"old_password": password, "new_password1": password, "new_password2": password})
        self.assertIn("new_password2", result.context["form"].errors)
        new_password = token_urlsafe(30)
        result = self.client.post(change_url, {"old_password": password, "new_password1": new_password, "new_password2": new_password})
        self.assertRedirects(result, "/dashboard/", fetch_redirect_response=False)
        user.refresh_from_db()
        self.assertFalse(user.check_password(password))
        self.assertTrue(user.check_password(new_password))
        self.assertTrue(self.client.get("/api/workspace/").json()["onboarding_pending"])
        self.assertEqual(self.post("/api/onboarding/complete/", {}).status_code, 204)
        self.client.logout()
        self.login(user.username, new_password)
        self.assertFalse(self.client.get("/api/workspace/").json()["onboarding_pending"])

    def test_bulk_assignment_is_atomic_and_audit_records_transfers_and_removals(self):
        self.login("admin", self.password)
        pending = Seller.objects.create(name="Pendiente", reference="NO-OWNER")
        rows = [{"id": self.seller.pk, "previous_owner": self.agent.pk}, {"id": pending.pk, "previous_owner": None}]
        bulk = "/api/assignments/"
        self.assertEqual(self.patch(bulk, {"owner": self.other.pk, "sellers": [rows[0], rows[0]]}).status_code, 400)
        self.assertEqual(self.patch(bulk, {"owner": self.other.pk, "sellers": [rows[0], rows[1] | {"previous_owner": self.agent.pk}]}).status_code, 409)
        self.assertFalse(SellerAssignment.objects.exists())
        self.seller.refresh_from_db()
        self.assertEqual(self.seller.owner_id, self.agent.pk)
        result = self.patch(bulk, {"owner": self.other.pk, "sellers": rows})
        self.assertEqual(result.json(), {"updated_count": 2})
        self.assertEqual(self.patch(bulk, {"owner": self.other.pk, "sellers": rows}).status_code, 409)
        self.assertEqual(self.patch(bulk, {"owner": self.other.pk, "sellers": [
            {"id": pending.pk, "previous_owner": self.other.pk},
        ]}).json(), {"updated_count": 0})

        counts = {user["id"]: user["seller_count"] for user in self.client.get("/api/users/").json()["users"]}
        self.assertEqual(counts[self.other.pk], 3)
        self.assertEqual(counts[self.agent.pk], 0)
        url = f"/api/assignments/{pending.pk}/"
        self.assertEqual(self.patch(url, {"owner": None, "previous_owner": self.other.pk}).status_code, 200)
        self.assertIsNone(self.client.get(f"/api/sellers/{pending.pk}/").json()["owner_name"])
        events = self.client.get(url + "history/").json()["results"]
        self.assertEqual([(e["previous_owner"], e["owner"], e["assigned_by"]) for e in events],
            [(self.other.username, None, "admin"), (None, self.other.username, "admin")])
        self.assertEqual(SellerAssignment.objects.count(), 3)

    def test_reassignment_transfers_metrics_plans_and_evidence_access(self):
        self.login("admin", self.password)
        result = self.post("/api/plans/", self.payload(responsible=self.agent.pk))
        self.assertEqual(result.status_code, 201, result.content)
        original = result.json()["id"]
        plan = ImprovementPlan.objects.get(pk=original)
        attachment = plan.evidence_attachments.create(name="diagnostico.txt", size=1, content=b"x")
        path = f"/api/plans/{original}/"
        evidence = path + f"evidence/{attachment.pk}/"
        assignment = f"/api/assignments/{self.seller.pk}/"
        transfer = {"owner": self.other.pk, "previous_owner": self.agent.pk}
        self.assertEqual(self.patch(assignment, transfer).status_code, 200)
        self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(self.client.get(f"/api/metrics/{self.baseline.pk}/").status_code, 200)

        self.client.logout()
        self.login(self.other.username, self.other_password)
        self.assertEqual(self.client.get(path).json()["created_by"], self.agent.pk)
        self.assertEqual(self.client.get(f"/api/sellers/{self.seller.pk}/").json()["open_plans"], 1)
        self.assertEqual(self.client.get("/api/overview/").json()["counts"]["open_plans"], 1)
        self.assertEqual(self.client.get(f"/api/metrics/{self.baseline.pk}/").status_code, 200)
        self.assertEqual(self.client.get(evidence).content, b"x")
        self.assertEqual(self.patch(path, {"title": "Plan heredado", "responsible": self.agent.pk}).status_code, 200)
        self.assertEqual(self.post(path + "actions/", {"description": "Revisar el diagnóstico", "kind": "corrective",
            "responsible": "Equipo", "due_date": "2026-10-23"}).status_code, 201)
        self.assertEqual(self.client.delete(path).status_code, 403)
        self.assertEqual(self.post("/api/plans/", self.payload(responsible=self.other.pk)).status_code, 201)
        self.assertEqual(self.client.get("/api/users/").status_code, 403)
        self.assertEqual(self.post("/api/users/", {}).status_code, 403)
        self.assertEqual(self.patch(f"/api/users/{self.other.pk}/", {"role": "ADMIN"}).status_code, 403)
        self.assertEqual(self.patch(assignment, transfer).status_code, 403)
        self.assertEqual(self.patch("/api/assignments/", {}).status_code, 403)
        self.assertEqual(self.client.get(assignment + "history/").status_code, 403)

        self.client.logout()
        self.client.force_login(self.agent)
        self.assertEqual(self.client.get(path).status_code, 200)  # La cuenta migrada conserva acceso global.
        self.client.logout()
        self.client.force_login(self.admin)
        self.assertEqual(self.patch(assignment, {"owner": self.agent.pk, "previous_owner": self.other.pk}).status_code, 200)
        self.client.logout()
        self.login(self.other.username, self.other_password)
        self.assertEqual(self.client.get(f"/api/sellers/{self.seller.pk}/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/metrics/{self.baseline.pk}/").status_code, 404)
        self.assertEqual(self.client.get(evidence).status_code, 404)
        self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.patch(path, {"title": "Privado"}).status_code, 404)
        self.assertEqual(self.patch("/api/plans/invalido/", {"title": "Privado"}).status_code, 404)
        self.assertEqual(self.post(path + "actions/", {}).status_code, 404)
        self.assertEqual(self.client.delete(path).status_code, 404)
        self.assertEqual(self.client.get("/api/plans/").json()["count"], 0)

    def test_deactivation_keeps_assignments_and_revokes_sessions_even_after_reactivation(self):
        agent = Client()
        agent.force_login(self.other)
        previous_cookie = agent.cookies["sessionid"].value
        self.login("admin", self.password)
        url = f"/api/users/{self.other.pk}/"
        response = self.patch(url, {"is_active": False})
        self.assertEqual(response.status_code, 200)
        self.assertEqual((response.json()["is_active"], response.json()["seller_count"]), (False, 1))
        self.assertEqual(agent.get("/api/workspace/")["X-SAP-Session"], "expired")
        failed_login = agent.post("/accounts/login/", {"username": self.other.username, "password": self.other_password})
        self.assertTrue(failed_login.context["form"].errors)
        self.assertEqual(self.patch(f"/api/assignments/{self.seller.pk}/", {
            "owner": self.other.pk, "previous_owner": self.agent.pk,
        }).status_code, 400)
        self.assertEqual(self.patch(f"/api/users/{self.agent.pk}/", {"is_active": False}).status_code, 403)
        self.assertTrue(self.patch(url, {"is_active": True}).json()["is_active"])
        agent.cookies["sessionid"] = previous_cookie
        self.assertEqual(agent.get("/api/workspace/")["X-SAP-Session"], "expired")
        response = agent.post("/accounts/login/", {"username": self.other.username, "password": self.other_password})
        self.assertRedirects(response, "/dashboard/", fetch_redirect_response=False)
        self.assertEqual(agent.get(f"/api/sellers/{self.hidden.pk}/").status_code, 200)

    def test_invalid_credentials_and_privilege_fields_rejected_atomically(self):
        self.login("admin", self.password)
        data = {"first_name": "Ana", "last_name": "Díaz", "email": "ana@example.invalid", "password": token_urlsafe(30)}
        for invalid in (
            {"first_name": ""}, {"email": "correo-inválido"}, {"password": "123"}, {"username": "admin"},
            {"role": "ADMIN"}, {"is_superuser": True}, {"is_staff": True},
        ):
            with self.subTest(fields=invalid.keys()):
                self.assertEqual(self.post("/api/users/", data | invalid).status_code, 400)
        self.assertFalse(get_user_model().objects.filter(email=data["email"]).exists())
        self.assertEqual(self.post("/api/users/", data).status_code, 201)
        self.assertEqual(self.post("/api/users/", data).status_code, 400)
        self.assertEqual(get_user_model().objects.filter(email=data["email"]).count(), 1)
