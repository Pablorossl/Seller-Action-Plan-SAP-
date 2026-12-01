import React from "react";
import { Icon } from "./ui.jsx";

const decimal = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 1 });

export function evidenceFileSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${decimal.format(bytes / 1024)} KB`;
  return `${decimal.format(bytes / (1024 * 1024))} MB`;
}

function fileType({ name, image_type }) {
  const extension = name.match(/\.([a-z0-9]{1,6})$/i)?.[1];
  const imageFormat = { "image/png": "PNG", "image/jpeg": "JPG", "image/gif": "GIF", "image/webp": "WebP" };
  return imageFormat[image_type] || extension?.toUpperCase() || "Archivo";
}

export function EvidenceAttachments({ attachments }) {
  if (!attachments?.length) return null;
  return (
    <ul className="evidence-gallery" aria-label="Archivos adjuntos del diagnóstico">
      {attachments.map((file) => (
        <li className="evidence-card" key={file.id}>
          {file.image_type && (
            <a className="evidence-preview" href={`${file.url}?preview=1`}
              target="_blank" rel="noopener" aria-label={`Ampliar ${file.name} (nueva pestaña)`}>
              <img src={`${file.url}?preview=1`} alt="" loading="lazy" />
              <span className="evidence-expand"><Icon name="expand" size={17} /></span>
            </a>
          )}
          <div className="evidence-card-body">
            {!file.image_type && <span className="evidence-file-icon"><Icon name="file" /></span>}
            <div className="evidence-file-details">
              <strong>{file.name}</strong>
              <small>{fileType(file)} · {evidenceFileSize(file.size)}</small>
            </div>
            <a className="button secondary compact evidence-download" href={file.url}
              aria-label={`Descargar ${file.name}`} title="Descargar">
              <Icon name="download" size={17} />
            </a>
          </div>
        </li>
      ))}
    </ul>
  );
}
