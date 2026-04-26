import {
  ArrowLeft,
  Banknote,
  Clock,
  Code2,
  MapPin,
  Play,
  ShieldCheck,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import AddCandidateForm from "../components/AddCandidateForm";
import { StateBadge } from "../components/StateBadge";
import { api } from "../lib/api";
import type { Campaign, CandidateListItem, CandidateState } from "../types";

const STATES: (CandidateState | "all")[] = [
  "all",
  "pending",
  "calling",
  "screen_complete",
  "advanced",
  "rejected",
  "failed",
];

function formatLakh(v: number) {
  return `₹${(v / 100000).toFixed(0)}L`;
}

function scoreColor(score: number | null): string {
  if (score == null) return "text-slate-400";
  if (score >= 80) return "text-emerald-600";
  if (score >= 60) return "text-brand-600";
  if (score >= 40) return "text-amber-600";
  return "text-red-600";
}

export default function CampaignDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [campaign, setCampaign] = useState<Campaign | null>(null);
  const [candidates, setCandidates] = useState<CandidateListItem[]>([]);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState<CandidateState | "all">("all");
  const [bulkBusy, setBulkBusy] = useState(false);

  const load = useCallback(async () => {
    if (!id) return;
    try {
      const [c, cands] = await Promise.all([api.getCampaign(id), api.listCandidates(id)]);
      setCampaign(c);
      setCandidates(cands);
    } catch (err: any) {
      setError(err.message || "failed to load campaign");
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    const hasCalling = candidates.some((c) => c.state === "calling");
    if (!hasCalling) return;
    const interval = setInterval(load, 3000);
    return () => clearInterval(interval);
  }, [candidates, load]);

  const filtered = filter === "all" ? candidates : candidates.filter((c) => c.state === filter);
  const pendingCount = candidates.filter((c) => c.state === "pending").length;

  const startAllPending = async () => {
    setBulkBusy(true);
    try {
      const pending = candidates.filter((c) => c.state === "pending");
      for (const cand of pending) {
        try {
          await api.triggerCall(cand.id);
        } catch (err) {
          console.error(`failed to trigger call for ${cand.id}`, err);
        }
      }
      await load();
    } finally {
      setBulkBusy(false);
    }
  };

  if (error) {
    return (
      <div className="max-w-7xl mx-auto px-6 py-10">
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg p-3">
          {error}
        </div>
      </div>
    );
  }

  if (!campaign)
    return (
      <div className="max-w-7xl mx-auto px-6 py-10 text-slate-500 animate-pulse">Loading…</div>
    );

  return (
    <div className="max-w-7xl mx-auto px-6 py-8 animate-fade-in">
      <button
        onClick={() => navigate("/")}
        className="btn-ghost !px-2 !py-1 text-xs mb-3"
      >
        <ArrowLeft className="w-3.5 h-3.5" />
        All roles
      </button>

      {/* Campaign header card */}
      <div className="card p-6 mb-6">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
              {campaign.role_title}
            </h1>
            <div className="flex flex-wrap items-center gap-2 mt-3">
              {campaign.stack_requirements.map((s, i) => (
                <span key={i} className="chip">
                  <Code2 className="w-3.5 h-3.5 text-brand-600" />
                  {s.stack} {s.min_yoe}+ yrs
                </span>
              ))}
              <span className="chip">
                <Banknote className="w-3.5 h-3.5 text-emerald-600" />
                {formatLakh(campaign.comp_band.fixed_min)}–
                {formatLakh(campaign.comp_band.fixed_max)}
              </span>
              <span className="chip">
                <MapPin className="w-3.5 h-3.5 text-rose-600" />
                {campaign.location_requirement.mode}
                {campaign.location_requirement.city ? `, ${campaign.location_requirement.city}` : ""}
              </span>
              <span className="chip">
                <Clock className="w-3.5 h-3.5 text-slate-500" />
                notice ≤ {campaign.max_notice_days}d
              </span>
              <span className="chip">
                <ShieldCheck className="w-3.5 h-3.5 text-slate-500" />
                {campaign.work_auth_requirement.replace("_", " ")}
              </span>
            </div>
          </div>
          {pendingCount > 0 && (
            <button className="btn-primary whitespace-nowrap" onClick={startAllPending} disabled={bulkBusy}>
              <Play className="w-4 h-4" />
              {bulkBusy ? "Starting…" : `Start all pending (${pendingCount})`}
            </button>
          )}
        </div>
      </div>

      <div className="mb-6">
        <AddCandidateForm campaignId={campaign.id} onAdded={load} />
      </div>

      <div className="flex items-center gap-1 mb-3 flex-wrap">
        {STATES.map((s) => {
          const count = s === "all" ? candidates.length : candidates.filter((c) => c.state === s).length;
          return (
            <button
              key={s}
              onClick={() => setFilter(s as any)}
              className={`text-xs px-3 py-1.5 rounded-full font-medium transition-colors ${
                filter === s
                  ? "bg-slate-900 text-white"
                  : "text-slate-600 hover:bg-slate-100 border border-slate-200"
              }`}
            >
              {s.replace("_", " ")}
              <span className={`ml-1.5 ${filter === s ? "text-slate-400" : "text-slate-400"}`}>
                {count}
              </span>
            </button>
          );
        })}
      </div>

      <div className="card overflow-hidden">
        {filtered.length === 0 ? (
          <div className="p-12 text-center">
            <p className="text-sm text-slate-500">
              No candidates {filter !== "all" ? `in "${filter.replace("_", " ")}"` : "yet"}.
            </p>
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50/60 border-b border-slate-100">
              <tr>
                <Th>Candidate</Th>
                <Th>Phone</Th>
                <Th>State</Th>
                <Th>Score</Th>
                <Th>DQ</Th>
                <Th className="text-right">Updated</Th>
                <Th className="w-10" />
              </tr>
            </thead>
            <tbody>
              {filtered.map((c) => (
                <tr
                  key={c.id}
                  className={`border-t border-slate-100 table-row-hover cursor-pointer ${
                    c.hard_dq_flag ? "opacity-75" : ""
                  }`}
                  onClick={() => navigate(`/candidates/${c.id}`)}
                >
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-3">
                      <Avatar name={c.name} />
                      <span className="font-medium text-slate-900">{c.name}</span>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-slate-500 font-mono text-xs">{c.phone_masked}</td>
                  <td className="px-4 py-3">
                    <StateBadge state={c.state} />
                  </td>
                  <td className={`px-4 py-3 font-semibold tabular-nums ${scoreColor(c.fit_score)}`}>
                    {c.fit_score != null ? c.fit_score : <span className="text-slate-300">—</span>}
                  </td>
                  <td className="px-4 py-3 text-xs">
                    {c.hard_dq_flag === true ? (
                      <span className="badge-red">DQ</span>
                    ) : c.hard_dq_flag === false ? (
                      <span className="badge-green">clear</span>
                    ) : (
                      <span className="text-slate-300">—</span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-500 text-right">
                    {new Date(c.updated_at).toLocaleTimeString()}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Link
                      className="text-sm text-slate-600 hover:text-brand-700 font-medium inline-flex items-center gap-0.5"
                      to={`/candidates/${c.id}`}
                      onClick={(e) => e.stopPropagation()}
                    >
                      View →
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

function Th({ children, className = "" }: { children?: React.ReactNode; className?: string }) {
  return (
    <th className={`px-4 py-2.5 text-left text-[10px] font-semibold text-slate-500 uppercase tracking-wider ${className}`}>
      {children}
    </th>
  );
}

function Avatar({ name }: { name: string }) {
  const initials = name
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
  const colors = [
    "bg-brand-100 text-brand-700",
    "bg-emerald-100 text-emerald-700",
    "bg-amber-100 text-amber-700",
    "bg-rose-100 text-rose-700",
    "bg-sky-100 text-sky-700",
  ];
  const hash = name.split("").reduce((acc, ch) => acc + ch.charCodeAt(0), 0);
  const cls = colors[hash % colors.length];
  return (
    <div
      className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-semibold shrink-0 ${cls}`}
    >
      {initials}
    </div>
  );
}
