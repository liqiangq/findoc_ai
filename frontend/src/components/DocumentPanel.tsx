import { ChangeEvent, FormEvent, useRef, useState } from "react";
import { FileText, Loader2, Upload } from "lucide-react";
import { DocumentSummary } from "../lib/api";

type Props = {
  documents: DocumentSummary[];
  isUploading: boolean;
  onUpload: (files: File[]) => Promise<void>;
};

export function DocumentPanel({ documents, isUploading, onUpload }: Props) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    setSelectedFiles(Array.from(event.target.files ?? []));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (selectedFiles.length === 0) {
      inputRef.current?.click();
      return;
    }
    await onUpload(selectedFiles);
    setSelectedFiles([]);
    if (inputRef.current) {
      inputRef.current.value = "";
    }
  }

  return (
    <aside className="border-r border-line bg-white">
      <div className="flex h-full flex-col">
        <div className="border-b border-line px-5 py-4">
          <h1 className="text-xl font-semibold text-ink">InsureDoc AI</h1>
          <p className="mt-1 text-sm text-slate-600">Insurance document assistant</p>
        </div>

        <form className="border-b border-line px-5 py-4" onSubmit={handleSubmit}>
          <input
            ref={inputRef}
            className="hidden"
            type="file"
            accept=".pdf,.txt,.md,application/pdf,text/plain,text/markdown"
            multiple
            onChange={handleFileChange}
          />
          <div className="flex items-center gap-2">
            <button
              className="inline-flex h-10 items-center justify-center rounded border border-line px-3 text-sm font-medium text-ink hover:bg-panel"
              type="button"
              title="Choose documents"
              onClick={() => inputRef.current?.click()}
            >
              <FileText className="mr-2 h-4 w-4" />
              Choose
            </button>
            <button
              className="inline-flex h-10 items-center justify-center rounded bg-accent px-3 text-sm font-medium text-white hover:bg-[#145e63] disabled:cursor-not-allowed disabled:opacity-60"
              type="submit"
              disabled={isUploading}
              title="Upload documents"
            >
              {isUploading ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Upload className="mr-2 h-4 w-4" />}
              Upload
            </button>
          </div>
          <p className="mt-3 min-h-5 text-sm text-slate-600">
            {selectedFiles.length > 0
              ? selectedFiles.map((file) => file.name).join(", ")
              : "PDF, TXT, and MD files are supported."}
          </p>
        </form>

        <div className="min-h-0 flex-1 overflow-y-auto px-5 py-4">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-700">Documents</h2>
            <span className="text-sm text-slate-500">{documents.length}</span>
          </div>
          <div className="space-y-2">
            {documents.length === 0 ? (
              <p className="text-sm text-slate-600">Upload an insurance policy, disclosure statement, or claims guide.</p>
            ) : (
              documents.map((document) => (
                <div className="rounded border border-line bg-panel p-3" key={document.document_id}>
                  <div className="flex items-start gap-2">
                    <FileText className="mt-0.5 h-4 w-4 shrink-0 text-accent" />
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-ink" title={document.document_name}>
                        {document.document_name}
                      </p>
                      <p className="mt-1 text-xs text-slate-500">{document.chunk_count} indexed chunks</p>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </aside>
  );
}
