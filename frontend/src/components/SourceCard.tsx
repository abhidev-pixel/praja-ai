"use client";

import { AlertTriangle, BookOpen, ChevronDown, FileText } from "lucide-react";
import type { SourceReference } from "@/types/api";

interface SourceCardProps {
  source: SourceReference;
}

export function SourceCard({ source }: SourceCardProps) {
  const isUnverified =
    source.verification_status === "requires_legal_verification" ||
    source.translation_status === "unofficial_working_transcription";

  const pageLabel =
    source.pdf_start_page !== null
      ? source.pdf_end_page && source.pdf_end_page !== source.pdf_start_page
        ? `PDF pp. ${source.pdf_start_page}–${source.pdf_end_page}`
        : `PDF p. ${source.pdf_start_page}`
      : "Page N/A";

  return (
    <details className="group rounded-xl border border-slate-200 bg-white shadow-xs transition-colors open:border-blue-200 open:bg-slate-50/60">
      <summary className="flex cursor-pointer list-none items-start justify-between gap-3 px-4 py-3 text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600">
        <div className="flex min-w-0 flex-1 items-start gap-2.5">
          <ChevronDown
            className="mt-0.5 h-4 w-4 shrink-0 -rotate-90 text-slate-500 transition-transform duration-200 group-open:rotate-0"
            aria-hidden="true"
          />
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-semibold uppercase tracking-wide text-blue-800">
                {source.act_name}
              </span>
              {source.section_number !== null && (
                <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
                  Section {source.section_number}
                </span>
              )}
              <span className="text-xs text-slate-500">{pageLabel}</span>
            </div>
            <p className="mt-1 text-sm font-medium text-slate-900">
              {source.section_title}
            </p>
          </div>
        </div>

        <div className="flex shrink-0 flex-col items-end gap-1">
          {isUnverified && (
            <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-[11px] font-medium text-amber-800 ring-1 ring-amber-200">
              <AlertTriangle className="h-3 w-3" aria-hidden="true" />
              Unverified Transcription
            </span>
          )}
          <span className="text-[11px] text-slate-500">
            Match {Math.round(source.similarity_score * 100)}%
          </span>
        </div>
      </summary>

      <div className="border-t border-slate-200/80 px-4 py-3 text-sm text-slate-700">
        <div className="mb-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500">
          {source.chapter && (
            <span className="inline-flex items-center gap-1">
              <BookOpen className="h-3.5 w-3.5" aria-hidden="true" />
              Chapter {source.chapter}
            </span>
          )}
          {source.gazette_start_page !== null && (
            <span>Gazette p. {source.gazette_start_page}</span>
          )}
          {source.source_file && (
            <span className="inline-flex items-center gap-1">
              <FileText className="h-3.5 w-3.5" aria-hidden="true" />
              {source.source_file}
            </span>
          )}
        </div>

        <p className="whitespace-pre-line rounded-lg bg-white p-3 text-xs leading-relaxed text-slate-700 ring-1 ring-slate-200/80">
          {source.excerpt}
        </p>

        <p className="mt-2 text-xs text-amber-800">
          Status: {source.translation_status.replaceAll("_", " ")} ·{" "}
          {source.verification_status.replaceAll("_", " ")}
        </p>
      </div>
    </details>
  );
}
