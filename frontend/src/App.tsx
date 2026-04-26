import { PhoneCall, Sparkles } from "lucide-react";
import { Link, Route, Routes } from "react-router-dom";
import CampaignDetail from "./pages/CampaignDetail";
import CampaignsList from "./pages/CampaignsList";
import CandidateDetail from "./pages/CandidateDetail";

export default function App() {
  return (
    <div className="min-h-full flex flex-col">
      <header className="border-b border-slate-200/80 bg-white/80 backdrop-blur sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5 group">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-brand-500 to-brand-700 flex items-center justify-center shadow-sm group-hover:shadow transition-shadow">
              <PhoneCall className="w-5 h-5 text-white" />
            </div>
            <span className="text-[15px] font-semibold tracking-tight text-slate-900">
              prescreen<span className="text-brand-600">-ai</span>
            </span>
          </Link>
          <div className="hidden sm:flex items-center gap-2 text-xs text-slate-500">
            <Sparkles className="w-3.5 h-3.5 text-brand-500" />
            <span>AI phone screens for SWE hiring</span>
          </div>
        </div>
      </header>
      <main className="flex-1">
        <Routes>
          <Route path="/" element={<CampaignsList />} />
          <Route path="/campaigns/:id" element={<CampaignDetail />} />
          <Route path="/candidates/:id" element={<CandidateDetail />} />
        </Routes>
      </main>
    </div>
  );
}
