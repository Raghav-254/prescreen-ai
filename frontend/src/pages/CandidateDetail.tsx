import {
  ArrowLeft,
  Banknote,
  Briefcase,
  ChevronDown,
  Code2,
  FileText,
  MapPin,
  Phone,
  PlayCircle,
  ShieldCheck,
  Sparkles,
  Star,
  ThumbsDown,
  ThumbsUp,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import ScoreRing from "../components/ScoreRing";
import { ReqStatusBadge, StateBadge } from "../components/StateBadge";
import { api } from "../lib/api";
import type { CandidateDetail as CandidateDetailType } from "../types";

function fmtInr(v: number | undefined | null): string {
  if (v == null) return "—";
  return `₹${(v / 100000).toFixed(1)}L`;
}

export default function CandidateDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [candidate, setCandidate] = useState<CandidateDetailType | null>(null);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [transcriptOpen, setTranscriptOpen] = useState(true);

  const load = useCallback(async () => {
    if (!id) return;
    try {
      const data = await api.getCandidate(id);
      setCandidate(data);
      setNote(data.recruiter_note || "");
    } catch (err: any) {
      setError(err.message || "failed to load candidate");
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  const onDecide = async (decision: "advance" | "reject") => {
    if (!id) return;
    if (decision === "reject" && !note.trim()) {
      setError("Rejection requires a note.");
      return;
    }
    setSubmitting(true);
    setError("");
    try {
      const updated = await api.recordDecision(id, { decision, note: note.trim() || undefined });
      setCandidate(updated);
    } catch (err: any) {
      setError(err.message || "failed to record decision");
    } finally {
      setSubmitting(false);
    }
  };

  if (error && !candidate)
    return (
      <div className="max-w-5xl mx-auto px-6 py-10">
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg p-3">
          {error}
        </div>
      </div>
    );
  if (!candidate)
    return (
      <div className="max-w-5xl mx-auto px-6 py-10 text-slate-500 animate-pulse">Loading…</div>
    );

  const isDecided = candidate.recruiter_decision != null;

  return (
    <div className="max-w-5xl mx-auto px-6 py-8 animate-fade-in">
      <button
        onClick={() => navigate(`/campaigns/${candidate.campaign_id}`)}
        className="btn-ghost !px-2 !py-1 text-xs mb-3"
      >
        <ArrowLeft className="w-3.5 h-3.5" />
        {candidate.campaign?.role_title || "Campaign"}
      </button>

      {/* Hero card */}
      <div className="card p-6 mb-5 relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-br from-brand-50/40 via-white to-white pointer-events-none" />
        <div className="relative flex items-start gap-6">
          <ScoreRing score={candidate.fit_score} />
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-3 flex-wrap">
              <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
                {candidate.name}
              </h1>
              <StateBadge state={candidate.state} />
              {candidate.hard_dq_flag === true && (
                <span className="badge-red">hard disqualifier</span>
              )}
            </div>
            <div className="flex items-center gap-1.5 mt-1 text-sm text-slate-500 font-mono">
              <Phone className="w-3.5 h-3.5" />
              {candidate.phone}
            </div>
            {candidate.state === "calling" && (
              <div className="mt-4 inline-flex items-center gap-2 text-sm text-blue-700 bg-blue-50 border border-blue-200 rounded-lg px-3 py-2">
                <span className="w-2 h-2 rounded-full bg-blue-500 animate-pulse-dot" />
                Call in progress — refresh in a moment.
              </div>
            )}
            {candidate.state === "failed" && !candidate.call?.transcript_text && (
              <div className="mt-4 text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
                Call failed. No transcript available.
              </div>
            )}
          </div>
        </div>
      </div>

      {error && (
        <div className="mb-4 text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg p-3">
          {error}
        </div>
      )}

      {/* Per-requirement breakdown */}
      {candidate.score_breakdown && (
        <Section title="Per-requirement breakdown" icon={<Sparkles className="w-4 h-4" />}>
          <ul className="divide-y divide-slate-100">
            {candidate.score_breakdown.map((item, idx) => (
              <li key={idx} className="py-2.5 flex items-start gap-3">
                <ReqStatusBadge status={item.status} />
                <div className="flex-1 min-w-0">
                  <div className="font-mono text-[11px] text-slate-500 uppercase tracking-wider">
                    {item.req}
                  </div>
                  <div className="text-sm text-slate-800 mt-0.5">{item.reason}</div>
                </div>
              </li>
            ))}
          </ul>
        </Section>
      )}

      {/* Extracted info */}
      {candidate.extraction && (
        <Section title="Extracted info" icon={<FileText className="w-4 h-4" />}>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-3">
            <Field
              icon={<Banknote className="w-4 h-4 text-emerald-600" />}
              label="Current comp"
              value={
                <>
                  {fmtInr(candidate.extraction.current_comp?.fixed)} fixed
                  {candidate.extraction.current_comp?.variable
                    ? ` + ${fmtInr(candidate.extraction.current_comp.variable)} variable`
                    : ""}
                </>
              }
            />
            <Field
              icon={<Banknote className="w-4 h-4 text-emerald-600" />}
              label="Expected"
              value={
                <>
                  {fmtInr(candidate.extraction.expected_comp?.fixed)}
                  {candidate.extraction.expected_comp?.negotiable && (
                    <span className="text-[10px] text-amber-700 bg-amber-50 rounded px-1.5 py-0.5 ml-2">
                      negotiable
                    </span>
                  )}
                </>
              }
            />
            <Field
              icon={<Briefcase className="w-4 h-4 text-slate-500" />}
              label="Notice"
              value={
                candidate.extraction.notice_period_days != null
                  ? `${candidate.extraction.notice_period_days} days`
                  : "—"
              }
            />
            <Field
              icon={<MapPin className="w-4 h-4 text-rose-600" />}
              label="Location"
              value={
                <>
                  {candidate.extraction.location_preference?.mode || "—"}
                  {candidate.extraction.location_preference?.preferred_city
                    ? `, ${candidate.extraction.location_preference.preferred_city}`
                    : ""}
                </>
              }
            />
            <Field
              icon={<ShieldCheck className="w-4 h-4 text-slate-500" />}
              label="Work auth"
              value={candidate.extraction.work_auth?.replace("_", " ") || "—"}
            />
            <Field
              icon={<Star className="w-4 h-4 text-amber-500" />}
              label="Interest"
              value={
                candidate.extraction.interest_level != null
                  ? `${candidate.extraction.interest_level}/5`
                  : "—"
              }
            />
            <Field
              icon={<Code2 className="w-4 h-4 text-brand-600" />}
              label="Stack experience"
              value={
                candidate.extraction.stack_experience && candidate.extraction.stack_experience.length > 0 ? (
                  <div className="flex flex-wrap gap-1.5 mt-0.5">
                    {candidate.extraction.stack_experience.map((s, i) => (
                      <span key={i} className="chip !bg-brand-50 !text-brand-700">
                        {s.stack} {s.yoe}y · {s.depth}
                      </span>
                    ))}
                  </div>
                ) : (
                  "—"
                )
              }
              span="sm:col-span-2"
            />
          </div>
          {candidate.extraction.custom_answers &&
            Object.keys(candidate.extraction.custom_answers).length > 0 && (
              <div className="mt-5 pt-5 border-t border-slate-100">
                <div className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider mb-2">
                  Custom answers
                </div>
                <ul className="space-y-2">
                  {Object.entries(candidate.extraction.custom_answers).map(([k, v]) => (
                    <li key={k} className="text-sm">
                      <span className="text-slate-400 font-mono text-xs">{k}:</span>{" "}
                      <span className="text-slate-800">{v as string}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
        </Section>
      )}

      {/* Recording */}
      {candidate.call?.recording_url && (
        <Section title="Recording" icon={<PlayCircle className="w-4 h-4" />}>
          <audio controls src={candidate.call.recording_url} className="w-full" />
        </Section>
      )}

      {/* Transcript */}
      {candidate.call?.transcript_text && (
        <div className="card p-5 mb-4">
          <button
            onClick={() => setTranscriptOpen((v) => !v)}
            className="w-full flex items-center gap-2 text-left"
          >
            <FileText className="w-4 h-4 text-slate-500" />
            <h2 className="text-sm font-semibold text-slate-700 flex-1">Transcript</h2>
            <ChevronDown
              className={`w-4 h-4 text-slate-400 transition-transform ${transcriptOpen ? "rotate-180" : ""}`}
            />
          </button>
          {transcriptOpen && (
            <pre className="mt-3 text-xs whitespace-pre-wrap font-mono text-slate-700 bg-slate-50 p-3 rounded-lg max-h-80 overflow-auto">
              {candidate.call.transcript_text}
            </pre>
          )}
        </div>
      )}

      {/* Decision */}
      <div className="card p-5 sticky bottom-4">
        <label className="label">Recruiter note</label>
        <textarea
          className="input min-h-[80px]"
          value={note}
          onChange={(e) => setNote(e.target.value)}
          disabled={isDecided}
          placeholder="Why advance / reject? (required for rejection)"
        />
        {isDecided ? (
          <div className="mt-3 text-sm bg-slate-50 border border-slate-200 rounded-lg p-3 flex items-center gap-2">
            {candidate.recruiter_decision === "advance" ? (
              <ThumbsUp className="w-4 h-4 text-emerald-600" />
            ) : (
              <ThumbsDown className="w-4 h-4 text-red-600" />
            )}
            <span className="text-slate-700">
              Decision recorded: <strong>{candidate.recruiter_decision}</strong>
            </span>
            {candidate.decision_at && (
              <span className="text-xs text-slate-400 ml-auto">
                {new Date(candidate.decision_at).toLocaleString()}
              </span>
            )}
          </div>
        ) : (
          <div className="mt-3 flex items-center justify-end gap-2">
            <button
              className="btn-secondary"
              onClick={() => onDecide("reject")}
              disabled={submitting || candidate.state === "calling"}
            >
              <ThumbsDown className="w-4 h-4" />
              Reject
            </button>
            <button
              className="btn-success"
              onClick={() => onDecide("advance")}
              disabled={submitting || candidate.state === "calling"}
            >
              <ThumbsUp className="w-4 h-4" />
              Advance to tech round
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

function Section({
  title,
  icon,
  children,
}: {
  title: string;
  icon?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <div className="card p-5 mb-4">
      <div className="flex items-center gap-2 mb-3">
        {icon}
        <h2 className="text-sm font-semibold text-slate-700">{title}</h2>
      </div>
      {children}
    </div>
  );
}

function Field({
  icon,
  label,
  value,
  span = "",
}: {
  icon: React.ReactNode;
  label: string;
  value: React.ReactNode;
  span?: string;
}) {
  return (
    <div className={span}>
      <div className="flex items-center gap-1.5 text-[10px] font-semibold text-slate-500 uppercase tracking-wider">
        {icon}
        {label}
      </div>
      <div className="text-sm text-slate-900 mt-1">{value}</div>
    </div>
  );
}
