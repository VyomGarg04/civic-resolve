import Link from "next/link";
import {
  ArrowRight,
  CheckCircle2,
  CopyCheck,
  FileAudio,
  GitBranch,
  MapPin,
  ShieldCheck,
} from "lucide-react";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-white text-slate-900">
      <header className="border-b border-slate-200 bg-white/95 sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-lg bg-teal-700 text-white flex items-center justify-center font-bold">
              CR
            </div>
            <div>
              <span className="font-bold text-lg tracking-tight text-slate-900">CIVICRESOLVE</span>
              <span className="hidden sm:inline-block ml-2 text-xs text-slate-500">
                Smart Municipal Grievance Triage
              </span>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Link
              href="/login"
              className="text-sm font-medium text-slate-700 hover:text-slate-900 px-3 py-2"
            >
              Sign In
            </Link>
            <Link
              href="/register"
              className="inline-flex items-center gap-1.5 rounded-lg bg-teal-700 px-4 py-2 text-sm font-medium text-white hover:bg-teal-800"
            >
              Citizen Register
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      <main>
        <section className="max-w-6xl mx-auto px-6 py-16 md:py-24 grid md:grid-cols-2 gap-12 items-center">
          <div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-teal-50 border border-teal-200 px-3 py-1 text-xs font-semibold text-teal-800">
              <ShieldCheck className="h-3.5 w-3.5" />
              PS 24 · Smart Governance &amp; Citizen Services
            </span>
            <h1 className="text-3xl md:text-5xl font-bold tracking-tight text-slate-900 mt-4 leading-tight">
              Transparent Civic Grievance Triage &amp; Verified Resolution
            </h1>
            <p className="text-slate-600 mt-4 text-base md:text-lg leading-relaxed">
              Report municipal issues via text, photographs, or regional-language voice recordings.
              CIVICRESOLVE extracts structured details, detects duplicates for officer review,
              routes cases to the right department, and enforces evidence-backed closure.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                href="/register"
                className="inline-flex items-center gap-2 rounded-lg bg-teal-700 px-5 py-3 text-sm font-semibold text-white hover:bg-teal-800"
              >
                Report an Issue
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/login"
                className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-slate-800 hover:bg-slate-50"
              >
                Officer / Admin Login
              </Link>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <FeatureCard
              icon={<FileAudio className="h-5 w-5 text-teal-700" />}
              title="Multimodal Intake"
              desc="Submit typed text, photos, or Kannada, Hindi, and English voice recordings."
            />
            <FeatureCard
              icon={<CopyCheck className="h-5 w-5 text-amber-600" />}
              title="Human-Confirmed Duplicates"
              desc="7-day geo & semantic duplicate detection with side-by-side officer verification."
            />
            <FeatureCard
              icon={<GitBranch className="h-5 w-5 text-sky-700" />}
              title="Rule-Based Routing"
              desc="Configurable ward and category routing rules with full reassignment audit trails."
            />
            <FeatureCard
              icon={<CheckCircle2 className="h-5 w-5 text-emerald-600" />}
              title="Verified Closure Gate"
              desc="No complaint closes without uploaded resolution evidence and officer approval."
            />
          </div>
        </section>

        <section className="bg-slate-50 border-t border-slate-200 py-12">
          <div className="max-w-6xl mx-auto px-6 flex flex-col md:flex-row items-center justify-between gap-6">
            <div className="flex items-center gap-3">
              <MapPin className="h-6 w-6 text-teal-700" />
              <div>
                <h2 className="font-semibold text-slate-900">Built for Accountable Municipal Operations</h2>
                <p className="text-sm text-slate-600">
                  Role-isolated portals for Citizens, Ward Grievance Officers, and Administrators.
                </p>
              </div>
            </div>
            <Link
              href="/login"
              className="text-sm font-semibold text-teal-700 hover:text-teal-800 underline underline-offset-4"
            >
              Explore Synthetic Demo Portal &rarr;
            </Link>
          </div>
        </section>
      </main>
    </div>
  );
}

function FeatureCard({
  icon,
  title,
  desc,
}: {
  icon: React.ReactNode;
  title: string;
  desc: string;
}) {
  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-5">
      <div className="h-9 w-9 rounded-lg bg-white border border-slate-200 flex items-center justify-center mb-3">
        {icon}
      </div>
      <h3 className="font-semibold text-slate-900 text-sm">{title}</h3>
      <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">{desc}</p>
    </div>
  );
}
