import {
  Briefcase,
  ChevronRight,
  ClipboardList,
  Phone,
  Plus,
  Sparkles,
  Users,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import CreateCampaignModal from "../components/CreateCampaignModal";
import { api } from "../lib/api";
import type { CampaignSummary } from "../types";

export default function CampaignsList() {
  const [campaigns, setCampaigns] = useState<CampaignSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const navigate = useNavigate();

  const load = async () => {
    try {
      const data = await api.listCampaigns();
      setCampaigns(data);
    } catch (err: any) {
      setError(err.message || "failed to load roles");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const totalCandidates = campaigns.reduce((acc, c) => acc + c.candidate_count, 0);
  const totalPending = campaigns.reduce((acc, c) => acc + c.pending_count, 0);

  const isEmpty = !loading && campaigns.length === 0;

  return (
    <div className="max-w-7xl mx-auto px-6 py-8 animate-fade-in">
      {/* Header strip */}
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-semibold tracking-tight text-slate-900">Open roles</h1>
        {!isEmpty && (
          <button className="btn-primary" onClick={() => setShowCreate(true)}>
            <Plus className="w-4 h-4" />
            New role
          </button>
        )}
      </div>

      {/* Stats — only once there's data */}
      {!isEmpty && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-6">
          <StatCard
            icon={<Briefcase className="w-4 h-4" />}
            label="Open roles"
            value={campaigns.length}
          />
          <StatCard
            icon={<Users className="w-4 h-4" />}
            label="Candidates"
            value={totalCandidates}
          />
          <StatCard
            icon={
              <span className="inline-block w-2 h-2 rounded-full bg-amber-500 animate-pulse-dot" />
            }
            label="Pending screens"
            value={totalPending}
            valueClass={totalPending > 0 ? "text-amber-700" : "text-slate-400"}
          />
        </div>
      )}

      {error && (
        <div className="mb-6 text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg p-3">
          {error}
        </div>
      )}

      {loading ? (
        <div className="card p-10">
          <div className="space-y-3 animate-pulse">
            <div className="h-4 bg-slate-100 rounded w-1/3" />
            <div className="h-4 bg-slate-100 rounded w-1/2" />
            <div className="h-4 bg-slate-100 rounded w-1/4" />
          </div>
        </div>
      ) : isEmpty ? (
        <EmptyState onCreate={() => setShowCreate(true)} />
      ) : (
        <div className="card overflow-hidden">
          <div className="px-5 py-3 border-b border-slate-100 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-700">All roles</h2>
            <span className="text-xs text-slate-400">{campaigns.length} total</span>
          </div>
          <ul className="divide-y divide-slate-100">
            {campaigns.map((c) => (
              <li
                key={c.id}
                className="px-5 py-4 flex items-center gap-4 cursor-pointer group table-row-hover"
                onClick={() => navigate(`/campaigns/${c.id}`)}
              >
                <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-brand-50 to-brand-100 text-brand-700 flex items-center justify-center shrink-0">
                  <Briefcase className="w-5 h-5" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="font-medium text-slate-900 truncate">{c.role_title}</div>
                  <div className="text-xs text-slate-500 mt-0.5">
                    Created {new Date(c.created_at).toLocaleString()}
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="text-right">
                    <div className="text-sm font-semibold text-slate-900 tabular-nums">
                      {c.candidate_count}
                    </div>
                    <div className="text-[10px] uppercase tracking-wide text-slate-400">
                      candidates
                    </div>
                  </div>
                  {c.pending_count > 0 ? (
                    <span className="badge-amber">
                      <span className="w-1.5 h-1.5 rounded-full bg-amber-500 animate-pulse-dot" />
                      {c.pending_count} pending
                    </span>
                  ) : (
                    <span className="badge-neutral">all screened</span>
                  )}
                  <ChevronRight className="w-4 h-4 text-slate-300 group-hover:text-slate-500 group-hover:translate-x-0.5 transition-all" />
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}

      {showCreate && (
        <CreateCampaignModal
          onClose={() => setShowCreate(false)}
          onCreated={(id) => {
            setShowCreate(false);
            navigate(`/campaigns/${id}`);
          }}
        />
      )}
    </div>
  );
}

function StatCard({
  icon,
  label,
  value,
  valueClass = "text-slate-900",
}: {
  icon: React.ReactNode;
  label: string;
  value: number;
  valueClass?: string;
}) {
  return (
    <div className="card p-4">
      <div className="flex items-center gap-2 text-xs uppercase tracking-wide text-slate-500 mb-2">
        {icon}
        {label}
      </div>
      <div className={`text-2xl font-semibold tabular-nums ${valueClass}`}>{value}</div>
    </div>
  );
}

function EmptyState({ onCreate }: { onCreate: () => void }) {
  return (
    <div className="card p-8 sm:p-12">
      <div className="max-w-2xl mx-auto text-center">
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-brand-50 text-brand-700 text-xs font-medium mb-4">
          <Sparkles className="w-3.5 h-3.5" />
          AI phone screens for SWE hiring
        </div>
        <h2 className="text-2xl font-semibold tracking-tight text-slate-900">
          Let the agent run your first-round SWE screens.
        </h2>
        <p className="text-slate-600 mt-3 text-[15px] leading-relaxed">
          Add a role, upload your candidate list, and the agent calls each one for a 5-minute
          structured screen. You get transcripts, extracted data, and a fit score — so you only
          spend time on candidates who've already cleared the basics.
        </p>

        <button className="btn-primary mt-6" onClick={onCreate}>
          <Plus className="w-4 h-4" />
          Create your first role
        </button>

        {/* How it works */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mt-10 text-left">
          <Step
            num={1}
            icon={<Briefcase className="w-4 h-4" />}
            title="Add a role"
            body="Stack + years of experience, comp band, notice period, location, work authorization."
          />
          <Step
            num={2}
            icon={<ClipboardList className="w-4 h-4" />}
            title="List candidates"
            body="Add one at a time or upload a CSV. Phone numbers in E.164 format."
          />
          <Step
            num={3}
            icon={<Phone className="w-4 h-4" />}
            title="Agent screens them"
            body="5-minute structured call per candidate. You review the transcript, score, and advance."
          />
        </div>
      </div>
    </div>
  );
}

function Step({
  num,
  icon,
  title,
  body,
}: {
  num: number;
  icon: React.ReactNode;
  title: string;
  body: string;
}) {
  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50/50 p-4">
      <div className="flex items-center gap-2 mb-2">
        <span className="inline-flex w-6 h-6 items-center justify-center rounded-full bg-brand-600 text-white text-xs font-semibold">
          {num}
        </span>
        <span className="inline-flex items-center gap-1.5 text-sm font-semibold text-slate-800">
          {icon}
          {title}
        </span>
      </div>
      <p className="text-xs text-slate-600 leading-relaxed">{body}</p>
    </div>
  );
}
