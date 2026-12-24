from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from PIL import Image

from sellers.models import AGENT_GROUP, ProfilePhoto


class ProfileTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("agente", password="Pino-azul-483!")
        self.user.groups.add(Group.objects.get_or_create(name=AGENT_GROUP)[0])
        self.other = get_user_model().objects.create_user("otro", is_superuser=True)
        self.client.force_login(self.user)

    def test_identity(self):
        path = "/api/profile/"
        self.assertEqual(Client().patch(path).status_code, 403)
        self.assertEqual(self.client.patch(path, {"username": "otro"}, "application/json").status_code, 400)
        for key in ("id", "user", "role", "email", "is_staff", "password", "groups"):
            response = self.client.patch(path, {key: self.other.pk, "username": "atajo"}, "application/json")
            self.assertEqual(response.status_code, 400)
        data = {"username": "nuevo", "first_name": "Ana", "last_name": "López"}
        self.assertEqual(self.client.patch(path, data, "application/json").json()["name"], "Ana López")
        self.client.logout()
        self.assertEqual(self.client.post("/accounts/login/", {"username": "nuevo", "password": "Pino-azul-483!"}).status_code, 302)
        self.assertEqual(self.client.get("/api/workspace/").json()["name"], "Ana López")
        self.other.refresh_from_db()
        self.assertEqual(self.other.username, "otro")

    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        for path in ("photo/", "password/"):
            self.assertEqual(client.post("/api/profile/" + path, {}).status_code, 403)

    def test_password(self):
        other = Client()
        other.force_login(self.user)
        path = "/api/profile/password/"
        new = "Bosque-violeta-765!"
        data = dict(old_password="Pino-azul-483!", new_password1=new, new_password2=new)
        for changes in ({"old_password": "error"}, {"new_password2": "otra"},
                        {"new_password1": "123", "new_password2": "123"}):
            self.assertEqual(self.client.post(path, data | changes).status_code, 400)
        self.assertEqual(self.client.post(path, data, "application/json").status_code, 204)
        self.assertEqual(self.client.get("/api/workspace/").status_code, 200)
        self.assertEqual(other.get("/api/workspace/").status_code, 403)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(new))

    def test_photo(self):
        path = "/api/profile/photo/"
        for fmt in ("PNG", "JPEG", "WEBP"):
            stream = BytesIO()
            Image.new("RGB", (600, 400), "red").save(stream, fmt)
            upload = SimpleUploadedFile("imagen." + fmt.lower(), stream.getvalue() + b"hidden")
            self.assertEqual(self.client.post(path, {"photo": upload}).status_code, 200)
            result = self.client.get(path).content
            self.assertNotIn(b"hidden", result)
            with Image.open(BytesIO(result)) as image:
                self.assertEqual((image.format, image.width), ("JPEG", 384))
        for content in (b"<svg/>", b"x" * (5 * 1024 * 1024 + 1), b"GIF89a"):
            upload = SimpleUploadedFile("a.jpg", content, "image/jpeg")
            self.assertEqual(self.client.post(path, {"photo": upload}).status_code, 400)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(path).status_code, 404)
        self.client.delete(path)
        self.assertEqual(ProfilePhoto.objects.count(), 1)
        self.client.force_login(self.user)
        self.assertTrue(self.client.get("/api/workspace/").json()["has_photo"])
        self.assertEqual(self.client.delete(path).status_code, 200)
        self.assertEqual(self.client.get(path).status_code, 404)

    def test_admin_can_only_edit_self(self):
        self.client.force_login(self.other)
        path = "/api/profile/"
        self.assertEqual(self.client.patch(path, {"first_name": "Elena"}, "application/json").status_code, 200)
        self.assertEqual(self.client.patch(path, {"id": self.user.pk, "first_name": "Cambio"}, "application/json").status_code, 400)
        self.user.refresh_from_db()
        self.other.refresh_from_db()
        self.assertEqual(self.other.first_name, "Elena")
        self.assertEqual(self.user.first_name, "")

    def test_invalid_fields_and_private_response(self):
        for data in ({"username": "con espacios"}, {"last_name": "  "}, {"first_name": "x" * 151}, [{}]):
            response = self.client.patch("/api/profile/", data, "application/json")
            self.assertEqual(response.status_code, 400)
        response = self.client.get("/api/workspace/")
        self.assertNotIn("password", response.json())
        self.assertIn("no-store", response.headers["Cache-Control"])

    def test_photo_rejects_other_formats_and_preserves_previous(self):
        path = "/api/profile/photo/"
        for fmt, status in (("PNG", 200), ("GIF", 400), ("BMP", 400)):
            stream = BytesIO()
            Image.new("RGB", (20, 20)).save(stream, fmt)
            upload = SimpleUploadedFile("imagen.png", stream.getvalue(), "image/png")
            self.assertEqual(self.client.post(path, {"photo": upload}).status_code, status)
        response = self.client.get(path)
        self.assertEqual(response["Content-Type"], "image/jpeg")
        self.assertIn("no-store", response["Cache-Control"])
