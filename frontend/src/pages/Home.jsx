import { useState } from 'react';
import { Link } from 'react-router-dom';
import BrandLogo from '../components/BrandLogo';

const WORKFLOW_STEPS = [
  { step: '01', title: 'Citizen Reports', desc: 'A person in distress submits a plain-text emergency message and optional location.' },
  { step: '02', title: 'LangGraph + Groq AI', desc: 'Extracts structured facts, flags missing info (never guesses), and evaluates risk indicators.' },
  { step: '03', title: 'Deterministic Safety', desc: 'Hard-coded safety rules trigger urgent guidance when immediate action is required.' },
  { step: '04', title: 'Consent & Share', desc: 'Cases stay private until the citizen explicitly consents to share with coordinators.' },
  { step: '05', title: 'Human-Approved Relief', desc: 'AI recommends resources & volunteers; a coordinator approves every assignment deterministically.' },
];

const TECH_STACK = [
  { layer: 'Frontend', name: 'React 18 + Vite', detail: 'Tailwind CSS glassmorphic UI, React Router, Axios', badge: 'UI' },
  { layer: 'Backend', name: 'FastAPI + Python', detail: 'Pydantic v2 contracts, SQLAlchemy ORM, Role-based JWT', badge: 'API' },
  { layer: 'AI & Agents', name: 'LangGraph + Groq', detail: 'Stateful conditional routing & structured JSON extraction', badge: 'AI' },
  { layer: 'Database', name: 'PostgreSQL', detail: 'Atomic row-locked inventory & full audit timeline events', badge: 'DB' },
  { layer: 'Mapping', name: 'Leaflet + OpenStreetMap', detail: 'Interactive incident & nearby verified facility maps', badge: 'GEO' },
  { layer: 'Safety', name: 'Deterministic Rules', detail: 'Zero-hallucination safety gates & human-in-the-loop approval', badge: 'SAFE' },
];

export default function Home() {
  const [activeStep, setActiveStep] = useState(0);

  return (
    <div className="min-h-screen">
      {/* Top Glass Navbar */}
      <header className="sticky top-0 z-30 border-b border-white/50 bg-cream/75 backdrop-blur-xl">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-3.5">
          <BrandLogo to="/" size="md" subtitle="Emergency Response & Relief AI" />
          <nav className="flex items-center gap-2.5">
            <a href="#workflow" className="hidden rounded-xl px-3 py-2 text-sm font-bold text-navy/80 transition hover:bg-navy/5 hover:text-navy sm:inline-block">
              How it works
            </a>
            <a href="#tech-stack" className="hidden rounded-xl px-3 py-2 text-sm font-bold text-navy/80 transition hover:bg-navy/5 hover:text-navy sm:inline-block">
              Tech stack
            </a>
            <Link to="/citizen/auth" className="btn-ghost !py-2">
              Citizen Portal
            </Link>
            <Link to="/volunteer/auth" className="btn-ghost !py-2">
              Volunteer
            </Link>
            <Link to="/login" className="btn-primary !py-2">
              Coordinator Desk
            </Link>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-5 py-10 sm:py-16">
        {/* Hero Section */}
        <section className="grid items-center gap-10 lg:grid-cols-12">
          <div className="animate-fade-up lg:col-span-7">
            <span className="inline-flex items-center gap-2 rounded-full border border-orange/30 bg-orange-soft/80 px-3.5 py-1 text-xs font-bold uppercase tracking-wider text-orange-deep backdrop-blur-sm">
              <span className="h-2 w-2 animate-pulse rounded-full bg-orange-deep" />
              AI-Assisted Emergency Coordination
            </span>

            <h1 className="mt-5 font-display text-4xl font-extrabold leading-[1.08] text-navy sm:text-6xl">
              Turn panic into <span className="text-orange">organized relief</span>, safely.
            </h1>

            <p className="mt-5 max-w-xl text-base leading-relaxed text-navy/80 sm:text-lg">
              <strong>Praesto AI</strong> transforms raw, urgent citizen messages into structured, verified incident reports — then helps coordinators match the right resources and volunteers, with a <strong>human always approving</strong> every final action.
            </p>

            <div className="mt-8 flex flex-wrap gap-3.5">
              <Link to="/citizen/auth" className="btn-primary px-6 py-3.5 text-base">
                🆘 Report an Emergency
              </Link>
              <Link to="/login" className="btn-navy px-6 py-3.5 text-base">
                🧭 Open Coordinator Desk
              </Link>
            </div>

            <div className="mt-8 flex flex-wrap items-center gap-6 text-xs font-bold text-navy/65">
              <span className="flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-emerald-500" />
                Consent-first sharing
              </span>
              <span className="flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-orange" />
                Deterministic inventory math
              </span>
              <span className="flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-navy" />
                Full audit timeline
              </span>
            </div>
          </div>

          {/* Interactive Portal Preview Card */}
          <div className="animate-fade-up lg:col-span-5" style={{ animationDelay: '120ms' }}>
            <div className="glass-card relative overflow-hidden">
              <div className="pointer-events-none absolute -right-12 -top-12 h-40 w-40 rounded-full bg-orange/15 blur-2xl" />
              <div className="flex items-center gap-4 border-b border-navy/10 pb-5">
                <img
                  src="/praesto-logo.jpg"
                  alt="Praesto AI emblem"
                  className="animate-float h-16 w-16 rounded-2xl object-cover shadow-lg shadow-navy/15 ring-2 ring-white"
                />
                <div>
                  <p className="font-display text-xl font-extrabold text-navy">Welcome to Praesto AI</p>
                  <p className="text-xs font-medium text-navy/65">Choose your workspace to begin</p>
                </div>
              </div>

              <div className="mt-5 space-y-3">
                <Link
                  to="/citizen/auth"
                  className="interactive-card group flex items-center justify-between gap-3 !p-4"
                >
                  <div>
                    <p className="font-display text-base font-extrabold text-navy group-hover:text-orange">
                      Module A · Citizen Assistant
                    </p>
                    <p className="mt-0.5 text-xs text-navy/70">
                      Report an incident, view AI triage &amp; safety guidance, share with consent.
                    </p>
                  </div>
                  <span className="rounded-xl bg-orange-soft px-3 py-1.5 text-xs font-bold text-orange-deep transition group-hover:bg-orange group-hover:text-white">
                    Enter →
                  </span>
                </Link>

                <Link
                  to="/volunteer/auth"
                  className="interactive-card group flex items-center justify-between gap-3 !p-4"
                >
                  <div>
                    <p className="font-display text-base font-extrabold text-navy group-hover:text-orange">
                      Module C · Volunteer Responder
                    </p>
                    <p className="mt-0.5 text-xs text-navy/70">
                      See coordinator-approved tasks, accept, update progress &amp; mark complete.
                    </p>
                  </div>
                  <span className="rounded-xl bg-orange-soft px-3 py-1.5 text-xs font-bold text-orange-deep transition group-hover:bg-orange group-hover:text-white">
                    Enter →
                  </span>
                </Link>

                <Link
                  to="/login"
                  className="interactive-card group flex items-center justify-between gap-3 !p-4"
                >
                  <div>
                    <p className="font-display text-base font-extrabold text-navy group-hover:text-orange">
                      Module B · Coordinator Desk
                    </p>
                    <p className="mt-0.5 text-xs text-navy/70">
                      Triage shared cases, review AI resource suggestions, approve &amp; track.
                    </p>
                  </div>
                  <span className="rounded-xl bg-sky px-3 py-1.5 text-xs font-bold text-navy transition group-hover:bg-navy group-hover:text-white">
                    Enter →
                  </span>
                </Link>
              </div>

              <p className="mt-4 rounded-xl bg-cream-2/80 px-3.5 py-2.5 text-[11px] leading-relaxed text-navy/75">
                <strong>Safety Notice:</strong> Praesto AI is decision-support software, not a replacement for emergency services. In a life-threatening emergency, call your local emergency number immediately.
              </p>
            </div>
          </div>
        </section>

        {/* Interactive Workflow Section */}
        <section id="workflow" className="mt-20 scroll-mt-24">
          <div className="mb-8 text-center animate-fade-up">
            <p className="text-xs font-bold uppercase tracking-widest text-orange">Project Details &amp; Architecture</p>
            <h2 className="mt-2 font-display text-3xl font-extrabold text-navy sm:text-4xl">
              One reliable, auditable workflow
            </h2>
            <p className="mx-auto mt-2 max-w-2xl text-sm text-navy/70">
              AI handles unstructured language; deterministic code handles safety triggers, permissions, inventory stock, and database state.
            </p>
          </div>

          <div className="grid gap-3 md:grid-cols-5">
            {WORKFLOW_STEPS.map((item, idx) => {
              const active = activeStep === idx;
              return (
                <button
                  key={item.step}
                  type="button"
                  onClick={() => setActiveStep(idx)}
                  className={`text-left transition-all duration-300 ${
                    active
                      ? 'glass-dark scale-[1.02] p-5 ring-2 ring-orange'
                      : 'interactive-card p-5'
                  }`}
                >
                  <span className={`font-mono text-xs font-bold ${active ? 'text-orange' : 'text-orange-deep'}`}>
                    STEP {item.step}
                  </span>
                  <h3 className={`mt-1.5 font-display text-base font-extrabold ${active ? 'text-white' : 'text-navy'}`}>
                    {item.title}
                  </h3>
                  <p className={`mt-2 text-xs leading-relaxed ${active ? 'text-cream/85' : 'text-navy/70'}`}>
                    {item.desc}
                  </p>
                </button>
              );
            })}
          </div>
        </section>

        {/* Tech Stack Section */}
        <section id="tech-stack" className="mt-20 scroll-mt-24">
          <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="text-xs font-bold uppercase tracking-widest text-orange">Built With</p>
              <h2 className="mt-2 font-display text-3xl font-extrabold text-navy sm:text-4xl">
                Technology Stack
              </h2>
            </div>
            <p className="max-w-md text-sm text-navy/70">
              Engineered for speed, reliability, and strict separation between AI reasoning and deterministic operations.
            </p>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {TECH_STACK.map((t, i) => (
              <div
                key={t.layer}
                className="interactive-card animate-fade-up"
                style={{ animationDelay: `${i * 50}ms` }}
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold uppercase tracking-wider text-navy/55">{t.layer}</span>
                  <span className="rounded-lg bg-navy px-2 py-0.5 font-mono text-[11px] font-bold text-cream">
                    {t.badge}
                  </span>
                </div>
                <h3 className="mt-2.5 font-display text-xl font-extrabold text-navy">{t.name}</h3>
                <p className="mt-1.5 text-sm text-navy/75">{t.detail}</p>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="mt-16 border-t border-navy/10 bg-white/40 py-6 backdrop-blur-sm">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-5 text-xs text-navy/70">
          <BrandLogo to="/" size="sm" />
          <p>Praesto AI · Emergency Response &amp; Relief Coordination Platform</p>
        </div>
      </footer>
    </div>
  );
}
