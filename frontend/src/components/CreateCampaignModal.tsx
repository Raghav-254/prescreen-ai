import { Plus, X } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import { api } from "../lib/api";
import type { StackRequirement } from "../types";

interface Props {
  onClose: () => void;
  onCreated: (id: string) => void;
}

export default function CreateCampaignModal({ onClose, onCreated }: Props) {
  const [roleTitle, setRoleTitle] = useState("");
  const [stacks, setStacks] = useState<StackRequirement[]>([{ stack: "", min_yoe: 1 }]);
  const [compMin, setCompMin] = useState("");
  const [compMax, setCompMax] = useState("");
  const [maxNotice, setMaxNotice] = useState("60");
  const [locMode, setLocMode] = useState<"onsite" | "hybrid" | "remote">("hybrid");
  const [locCity, setLocCity] = useState("Bangalore");
  const [workAuth, setWorkAuth] = useState("india_citizen");
  const [q1, setQ1] = useState("");
  const [q2, setQ2] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const addStack = () => setStacks([...stacks, { stack: "", min_yoe: 1 }]);
  const removeStack = (i: number) => setStacks(stacks.filter((_, idx) => idx !== i));
  const updateStack = (i: number, field: keyof StackRequirement, value: any) => {
    const copy = [...stacks];
    // @ts-expect-error dynamic assignment
    copy[i][field] = field === "min_yoe" ? Number(value) : value;
    setStacks(copy);
  };

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      const filteredStacks = stacks.filter((s) => s.stack.trim());
      const customQuestions = [q1, q2].map((q) => q.trim()).filter(Boolean);
      const created = await api.createCampaign({
        role_title: roleTitle.trim(),
        stack_requirements: filteredStacks,
        comp_band: {
          fixed_min: Number(compMin),
          fixed_max: Number(compMax),
          currency: "INR",
        },
        max_notice_days: Number(maxNotice),
        location_requirement: { mode: locMode, city: locMode === "remote" ? null : locCity },
        work_auth_requirement: workAuth,
        custom_questions: customQuestions,
      } as any);
      onCreated(created.id);
    } catch (err: any) {
      setError(err.message || "failed to create campaign");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div
      className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm flex items-start justify-center p-6 z-50 overflow-y-auto animate-fade-in"
      onClick={onClose}
    >
      <form
        className="card p-6 w-full max-w-xl my-10"
        onClick={(e) => e.stopPropagation()}
        onSubmit={onSubmit}
      >
        <div className="flex items-center justify-between mb-5">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">New role</h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Set the must-haves. The agent will screen every candidate against these.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="btn-ghost !p-1.5"
            aria-label="Close"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {error && (
          <div className="mb-3 text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg p-2">
            {error}
          </div>
        )}

        <div className="space-y-4">
          <div>
            <label className="label">Role title</label>
            <input
              className="input"
              value={roleTitle}
              onChange={(e) => setRoleTitle(e.target.value)}
              placeholder="Senior Backend Engineer — Payments"
              required
              autoFocus
            />
          </div>

          <div>
            <label className="label">Required stack</label>
            <div className="space-y-2">
              {stacks.map((s, i) => (
                <div key={i} className="flex items-center gap-2">
                  <input
                    className="input flex-1"
                    value={s.stack}
                    onChange={(e) => updateStack(i, "stack", e.target.value)}
                    placeholder="e.g. Go"
                  />
                  <input
                    className="input w-24"
                    type="number"
                    min={0}
                    value={s.min_yoe}
                    onChange={(e) => updateStack(i, "min_yoe", e.target.value)}
                  />
                  <span className="text-xs text-slate-500 whitespace-nowrap">yrs min</span>
                  {stacks.length > 1 && (
                    <button
                      type="button"
                      className="btn-ghost !p-1.5 hover:!text-red-600"
                      onClick={() => removeStack(i)}
                      aria-label="Remove stack"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              ))}
              <button
                type="button"
                className="text-sm text-brand-700 hover:text-brand-800 font-medium inline-flex items-center gap-1"
                onClick={addStack}
              >
                <Plus className="w-3.5 h-3.5" />
                Add stack
              </button>
            </div>
          </div>

          <div>
            <label className="label">Comp band (INR, fixed)</label>
            <div className="flex items-center gap-2">
              <input
                className="input w-40"
                type="number"
                value={compMin}
                placeholder="2500000"
                onChange={(e) => setCompMin(e.target.value)}
                required
              />
              <span className="text-sm text-slate-400">to</span>
              <input
                className="input w-40"
                type="number"
                value={compMax}
                placeholder="4500000"
                onChange={(e) => setCompMax(e.target.value)}
                required
              />
            </div>
          </div>

          <div>
            <label className="label">Max notice period (days)</label>
            <input
              className="input w-32"
              type="number"
              value={maxNotice}
              onChange={(e) => setMaxNotice(e.target.value)}
              required
            />
          </div>

          <div>
            <label className="label">Location</label>
            <div className="flex items-center gap-2">
              {(["onsite", "hybrid", "remote"] as const).map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setLocMode(m)}
                  className={`text-sm px-3 py-1.5 rounded-md font-medium transition-colors border ${
                    locMode === m
                      ? "bg-slate-900 text-white border-slate-900"
                      : "text-slate-700 border-slate-300 hover:bg-slate-50"
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>
            {locMode !== "remote" && (
              <input
                className="input mt-2"
                value={locCity}
                onChange={(e) => setLocCity(e.target.value)}
                placeholder="City"
              />
            )}
          </div>

          <div>
            <label className="label">Work authorization</label>
            <select
              className="input"
              value={workAuth}
              onChange={(e) => setWorkAuth(e.target.value)}
            >
              <option value="india_citizen">India citizen</option>
              <option value="any_work_auth">Any work auth</option>
            </select>
          </div>

          <div>
            <label className="label">Custom questions (up to 2, optional)</label>
            <input
              className="input mb-2"
              value={q1}
              onChange={(e) => setQ1(e.target.value)}
              placeholder="e.g. Comfortable with on-call rotation?"
            />
            <input
              className="input"
              value={q2}
              onChange={(e) => setQ2(e.target.value)}
              placeholder="e.g. IC or management track preference?"
            />
          </div>
        </div>

        <div className="flex items-center justify-end gap-2 mt-6">
          <button type="button" className="btn-secondary" onClick={onClose}>
            Cancel
          </button>
          <button type="submit" className="btn-primary" disabled={saving}>
            {saving ? "Creating…" : "Create role"}
          </button>
        </div>
      </form>
    </div>
  );
}
