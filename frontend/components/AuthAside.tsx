export default function AuthAside() {
  return (
    <section aria-label="About DocAssist" className="flex flex-[1_1_420px] flex-col gap-10 bg-card px-8 py-14 sm:px-16">
      <span className="flex items-center gap-2.5 text-xl font-semibold">
        <span className="grid size-8 place-items-center bg-ink text-paper" aria-hidden="true">D</span>
        DocAssist
      </span>
      <div className="mt-auto flex max-w-lg flex-col gap-5">
        <h2 className="text-5xl leading-[1.05] font-medium tracking-tight">
          Ask your documents. <span className="text-muted">Get answers you can check.</span>
        </h2>
        <p className="text-body">
          Upload your policies and handbooks, ask in plain language, and every answer points to the exact page it came from.
        </p>
      </div>
      <ul className="mb-auto flex max-w-lg flex-col gap-3 text-body">
        <li>✓ Every fact cites its source page</li>
        <li>✓ Your documents stay private to your account</li>
        <li>✓ Protected against hidden instructions in files</li>
      </ul>
    </section>
  );
}