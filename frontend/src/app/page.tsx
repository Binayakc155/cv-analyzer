import type { Metadata } from "next";
import Link from "next/link";
import type { LucideIcon } from "lucide-react";
import {
  ArrowDownRight,
  ArrowRight,
  BarChart3,
  BookOpen,
  BriefcaseBusiness,
  Check,
  ChevronDown,
  CircleDot,
  FileSearch,
  Fingerprint,
  GraduationCap,
  Layers3,
  LockKeyhole,
  Network,
  Radar,
  ScanText,
  ShieldCheck,
  Sparkles,
  Target,
  UserRound,
  UsersRound,
} from "lucide-react";
import { LandingNav } from "@/components/landing/landing-nav";
import { RecoveryHashRedirect } from "@/components/auth/recovery-hash-redirect";

export const metadata: Metadata = {
  title: "CV Analyzer — Beyond the resume",
  description: "Evidence-driven resume analysis, recruitment review, and personalized career development for candidates and hiring teams.",
};

type Icon = LucideIcon;

const featureRows: Array<{ icon: Icon; title: string; description: string }> = [
  { icon: FileSearch, title: "Resume extraction", description: "Turn PDF, DOCX, and TXT documents into structured fields with evidence spans and provenance." },
  { icon: ScanText, title: "Contextual skills", description: "Keep canonical, aspirational, negated, uncertain, and mixed skill evidence distinct." },
  { icon: Target, title: "Requirement matching", description: "Compare resumes with published roles while keeping unavailable evidence visible." },
  { icon: UsersRound, title: "Candidate review", description: "Inspect provisional ranking signals and the evidence behind them before acting." },
  { icon: Radar, title: "Integrity review", description: "Surface timeline and claim inconsistencies as neutral observations for human verification." },
  { icon: GraduationCap, title: "Career development", description: "Connect recommendations, confirmed learning needs, and prerequisite-aware roadmaps." },
];

const faqs = [
  ["How does CV screening work?", "The local prototype parses supported documents, extracts contextual evidence, compares resumes with published roles, and presents reviewable matching and ranking signals. The output is assistance for human review, not an automatic decision."],
  ["Does integrity analysis prove fraud?", "No. It surfaces possible contradictions, date discrepancies, and insufficient evidence. A flag is an observation for human verification and never a fraud verdict or rejection signal."],
  ["What happens to candidate privacy?", "Resume content is ownership-scoped. Employer access depends on an active authorized application or sharing relationship, and administrator monitoring excludes private candidate content."],
  ["What are job recommendations based on?", "Recommendations use the project’s local semantic and skill-relevance prototypes over published local roles. They are separate from match and ranking scores."],
  ["Which AI capabilities are experimental?", "The advanced screening, ranking, and integrity previews are opt-in research integrations. Independent human-labelled evaluation is pending and the experimental models are not production-qualified."],
] as const;

function SectionTitle({ id, title, children, className = "" }: { id?: string; title: string; children: React.ReactNode; className?: string }) {
  return (
    <div className={`landing-v3-section-title ${className}`}>
      <h2 id={id}>{title}</h2>
      <p>{children}</p>
    </div>
  );
}

function SmallArrowLink({ href, children, className = "" }: { href: string; children: React.ReactNode; className?: string }) {
  return <Link href={href} className={`landing-v3-arrow-link ${className}`}>{children}<ArrowRight aria-hidden="true" /></Link>;
}

function ProductPreview() {
  return (
    <div className="landing-preview landing-v3-product" role="img" aria-label="Illustrative CV Analyzer screening workspace with candidate evidence, requirements, and review states">
      <div className="landing-v3-product-topbar">
        <div className="landing-v3-window-controls" aria-hidden="true"><span /><span /><span /></div>
        <span className="landing-v3-product-label">CV Analyzer / Screening workspace</span>
        <span className="landing-v3-illustrative">Illustrative data</span>
      </div>
      <div className="landing-v3-product-body">
        <aside className="landing-v3-product-sidebar" aria-hidden="true">
          <div className="landing-v3-sidebar-logo"><span className="landing-logo-mark">CV</span><span>Analyzer</span></div>
          <div className="landing-v3-sidebar-group"><span>Workspace</span><b>Overview</b><b className="is-active">Screening</b><b>Applications</b></div>
          <div className="landing-v3-sidebar-group"><span>Review tools</span><b>Evidence</b><b>Integrity</b><b>Reports</b></div>
          <span className="landing-v3-sidebar-foot">CPU · local runtime</span>
        </aside>
        <div className="landing-v3-product-main">
          <div className="landing-v3-product-heading">
            <div><span className="landing-v3-overline">Role review</span><h3>Product designer</h3></div>
            <span className="landing-v3-status"><i />Human review</span>
          </div>
          <div className="landing-v3-product-columns">
            <div className="landing-v3-candidate-list">
              <div className="landing-v3-list-heading"><span>Candidate evidence</span><span>Review state</span></div>
              <div className="landing-v3-candidate is-selected"><span className="landing-v3-avatar">MC</span><span><b>Mira Chen</b><small>Product systems · Toronto</small></span><em>Review</em></div>
              <div className="landing-v3-candidate"><span className="landing-v3-avatar is-muted">AL</span><span><b>Alex Lee</b><small>Research design · Vancouver</small></span><em>Pending</em></div>
              <div className="landing-v3-candidate"><span className="landing-v3-avatar is-muted">SR</span><span><b>Samira Rao</b><small>Service design · Calgary</small></span><em>Pending</em></div>
            </div>
            <div className="landing-v3-evidence-panel">
              <div className="landing-v3-evidence-header"><div><span className="landing-v3-overline">Selected candidate</span><h4>Mira Chen</h4></div><span className="landing-v3-outline-tag">Evidence review</span></div>
              <div className="landing-v3-signal-row"><span className="landing-v3-signal-label"><i className="is-indigo" />Mandatory requirements</span><b>Available</b></div>
              <div className="landing-v3-signal-row"><span className="landing-v3-signal-label"><i className="is-amber" />Preferred requirements</span><b>Needs review</b></div>
              <div className="landing-v3-signal-row"><span className="landing-v3-signal-label"><i className="is-slate" />Experience relevance</span><b>Unavailable</b></div>
              <div className="landing-v3-highlight"><span>SKILL</span><p>“Built a shared component system for product teams.”</p><small>Evidence span · offset 184–236</small></div>
              <div className="landing-v3-product-foot"><span>Provenance: contextual matching</span><span>Review before action <ArrowRight aria-hidden="true" /></span></div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function PrincipleDiagram({ variant }: { variant: "context" | "evidence" | "human" }) {
  if (variant === "context") {
    return <svg className="landing-v3-principle-art" viewBox="0 0 180 100" aria-hidden="true"><path d="M18 50h40M122 50h40M58 50l20-22M58 50l20 22M102 28l20 22M102 72l20-22" /><circle cx="90" cy="50" r="12" /><circle cx="18" cy="50" r="4" /><circle cx="162" cy="50" r="4" /><circle cx="78" cy="28" r="4" /><circle cx="78" cy="72" r="4" /><circle cx="122" cy="28" r="4" /><circle cx="122" cy="72" r="4" /></svg>;
  }
  if (variant === "evidence") {
    return <svg className="landing-v3-principle-art" viewBox="0 0 180 100" aria-hidden="true"><rect x="20" y="18" width="140" height="64" rx="4" /><path d="M36 34h56M36 48h92M36 62h42M122 58l8 8 16-22" /><circle cx="136" cy="50" r="16" /></svg>;
  }
  return <svg className="landing-v3-principle-art" viewBox="0 0 180 100" aria-hidden="true"><path d="M24 72h132M42 72V38M78 72V24M114 72V46M150 72V32" /><path d="M36 38h12M72 24h12M108 46h12M144 32h12" /><circle cx="42" cy="28" r="8" /><circle cx="78" cy="14" r="8" /><circle cx="114" cy="36" r="8" /><circle cx="150" cy="22" r="8" /></svg>;
}

function ScreeningBoard() {
  return (
    <div className="landing-v3-screening-board" role="img" aria-label="Illustrative resume and job description comparison with reviewable requirement evidence">
      <div className="landing-v3-board-bar"><span>Comparison / product designer</span><span className="landing-v3-outline-tag">Illustrative</span></div>
      <div className="landing-v3-board-grid">
        <div className="landing-v3-document"><div className="landing-v3-document-head"><span className="landing-v3-file-icon">CV</span><span><b>Mira Chen</b><small>Resume evidence</small></span></div><div className="landing-v3-document-lines"><span /><span className="is-short" /><span className="is-highlight" /><span /><span className="is-highlight is-wide" /><span /><span className="is-short" /></div><div className="landing-v3-document-note"><CircleDot aria-hidden="true" /><span>Evidence spans remain attached to source text.</span></div></div>
        <div className="landing-v3-requirements"><div className="landing-v3-requirement-head"><b>Role requirements</b><span>Review state</span></div><div className="landing-v3-requirement"><span><i className="is-indigo" />Design systems</span><b>Evidence available</b></div><div className="landing-v3-requirement"><span><i className="is-indigo" />User research</span><b>Evidence available</b></div><div className="landing-v3-requirement"><span><i className="is-amber" />Product strategy</span><b>Needs review</b></div><div className="landing-v3-requirement"><span><i className="is-slate" />Experience level</span><b>Unavailable</b></div><div className="landing-v3-board-callout"><ShieldCheck aria-hidden="true" /><span>Context-aware matching keeps missing evidence distinct from negative evidence.</span></div></div>
      </div>
    </div>
  );
}

function IntegrityTimeline() {
  return (
    <div className="landing-v3-integrity-board" role="img" aria-label="Illustrative employment timeline and claim comparison for human review">
      <div className="landing-v3-board-bar"><span>Integrity review / evidence comparison</span><span className="landing-v3-warning-tag">Review required</span></div>
      <div className="landing-v3-integrity-content">
        <div className="landing-v3-timeline"><div className="landing-v3-timeline-title"><span>Claimed employment</span><small>Fictional dates</small></div><div className="landing-v3-timeline-track"><div className="landing-v3-time-row"><span>2019</span><div><b>Northstar Studio</b><small>Product designer · 2019–2022</small></div></div><div className="landing-v3-time-line"><i /><i /><i /></div><div className="landing-v3-time-row"><span>2022</span><div><b>Openfield Labs</b><small>Lead designer · 2022–present</small></div></div></div></div>
        <div className="landing-v3-claim-stack"><div className="landing-v3-claim"><span className="landing-v3-overline">Claim A</span><p>“Led the design system migration.”</p><small>Skill and experience evidence</small></div><div className="landing-v3-claim is-flagged"><span className="landing-v3-overline">Observation</span><p>Dates and duration need human verification.</p><small>Not proof of fraud · no verdict</small></div><div className="landing-v3-claim"><span className="landing-v3-overline">Claim B</span><p>“Worked across research and service design.”</p><small>Context is available in the source text</small></div></div>
      </div>
    </div>
  );
}

function RankingBoard() {
  return (
    <div className="landing-v3-ranking-board" role="img" aria-label="Illustrative provisional candidate review order with evidence review states">
      <div className="landing-v3-board-bar"><span>Candidate review order</span><span className="landing-v3-outline-tag">No automatic rejection</span></div>
      <div className="landing-v3-ranking-head"><span>Provisional order</span><span>Candidate</span><span>Signals</span><span>State</span></div>
      {["Mira Chen", "Alex Lee", "Samira Rao"].map((name, index) => <div className="landing-v3-ranking-row" key={name}><strong>{String(index + 1).padStart(2, "0")}</strong><span><b>{name}</b><small>{index === 0 ? "Product systems · selected" : "Additional candidate evidence"}</small></span><span className="landing-v3-ranking-bars"><i style={{ width: index === 0 ? "78%" : index === 1 ? "62%" : "48%" }} /><i style={{ width: index === 0 ? "58%" : index === 1 ? "72%" : "43%" }} /></span><em>{index === 0 ? "Review required" : "Not reranked"}</em></div>)}
      <div className="landing-v3-ranking-foot"><span>Ranking scores are experimental review signals.</span><span>Model provenance available <ArrowRight aria-hidden="true" /></span></div>
    </div>
  );
}

function TechnologyDiagram() {
  return (
    <div className="landing-v3-tech-diagram" role="img" aria-label="Illustrative local AI architecture from documents to evidence review">
      <svg viewBox="0 0 760 260" aria-hidden="true"><path d="M108 130h100M278 130h100M448 130h100M618 130h34" /><circle cx="108" cy="130" r="42" /><circle cx="278" cy="130" r="42" /><circle cx="448" cy="130" r="42" /><circle cx="618" cy="130" r="42" /><path d="M278 88V48M278 172v40M448 88V48M448 172v40" /><circle cx="278" cy="48" r="7" /><circle cx="278" cy="212" r="7" /><circle cx="448" cy="48" r="7" /><circle cx="448" cy="212" r="7" /></svg>
      <div className="landing-v3-tech-node node-document"><span>01</span><b>Documents</b><small>PDF · DOCX · TXT</small></div><div className="landing-v3-tech-node node-context"><span>02</span><b>Context</b><small>BERT · NER · regex</small></div><div className="landing-v3-tech-node node-semantic"><span>03</span><b>Semantic signals</b><small>SBERT · FAISS · NLI</small></div><div className="landing-v3-tech-node node-review"><span>04</span><b>Evidence review</b><small>human decision</small></div><div className="landing-v3-tech-branch branch-a"><b>skill models</b><small>possession · requirements</small></div><div className="landing-v3-tech-branch branch-b"><b>research models</b><small>experimental · opt-in</small></div>
    </div>
  );
}

function Journey({ id, icon: IconComponent, title, description, steps, href, action }: { id: string; icon: Icon; title: string; description: string; steps: string[]; href: string; action: string }) {
  return <section id={id} className="landing-v3-journey"><div className="landing-v3-journey-mark"><IconComponent aria-hidden="true" /></div><div><h3>{title}</h3><p>{description}</p></div><ol>{steps.map((step, index) => <li key={step}><span>{String(index + 1).padStart(2, "0")}</span>{step}</li>)}</ol><SmallArrowLink href={href}>{action}</SmallArrowLink></section>;
}

export default function HomePage() {
  return (
    <div className="landing-page" data-type="software">
      <RecoveryHashRedirect />
      <LandingNav />
      <main id="main-content">
        <section id="hero" className="landing-v3-hero" aria-labelledby="hero-heading">
          <div className="landing-v3-wrap landing-v3-hero-wrap">
            <div className="landing-v3-hero-copy">
              <h1 id="hero-heading"><span className="sr-only">AI-powered resume analysis. </span>Beyond the resume.<br /><span>Discover real potential.</span></h1>
              <p>Intelligent screening, evidence-driven CV analysis, and personalized career development. Built to make recruitment more transparent.</p>
              <div className="landing-v3-hero-actions"><Link href="/register" className="landing-v3-button landing-v3-button-primary">Get started <ArrowRight aria-hidden="true" /></Link><a href="#platform" className="landing-v3-button landing-v3-button-quiet">Explore platform <ArrowDownRight aria-hidden="true" /></a></div>
              <div className="landing-v3-hero-note"><span className="landing-v3-live-dot" />Local CPU-first prototype <span>·</span> human review required</div>
            </div>
            <ProductPreview />
          </div>
          <div className="landing-v3-hero-rule" aria-hidden="true"><span>Candidate evidence</span><span>Contextual matching</span><span>Human review</span></div>
        </section>

        <section id="features" className="landing-v3-philosophy landing-v3-light-section" aria-labelledby="philosophy-heading">
          <div className="landing-v3-wrap"><SectionTitle id="philosophy-heading" title="Make the evidence legible.">The product is built around a simple idea: useful intelligence should show its work and leave room for judgment.</SectionTitle><div className="landing-v3-principles"><article><PrincipleDiagram variant="context" /><h3>Understand beyond keywords.</h3><p>Read skills, roles, and requirements in context instead of rewarding a word that appears without meaning.</p></article><article><PrincipleDiagram variant="evidence" /><h3>Explain every important finding.</h3><p>Keep source text, offsets, model provenance, unavailable values, and review states close to the result.</p></article><article><PrincipleDiagram variant="human" /><h3>Keep humans in control.</h3><p>Screening and integrity outputs are review signals. They never become automatic rejection or fraud verdicts.</p></article></div></div>
        </section>

        <section id="platform" className="landing-v3-showcase landing-v3-dark-section" aria-labelledby="platform-heading">
          <div className="landing-v3-wrap landing-v3-showcase-grid"><div><SectionTitle id="platform-heading" title="Screening that shows its work.">Bring the resume and the role into the same frame. See what is supported, what needs review, and what the source does not establish.</SectionTitle><div className="landing-v3-showcase-details"><div><span>01</span><b>Context-aware matching</b><p>Mandatory, preferred, experience, and missing evidence keep their own meaning.</p></div><div><span>02</span><b>Evidence at the point of decision</b><p>Review source spans and provenance before relying on a signal.</p></div><div><span>03</span><b>Nulls stay null</b><p>Unavailable information is not turned into a negative conclusion.</p></div></div><SmallArrowLink href="/register/employer" className="landing-v3-light-link">Explore employer workspace</SmallArrowLink></div><ScreeningBoard /></div>
        </section>

        <section id="integrity" className="landing-v3-integrity landing-v3-light-section" aria-labelledby="integrity-heading">
          <div className="landing-v3-wrap landing-v3-showcase-grid is-reverse"><IntegrityTimeline /><div><SectionTitle id="integrity-heading" title="Find inconsistencies. Understand the evidence.">Chronology checks and semantic observations help a person ask a better question. They do not decide what is true.</SectionTitle><div className="landing-v3-neutral-note"><LockKeyhole aria-hidden="true" /><div><b>Review observation</b><p>Inconsistency flags are signals for verification, never proof of fraud, dishonesty, or a hiring outcome.</p></div></div><SmallArrowLink href="/register/candidate">See candidate review tools</SmallArrowLink></div></div>
        </section>

        <section id="ranking" className="landing-v3-showcase landing-v3-dark-section" aria-labelledby="ranking-heading">
          <div className="landing-v3-wrap"><div className="landing-v3-narrow-title"><SectionTitle id="ranking-heading" title="Compare candidates without hiding the caveats.">A provisional review order can bring attention to evidence. The person reviewing it remains responsible for the decision.</SectionTitle></div><RankingBoard /><div className="landing-v3-inline-disclaimer"><span>Experimental score</span><p>Ranking is not a hiring probability and never applies an integrity penalty or automatic rejection threshold.</p></div></div>
        </section>

        <section id="how-it-works" className="landing-v3-career landing-v3-light-section" aria-labelledby="career-heading">
          <div className="landing-v3-wrap landing-v3-career-grid"><div><SectionTitle id="career-heading" title="A clearer next step for every candidate.">The candidate workspace turns a resume into an ongoing conversation with evidence, opportunity, and learning.</SectionTitle><SmallArrowLink href="/register/candidate">Explore candidate workspace</SmallArrowLink></div><div className="landing-v3-career-map"><div className="landing-v3-career-step is-first"><span>01</span><div><b>Understand your resume</b><p>Extract fields, skills, and evidence you can review.</p></div></div><div className="landing-v3-career-line" /><div className="landing-v3-career-step"><span>02</span><div><b>Discover relevant roles</b><p>Compare published opportunities with contextual signals.</p></div></div><div className="landing-v3-career-line" /><div className="landing-v3-career-step"><span>03</span><div><b>Confirm your learning path</b><p>Turn verified learning needs into a candidate-reported roadmap.</p></div></div></div></div>
        </section>

        <section id="technology" className="landing-v3-technology landing-v3-dark-section" aria-labelledby="technology-heading">
          <div className="landing-v3-wrap"><div className="landing-v3-technology-heading"><SectionTitle id="technology-heading" title="A local stack built around context.">The research prototypes combine document processing, contextual NLP, semantic retrieval, and explainable review surfaces. The architecture stays visible without making the visitor learn the whole stack.</SectionTitle><span className="landing-v3-technology-note">Models are local, CPU-compatible, and independently unqualified for production.</span></div><TechnologyDiagram /><div className="landing-v3-model-list"><span>BERT / constrained NER</span><span>Sentence-BERT</span><span>TF-IDF / FAISS</span><span>Contextual classifiers</span><span>MiniLM NLI · experimental</span></div></div>
        </section>

        <section className="landing-v3-journeys landing-v3-light-section" aria-labelledby="journeys-heading">
          <div className="landing-v3-wrap"><SectionTitle id="journeys-heading" title="One product. Two moments that matter.">Candidates and employers get distinct workspaces, with privacy and authorization boundaries kept visible.</SectionTitle><div className="landing-v3-journey-grid"><Journey id="candidate-experience" icon={UserRound} title="For candidates" description="Turn a resume into a clearer career plan." steps={["Upload resume", "Understand skills", "Discover opportunities", "Confirm learning needs"]} href="/register/candidate" action="For candidates" /><Journey id="employer-experience" icon={BriefcaseBusiness} title="For employers" description="Review candidate evidence with context." steps={["Publish a job", "Review applications", "Compare relevance", "Examine evidence"]} href="/register/employer" action="For employers" /></div></div>
        </section>

        <section id="responsible-ai" className="landing-v3-responsible" aria-labelledby="responsible-heading">
          <div className="landing-v3-wrap landing-v3-responsible-grid"><div><SectionTitle id="responsible-heading" title="AI that knows where its evidence ends.">Transparent by design means making limits part of the product experience, not hiding them in a footnote.</SectionTitle></div><div className="landing-v3-responsible-list"><div><ShieldCheck aria-hidden="true" /><b>Evidence before conclusions</b><p>Source spans and model provenance stay attached to important findings.</p></div><div><LockKeyhole aria-hidden="true" /><b>Privacy-aware workflows</b><p>Ownership, active applications, and role boundaries protect private resume content.</p></div><div><Network aria-hidden="true" /><b>Human oversight</b><p>Uncertain, stale, unavailable, and review-required states remain visible.</p></div><div><Sparkles aria-hidden="true" /><b>Prototype boundaries</b><p>Independent evaluation is pending. Experimental models remain unqualified for production.</p></div></div></div>
        </section>

        <section className="landing-v3-faq landing-v3-light-section" aria-labelledby="faq-heading"><div className="landing-v3-wrap landing-v3-faq-wrap"><SectionTitle id="faq-heading" title="Questions, answered plainly.">A short guide to what the prototype does, what it does not do, and where people remain responsible.</SectionTitle><div className="landing-v3-faq-list">{faqs.map(([question, answer]) => <details key={question}><summary>{question}<ChevronDown aria-hidden="true" /></summary><p>{answer}</p></details>)}</div></div></section>

        <section className="landing-v3-close landing-v3-dark-section" aria-labelledby="close-heading"><div className="landing-v3-wrap"><div className="landing-v3-close-copy"><h2 id="close-heading">Make better-informed career and recruitment decisions.</h2><p>Start with the evidence you already have. Choose the workspace that fits your next step.</p><div className="landing-v3-hero-actions"><Link href="/register" className="landing-v3-button landing-v3-button-primary">Get started <ArrowRight aria-hidden="true" /></Link><Link href="/login" className="landing-v3-button landing-v3-button-quiet">Sign in <ArrowRight aria-hidden="true" /></Link></div></div></div></section>
      </main>
      <footer className="landing-v3-footer"><div className="landing-v3-wrap"><div className="landing-v3-footer-main"><Link href="/" className="landing-v3-footer-brand"><span className="landing-logo-mark">CV</span><span>CV Analyzer</span></Link><p>Explainable resume intelligence for candidates and hiring teams.</p></div><nav aria-label="Footer navigation"><a href="#platform">Product</a><a href="#candidate-experience">Candidates</a><a href="#employer-experience">Employers</a><a href="#technology">Technology</a><Link href="/login">Login</Link><Link href="/register">Get started</Link></nav><div className="landing-v3-footer-bottom"><span>Local academic prototype · human review required</span><span>No automatic candidate rejection</span></div></div></footer>
    </div>
  );
}
