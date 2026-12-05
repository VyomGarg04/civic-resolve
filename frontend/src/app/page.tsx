import Link from "next/link";
import {
  ArrowRight,
  Bell,
  CheckCircle2,
  CopyCheck,
  FileAudio,
  GitBranch,
  MapPin,
  UserPlus,
} from "lucide-react";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      <header className="border-b border-slate-800 bg-slate-900 text-white sticky top-0 z-20">
        <div className="max-w-6xl mx-auto px-6 py-3.5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="h-8 w-8 rounded-md bg-teal-600 text-white flex items-center justify-center font-bold text-sm">
              CR
            </div>
            <div>
              <span className="font-bold text-base tracking-tight text-white">CIVICRESOLVE</span>
              <span className="hidden sm:inline-block ml-2.5 text-xs text-slate-400">
                Municipal Grievance Operations
              </span>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Link
              href="/login"
              className="text-sm font-medium text-slate-200 hover:text-white px-3 py-1.5"
            >
              Sign In
            </Link>
            <Link
              href="/register"
              className="inline-flex items-center gap-1.5 rounded-md bg-teal-600 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-700"
            >
              Citizen Register
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      <main>
        {/* Authoritative Civic Portal Banner */}
        <section className="bg-white border-b border-slate-200">
          <div className="max-w-6xl mx-auto px-6 py-14 md:py-18 grid md:grid-cols-12 gap-10 items-center">
            <div className="md:col-span-7">
              <div className="text-xs font-semibold uppercase tracking-wider text-teal-800 mb-2">
                Municipal Citizen Services · Problem Statement 24
              </div>
              <h1 className="text-3xl md:text-4xl font-bold tracking-tight text-slate-900 leading-tight">
                Citizen Grievance Triage &amp; Verified Resolution Portal
              </h1>
              <p className="text-slate-600 mt-4 text-base leading-relaxed max-w-2xl">
                Report neighborhood infrastructure, sanitation, water, or streetlight issues using
                text, photographs, or Kannada, Hindi, and English voice recordings. Every case is
                triaged, deduplicated under officer supervision, routed by rule, and closed only
                with verified resolution proof.
              </p>
              <div className="mt-7 flex flex-wrap gap-3">
                <Link
                  href="/register"
                  className="inline-flex items-center gap-2 rounded-md bg-teal-700 px-5 py-2.5 text-sm font-semibold text-white hover:bg-teal-800"
                >
                  Register as Citizen
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <Link
                  href="/login"
                  className="inline-flex items-center gap-2 rounded-md border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-slate-800 hover:bg-slate-50"
                >
                  Sign In (Citizen / Officer / Admin)
                </Link>
              </div>
            </div>

            <div className="md:col-span-5 grid grid-cols-1 sm:grid-cols-2 gap-3.5">
              <CapabilityCard
                icon={<FileAudio className="h-4 w-4 text-teal-700" />}
                title="Multimodal Intake"
                desc="Typed text, JPG/PNG/WEBP photos, and WAV/MP3/M4A voice notes."
              />
              <CapabilityCard
                icon={<CopyCheck className="h-4 w-4 text-amber-700" />}
                title="Duplicate Review"
                desc="7-day geo & text matching; officers confirm before merging."
              />
              <CapabilityCard
                icon={<GitBranch className="h-4 w-4 text-sky-700" />}
                title="Department Routing"
                desc="Configurable ward and category rules with reassignment logs."
              />
              <CapabilityCard
                icon={<CheckCircle2 className="h-4 w-4 text-emerald-700" />}
                title="Closure Verification"
                desc="Resolution photo and officer sign-off required before closing."
              />
            </div>
          </div>
        </section>

        {/* Self-Explanatory Citizen Walkthrough */}
        <section className="max-w-6xl mx-auto px-6 py-12">
          <div className="mb-7">
            <h2 className="text-xl font-bold text-slate-900">
              How to Use CIVICRESOLVE (Citizen Guide)
            </h2>
            <p className="text-sm text-slate-600 mt-1">
              New to the portal? Follow these four steps to submit a grievance and track its resolution.
            </p>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StepCard
              step="01"
              icon={<UserPlus className="h-4 w-4 text-slate-700" />}
              title="Register & Select Ward"
              desc="Create your citizen account, choose your Municipal Ward, and set your preferred language (English, Kannada, or Hindi)."
            />
            <StepCard
              step="02"
              icon={<MapPin className="h-4 w-4 text-slate-700" />}
              title="Submit & Pin Location"
              desc="Open Submit Complaint in the left sidebar. Enter text, attach photos or voice, and click the map to pin the location."
            />
            <StepCard
              step="03"
              icon={<Bell className="h-4 w-4 text-slate-700" />}
              title="Track & Listen to Updates"
              desc="Use Track Complaints for status timelines and click the top-right Bell icon for text and audio updates."
            />
            <StepCard
              step="04"
              icon={<CheckCircle2 className="h-4 w-4 text-slate-700" />}
              title="Verify Proof or Reopen"
              desc="Inspect the officer's uploaded repair photo once Resolved. If the issue persists, click Reopen Complaint."
            />
          </div>
        </section>
      </main>
    </div>
  );
}

function CapabilityCard({
  icon,
  title,
  desc,
}: {
  icon: React.ReactNode;
  title: string;
  desc: string;
}) {
  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
      <div className="flex items-center gap-2 mb-1.5">
        {icon}
        <h3 className="font-semibold text-slate-900 text-sm">{title}</h3>
      </div>
      <p className="text-xs text-slate-600 leading-relaxed">{desc}</p>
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
    <div className="rounded-lg border border-slate-200 bg-white p-5">
      <div className="flex items-center justify-between mb-3">
        <span className="font-mono text-xs font-bold text-teal-800 bg-teal-50 border border-teal-200 px-2 py-0.5 rounded">
          STEP {step}
        </span>
        {icon}
      </div>
      <h3 className="font-semibold text-slate-900 text-sm">{title}</h3>
      <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">{desc}</p>
    </div>
  );
}
