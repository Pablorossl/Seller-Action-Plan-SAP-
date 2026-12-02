import React, { useId, useRef, useState } from "react";
import {
  Badge, Empty, Field, FormActions, FormError, Modal, Pagination, Resource,
  ScrollableTable, SearchBox, useMutation, useResource,
} from "../components/ui.jsx";

const accountsUrl = "/api/users/";
const assignmentUrl = "/api/assignments/";
const accountName = user => [user.first_name, user.last_name].filter(Boolean).join(" ") || user.username;
const sellerCount = count => `${count} ${count === 1 ? "vendedor" : "vendedores"}`;

function matchesSearch(search, ...values) {
  const normalize = value => value.normalize("NFD").replace(/\p{M}/gu, "").toLocaleLowerCase("es");
  const text = normalize(values.filter(Boolean).join(" "));
  return normalize(search).trim().split(/\s+/).every(word => text.includes(word));
}

function AccountForm({ user, close, saved }) {
  const mutation = useMutation(saved);
  const fields = mutation.error?.fields;
  function submit(event) {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget));
    if (user) {
      for (const name of Object.keys(data)) {
        if (data[name].trim() === user[name]) delete data[name];
      }
    } else {
      data.is_active = data.is_active === "on";
    }
    mutation.submit(user ? `${accountsUrl}${user.id}/` : accountsUrl, data, user ? "PATCH" : "POST", null);
  }
  return (
    <Modal title={user ? "Editar usuario" : "Crear usuario"} close={close} busy={mutation.busy}>
      <form onSubmit={submit}>
        <fieldset className="account-fields" disabled={mutation.busy}>
          <div className="form-grid">
            <Field label="Nombre" name="first_name" autoComplete="section-account given-name"
              defaultValue={user?.first_name} required={!user || !!user.first_name} maxLength={150} errors={fields} />
            <Field label="Apellidos" name="last_name" autoComplete="section-account family-name"
              defaultValue={user?.last_name} required={!user || !!user.last_name} maxLength={150} errors={fields} />
          </div>
          <Field label="Correo electrónico" name="email" type="email" autoComplete="section-account email"
            defaultValue={user?.email} required={!user || !!user.email} maxLength={254} errors={fields} />
          {!user && <>
            <Field label="Contraseña inicial" name="password" type="password" autoComplete="new-password"
              required minLength={8} maxLength={128} errors={fields}
              hint="El usuario deberá cambiarla al iniciar sesión." />
            <label className="check-label"><input type="checkbox" name="is_active" defaultChecked /> Cuenta activa</label>
          </>}
        </fieldset>
        <FormError error={mutation.error} />
        <FormActions close={close} busy={mutation.busy} label={user ? "Guardar cambios" : "Crear usuario"} />
      </form>
    </Modal>
  );
}

function Confirmation({ title, children, label, close, busy, error, submit, reload }) {
  const descriptionId = useId();
  return (
    <Modal title={title} close={close} busy={busy} descriptionId={descriptionId}>
      <p id={descriptionId}>{children}</p>
      <FormError error={error} />
      {error?.status === 409 && reload &&
        <button type="button" className="button secondary" onClick={reload}>Recargar vendedores</button>}
      <form onSubmit={event => { event.preventDefault(); submit(); }}>
        <FormActions close={close} busy={busy} label={label} />
      </form>
    </Modal>
  );
}

function AccountStatus({ user, close, saved }) {
  const mutation = useMutation(saved);
  const action = user.is_active ? "Desactivar cuenta" : "Activar cuenta";
  return (
    <Confirmation title={action} label={action} close={close} busy={mutation.busy} error={mutation.error}
      submit={() => mutation.submit(`${accountsUrl}${user.id}/`, { is_active: !user.is_active }, "PATCH")}>
      {user.is_active
        ? `${accountName(user)} perderá el acceso y conservará sus vendedores asignados.`
        : `${accountName(user)} podrá volver a iniciar sesión y acceder a sus vendedores asignados.`}
    </Confirmation>
  );
}

function AccountTable({ users, currentUser, onEdit, onStatus, onSellers }) {
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const visible = users.filter(user => matchesSearch(search, accountName(user), user.username, user.email) &&
    (!status || user.is_active === (status === "active")));
  return (
    <section className="panel users-panel" aria-label="Usuarios registrados">
      <div className="toolbar">
        <SearchBox onSearch={setSearch} placeholder="Buscar por nombre, usuario o correo…" />
        <label className="filter-label">Estado
          <select value={status} onChange={event => setStatus(event.target.value)}>
            <option value="">Todas las cuentas</option>
            <option value="active">Activas</option>
            <option value="inactive">Inactivas</option>
          </select>
        </label>
      </div>
      {visible.length ? (
        <ScrollableTable label="Usuarios registrados">
          <table>
            <thead><tr>
              <th scope="col">Usuario</th><th scope="col">Correo electrónico</th><th scope="col">Rol</th>
              <th scope="col">Estado</th><th scope="col">Vendedores asignados</th><th scope="col">Acciones</th>
            </tr></thead>
            <tbody>{visible.map(user => (
              <tr key={user.id}>
                <td><strong>{accountName(user)}</strong>{accountName(user) !== user.username &&
                  <small className="account-username">{user.username}</small>}</td>
                <td>{user.email || "—"}</td>
                <td>{user.role === "ADMIN" ? "Administrador" : "Agente"}</td>
                <td><Badge status={user.is_active ? "ok" : "closed"}>{user.is_active ? "Activa" : "Inactiva"}</Badge></td>
                <td><button type="button" className="button secondary compact"
                  aria-label={`Ver ${sellerCount(user.seller_count)} de ${accountName(user)}`}
                  onClick={() => onSellers(user.id)}>{user.seller_count}</button></td>
                <td><div className="account-actions">
                  <button type="button" className="button secondary compact" onClick={() => onEdit(user)}>Editar</button>
                  {user.id !== currentUser.id && <button type="button" className="button secondary compact"
                    onClick={() => onStatus(user)}>{user.is_active ? "Desactivar" : "Activar"}</button>}
                </div></td>
              </tr>
            ))}</tbody>
          </table>
        </ScrollableTable>
      ) : <Empty title="No se encontraron usuarios" icon="users" />}
    </section>
  );
}

const auditDate = new Intl.DateTimeFormat("es-ES", {
  dateStyle: "short", timeStyle: "short", timeZone: "Europe/Madrid",
});

function History({ seller, close }) {
  const [page, setPage] = useState(1);
  const resource = useResource(`${assignmentUrl}${seller.id}/history/?page=${page}`);
  return (
    <Modal title={`Historial de asignación de ${seller.name}`} close={close}>
      <Resource resource={resource}>{data => data.results.length ? <>
        <ScrollableTable label="Historial de asignación" compact>
          <table>
            <thead><tr><th scope="col">Fecha</th><th scope="col">Responsable anterior</th>
              <th scope="col">Nuevo responsable</th><th scope="col">Cambio realizado por</th></tr></thead>
            <tbody>{data.results.map(event => (
              <tr key={event.id}>
                <td><time dateTime={event.created_at}>{auditDate.format(new Date(event.created_at))}</time></td>
                <td>{event.previous_owner || "Sin asignar"}</td><td>{event.owner || "Sin asignar"}</td>
                <td>{event.assigned_by}</td>
              </tr>
            ))}</tbody>
          </table>
        </ScrollableTable>
        <Pagination data={data} page={page} setPage={setPage} />
      </> : <Empty title="Todavía no hay cambios de asignación registrados" icon="sellers" />}</Resource>
    </Modal>
  );
}

function AssignmentConfirmation({ changes, owner, close, saved, reload }) {
  const mutation = useMutation(({ updated_count }) => saved(updated_count));
  const transfers = changes.filter(seller => seller.previous_owner !== null).length;
  return (
    <Confirmation title={owner ? "Confirmar asignación" : "Quitar responsable"}
      label={owner ? "Asignar vendedores" : "Quitar responsable"} close={close}
      busy={mutation.busy} error={mutation.error} reload={reload}
      submit={() => mutation.submit(assignmentUrl, { owner: owner?.id ?? null, sellers: changes }, "PATCH")}>
      {owner
        ? `Asignarás ${sellerCount(changes.length)} a ${accountName(owner)}.`
        : `Quitarás el responsable de ${sellerCount(changes.length)}.`}
      {owner && transfers > 0 && ` ${sellerCount(transfers)} ${transfers === 1 ? "cambiará" : "cambiarán"} de responsable.`}
    </Confirmation>
  );
}

function Assignments({ data, ownerFilter, setOwnerFilter, heading, onChange, reload }) {
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState(new Map());
  const [destination, setDestination] = useState("");
  const [confirm, setConfirm] = useState(false);
  const [history, setHistory] = useState(null);
  const users = new Map(data.users.map(user => [user.id, user]));
  const sellerOwners = data.users.filter(user => user.seller_count > 0);
  const candidates = data.users.filter(user => user.is_active);
  const visible = data.sellers.filter(seller => {
    const owner = users.get(seller.owner_id);
    if (!matchesSearch(search, seller.name, seller.reference, owner && accountName(owner), seller.owner_name)) return false;
    if (ownerFilter === "unassigned") return seller.owner_id === null;
    if (ownerFilter === "assigned") return seller.owner_id !== null;
    return !ownerFilter || seller.owner_id === Number(ownerFilter);
  });
  const ownerId = destination === "unassigned" ? null : Number(destination);
  const destinationUser = users.get(ownerId);
  const changes = Array.from(selected, ([id, previous_owner]) => ({ id, previous_owner }))
    .filter(seller => seller.previous_owner !== ownerId);
  const allVisibleSelected = visible.every(seller => selected.has(seller.id));
  function saveAssignment(count) {
    onChange(changes, destinationUser, count);
    setSelected(new Map());
    setConfirm(false);
  }

  function selectSellers(sellers, checked) {
    setSelected(current => {
      const next = new Map(current);
      for (const seller of sellers) {
        if (checked && !next.has(seller.id)) next.set(seller.id, seller.owner_id);
        if (!checked) next.delete(seller.id);
      }
      return next;
    });
  }
  return (
    <section className="panel users-panel" aria-labelledby="seller-assignments-title">
      <div className="users-panel-heading">
        <h2 ref={heading} id="seller-assignments-title" tabIndex={-1}>Asignación de vendedores</h2>
      </div>
      <div className="toolbar">
        <SearchBox onSearch={setSearch} placeholder="Buscar por vendedor, referencia o responsable…" />
        <label className="filter-label">Asignación
          <select value={ownerFilter} onChange={event => setOwnerFilter(event.target.value)}>
            <option value="">Todos los vendedores</option>
            <option value="unassigned">Sin asignar</option>
            <option value="assigned">Asignados</option>
            {sellerOwners.map(user => <option key={user.id} value={user.id}>{accountName(user)} · {user.username}</option>)}
            {ownerFilter && users.has(Number(ownerFilter)) && !users.get(Number(ownerFilter)).seller_count &&
              <option value={ownerFilter}>{accountName(users.get(Number(ownerFilter)))}</option>}
          </select>
        </label>
      </div>
      <div className="toolbar assignment-controls">
        <div className="account-actions">
          {visible.length > 0 && <button className="button secondary compact" type="button"
            onClick={() => selectSellers(visible, !allVisibleSelected)}>
            {allVisibleSelected ? "Deseleccionar resultados" : "Seleccionar resultados"}
          </button>}
          <span role="status">{selected.size} seleccionados</span>
          {selected.size > 0 && <button className="button secondary compact" type="button"
            onClick={() => setSelected(new Map())}>Limpiar selección</button>}
        </div>
        <label className="filter-label">Destino
          <select value={destination} onChange={event => setDestination(event.target.value)}>
            <option value="">Selecciona un destino</option>
            <option value="unassigned">Quitar responsable</option>
            {candidates.map(user => <option key={user.id} value={user.id}>{accountName(user)} · {user.username}</option>)}
          </select>
        </label>
        <button type="button" className="button primary"
          disabled={!destination || (!destinationUser?.is_active && ownerId !== null) || !changes.length}
          onClick={() => setConfirm(true)}>
          Revisar asignación
        </button>
      </div>
      {visible.length ? (
        <ScrollableTable label="Vendedores y responsables">
          <table>
            <thead><tr><th scope="col">Selección</th><th scope="col">Vendedor</th><th scope="col">Referencia</th>
              <th scope="col">Responsable actual</th><th scope="col">Historial</th></tr></thead>
            <tbody>{visible.map(seller => {
              const owner = users.get(seller.owner_id);
              return (
                <tr key={seller.id}>
                  <td><input type="checkbox" aria-label={`Seleccionar ${seller.name} (${seller.reference})`}
                    checked={selected.has(seller.id)} onChange={event => selectSellers([seller], event.target.checked)} /></td>
                  <td><strong>{seller.name}</strong></td>
                  <td><code>{seller.reference}</code></td>
                  <td>{seller.owner_id === null ? <Badge status="pending">Sin asignar</Badge> :
                    <Badge status="ok">{owner ? `${accountName(owner)}${owner.is_active ? "" : " · Cuenta inactiva"}` : seller.owner_name}</Badge>}</td>
                  <td><button type="button" className="button secondary compact" onClick={() => setHistory(seller)}>Ver historial</button></td>
                </tr>
              );
            })}</tbody>
          </table>
        </ScrollableTable>
      ) : <Empty title="No se encontraron vendedores" icon="sellers" />}
      {history && <History seller={history} close={() => setHistory(null)} />}
      {confirm && <AssignmentConfirmation changes={changes} owner={destinationUser} saved={saveAssignment}
        close={() => setConfirm(false)} reload={reload} />}
    </section>
  );
}

export function Users({ user }) {
  const resource = useResource(accountsUrl);
  const [editor, setEditor] = useState(undefined);
  const [status, setStatus] = useState(null);
  const [notice, setNotice] = useState("");
  const [ownerFilter, setOwnerFilter] = useState("");
  const assignmentHeading = useRef(null);

  function selectOwner(id) {
    setOwnerFilter(String(id));
    assignmentHeading.current?.focus();
  }

  function saveAccount(account, message) {
    const data = resource.data;
    const users = [...data.users.filter(existing => existing.id !== account.id), account];
    users.sort((first, second) => first.username.localeCompare(second.username, "es"));
    resource.setData({ ...data, users });
    setNotice(message);
  }

  function updateAssignments(changes, owner, count) {
    const ids = new Set(changes.map(seller => seller.id));
    const counts = new Map();
    const sellers = resource.data.sellers.map(seller => {
      const updated = ids.has(seller.id) ? { ...seller, owner_id: owner?.id ?? null, owner_name: owner?.username ?? null } : seller;
      counts.set(updated.owner_id, (counts.get(updated.owner_id) || 0) + 1);
      return updated;
    });
    resource.setData({ sellers, users: resource.data.users.map(account => ({ ...account, seller_count: counts.get(account.id) || 0 })) });
    setNotice(`Asignación guardada. Se actualizó el responsable de ${sellerCount(count)}.`);
  }

  return <>
    <div className="page-heading"><h1>Gestión de usuarios</h1>
      <button className="button primary" disabled={!resource.data} onClick={() => setEditor(null)}>Crear usuario</button>
    </div>
    <div className={notice ? "success-notice users-notice" : undefined} role="status">{notice}</div>
    <Resource resource={resource}>{data => <>
      <AccountTable users={data.users} currentUser={user} onEdit={setEditor} onStatus={setStatus} onSellers={selectOwner} />
      <Assignments data={data} ownerFilter={ownerFilter} setOwnerFilter={setOwnerFilter} heading={assignmentHeading}
        onChange={updateAssignments} reload={() => { setNotice(""); resource.reload(); }} />
    </>}</Resource>
    {editor !== undefined && <AccountForm user={editor} close={() => setEditor(undefined)} saved={account => {
      saveAccount(account, editor ? "Datos del usuario actualizados." : `Cuenta creada. Nombre de usuario: ${account.username}`);
      setEditor(undefined);
    }} />}
    {status && <AccountStatus user={status} close={() => setStatus(null)} saved={account => {
      saveAccount(account, account.is_active ? "Cuenta activada." : "Cuenta desactivada.");
      setStatus(null);
    }} />}
  </>;
}
