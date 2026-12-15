"use client";

import type { FormEvent } from "react";
import type { ApiTeam } from "../../lib/campus-api";
import { Dialog } from "./dialog";

export type ConnectedForm = "space" | "team" | "project" | "submission";

/** Creation forms of the connected Campus: space, team, project and submission. */
export function ConnectedFormDialog({
  form,
  busy,
  error,
  teams,
  onSubmit,
  onClose,
}: {
  form: ConnectedForm;
  busy: boolean;
  error: string;
  teams: ApiTeam[];
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onClose: () => void;
}) {
  return (
    <Dialog
      title={
        form === "space"
          ? "Crea un espai docent"
          : form === "team"
            ? "Crea el teu equip"
            : form === "project"
              ? "Dona forma a una idea"
              : "Presenta una nova versió"
      }
      close={() => {
        if (!busy) onClose();
      }}
    >
      {error && (
        <p className="notice error" role="alert">
          {error}
        </p>
      )}
      <form onSubmit={onSubmit}>
        {form === "space" && (
          <>
            <label>
              Nom de l’espai
              <input name="title" required maxLength={100} />
            </label>
            <label>
              Assignatura o àmbit
              <input name="subject" required maxLength={150} />
            </label>
            <label>
              Data orientativa d’entrega
              <input name="due" type="date" />
            </label>
          </>
        )}
        {form === "team" && (
          <>
            <p className="muted">
              El teu compte s’afegirà a l’equip. Després podràs convidar
              companys que ja siguin alumnes d’aquest espai.
            </p>
            <label>
              Nom de l’equip
              <input name="name" required maxLength={100} />
            </label>
          </>
        )}
        {form === "project" && (
          <>
            <label>
              Nom del projecte
              <input name="title" required maxLength={100} />
            </label>
            <label>
              Equip
              <select name="team" aria-label="Equip del projecte">
                {teams.map((t) => (
                  <option value={t.id} key={t.id}>
                    {t.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Quin problema voleu resoldre?
              <textarea
                name="description"
                required
                minLength={20}
                maxLength={5000}
                rows={4}
              />
            </label>
            <label>
              Àmbit
              <input
                name="category"
                required
                maxLength={100}
                defaultValue="Innovació"
              />
            </label>
          </>
        )}
        {form === "submission" && (
          <>
            <p className="muted">
              Aquesta entrega de text quedarà desada al projecte i disponible
              per al professor.
            </p>
            <label>
              Què heu treballat?
              <textarea
                name="note"
                required
                minLength={10}
                maxLength={10000}
                rows={6}
              />
            </label>
          </>
        )}
        <div className="form-actions">
          <button
            className="button secondary"
            type="button"
            disabled={busy}
            onClick={onClose}
          >
            Cancel·la
          </button>
          <button className="button primary" disabled={busy}>
            {busy
              ? "Desant…"
              : form === "submission"
                ? "Presenta l’entrega"
                : form === "space"
                  ? "Crea l’espai"
                  : form === "team"
                    ? "Crea l’equip"
                    : "Crea el projecte"}
          </button>
        </div>
      </form>
    </Dialog>
  );
}
