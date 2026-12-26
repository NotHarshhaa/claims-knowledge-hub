import { Badge } from "@/components/ui/badge";

const TONES = {
  neutral: "border-border bg-muted text-foreground",
  agree: "border-agree/25 bg-agree-soft text-agree",
  caution: "border-caution/30 bg-caution-soft text-caution",
  conflict: "border-conflict/25 bg-conflict-soft text-conflict",
};

export type Tone = keyof typeof TONES;

export function Tag({ tone = "neutral", children }: { tone?: Tone; children: React.ReactNode }) {
  return (
    <Badge variant="outline" className={`h-6 rounded-sm ${TONES[tone]}`}>
      {children}
    </Badge>
  );
}
