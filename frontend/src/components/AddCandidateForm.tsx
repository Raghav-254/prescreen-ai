import { CheckCircle2, FileUp, UserPlus } from "lucide-react";
import { FormEvent, useRef, useState } from "react";
import { api } from "../lib/api";

interface Props {
  campaignId: string;
  onAdded: () => void;
}

type Mode = "single" | "csv";

export default function AddCandidateForm({ campaignId, onAdded }: Props) {
  const [mode, setMode] = useState<Mode>("single");
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [resumeLink, setResumeLink] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const fileInputRef = useRef<HTMLInputElement>(null);

  const onSubmitSingle = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setMessage("");
    setSaving(true);
    try {
      await api.addCandidate(campaignId, {
        name: name.trim(),
        phone: phone.trim(),
        resume_link: resumeLink.trim() || undefined,
      });
      setName("");
      setPhone("");
      setResumeLink("");
      setMessage(`Added ${name.trim()}.`);
      onAdded();
      setTimeout(() => setMessage(""), 2500);
    } catch (err: any) {
      setError(err.message || "failed to add candidate");
    } finally {
      setSaving(false);
    }
  };

  const onCsvChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError("");
    setMessage("");
    setSaving(true);
    try {
      const result = await api.addCandidatesCsv(campaignId, file);
      setMessage(
        `${result.accepted.length} added${result.rejected.length ? ` · ${result.rejected.length} rejected` : ""}.`
      );
      onAdded();
      if (fileInputRef.current) fileInputRef.current.value = "";
      setTimeout(() => setMessage(""), 4000);
    } catch (err: any) {
      setError(err.message || "failed to upload CSV");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="card p-4">
      <div className="flex items-center gap-3 mb-3">
        <h3 className="text-sm font-semibold text-slate-700">Add candidates</h3>
        <div className="ml-auto inline-flex items-center rounded-lg border border-slate-200 p-0.5 bg-slate-50">
          <button
            className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs font-medium transition-colors ${
              mode === "single" ? "bg-white text-slate-900 shadow-sm" : "text-slate-500 hover:text-slate-700"
            }`}
            onClick={() => setMode("single")}
          >
            <UserPlus className="w-3.5 h-3.5" />
            Single
          </button>
          <button
            className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs font-medium transition-colors ${
              mode === "csv" ? "bg-white text-slate-900 shadow-sm" : "text-slate-500 hover:text-slate-700"
            }`}
            onClick={() => setMode("csv")}
          >
            <FileUp className="w-3.5 h-3.5" />
            CSV
          </button>
        </div>
      </div>

      {error && (
        <div className="mb-2 text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg p-2">
          {error}
        </div>
      )}
      {message && (
        <div className="mb-2 text-sm text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg p-2 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4" />
          {message}
        </div>
      )}

      {mode === "single" ? (
        <form onSubmit={onSubmitSingle} className="grid grid-cols-1 sm:grid-cols-4 gap-2">
          <input
            className="input sm:col-span-1"
            placeholder="Name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
          <input
            className="input sm:col-span-1"
            placeholder="+91 98765 43210"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            required
          />
          <input
            className="input sm:col-span-1"
            placeholder="Resume link (optional)"
            value={resumeLink}
            onChange={(e) => setResumeLink(e.target.value)}
          />
          <button className="btn-primary sm:col-span-1" disabled={saving}>
            {saving ? "Adding…" : "Add candidate"}
          </button>
        </form>
      ) : (
        <div className="space-y-2">
          <p className="text-xs text-slate-500">
            CSV columns: <code className="font-mono bg-slate-100 rounded px-1.5 py-0.5 text-slate-700">name,phone,resume_link</code>.
            Phones must be E.164 (e.g. <span className="font-mono">+919876543210</span>).
          </p>
          <label className="inline-flex items-center gap-2 border-2 border-dashed border-slate-300 rounded-lg px-4 py-3 cursor-pointer hover:border-brand-500 hover:bg-brand-50/40 transition-colors text-sm text-slate-600">
            <FileUp className="w-4 h-4" />
            <span>{saving ? "Uploading…" : "Choose CSV file"}</span>
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,text/csv"
              onChange={onCsvChange}
              disabled={saving}
              className="hidden"
            />
          </label>
        </div>
      )}
    </div>
  );
}
