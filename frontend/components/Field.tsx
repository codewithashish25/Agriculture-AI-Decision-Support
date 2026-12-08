import type { ReactNode } from "react";

export function Field({
  label,
  unit,
  children,
}: {
  label: string;
  unit?: string;
  children: ReactNode;
}) {
  return (
    <div className="field">
      <label>
        {label} {unit && <span className="field-unit">({unit})</span>}
      </label>
      {children}
    </div>
  );
}
