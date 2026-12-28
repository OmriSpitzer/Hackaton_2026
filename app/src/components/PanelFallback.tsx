interface PanelFallbackProps {
  label?: string;
  full?: boolean;
}

export default function PanelFallback({ label = "טוען...", full = false }: PanelFallbackProps) {
  return (
    <div
      className={`flex items-center justify-center text-sm text-hamal-muted ${
        full ? "min-h-screen" : "h-full min-h-[200px]"
      }`}
    >
      <span className="animate-pulse">{label}</span>
    </div>
  );
}
