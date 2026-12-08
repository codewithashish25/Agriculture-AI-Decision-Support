export default function Notice({
  children,
  variant = "info",
}: {
  children: React.ReactNode;
  variant?: "info" | "error";
}) {
  return (
    <div className={`notice${variant === "error" ? " error" : ""}`} role={variant === "error" ? "alert" : undefined}>
      {children}
    </div>
  );
}
