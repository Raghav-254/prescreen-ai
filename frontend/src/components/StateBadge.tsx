import {
  CheckCircle2,
  Clock,
  MinusCircle,
  PhoneCall,
  ThumbsDown,
  ThumbsUp,
  XCircle,
} from "lucide-react";
import type { CandidateState } from "../types";

const MAP: Record<
  CandidateState,
  { label: string; cls: string; Icon: React.ComponentType<{ className?: string }> }
> = {
  pending: { label: "pending", cls: "badge-neutral", Icon: Clock },
  calling: { label: "calling", cls: "badge-blue animate-pulse-dot", Icon: PhoneCall },
  screen_complete: { label: "screened", cls: "badge-brand", Icon: CheckCircle2 },
  advanced: { label: "advanced", cls: "badge-green", Icon: ThumbsUp },
  rejected: { label: "rejected", cls: "badge-red", Icon: ThumbsDown },
  failed: { label: "failed", cls: "badge-neutral", Icon: MinusCircle },
};

export function StateBadge({ state }: { state: CandidateState }) {
  const m = MAP[state] || MAP.failed;
  const Icon = m.Icon;
  return (
    <span className={m.cls}>
      <Icon className="w-3 h-3" />
      {m.label}
    </span>
  );
}

export function ReqStatusBadge({ status }: { status: "pass" | "soft" | "fail" }) {
  const cfg = {
    pass: { cls: "badge-green", Icon: CheckCircle2, label: "pass" },
    soft: { cls: "badge-amber", Icon: MinusCircle, label: "soft" },
    fail: { cls: "badge-red", Icon: XCircle, label: "fail" },
  }[status];
  const Icon = cfg.Icon;
  return (
    <span className={cfg.cls}>
      <Icon className="w-3 h-3" />
      {cfg.label}
    </span>
  );
}
