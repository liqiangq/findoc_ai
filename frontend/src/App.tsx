import { useEffect, useState } from "react";
import { AlertCircle } from "lucide-react";
import { AskResponse, DocumentSummary, askQuestion, fetchDocuments, uploadDocuments } from "./lib/api";
import { DocumentPanel } from "./components/DocumentPanel";
import { QuestionPanel } from "./components/QuestionPanel";

export default function App() {
  const [documents, setDocuments] = useState<DocumentSummary[]>([]);
  const [answer, setAnswer] = useState<AskResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [isAsking, setIsAsking] = useState(false);

  useEffect(() => {
    fetchDocuments()
      .then(setDocuments)
      .catch(() => setError("Could not reach the backend. Start the FastAPI server on port 8000."));
  }, []);

  async function handleUpload(files: File[]) {
    setError(null);
    setIsUploading(true);
    try {
      const uploaded = await uploadDocuments(files);
      setDocuments((current) => mergeDocuments(current, uploaded));
    } catch (caught) {
      setError(readError(caught, "Document upload failed."));
    } finally {
      setIsUploading(false);
    }
  }

  async function handleAsk(question: string) {
    setError(null);
    setIsAsking(true);
    try {
      setAnswer(await askQuestion(question));
    } catch (caught) {
      setError(readError(caught, "Question answering failed."));
    } finally {
      setIsAsking(false);
    }
  }

  return (
    <div className="min-h-screen bg-panel text-ink">
      {error ? (
        <div className="border-b border-[#ffd4ad] bg-[#fff4e8] px-4 py-3 text-sm text-warn">
          <div className="mx-auto flex max-w-7xl items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        </div>
      ) : null}

      <div className="grid min-h-screen grid-cols-1 md:grid-cols-[340px_minmax(0,1fr)]">
        <DocumentPanel documents={documents} isUploading={isUploading} onUpload={handleUpload} />
        <QuestionPanel answer={answer} isAsking={isAsking} onAsk={handleAsk} />
      </div>
    </div>
  );
}

function mergeDocuments(current: DocumentSummary[], uploaded: DocumentSummary[]): DocumentSummary[] {
  const documents = new Map(current.map((document) => [document.document_id, document]));
  uploaded.forEach((document) => documents.set(document.document_id, document));
  return Array.from(documents.values());
}

function readError(caught: unknown, fallback: string): string {
  if (typeof caught === "object" && caught !== null && "response" in caught) {
    const response = caught.response as { data?: { detail?: string } };
    if (response.data?.detail) {
      return response.data.detail;
    }
  }
  return fallback;
}
