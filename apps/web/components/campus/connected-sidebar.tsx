"use client";

import Link from "next/link";
import { BookOpen, LogOut, Plus, Sprout, Users } from "lucide-react";
import { logoutAction } from "../../app/actions";
import type { ApiSpace, ApiUser } from "../../lib/campus-api";

export function ConnectedSidebar({
  spaces,
  spaceId,
  user,
  onSelectSpace,
  onCreateSpace,
}: {
  spaces: ApiSpace[];
  spaceId: string;
  user: ApiUser | null;
  onSelectSpace: (id: string) => void;
  onCreateSpace: () => void;
}) {
  return (
    <aside className="sidebar">
      <Link className="brand" href="/campus">
        <span className="brand-icon">
          <Sprout size={25} />
        </span>
        <span>
          IncForStartUp<small>CAMPUS</small>
        </span>
      </Link>
      <div className="workspace-label">ELS TEUS ESPAIS</div>
      <nav aria-label="Espais del teu compte">
        <Link className="text-button" href="/private">
          Documents privats
        </Link>
        {spaces.map((s) => (
          <button
            className={`nav-item ${spaceId === s.id ? "active" : ""}`}
            key={s.id}
            onClick={() => onSelectSpace(s.id)}
            aria-label={s.title}
          >
            <BookOpen size={18} />
            <span>{s.title}</span>
          </button>
        ))}
      </nav>
      <button
        className="nav-item"
        onClick={onCreateSpace}
        aria-label="Crea un espai docent"
      >
        <Plus size={18} />
        <span>Crea un espai docent</span>
      </button>
      <div className="sidebar-bottom">
        <div className="profile">
          <span className="profile-avatar">
            <Users size={18} />
          </span>
          <div>
            <strong>{user?.display_name ?? "El teu compte"}</strong>
            <small>Els permisos depenen de l’espai</small>
          </div>
        </div>
        <form action={logoutAction}>
          <button className="nav-item" aria-label="Tanca la sessió">
            <LogOut size={17} />
            <span>Tanca la sessió</span>
          </button>
        </form>
      </div>
    </aside>
  );
}
