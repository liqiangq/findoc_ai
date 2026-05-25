import { FormEvent, useState } from "react";
import { Loader2, Send } from "lucide-react";
import { AskResponse } from "../lib/api";

type Props = {
  answer: AskResponse | null;
  isAsking: boolean;
  onAsk: (question: string) => Promise<void>;
};

const examples = [
  "What does this policy cover?",
  "What is excluded from this insurance policy?",
  "How do I make a claim?",
  "Summarise this policy in simple English."
];

export function QuestionPanel({ answer, isAsking, onAsk }: Props) {
  const [question, setQuestion] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = question.trim();
    if (!trimmed) {
      return;
    }
    await onAsk(trimmed);
  }

  return (
    <main className="min-w-0 bg-panel">
      <div className="mx-auto flex min-h-screen max-w-5xl flex-col px-5 py-5">
        <form className="border-b border-line pb-4" onSubmit={handleSubmit}>
          <label className="text-sm font-semibold uppercase tracking-wide text-slate-700" htmlFor="question">
            Ask a question
          </label>
          <div className="mt-2 flex gap-2">
            <textarea
              id="question"
              className="min-h-24 flex-1 resize-y rounded border border-line bg-white px-3 py-2 text-base text-ink outline-none focus:border-accent focus:ring-2 focus:ring-accent/20"
              placeholder="Ask about cover, exclusions, claim rules, excess amounts, cancellation terms..."
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
            />
            <button
              className="inline-flex h-11 w-11 shrink-0 items-center justify-center rounded bg-accent text-white hover:bg-[#145e63] disabled:cursor-not-allowed disabled:opacity-60"
              type="submit"
              title="Ask question"
              disabled={isAsking || question.trim().length < 3}
            >
              {isAsking ? <Loader2 className="h-5 w-5 animate-spin" /> : <Send className="h-5 w-5" />}
            </button>
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            {examples.map((example) => (
              <button
                className="rounded border border-line bg-white px-2.5 py-1.5 text-sm text-slate-700 hover:border-accent hover:text-ink"
                key={example}
                type="button"
                onClick={() => setQuestion(example)}
              >
                {example}
              </button>
            ))}
          </div>
        </form>

        <section className="min-h-0 flex-1 overflow-y-auto py-5">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-700">Answer</h2>
          <div className="mt-3 rounded border border-line bg-white p-4">
            {answer ? (
              <p className="whitespace-pre-wrap text-base leading-7 text-ink">{answer.answer}</p>
            ) : (
              <p className="text-base text-slate-600">Upload a document, then ask a question to get an answer with citations.</p>
            )}
          </div>

          <h2 className="mt-6 text-sm font-semibold uppercase tracking-wide text-slate-700">Citations</h2>
          <div className="mt-3 space-y-3">
            {answer?.citations.length ? (
              answer.citations.map((citation) => (
                <article className="rounded border border-line bg-white p-4" key={`${citation.document_id}-${citation.chunk_index}`}>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-sm font-semibold text-ink">
                      {citation.document_name} · page {citation.page_number}
                    </h3>
                    <span className="rounded bg-panel px-2 py-1 text-xs text-slate-600">
                      score {citation.score.toFixed(2)}
                    </span>
                  </div>
                  <p className="mt-2 text-sm leading-6 text-slate-700">{citation.snippet}</p>
                </article>
              ))
            ) : (
              <p className="text-sm text-slate-600">Source snippets will appear here after a question is answered.</p>
            )}
          </div>
        </section>
      </div>
    </main>
  );
}
