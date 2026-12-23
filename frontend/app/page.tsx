import Link from "next/link";

const REPO = "https://github.com/Jeetshewale/DocAssistant";
const LABEL = "font-mono text-[13px] tracking-[0.08em] text-muted uppercase";

const STACK = ["Gemini", "FastAPI", "PostgreSQL + pgvector", "Model Context Protocol", "Next.js"];

const STATS = [
  { value: "10/10", label: "eval questions answered correctly" },
  { value: "100%", label: "of answers cite their source" },
  { value: "2.3 s", label: "average time to an answer" },
  { value: "187", label: "automated tests on every push" },
];

const STEPS = [
  { n: "01", title: "Upload", text: "PDFs and Word files are split into passages and made searchable. You decide whether each file is private or shared. Your files are private to your account." },
  { n: "02", title: "Ask", text: "An agent searches only the documents you are allowed to see, and uses tools like a calculator when the answer needs maths." },
  { n: "03", title: "Verify", text: "Every citation is checked against the passages that were actually found. If the documents do not say it, DocAssist says so." },
];

const SAFETY = [
  { title: "Permissions in every query", text: "Roles and document sharing are checked in the database, on every request." },
  { title: "Prompt-injection defence", text: "Suspicious questions are blocked, and text from files is treated as data, never instructions." },
  { title: "Personal data masked", text: "Emails, phone and card numbers are hidden before anything reaches the model." },
  { title: "Every answer traced", text: "Each step is timed and logged, so a bad answer can be explained and turned into a test." },
];

export default function Landing() {
  return (
    <>
      <header className="flex flex-wrap items-center gap-x-10 gap-y-3 border-b border-line px-6 py-5 sm:px-14">
        <span className="flex items-center gap-2.5 text-[19px] font-semibold tracking-tight">
          <span className="grid size-7 place-items-center bg-ink font-bold text-paper" aria-hidden="true">D</span>
          DocAssist
        </span>
        <nav aria-label="Main" className="flex flex-wrap gap-7 text-[15px]">
          <a href="#how" className="hover:text-muted">How it works</a>
          <a href="#security" className="hover:text-muted">Security</a>
          <a href="#results" className="hover:text-muted">Results</a>
          <a href={REPO} className="hover:text-muted">GitHub</a>
        </nav>
        <div className="ml-auto flex gap-2">
          <Link href="/login" className="flex h-11 items-center rounded-lg bg-card px-5 text-[15px] font-medium">Sign in</Link>
          <Link href="/register" className="flex h-11 items-center bg-ink px-5 text-[15px] font-medium text-paper">Sign up</Link>
        </div>
      </header>

      <main>
        <section className="mx-auto flex max-w-[1280px] flex-wrap items-center gap-14 px-6 py-20 sm:px-14 sm:py-24">
          <div className="flex flex-[1_1_460px] flex-col gap-6">
            <span className={LABEL}>[ AI document assistant ]</span>
            <h1 className="text-5xl leading-[1.02] font-medium tracking-[-0.04em] sm:text-[64px]">
              Answers from your documents. With the page to prove it.
            </h1>
            <p className="max-w-[520px] text-[19px] text-body">
              Upload policies and handbooks, ask in plain language, and get short answers where every fact cites its source.
            </p>
            <div className="flex flex-wrap gap-2.5">
              <Link href="/register" className="flex h-[52px] items-center bg-ink px-6 font-medium text-paper">↑ Upload a document</Link>
              <a href="#how" className="flex h-[52px] items-center rounded-lg bg-card px-6 font-medium">See how it works</a>
            </div>
          </div>

          <div aria-label="Example answer" className="flex flex-[1_1_460px] flex-col gap-3.5 rounded-[14px] bg-card p-7">
            <p className="self-end rounded-[10px] bg-ink px-4 py-3 text-[15px] text-paper">How many sick leave days do employees get?</p>
            <div className="flex flex-col gap-3.5 rounded-[10px] bg-surface p-5 shadow-sm">
              <div className="flex justify-between gap-3 font-mono text-xs text-muted">
                <span>ANSWER</span>
                <span>✓ CHECKED · 1 SOURCE</span>
              </div>
              <p className="text-[22px] leading-snug font-medium tracking-tight">Employees receive 10 days of paid sick leave per year.</p>
              <p className="rounded-lg bg-paper px-3.5 py-3 text-sm text-body">
                <span className="font-mono text-xs text-ink">sample.pdf · p.2</span>
                <br />
                &ldquo;Employees receive 10 days of paid sick leave per year.&rdquo;
              </p>
            </div>
          </div>
        </section>

        <section aria-label="Built with" className="border-y border-line">
          <div className="mx-auto flex max-w-[1280px] flex-wrap items-center gap-x-12 gap-y-3 px-6 py-7 font-mono text-sm text-body sm:px-14">
            <span className="text-muted">BUILT WITH</span>
            {STACK.map((name) => (
              <span key={name}>{name}</span>
            ))}
          </div>
        </section>

        <section id="results" aria-label="Results" className="mx-auto grid max-w-[1280px] grid-cols-2 gap-y-10 px-6 py-20 sm:grid-cols-4 sm:px-14">
          {STATS.map((s) => (
            <div key={s.label} className="border-line pr-6 sm:border-r sm:last:border-r-0 sm:[&:not(:first-child)]:pl-6">
              <p className="text-[56px] leading-none font-medium tracking-[-0.04em]">{s.value}</p>
              <p className="mt-2.5 text-[15px] text-body">{s.label}</p>
            </div>
          ))}
        </section>

        <section id="how" className="mx-auto flex max-w-[1280px] flex-col gap-9 px-6 pb-24 sm:px-14">
          <div>
            <span className={LABEL}>[ How it works ]</span>
            <h2 className="mt-2.5 text-[44px] leading-[1.1] font-medium tracking-tight">Three steps from file to answer</h2>
          </div>
          <div className="grid gap-4 md:grid-cols-3">
            {STEPS.map((step, i) => (
              <div key={step.n} className={`flex min-h-60 flex-col gap-3.5 rounded-[14px] p-7 ${i === 2 ? "bg-ink text-paper" : "bg-card"}`}>
                <span className={`font-mono text-[13px] ${i === 2 ? "text-[#b9b3ad]" : "text-muted"}`}>{step.n}</span>
                <h3 className="text-[26px] font-medium tracking-tight">{step.title}</h3>
                <p className={i === 2 ? "text-[#d9d4cf]" : "text-body"}>{step.text}</p>
              </div>
            ))}
          </div>
        </section>

        <section id="security" className="bg-soft">
          <div className="mx-auto flex max-w-[1280px] flex-wrap gap-12 px-6 py-24 sm:px-14">
            <div className="flex-[1_1_340px]">
              <span className={LABEL}>[ Security ]</span>
              <h2 className="mt-2.5 text-[44px] leading-[1.1] font-medium tracking-tight">Safe by design, not by prompt</h2>
              <p className="mt-4 text-body">
                Every rule that protects your data is enforced in code, so a clever question or a poisoned file cannot talk its way around it.
              </p>
            </div>
            <ol className="flex flex-[2_1_560px] flex-col">
              {SAFETY.map((item, i) => (
                <li key={item.title} className="flex gap-6 border-t border-[#cfc9c3] py-5 last:border-b">
                  <span className="pt-1 font-mono text-[13px] text-muted">0{i + 1}</span>
                  <div>
                    <p className="text-xl font-medium">{item.title}</p>
                    <p className="text-body">{item.text}</p>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section className="mx-auto flex max-w-[1280px] flex-col items-start gap-6 px-6 py-24 sm:px-14">
          <h2 className="max-w-[820px] text-5xl leading-[1.05] font-medium tracking-[-0.04em] sm:text-[56px]">
            Stop searching PDFs. Start asking them.
          </h2>
          <Link href="/register" className="flex h-[52px] items-center bg-ink px-6 font-medium text-paper">Sign up</Link>
        </section>
      </main>

      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-[1280px] flex-wrap justify-between gap-4 px-6 py-7 font-mono text-[13px] text-muted sm:px-14">
          <span>DOCASSIST · A PORTFOLIO PROJECT</span>
          <a href={REPO} className="underline">GITHUB</a>
        </div>
      </footer>
    </>
  );
}