import type { ReactNode } from "react";
import FieldStrip from "./FieldStrip";

/**
 * Page banner. If a matching photo exists in /public it is used as the
 * background; otherwise the drawn wheat band shows through. Either way the
 * text sits on a dark green wash, so contrast holds whichever it is.
 *
 * Drop your own photos in frontend/public/ named:
 *   hero.jpg  crop.jpg  disease.jpg  yield.jpg  price.jpg
 */
export default function Banner({
  photo,
  tag,
  title,
  children,
}: {
  photo?: string;
  tag?: string;
  title: string;
  children?: ReactNode;
}) {
  return (
    <header
      className="banner"
      style={photo ? ({ ["--banner-photo" as string]: `url(${photo})` }) : undefined}
    >
      {!photo && (
        <div className="banner-illus" aria-hidden="true">
          <div style={{ position: "absolute", bottom: 0, left: 0, right: 0, opacity: 0.5 }}>
            <FieldStrip height={110} tone="dark" />
          </div>
        </div>
      )}
      <div className="banner-inner">
        {tag && <span className="banner-tag">{tag}</span>}
        <h1>{title}</h1>
        {children}
      </div>
    </header>
  );
}
