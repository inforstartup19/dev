"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import { Check, GraduationCap, X } from "lucide-react";
import {
  rubric,
  score,
  status,
  type Delivery,
  type Project,
} from "../../lib/model";

const initials = (name: string) =>
  name
    .split(" ")
    .map((n) => n[0])
    .slice(0, 2)
    .join("");

export function Badge({ project }: { project: Project }) {
  const value = status(project);
  return (
    <span
      className={`badge ${value === "Avaluat" ? "green" : value === "Esborrany" ? "gray" : "amber"}`}
    >
      <span />
      {value}
    </span>
  );
}
export function Modal({
  title,
  children,
  onClose,
}: {
  title: string;
  children: ReactNode;
  onClose: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);
  return (
    <dialog ref={ref} onCancel={onClose} aria-labelledby="modal-title">
      <div className="dialog-header">
        <h2 id="modal-title">{title}</h2>
        <button className="icon-button" aria-label="Tanca" onClick={onClose}>
          <X size={20} />
        </button>
      </div>
      {children}
    </dialog>
  );
}
export function Team({ names }: { names: string[] }) {
  return (
    <div className="team">
      <span className="avatars">
        {names.slice(0, 3).map((name, i) => (
          <span
            title={name}
            key={name + i}
            style={{ background: ["#d9e7d9", "#eddcd1", "#deddf0"][i % 3] }}
          >
            {initials(name)}
          </span>
        ))}
      </span>
      <span>{names.length} membres</span>
    </div>
  );
}
export function ReviewForm({
  delivery,
  onSave,
}: {
  delivery: Delivery;
  onSave: (scores: number[], feedback: string) => void;
}) {
  const [values, setValues] = useState<string[]>(
    delivery.review?.scores.map(String) ?? ["", "", "", ""],
  );
  const [feedback, setFeedback] = useState(delivery.review?.feedback ?? "");
  const ready = values.every(
    (v) => v !== "" && Number(v) >= 0 && Number(v) <= 10,
  );
  return (
    <form
      className="review-form"
      onSubmit={(e) => {
        e.preventDefault();
        if (ready) onSave(values.map(Number), feedback.trim());
      }}
    >
      <div className="section-heading">
        <div>
          <span className="eyebrow">AVALUACIÓ DOCENT</span>
          <h3>Una orientació per avançar</h3>
        </div>
        <GraduationCap size={23} />
      </div>
      <p className="muted">
        Valora aquesta versió. La nota és una proposta del professor, sense
        avaluació automàtica.
      </p>
      {rubric.map((criterion, i) => (
        <label className="rubric-row" key={criterion.label}>
          <span>
            {criterion.label}
            <small>{criterion.weight}% de la valoració</small>
          </span>
          <span className="number-wrap">
            <input
              aria-label={criterion.label}
              type="number"
              min="0"
              max="10"
              step="0.1"
              required
              value={values[i]}
              onChange={(e) =>
                setValues(values.map((v, j) => (j === i ? e.target.value : v)))
              }
            />
            <span>/ 10</span>
          </span>
        </label>
      ))}
      <div className="weighted">
        <span>Valoració ponderada</span>
        <strong>
          {ready ? score(values.map(Number)).toLocaleString("ca-ES") : "—"}{" "}
          <small>/ 10</small>
        </strong>
      </div>
      <label>
        Comentari per a l’equip
        <textarea
          required
          minLength={5}
          maxLength={4000}
          value={feedback}
          onChange={(e) => setFeedback(e.target.value)}
          placeholder="Què funciona bé? Quin és el següent pas?"
          rows={4}
        />
      </label>
      <button className="button primary" type="submit">
        <Check size={17} />
        {delivery.review ? "Desa els canvis" : "Publica el feedback"}
      </button>
    </form>
  );
}
