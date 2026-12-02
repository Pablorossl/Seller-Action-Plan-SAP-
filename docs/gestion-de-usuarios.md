# Gestión de usuarios y asignación de vendedores

## Operación en SAP

Abre **Gestión de usuarios** con una cuenta ADMIN. **Crear usuario** solicita nombre, apellidos, correo y contraseña inicial. SAP genera un nombre de usuario a partir del correo y lo muestra al guardar y en la tabla. Comparte ese identificador para el inicio de sesión. El correo se puede editar sin cambiar el identificador de acceso.

La tabla permite buscar cuentas y filtrar por estado. Pulsa el contador para ver los vendedores de una cuenta. Desde la misma fila puedes editar sus datos, desactivarla o reactivarla. La desactivación revoca las sesiones y conserva las asignaciones. Los vendedores de una cuenta inactiva se pueden reasignar a una activa o dejar pendientes.

En **Asignación de vendedores**, busca por nombre, referencia o responsable. Puedes filtrar por asignación y marcar vendedores individualmente o seleccionar todos los resultados del filtro. La selección se conserva al cambiar los filtros y puedes limpiarla en cualquier momento. Elige el usuario de destino o **Quitar responsable**, revisa el número de cambios y confirma. **Ver historial** muestra la fecha, los responsables anterior y nuevo y la cuenta que aplicó cada cambio.

## Decisiones técnicas

- Se mantiene Django `auth.User` con autenticación por sesión, CSRF, validación de contraseñas y hashing nativo. Las altas en SAP son cuentas de agente con los permisos Django de planes ya establecidos. La gestión de grupos y permisos permanece en Django Admin para superusuarios.
- Se distingue el cambio de contraseña inicial de la guía de bienvenida. El middleware limita la sesión inicial al cambio de contraseña y al cierre de sesión. Una versión en el perfil invalida las sesiones anteriores a la desactivación incluso después de reactivar la cuenta. El administrador puede editar sus datos y su cuenta debe permanecer activa desde SAP.
- `Seller.owner` es la FK anulable que determina el único responsable. La API y el portal reutilizan `visible_sellers()`: ADMIN tiene alcance global y el agente tiene alcance sobre sus asignaciones. Las métricas, planes, acciones, revisiones y adjuntos se autorizan según el vendedor actual. El nuevo responsable puede continuar un plan heredado con sus permisos Django. La autoría y las evidencias del plan se conservan, y la eliminación de un plan finalizado requiere ser su autor o administrador.
- El lote comprueba el responsable previo de cada vendedor tras adquirir los bloqueos en orden estable. Un conflicto devuelve HTTP `409` y revierte todo el lote. El cambio de propietario y sus eventos de auditoría se guardan en la misma transacción. Las selecciones de destino se limitan a cuentas activas. Django Admin enlaza a esta misma interfaz para modificar asignaciones.
- El directorio administrativo reutiliza `GET /api/users/`, que devuelve las cuentas de SAP, sus contadores y el inventario de vendedores. React aplica los filtros sobre ese catálogo. El historial de cada vendedor se consulta con paginación en `GET /api/assignments/{id}/history/`.

`PATCH /api/assignments/` recibe el ID de destino en `owner` y la selección en `sellers`. Cada elemento incluye `id` y `previous_owner`. Envía `owner: null` para dejar los vendedores pendientes de asignación. La respuesta devuelve `updated_count`.

## Migración y verificación

`sellers.0003_seller_assignment_history` añade dos campos al perfil y la tabla `SellerAssignment`. Conserva usuarios, hashes, propietarios, planes e indicadores existentes. El cambio inicial se exige en las altas hechas con la nueva versión. El historial comienza a registrarse al usar la nueva gestión.

Aplica la migración antes de servir el nuevo backend y el nuevo bundle React. Para Neon, el procedimiento existente usa una conexión directa durante la migración. [Configuración de Neon](neon-setup.md).

```bash
npm test
npm run build
DJANGO_DEBUG=True DATABASE_URL='' .venv/bin/python backend/manage.py test backend/sellers backend/action_plans backend/config backend/quality --noinput
python3 scripts/verify_workspace.py
```

La suite comprueba alta, edición, cambio inicial, transferencias, retirada, conservación de planes y adjuntos, acceso directo a la API, desactivación y reactivación. Con PostgreSQL también verifica las reasignaciones simultáneas. El recorrido Chromium usa una base temporal, comprueba los datos tras la migración y prueba la pantalla a 320 y 390 píxeles además del flujo de escritorio.
