"""Chromium, Django y SQLite temporal. Ejecutar tras compilar React."""
from secrets import token_urlsafe
from tempfile import TemporaryDirectory
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

import verify_login


def prepare(manage):
    manage("migrate", "auth")
    manage("migrate", "action_plans")
    manage("shell", "-c", """import os
from django.contrib.auth import get_user_model
from django.core.management import call_command
user = get_user_model().objects.create_user(username='evaluador', password=os.environ['SAP_QA_PASSWORD'])
call_command('configure_plan_agent', username=user.username, interface_only=True)
""")
    manage("migrate", "--noinput")
    manage("shell", "-c", """from django.contrib.auth import get_user_model
from django.core.management import call_command
from sellers.models import Seller
call_command('seed_plan_demo', owner='admin')
Seller.objects.create(name='Tienda Ficticia Pendiente', reference='QA-PENDIENTE')
Seller.objects.create(name='Vendedor privado', reference='QA-PRIVADO', owner=get_user_model().objects.get(username='admin'))
""")
    manage("migrate", "sellers", "0002", "--noinput")
    manage("migrate", "--noinput")


def verify(base, password):
    with sync_playwright() as runner:
        browser = runner.chromium.launch()
        context = browser.new_context(viewport={"width": 1280, "height": 900})
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def login(p, username, secret, target="/dashboard/"):
            p.goto(base + "/")
            p.get_by_label("Nombre de usuario").fill(username)
            p.get_by_label("Contraseña", exact=True).fill(secret)
            p.get_by_role("button", name="Iniciar sesión").click()
            p.wait_for_url(base + target)

        def logout(p):
            p.get_by_role("button", name="Cerrar sesión").click()
            p.wait_for_url(base + "/accounts/login/")

        login(page, "admin", password)
        plans = context.request.get(base + "/api/plans/").json()
        assert plans["count"] == 1
        plan = plans["results"][0]
        assert plan["status"] == "closed"
        page.get_by_role("link", name="Gestión de usuarios").click()
        page.get_by_role("button", name="Crear usuario").click()
        dialog = page.get_by_role("dialog")
        dialog.get_by_label("Nombre").fill("Mar")
        dialog.get_by_label("Apellidos").fill("Pérez")
        dialog.get_by_label("Correo electrónico").fill("mar@example.invalid")
        secret = token_urlsafe(25)
        dialog.get_by_label("Contraseña inicial").fill(secret)
        dialog.get_by_role("button", name="Crear usuario").click()
        row = page.get_by_role("row").filter(has_text="Mar Pérez")
        expect(row).to_contain_text("mar@example.invalid")
        username = row.locator(".account-username").inner_text()
        row.get_by_role("button", name="Editar").click()
        dialog.get_by_label("Nombre").fill("María")
        dialog.get_by_role("button", name="Guardar cambios").click()
        row = page.get_by_role("row").filter(has_text="María Pérez")
        expect(row).to_be_visible()

        assignments = page.get_by_role("region", name="Asignación de vendedores")
        assignment_filter = assignments.get_by_role("combobox", name="Asignación")
        assignment_filter.select_option("unassigned")
        expect(assignments.get_by_role("row").filter(has_text="QA-PENDIENTE")).to_be_visible()
        expect(assignments.get_by_role("row").filter(has_text="SAP-DEMO-PLAN")).to_have_count(0)
        assignment_filter.select_option("")
        assignments.get_by_role("textbox", name="Buscar por vendedor, referencia o responsable…").fill("tienda ficticia")
        assignments.get_by_role("button", name="Buscar", exact=True).click()
        assignments.get_by_role("button", name="Seleccionar resultados").click()
        expect(assignments.get_by_text("2 seleccionados")).to_be_visible()
        assignments.get_by_label("Destino").select_option(label=f"María Pérez · {username}")
        assignments.get_by_role("button", name="Revisar asignación").click()
        dialog.get_by_role("button", name="Asignar vendedores").click()
        expect(row.get_by_role("button", name="Ver 2 vendedores de María Pérez")).to_be_visible()
        seller_row = assignments.get_by_role("row").filter(has_text="SAP-DEMO-PLAN")
        seller_row.get_by_role("button", name="Ver historial").click()
        expect(dialog.get_by_role("row").filter(has_text=username)).to_contain_text("admin")
        dialog.get_by_role("button", name="Cerrar formulario").click()

        for width in (390, 320):
            page.set_viewport_size({"width": width, "height": 780})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            expect(assignments.get_by_label("Destino")).to_be_visible()
        page.set_viewport_size({"width": 1280, "height": 900})

        agent_context = browser.new_context()
        agent = agent_context.new_page()
        agent.on("pageerror", lambda error: errors.append(str(error)))
        login(agent, username, secret, "/accounts/password-change/")
        assert agent_context.request.get(base + "/api/sellers/").status == 403
        personal = token_urlsafe(25)
        agent.locator("#id_old_password").fill(secret)
        agent.locator("#id_new_password1").fill(personal)
        agent.locator("#id_new_password2").fill(personal)
        agent.get_by_role("button", name="Guardar contraseña").click()
        agent.wait_for_url(base + "/dashboard/")
        guide = agent.get_by_role("dialog")
        expect(guide).to_contain_text("Paso 1 de 4")
        guide.get_by_text("Siguiente").click()
        expect(guide).to_contain_text("Tus vendedores asignados")
        guide.get_by_text("Atrás").click()
        for _ in range(3):
            guide.get_by_text("Siguiente").click()
        guide.get_by_text("Finalizar").click()
        expect(guide).to_have_count(0)
        logout(agent)
        login(agent, username, personal)
        expect(guide).to_have_count(0)
        expect(agent.get_by_role("link", name="Gestión de usuarios")).to_have_count(0)
        agent.goto(base + "/dashboard/#/users")
        expect(agent.get_by_role("heading", name="Acceso denegado")).to_be_visible()
        assert agent_context.request.get(base + "/api/users/").status == 403
        assert agent_context.request.get(base + "/api/plans/").json()["count"] == 1
        assert agent_context.request.get(base + "/api/sellers/").json()["count"] == 2
        agent.get_by_role("button", name="Guía de SAP").click()
        guide.get_by_text("Omitir guía").click()
        expect(guide).to_have_count(0)

        seller_row.get_by_role("checkbox").check()
        assignments.get_by_label("Destino").select_option(label="Quitar responsable")
        assignments.get_by_role("button", name="Revisar asignación").click()
        dialog.get_by_role("button", name="Quitar responsable").click()
        expect(seller_row.get_by_text("Sin asignar")).to_be_visible()
        assert agent_context.request.get(base + f"/api/plans/{plan['id']}/").status == 404

        row.get_by_role("button", name="Desactivar", exact=True).click()
        dialog.get_by_role("button", name="Desactivar cuenta").click()
        expect(row.get_by_text("Inactiva", exact=True)).to_be_visible()
        agent.get_by_role("link", name="Vendedores", exact=True).click()
        agent.wait_for_url("**/accounts/login/?next=*")
        row.get_by_role("button", name="Activar", exact=True).click()
        dialog.get_by_role("button", name="Activar cuenta").click()
        expect(row.get_by_text("Activa", exact=True)).to_be_visible()
        login(agent, username, personal)
        assert agent_context.request.get(base + "/api/sellers/").json()["count"] == 1
        assert not errors, errors
        browser.close()
        print("Correcto: migración con historial, alta, edición, cambio de contraseña, asignación múltiple, retirada, estados, permisos y diseño responsive.")


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        verify_login.OUT = Path(temp)
        verify_login.main(prepare=prepare, browser_check=verify)
