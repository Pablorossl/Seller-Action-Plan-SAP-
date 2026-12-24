import React, { useEffect, useState } from "react";
import { Avatar, Field, FormActions, FormError, useMutation } from "../components/ui.jsx";

function ProfileForm({ title, path, method, saved, cancel, children }) {
  const [revision, reset] = useState(0);
  const [success, setSuccess] = useState(false);
  const mutation = useMutation(result => {
    saved?.(result);
    reset(value => value + 1);
    setSuccess(true);
  });
  function submit(event) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    if (method === "DELETE") {
      mutation.submit(path, undefined, method);
      return;
    }
    // La firma de reintento no debe conservar contraseñas en memoria.
    const payload = data.has("photo") ? data : Object.fromEntries(data);
    mutation.submit(path, payload, method, null);
  }
  return <section className="panel profile-section" aria-label={title}>
    <h2>{title}</h2>
    <form onSubmit={submit} onChange={() => setSuccess(false)}>
      <FormError error={mutation.error}/>
      <fieldset key={revision} className="account-fields" disabled={mutation.busy}>
        {children(mutation.error?.fields)}
        <FormActions busy={mutation.busy} close={() => {
          cancel?.();
          reset(value => value + 1);
          setSuccess(false);
        }} />
      </fieldset>
      <div role="status">{success && <p className="success-notice">Cambios guardados.</p>}</div>
    </form>
  </section>;
}

function Photo({ user, errors, remove, setRemove }) {
  const [preview, setPreview] = useState("");
  useEffect(() => () => URL.revokeObjectURL(preview), [preview]);
  async function select(event) {
    const input = event.target;
    const file = input.files[0];
    setPreview("");
    input.setCustomValidity("");
    if (!file) return;
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)
        || !file.size || file.size > 5 * 1024 * 1024) {
      input.setCustomValidity("Elige un archivo JPEG, PNG o WebP de hasta 5 MB.");
      input.reportValidity();
      return;
    }
    input.setCustomValidity("Validando fotografía…");
    try {
      const bitmap = await createImageBitmap(file);
      try {
        if (input.files[0] !== file) return;
        if (bitmap.width * bitmap.height > 16_000_000) {
          input.setCustomValidity("La fotografía supera los 16 megapíxeles.");
          input.reportValidity();
          return;
        }
        // Deja margen para el multipart en el proxy de producción.
        if (file.size > 4 * 1024 * 1024) {
          const canvas = document.createElement("canvas");
          const scale = Math.min(1, 768 / Math.max(bitmap.width, bitmap.height));
          canvas.width = Math.max(1, Math.round(bitmap.width * scale));
          canvas.height = Math.max(1, Math.round(bitmap.height * scale));
          canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
          const blob = await new Promise(resolve => canvas.toBlob(resolve, "image/jpeg", 0.9));
          if (!input.isConnected || input.files[0] !== file) return;
          const transfer = new DataTransfer();
          transfer.items.add(new File([blob], "perfil.jpg", { type: blob.type }));
          input.files = transfer.files;
        }
        input.setCustomValidity("");
        setPreview(URL.createObjectURL(input.files[0]));
      } finally {
        bitmap.close();
      }
    } catch {
      if (input.files[0] !== file) return;
      input.setCustomValidity("No se pudo leer la imagen. Selecciona otra fotografía.");
      input.reportValidity();
    }
  }
  return <>
    <Avatar name={user.name} src={!remove && (preview || (user.has_photo && `/api/profile/photo/?v=${user.photoVersion || 0}`))} />
    {remove ? <p>Al guardar se eliminará tu fotografía.</p> :
      <Field label="Seleccionar fotografía" name="photo" type="file" accept="image/jpeg,image/png,image/webp"
        hint="JPEG, PNG o WebP. Máximo 5 MB y 16 megapíxeles." required errors={errors} onChange={select} />}
    {user.has_photo && <button className="button secondary" type="button" onClick={() => {
      setPreview("");
      setRemove(!remove);
    }}>{remove ? "Conservar fotografía" : "Eliminar fotografía"}</button>}
  </>;
}

function PasswordFields({ errors }) {
  const [visible, setVisible] = useState(false);
  const [strength, setStrength] = useState(0);
  function validate(event) {
    const { new_password1: first, new_password2: second } = event.currentTarget.closest("form").elements;
    second.setCustomValidity(first.value !== second.value ? "Las contraseñas no coinciden." : "");
    const value = first.value;
    const variety = [/[a-z]/, /[A-Z]/, /[0-9]/, /[^a-zA-Z0-9]/].filter(rule => rule.test(value)).length;
    setStrength(!value ? 0 : value.length < 8 || variety === 1 ? 1 : value.length >= 12 && variety >= 3 ? 3 : 2);
  }
  const props = { type: visible ? "text" : "password", required: true, errors };
  return <div className="profile-password" onInput={validate}>
    <Field {...props} name="old_password" label="Contraseña actual" autoComplete="current-password" />
    <Field {...props} name="new_password1" label="Nueva contraseña" autoComplete="new-password" minLength={8}
      hint="Usa al menos 8 caracteres. Evita contraseñas comunes, solo numéricas o similares a tus datos." />
    <label>Fortaleza estimada <meter min="0" max="3" value={strength} /> {["", "Baja", "Media", "Alta"][strength]}</label>
    <Field {...props} name="new_password2" label="Confirmar nueva contraseña" autoComplete="new-password" minLength={8} />
    <button type="button" className="button secondary" aria-pressed={visible} onClick={() => setVisible(!visible)}>
      {visible ? "Ocultar" : "Mostrar"} contraseñas
    </button>
  </div>;
}

export function Profile({ session }) {
  const user = session.data;
  const [remove, setRemove] = useState(false);
  const update = changes => session.setData({ ...user, ...changes });
  return <>
    <div className="page-heading"><h1>Mi perfil</h1></div>
    <div className="profile-layout">
      <ProfileForm title="Información personal" path="/api/profile/" method="PATCH" saved={update}>
        {errors => <>
          <p>{user.email || "Sin correo registrado"} · {user.role === "ADMIN" ? "Administrador" : "Agente"}</p>
          <div className="form-grid">
            <Field label="Nombre" name="first_name" defaultValue={user.first_name} autoComplete="given-name" maxLength={150} required errors={errors}/>
            <Field label="Apellidos" name="last_name" defaultValue={user.last_name} autoComplete="family-name" maxLength={150} required errors={errors}/>
          </div>
          <Field label="Nombre de usuario" name="username" defaultValue={user.username} autoComplete="username"
            hint="Usa este nombre para iniciar sesión. Admite letras, números y @ . + - _." maxLength={150} required errors={errors}/>
        </>}
      </ProfileForm>
      <ProfileForm title="Fotografía de perfil" path="/api/profile/photo/" cancel={() => setRemove(false)} method={remove ? "DELETE" : "POST"}
        saved={result => {
          update({ ...result, photoVersion: Date.now() });
          setRemove(false);
        }}>
        {errors => <Photo user={user} errors={errors} remove={remove} setRemove={setRemove} />}
      </ProfileForm>
      <ProfileForm title="Seguridad" path="/api/profile/password/" method="POST">
        {errors => <PasswordFields errors={errors} />}
      </ProfileForm>
    </div>
  </>;
}
