import Link from "next/link";
import {
  ArrowRight,
  Bell,
  CheckCircle2,
  CopyCheck,
  FileAudio,
  GitBranch,
  MapPin,
  ShieldCheck,
  UserPlus,
} from "lucide-react";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white/95 backdrop-blur sticky top-0 z-20">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-lg bg-teal-700 text-white flex items-center justify-center font-bold shadow-xs">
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
              className="inline-flex items-center gap-1.5 rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-800 shadow-xs"
            >
              Citizen Register
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      <main>
        {/* Hero */}
        <section className="bg-white border-b border-slate-200">
          <div className="max-w-6xl mx-auto px-6 py-14 md:py-20 grid md:grid-cols-2 gap-12 items-center">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-teal-50 border border-teal-200 px-3 py-1 text-xs font-semibold text-teal-800">
                <ShieldCheck className="h-3.5 w-3.5" />
                PS 24 · Smart Governance &amp; Citizen Services
              </span>
              <h1 className="text-3xl md:text-5xl font-bold tracking-tight text-slate-900 mt-4 leading-tight">
                Transparent Civic Grievance Triage &amp; Verified Resolution
              </h1>
              <p className="text-slate-600 mt-4 text-base md:text-lg leading-relaxed">
                Report municipal issues via text, photographs, or Kannada, Hindi, and English voice
                recordings. CIVICRESOLVE extracts structured details, flags duplicates for officer
                review, routes cases to the right department, and requires photo proof before closure.
              </p>
              <div className="mt-8 flex flex-wrap gap-3">
                <Link
                  href="/register"
                  className="inline-flex items-center gap-2 rounded-lg bg-teal-700 px-5 py-3 text-sm font-semibold text-white hover:bg-teal-800 shadow-xs"
                >
                  New Citizen? Register &amp; Report
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <Link
                  href="/login"
                  className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-slate-800 hover:bg-slate-50"
                >
                  Sign In (Citizen / Officer / Admin)
                </Link>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <FeatureCard
                icon={<FileAudio className="h-5 w-5 text-teal-700" />}
                title="Multimodal Intake"
                desc="Submit typed text, photos (JPG/PNG/WEBP), or regional-language voice recordings."
              />
              <FeatureCard
                icon={<CopyCheck className="h-5 w-5 text-amber-600" />}
                title="Officer-Verified Duplicates"
                desc="7-day geo & semantic duplicate detection with side-by-side officer confirmation."
              />
              <FeatureCard
                icon={<GitBranch className="h-5 w-5 text-sky-700" />}
                title="Rule-Based Routing"
                desc="Configurable ward and category rules route cases to Sanitation, Electrical, PWD, or Water."
              />
              <FeatureCard
                icon={<CheckCircle2 className="h-5 w-5 text-emerald-600" />}
                title="Verified Closure Gate"
                desc="No complaint closes without uploaded resolution evidence and officer approval."
              />
            </div>
          </div>
        </section>

        {/* Self-Explanatory 4-Step Guide for New Citizens */}
        <section className="max-w-6xl mx-auto px-6 py-14">
          <div className="text-center max-w-2xl mx-auto mb-10">
            <h2 className="text-2xl font-bold text-slate-900">
              How CIVICRESOLVE Works (4 Simple Steps)
            </h2>
            <p className="text-sm text-slate-600 mt-2">
              First time reporting a civic issue? Follow these steps to submit and track your case.
            </p>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
            <StepCard
              step="1"
              icon={<UserPlus className="h-5 w-5 text-teal-700" />}
              title="Create Your Account"
              desc="Click Citizen Register, select your Municipal Ward and preferred language (English, Kannada, or Hindi)."
            />
            <StepCard
              step="2"
              icon={<MapPin className="h-5 w-5 text-sky-700" />}
              title="Submit & Pin Location"
              desc="Go to Submit Complaint in the sidebar. Add text, photos, or voice, and click the map to pin the exact spot."
            />
            <StepCard
              step="3"
              icon={<Bell className="h-5 w-5 text-amber-600" />}
              title="Receive Live Updates"
              desc="Check Track Complaints or the top-right Bell icon for status updates and synthesized audio alerts."
            />
            <StepCard
              step="4"
              icon={<CheckCircle2 className="h-5 w-5 text-emerald-600" />}
              title="Inspect Proof or Reopen"
              desc="Once resolved, view the officer's uploaded repair photo. If the issue persists, click Reopen Complaint."
            />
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
    <div className="rounded-xl border border-slate-200 bg-slate-50/80 p-5 shadow-2xs">
      <div className="h-9 w-9 rounded-lg bg-white border border-slate-200 flex items-center justify-center mb-3">
        {icon}
      </div>
      <h3 className="font-semibold text-slate-900 text-sm">{title}</h3>
      <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">{desc}</p>
    </div>
  );
}

function StepCard({
  step,
  icon,
  title,
  desc,
}: {
  step: string;
  icon: React.ReactNode;
  title: string;
  desc: string;
}) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
      <div className="flex items-center justify-between mb-3">
        <div className="h-9 w-9 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-center">
          {icon}
        </div>
        <span className="text-xs font-bold text-teal-800 bg-teal-50 border border-teal-200 px-2.5 py-0.5 rounded-full">
          Step {step}
        </span>
      </div>
      <h3 className="font-semibold text-slate-900 text-sm">{title}</h3>
      <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">{desc}</p>
    </div>
  );
}
