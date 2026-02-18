type StatusPillProps = {
  label: string;
  tone?: "ok" | "warn" | "error" | "info";
};

export default function StatusPill({ label, tone = "info" }: StatusPillProps) {
  return <span className={`pill pill-${tone}`}>{label}</span>;
}
