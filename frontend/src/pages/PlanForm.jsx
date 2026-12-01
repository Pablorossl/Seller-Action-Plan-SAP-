import React, { useEffect, useId, useRef, useState } from "react";
import { evidenceFileSize } from "../components/EvidenceAttachments.jsx";
import { api } from "../services/api.js";
import { useUnsavedChanges } from "../components/UnsavedChanges.jsx";
import { messages } from "../services/uiPresentation.js";
import {
  Badge,
  Empty,
  ErrorState,
  Field,
  FormActions,
  FormError,
  Icon,
  Loading,
  PageHeading,
  Pagination,
  Resource,
  SearchBox,
  date,
  planUrl,
  sellerUrl,
  useMutation,
  useResource,
  value,
} from "../components/ui.jsx";

const MAX_EVIDENCE_FILES = 5;
const MAX_EVIDENCE_SIZE = 4 * 1024 * 1024;

function RecordPicker({
  label,
  url,
  chosen,
  onSelect,
  pageSize = 50,
  render = (item) => item.name,
}) {
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const resource = useResource(
    `${url}?${new URLSearchParams({ search, page })}`,
  );
  return (
    <fieldset className="record-picker">
      <legend className="picker-label">{label} *</legend>
      {chosen && (
        <div className="selected-record">
          <Icon name="check" size={17} />
          {render(chosen)}
        </div>
      )}
      <SearchBox
        placeholder={`Buscar ${label.toLowerCase()}…`}
        onSearch={(text) => {
          setSearch(text);
          setPage(1);
        }}
      />
      <Resource resource={resource}>
        {(data) => (
          <>
            <div className="picker-options">
              {data.results.map((item) => (
                <button
                  type="button"
                  aria-pressed={chosen?.id === item.id}
                  className={chosen?.id === item.id ? "selected" : ""}
                  key={item.id}
                  onClick={() => onSelect(item)}
                >
                  {render(item)}
                  <Icon
                    name={chosen?.id === item.id ? "check" : "plus"}
                    size={15}
                  />
                </button>
              ))}
            </div>
            {!data.results.length && (
              <p className="muted">Sin coincidencias.</p>
            )}
            <Pagination data={data} page={page} setPage={setPage} pageSize={pageSize} />
          </>
        )}
      </Resource>
    </fieldset>
  );
}

export function PlanForm({ user, params, existing, onSaved, onCancel }) {
  const sectionPrefix = useId();
  const fileInput = useRef(null);
  const focusSection = (section) => {
    const heading = document.getElementById(`${sectionPrefix}-${section}`);
    heading?.focus({ preventScroll: true });
    heading?.scrollIntoView({ block: "start" });
  };
  const sellerId = existing?.seller || params.get("seller");
  const [selectedSeller, setSelectedSeller] = useState(null);
  const [responsible, setResponsible] = useState({
    id: existing?.responsible || user.id,
    name: existing?.responsible_name || user.name,
  });
  const [form, setForm] = useState(
    existing
      ? Object.fromEntries(
          [
            "title",
            "problem",
            "root_cause",
            "due_date",
            "next_review_on",
          ].map((key) => [key, existing[key] || ""]),
        )
      : {
          title: "",
          problem: "",
          root_cause: "",
          due_date: "",
          next_review_on: "",
        },
  );
  const [uploads, setUploads] = useState([]);
  const [removedEvidence, setRemovedEvidence] = useState([]);
  const [attachmentError, setAttachmentError] = useState("");
  const savedAttachments = (existing?.evidence_attachments || [])
    .filter((file) => !removedEvidence.includes(file.id));
  const attachments = [...savedAttachments, ...uploads];
  const attachmentBytes = attachments.reduce((total, file) => total + file.size, 0);
  const requiresEvidenceFile = !existing?.evidence?.trim();
  const [selected, setSelected] = useState([]);
  const [metricPage, setMetricPage] = useState(1);
  const [initError, setInitError] = useState(null);
  const [initializing, setInitializing] = useState(!!params.get("metric") && !existing);
  const metricResource = useResource(
    !existing && selectedSeller
      ? `/api/metrics/?seller=${selectedSeller.id}&page=${metricPage}`
      : null,
  );
  const mutation = useMutation((result) => {
    guard.markSaved();
    if (onSaved) onSaved(result);
    else location.hash = planUrl(result.id);
  });
  const uploadFeedback = attachmentError || messages(mutation.error?.fields?.evidence_files);
  const guard = useUnsavedChanges({
    form,
    responsible: responsible.id,
    seller: sellerId || selectedSeller?.id || "",
    metrics: selected.map(({ baseline, target_value }) => ({ baseline, target_value })),
    uploads: uploads.map(({ id }) => id),
    removedEvidence,
  }, { busy: mutation.busy });
  const backUrl = existing ? planUrl(existing.id) : sellerId ? sellerUrl(sellerId) : "#/plans";
  const cancel = guard.close(() => {
    if (onCancel) onCancel();
    else location.hash = backUrl;
  });
  useEffect(() => {
    if (existing) document.querySelector(".page-heading h1")?.focus();
  }, [initializing]);
  useEffect(() => {
    if (!sellerId) return;
    const controller = new AbortController();
    api(`/api/sellers/${sellerId}/`, { signal: controller.signal })
      .then(setSelectedSeller)
      .catch((error) => {
        if (error.name !== "AbortError") setInitError(error);
      });
    return () => controller.abort();
  }, [sellerId]);
  useEffect(() => {
    const id = params.get("metric");
    if (!id || existing) return;
    const controller = new AbortController();
    api(`/api/metrics/${id}/`, { signal: controller.signal })
      .then((metric) => {
        if (String(metric.seller) !== String(sellerId)) return;
        const initialMetric = { baseline: metric.id, target_value: "" };
        guard.resetBaseline({ form, responsible: responsible.id, seller: sellerId, metrics: [initialMetric], uploads: [], removedEvidence: [] });
        setSelected([{ ...initialMetric, metric }]);
      })
      .catch((error) => {
        if (error.name !== "AbortError") setInitError(error);
      })
      .finally(() => { if (!controller.signal.aborted) setInitializing(false); });
    return () => controller.abort();
  }, [sellerId, existing, params.get("metric")]);
  const change = (name) => ({
    value: form[name],
    onChange: (e) => setForm((f) => ({ ...f, [name]: e.target.value })),
    errors: mutation.error?.fields,
    name,
  });
  const chooseMetric = (metric) => {
    if (selected.some((m) => m.baseline === metric.id)) return;
    setSelected([
      ...selected,
      { baseline: metric.id, target_value: "", metric },
    ]);
  };
  const addAttachments = (list) => {
    const files = Array.from(list);
    if (!files.length) return;
    const addedBytes = files.reduce((total, file) => total + file.size, 0);
    const error = files.some((file) => file.size === 0) ? "Selecciona archivos que tengan contenido."
      : attachments.length + files.length > MAX_EVIDENCE_FILES ? "Puedes adjuntar hasta 5 archivos por plan."
      : attachmentBytes + addedBytes > MAX_EVIDENCE_SIZE ? "Los adjuntos del plan pueden ocupar hasta 4 MB en total."
      : "";
    setAttachmentError(error);
    if (error) return;
    setUploads((pending) => [...pending, ...files.map((file) => ({
      id: crypto.randomUUID(), file, name: file.name, size: file.size,
    }))]);
  };
  const removeAttachment = ({ id, file }) => {
    if (file) setUploads((pending) => pending.filter((upload) => upload.id !== id));
    else setRemovedEvidence((removed) => [...removed, id]);
    setAttachmentError("");
    fileInput.current?.focus();
  };
  const pasteAttachments = (event) => {
    if (mutation.busy || !event.clipboardData.files.length) return;
    event.preventDefault();
    addAttachments(event.clipboardData.files);
  };
  const submit = (e) => {
    e.preventDefault();
    if (requiresEvidenceFile && !attachments.length) {
      setAttachmentError("Para guardar el plan, añade al menos un adjunto.");
      fileInput.current?.focus();
      return;
    }
    const payload = {
      ...form,
      ...(existing ? { revision: existing.revision } : {}),
      responsible: responsible.id,
      next_review_on: form.next_review_on || null,
      ...(removedEvidence.length ? { remove_evidence_ids: removedEvidence } : {}),
    };
    if (!existing)
      Object.assign(payload, {
        seller: selectedSeller?.id || null,
        metrics: selected.map(({ baseline, target_value }) => ({
          baseline,
          target_value,
        })),
      });
    let body = payload;
    if (uploads.length) {
      body = new FormData();
      body.append("plan", JSON.stringify(payload));
      for (const { file } of uploads) body.append("evidence_files", file);
    }
    mutation.submit(
      existing ? `/api/plans/${existing.id}/` : "/api/plans/",
      body,
      existing ? "PATCH" : "POST",
      [payload, uploads.map(({ id }) => id)],
    );
  };
  if (initError) return <ErrorState error={initError} />;
  if (initializing) return <Loading />;
  return (
    <>
      <a
        className="back-link"
        href={backUrl}
        onClick={existing ? (event) => { event.preventDefault(); void cancel(); } : undefined}
      >
        ←{" "}
        {existing
          ? "Volver al plan"
          : sellerId
            ? "Volver al vendedor"
            : "Volver a planes"}
      </a>
      <PageHeading
        eyebrow={existing ? `PLAN #${existing.id}` : "NUEVO PLAN"}
        title={
          existing
            ? "Editar diagnóstico y seguimiento"
            : "Cada mejora empieza con un plan"
        }
        description={<>
          {existing && <span className="form-context">{existing.title} · {existing.seller_name}</span>}
          Documenta el diagnóstico, fija metas por indicador y organiza el seguimiento. Los campos con * son obligatorios.
        </>}
      />
      <nav aria-label="Secciones del formulario" className="form-section-nav">
      <p className="muted">Ir a una sección del formulario:</p>
      <ol className="stepper form-stepper">
        {[["diagnosis", "Diagnóstico"], ["metrics", "Indicadores y objetivos"], ["followup", "Responsable y plazos"]].map(([key, label], index) =>
          <li key={key}><button type="button" onClick={() => focusSection(key)}>
            <span>{index + 1}</span>{" "}{label}
          </button></li>
        )}
      </ol>
      </nav>
      <form className="plan-form" onSubmit={submit} onPaste={pasteAttachments}>
        <FormError error={mutation.error} />
        <fieldset disabled={mutation.busy}>
          <section className="panel form-panel">
            <div className="section-number">01</div>
            <div className="form-section-body">
              <h2 id={`${sectionPrefix}-diagnosis`} tabIndex={-1}>Entender el problema</h2>
              <p className="muted">
                Un diagnóstico concreto ayuda a definir acciones que funcionan.
              </p>
              {sellerId ? (
                <div className="selected-record">
                  <Icon name="sellers" />
                  {selectedSeller
                    ? `${selectedSeller.name} · ${selectedSeller.reference}`
                    : "Cargando vendedor…"}
                </div>
              ) : (
                <RecordPicker
                  label="Vendedor"
                  url="/api/sellers/"
                  chosen={selectedSeller}
                  render={(s) => `${s.name} · ${s.reference}`}
                  onSelect={(s) => {
                    setSelectedSeller(s);
                    setSelected([]);
                    setMetricPage(1);
                  }}
                />
              )}
              <Field
                label="Título del plan"
                required
                maxLength={200}
                placeholder="Ej. Reducir las incidencias en los envíos"
                {...change("title")}
              />
              <div className="form-grid">
                <Field
                  label="Problema identificado"
                  required
                  {...change("problem")}
                >
                  <textarea
                    rows="3"
                    placeholder="Qué ocurre y cómo afecta al vendedor"
                  />
                </Field>
                <Field label="Causa raíz" required {...change("root_cause")}>
                  <textarea
                    rows="3"
                    placeholder="Qué proceso o control está fallando"
                  />
                </Field>
              </div>
              <div className="field evidence-upload" role="group" aria-labelledby={`${sectionPrefix}-evidence-title`}>
                <h3 id={`${sectionPrefix}-evidence-title`}>
                  Evidencia del diagnóstico{requiresEvidenceFile && <span aria-hidden="true"> *</span>}
                </h3>
                <input id={`${sectionPrefix}-attachments`} className="sr-only" ref={fileInput} type="file" multiple
                  aria-describedby={`${sectionPrefix}-attachment-help${uploadFeedback ? ` ${sectionPrefix}-attachment-error` : ""}`}
                  aria-invalid={Boolean(uploadFeedback)}
                  onChange={(event) => { addAttachments(event.target.files); event.target.value = ""; }} />
                <label className="button secondary" htmlFor={`${sectionPrefix}-attachments`}>
                  <Icon name="attachment" size={17} /> Adjuntar archivos y capturas
                </label>
                <small id={`${sectionPrefix}-attachment-help`}>
                  {requiresEvidenceFile ? "Adjunta al menos un archivo o pega una captura." : "Selecciona archivos o pega una captura."}
                  {" "}Hasta 5 adjuntos y 4 MB en total.
                </small>
                {uploadFeedback && (
                  <small id={`${sectionPrefix}-attachment-error`} className="field-error" role={attachmentError ? "status" : undefined}>{uploadFeedback}</small>
                )}
                {attachments.length > 0 && (
                  <ul className="evidence-upload-list" aria-label="Archivos adjuntos del diagnóstico">
                    {attachments.map((file) => (
                      <li key={file.id}>
                        <span className="evidence-file-icon"><Icon name="file" size={17} /></span>
                        <div className="evidence-file-details">
                          <strong>{file.name}</strong>
                          <small>{evidenceFileSize(file.size)}</small>
                        </div>
                        <button type="button" className="button secondary compact"
                          aria-label={`Quitar ${file.name}`} onClick={() => removeAttachment(file)}>
                          Quitar
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </section>
          <section className="panel form-panel">
            <div className="section-number">02</div>
            <div className="form-section-body">
              <h2 id={`${sectionPrefix}-metrics`} tabIndex={-1}>Medir la mejora</h2>
              {!existing && (
                <>
                  <p className="muted">
                    Selecciona al menos un indicador inicial. El plan toma sus fechas de esos datos,
                    así que todos los indicadores deben corresponder al mismo periodo.
                    Cada objetivo debe mejorar el valor inicial.
                  </p>
                  {selectedSeller ? (
                    <Resource resource={metricResource}>
                      {(data) => (
                        <>
                          {data.results.length ? (
                            <div className="baseline-options">
                              {data.results.map((m) => (
                                <div className="baseline-option" key={m.id}>
                                  <div>
                                    <strong>{m.label}</strong>
                                    <small>
                                      {m.channel} · {date(m.period_start)} —{" "}
                                      {date(m.period_end)}
                                    </small>
                                    <Badge status={m.classification} />
                                    {m.is_future && <small>Observación futura · excluida del resumen actual</small>}
                                  </div>
                                  <strong>{value(m.value, m.unit)}</strong>
                                  <button
                                    className="button secondary compact"
                                    type="button"
                                    disabled={selected.some(
                                      (s) => s.baseline === m.id,
                                    )}
                                    onClick={() => chooseMetric(m)}
                                  >
                                    {selected.some((s) => s.baseline === m.id)
                                      ? "Añadido"
                                      : "Añadir"}
                                    <Icon name="plus" size={15} />
                                  </button>
                                </div>
                              ))}
                            </div>
                          ) : (
                            <Empty title="Sin observaciones iniciales">
                              Este vendedor necesita indicadores registrados
                              antes de crear un plan.
                            </Empty>
                          )}
                          <Pagination
                            data={data}
                            page={metricPage}
                            setPage={setMetricPage}
                          />
                        </>
                      )}
                    </Resource>
                  ) : (
                    <p className="info-note">
                      Selecciona primero un vendedor para consultar sus
                      indicadores.
                    </p>
                  )}
                  {selected.map((m, index) => (
                    <div className="target-row" key={m.baseline}>
                      <div>
                        <strong>{m.metric.label}</strong>
                        <small>
                          {m.metric.channel} · Inicial:{" "}
                          {value(m.metric.value, m.metric.unit)}
                        </small>
                      </div>
                      <Field
                        label={`Objetivo · ${m.metric.unit === "hours" ? "horas" : "%"}`}
                        name="target_value"
                        errors={mutation.error?.fields?.metrics?.[index]}
                        required
                        type="number"
                        step="0.01"
                        value={m.target_value}
                        onChange={(e) =>
                          setSelected(
                            selected.map((item, i) =>
                              i === index
                                ? { ...item, target_value: e.target.value }
                                : item,
                            ),
                          )
                        }
                      />
                      <button
                        type="button"
                        className="icon-button"
                        aria-label={`Quitar ${m.metric.label}`}
                        onClick={() =>
                          setSelected(
                            selected.filter((s) => s.baseline !== m.baseline),
                          )
                        }
                      >
                        <Icon name="close" size={18} />
                      </button>
                    </div>
                  ))}
                </>
              )}
              {existing && (
                <>
                  <p className="info-note">
                    Los indicadores iniciales y su periodo se conservan para
                    mantener la trazabilidad del plan.
                  </p>
                  <div className="form-grid">
                    <Field label="Inicio del periodo de referencia" type="date" readOnly value={existing.period_start} />
                    <Field label="Fin del periodo de referencia" type="date" readOnly value={existing.period_end} />
                  </div>
                </>
              )}
            </div>
          </section>
          <section className="panel form-panel">
            <div className="section-number">03</div>
            <div className="form-section-body">
              <h2 id={`${sectionPrefix}-followup`} tabIndex={-1}>Organizar el seguimiento</h2>
              <RecordPicker
                label="Responsable del seguimiento"
                url="/api/responsibles/"
                pageSize={20}
                chosen={responsible}
                onSelect={setResponsible}
              />
              <div className="form-grid">
                <Field
                  label="Fecha objetivo del plan"
                  required
                  type="date"
                  {...change("due_date")}
                />
                <Field
                  label="Próxima revisión"
                  type="date"
                  hint="Opcional. No se programará una fecha automáticamente."
                  {...change("next_review_on")}
                />
              </div>
            </div>
          </section>
        </fieldset>
        <div className="form-bottom">
          <p>
            <Icon name="plans" size={17} />
            {existing
              ? "El histórico se conserva al guardar."
              : "Se guardará como borrador. Después podrás añadir las acciones y activarlo."}
          </p>
          <FormActions
            busy={mutation.busy}
            close={cancel}
            label={existing ? "Guardar cambios" : "Crear borrador"}
          />
        </div>
      </form>
    </>
  );
}
