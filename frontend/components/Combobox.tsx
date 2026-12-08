"use client";

import { useMemo, useState } from "react";

/**
 * A filterable select. The price module has thousands of markets, so a
 * plain <select> is unusable — the user types to narrow the list.
 */
export default function Combobox({
  id,
  options,
  value,
  onChange,
  placeholder = "Type to search",
}: {
  id: string;
  options: string[];
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
}) {
  const [query, setQuery] = useState("");

  const matches = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return options.slice(0, 200);
    return options.filter((o) => o.toLowerCase().includes(q)).slice(0, 200);
  }, [options, query]);

  return (
    <>
      <input
        type="text"
        list={`${id}-list`}
        value={value}
        placeholder={placeholder}
        onChange={(e) => {
          onChange(e.target.value);
          setQuery(e.target.value);
        }}
        autoComplete="off"
      />
      <datalist id={`${id}-list`}>
        {matches.map((o) => (
          <option key={o} value={o} />
        ))}
      </datalist>
    </>
  );
}
