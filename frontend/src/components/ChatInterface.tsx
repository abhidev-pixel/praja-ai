"use client";

import { useEffect, useId, useRef, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  BookOpen,
  Check,
  Copy,
  FileWarning,
  Info,
  Loader2,
  PhoneCall,
  Plus,
  Scale,
  Send,
  ShieldCheck,
  ThumbsDown,
  ThumbsUp,
} from "lucide-react";
import { askQuestion, fetchSources, submitFeedback } from "@/lib/api";
import type { ChatResponse, SourcesListResponse } from "@/types/api";
import { SourceCard } from "@/components/SourceCard";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  response?: ChatResponse;
  error?: string;
}

const EXAMPLE_QUESTIONS = [
  "Can police arrest me without explaining the reason?",
  "What are my rights during police questioning?",
  "Can police search my vehicle?",
  "What should I do if someone threatens me?",
  "How can I file a complaint against police misconduct?",
];

const FEATURED_TOPICS = [
  {
    title: "Police Duties & Citizen Rights",
    description:
      "Understand what police officers are required to do and citizens' rights at police stations.",
    prompt: "What are the general duties of the Kerala Police?",
  },
  {
    title: "Arrest & Custody Safeguards",
    description:
      "Learn about lawful arrest procedures, custody rights, and basic protections.",
    prompt: "Can police arrest me without explaining the reason?",
  },
  {
    title: "Complaints Against Misconduct",
    description:
      "How citizens can report police misconduct or seek accountability.",
    prompt: "How can I file a complaint against police misconduct?",
  },
  {
    title: "Public Order & Traffic",
    description:
      "Rules around public places, vehicle checks, and lawful police directions.",
    prompt: "Can police search my vehicle?",
  },
];

export function ChatInterface() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [feedbackGiven, setFeedbackGiven] = useState<Record<string, boolean>>({});
  const [sourcesInfo, setSourcesInfo] = useState<SourcesListResponse | null>(null);

  const inputId = useId();
  const helpTextId = useId();
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    fetchSources()
      .then(setSourcesInfo)
      .catch(() => {
        // Non-blocking: sources panel shows a fallback message if backend is offline
      });
  }, []);

  useEffect(() => {
    if (messages.length > 0) {
      messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, isLoading]);

  async function handleSend(questionText?: string) {
    const query = (questionText ?? input).trim();
    if (query.length < 3 || isLoading) return;

    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: query,
    };

    setMessages((prev) => [...prev, userMsg]);
    if (!questionText) setInput("");
    setIsLoading(true);

    try {
      const data = await askQuestion(query);
      const assistantMsg: ChatMessage = {
        id: `assistant-${Date.now()}`,
        role: "assistant",
        content: data.answer,
        response: data,
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      const message =
        err instanceof Error
          ? err.message
          : "Unable to reach the Praja AI backend right now.";
      const errorMsg: ChatMessage = {
        id: `error-${Date.now()}`,
        role: "assistant",
        content: "",
        error: message,
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setIsLoading(false);
    }
  }

  function handleNewConversation() {
    setMessages([]);
    setInput("");
    setFeedbackGiven({});
    textareaRef.current?.focus();
  }

  async function handleCopy(id: string, text: string) {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 2000);
    } catch {
      // Clipboard API unavailable
    }
  }

  async function handleFeedback(
    messageId: string,
    helpful: boolean,
    sectionRefs: string[]
  ) {
    if (feedbackGiven[messageId] !== undefined) return;
    setFeedbackGiven((prev) => ({ ...prev, [messageId]: helpful }));
    try {
      await submitFeedback(helpful, sectionRefs);
    } catch {
      // Non-blocking feedback submission
    }
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.nativeEvent.isComposing) return;
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  const hasConversation = messages.length > 0;

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900">
      {/* Header */}
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur-xs">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-slate-900 text-white shadow-xs">
              <Scale className="h-5 w-5 text-blue-300" aria-hidden="true" />
            </div>
            <div>
              <span className="text-lg font-bold tracking-tight text-slate-900">
                PRAJA AI
              </span>
              <p className="text-xs text-slate-600">
                Know Your Rights. Understand Your Law.
              </p>
            </div>
          </div>

          <nav aria-label="Primary" className="flex items-center gap-2 sm:gap-3">
            <a
              href="#sources-about"
              className="hidden rounded-lg px-3 py-2 text-sm font-medium text-slate-600 transition-colors hover:bg-slate-100 hover:text-slate-900 sm:inline-block"
            >
              Sources &amp; Privacy
            </a>
            {hasConversation && (
              <button
                type="button"
                onClick={handleNewConversation}
                className="inline-flex min-h-10 items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-800 shadow-xs transition-colors hover:bg-slate-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
              >
                <Plus className="h-4 w-4" aria-hidden="true" />
                New Conversation
              </button>
            )}
          </nav>
        </div>
      </header>

      {/* Main Content */}
      <main id="main-content" className="mx-auto flex w-full max-w-5xl flex-1 flex-col px-4 py-6 sm:px-6">
        {/* Emergency & Educational Banner */}
        <div
          role="note"
          className="mb-6 flex flex-col gap-2 rounded-xl border border-blue-200 bg-blue-50/80 px-4 py-3 text-xs text-slate-700 sm:flex-row sm:items-center sm:justify-between"
        >
          <div className="flex items-start gap-2">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue-700" aria-hidden="true" />
            <span>
              <strong>Educational Assistant Only:</strong> Praja AI explains laws in
              simple English and is not a lawyer or legal advice.
            </span>
          </div>
          <div className="flex shrink-0 items-center gap-1.5 font-semibold text-slate-900">
            <PhoneCall className="h-3.5 w-3.5 text-blue-700" aria-hidden="true" />
            <span>India Emergency: 112 / Police: 100</span>
          </div>
        </div>

        {/* Hero (shown before first message) */}
        {!hasConversation && (
          <section className="mb-8 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8">
            <div className="max-w-3xl">
              <div className="mb-3 inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-800">
                <ShieldCheck className="h-3.5 w-3.5 text-blue-700" aria-hidden="true" />
                Indian Citizen Legal Awareness MVP
              </div>
              <h1 className="text-2xl font-bold tracking-tight text-slate-950 sm:text-4xl">
                Understand your rights and Indian law in plain language.
              </h1>
              <p className="mt-3 text-base leading-relaxed text-slate-600">
                Ask questions about police powers, citizen rights, arrest safeguards,
                and complaint procedures. Every answer is grounded in retrieved legal
                sections with transparent citations and verification notices.
              </p>
            </div>
          </section>
        )}

        {/* Chat Thread */}
        {hasConversation && (
          <section
            aria-label="Conversation"
            aria-live="polite"
            className="mb-6 flex-1 space-y-6"
          >
            {messages.map((msg) =>
              msg.role === "user" ? (
                <div key={msg.id} className="flex justify-end">
                  <div className="max-w-2xl rounded-2xl rounded-br-sm bg-slate-900 px-4 py-3 text-sm leading-relaxed text-white shadow-xs sm:text-base">
                    {msg.content}
                  </div>
                </div>
              ) : msg.error ? (
                <div
                  key={msg.id}
                  role="alert"
                  className="flex items-start gap-3 rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-900"
                >
                  <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-red-600" aria-hidden="true" />
                  <div>
                    <p className="font-semibold">Unable to get a response</p>
                    <p className="mt-1 text-red-800">{msg.error}</p>
                  </div>
                </div>
              ) : (
                <article
                  key={msg.id}
                  className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6"
                >
                  <div className="mb-3 flex items-center justify-between gap-2 border-b border-slate-100 pb-3">
                    <div className="flex items-center gap-2">
                      <Scale className="h-4 w-4 text-blue-700" aria-hidden="true" />
                      <span className="text-sm font-semibold text-slate-900">
                        Praja AI Explanation
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleCopy(msg.id, msg.content)}
                      className="inline-flex min-h-8 items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs font-medium text-slate-600 transition-colors hover:bg-slate-100 hover:text-slate-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
                    >
                      {copiedId === msg.id ? (
                        <>
                          <Check className="h-3.5 w-3.5 text-emerald-600" aria-hidden="true" />
                          Copied
                        </>
                      ) : (
                        <>
                          <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                          Copy answer
                        </>
                      )}
                    </button>
                  </div>

                  {/* Answer body */}
                  <div className="whitespace-pre-line text-sm leading-relaxed text-slate-800 sm:text-base">
                    {msg.content}
                  </div>

                  {/* Verification Warnings */}
                  {msg.response && msg.response.verification_warnings.length > 0 && (
                    <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50/80 p-3.5 text-xs text-amber-950">
                      <div className="flex items-center gap-1.5 font-semibold">
                        <FileWarning className="h-4 w-4 text-amber-700" aria-hidden="true" />
                        Source Verification Notice
                      </div>
                      <ul className="mt-1.5 list-disc space-y-1 pl-5 text-amber-900">
                        {msg.response.verification_warnings.map((warn, i) => (
                          <li key={i}>{warn}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Retrieved Legal Sources */}
                  {msg.response && msg.response.sources.length > 0 && (
                    <div className="mt-5">
                      <h2 className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
                        Retrieved Legal Sources ({msg.response.sources.length})
                      </h2>
                      <div className="space-y-2.5">
                        {msg.response.sources.map((src) => (
                          <SourceCard key={src.document_id} source={src} />
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Disclaimer & Feedback */}
                  {msg.response && (
                    <div className="mt-5 flex flex-col gap-3 border-t border-slate-100 pt-3 text-xs text-slate-500 sm:flex-row sm:items-center sm:justify-between">
                      <p className="max-w-2xl leading-relaxed">
                        {msg.response.disclaimer}
                      </p>
                      <div className="flex shrink-0 items-center gap-2">
                        <span>Helpful?</span>
                        <button
                          type="button"
                          aria-label="Mark answer as helpful"
                          aria-pressed={feedbackGiven[msg.id] === true}
                          onClick={() =>
                            handleFeedback(
                              msg.id,
                              true,
                              msg.response?.section_references ?? []
                            )
                          }
                          className={`rounded-lg p-1.5 transition-colors ${
                            feedbackGiven[msg.id] === true
                              ? "bg-blue-100 text-blue-800"
                              : "hover:bg-slate-100 text-slate-500"
                          }`}
                        >
                          <ThumbsUp className="h-4 w-4" aria-hidden="true" />
                        </button>
                        <button
                          type="button"
                          aria-label="Mark answer as not helpful"
                          aria-pressed={feedbackGiven[msg.id] === false}
                          onClick={() =>
                            handleFeedback(
                              msg.id,
                              false,
                              msg.response?.section_references ?? []
                            )
                          }
                          className={`rounded-lg p-1.5 transition-colors ${
                            feedbackGiven[msg.id] === false
                              ? "bg-slate-200 text-slate-900"
                              : "hover:bg-slate-100 text-slate-500"
                          }`}
                        >
                          <ThumbsDown className="h-4 w-4" aria-hidden="true" />
                        </button>
                      </div>
                    </div>
                  )}
                </article>
              )
            )}

            {isLoading && (
              <div
                role="status"
                className="flex items-center gap-3 rounded-2xl border border-slate-200 bg-white p-4 text-sm text-slate-600 shadow-xs"
              >
                <Loader2 className="h-5 w-5 animate-spin text-blue-700" aria-hidden="true" />
                <span>Searching legal sections and preparing a grounded explanation...</span>
              </div>
            )}
            <div ref={messagesEndRef} />
          </section>
        )}

        {/* Chat Input Form */}
        <section aria-label="Ask a legal question" className="mb-8">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="rounded-2xl border border-slate-300 bg-white p-3 shadow-sm focus-within:border-blue-600 focus-within:ring-2 focus-within:ring-blue-100"
          >
            <label htmlFor={inputId} className="sr-only">
              Ask a legal question in plain English
            </label>
            <textarea
              ref={textareaRef}
              id={inputId}
              rows={2}
              maxLength={1000}
              enterKeyHint="send"
              aria-describedby={helpTextId}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask a legal question (e.g., What are my rights at a police station?)"
              className="w-full resize-y bg-transparent px-2 py-1.5 text-base text-slate-900 placeholder:text-slate-400 focus:outline-none"
            />
            <div className="mt-2 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2">
              <p id={helpTextId} className="text-xs text-slate-500">
                Do not enter Aadhaar numbers, passwords, or private personal details.
              </p>
              <button
                type="submit"
                disabled={isLoading || input.trim().length < 3}
                className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-blue-900 disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
              >
                {isLoading ? (
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                ) : (
                  <Send className="h-4 w-4" aria-hidden="true" />
                )}
                Ask Praja AI
              </button>
            </div>
          </form>
        </section>

        {/* Example Questions & Featured Topics (shown on homepage) */}
        {!hasConversation && (
          <>
            <section className="mb-10" aria-labelledby="examples-heading">
              <h2
                id="examples-heading"
                className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-500"
              >
                Example Questions
              </h2>
              <div className="flex flex-wrap gap-2.5">
                {EXAMPLE_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => handleSend(q)}
                    className="min-h-10 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-left text-sm text-slate-700 shadow-2xs transition-colors hover:border-blue-300 hover:bg-blue-50/50 hover:text-slate-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </section>

            <section className="mb-10" aria-labelledby="topics-heading">
              <h2
                id="topics-heading"
                className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-500"
              >
                Featured Legal Topics
              </h2>
              <div className="grid gap-4 sm:grid-cols-2">
                {FEATURED_TOPICS.map((topic) => (
                  <button
                    key={topic.title}
                    type="button"
                    onClick={() => handleSend(topic.prompt)}
                    className="flex flex-col items-start rounded-2xl border border-slate-200 bg-white p-5 text-left shadow-2xs transition-all hover:border-blue-300 hover:shadow-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600"
                  >
                    <div className="mb-2 flex items-center gap-2 text-slate-900">
                      <BookOpen className="h-4 w-4 text-blue-700" aria-hidden="true" />
                      <h3 className="text-base font-semibold">{topic.title}</h3>
                    </div>
                    <p className="text-sm leading-relaxed text-slate-600">
                      {topic.description}
                    </p>
                  </button>
                ))}
              </div>
            </section>
          </>
        )}

        {/* Sources, About & Privacy */}
        <section
          id="sources-about"
          className="mt-auto rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs"
          aria-labelledby="sources-heading"
        >
          <div className="grid gap-6 md:grid-cols-2">
            <div>
              <h2 id="sources-heading" className="text-base font-semibold text-slate-900">
                Knowledge Base &amp; Verification Status
              </h2>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">
                Praja AI retrieves answers directly from indexed statutory sections
                rather than guessing from memory.
              </p>

              {sourcesInfo && sourcesInfo.acts.length > 0 ? (
                <ul className="mt-3 space-y-2">
                  {sourcesInfo.acts.map((act) => (
                    <li
                      key={act.act_name}
                      className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold text-slate-900">
                          {act.act_name} {act.act_number ? `(${act.act_number})` : ""}
                        </span>
                        <span className="rounded-md bg-white px-2 py-0.5 font-medium text-slate-700 ring-1 ring-slate-200">
                          {act.section_count} sections indexed
                        </span>
                      </div>
                      <p className="mt-1.5 inline-flex items-center gap-1 text-amber-800">
                        <AlertTriangle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                        {act.translation_status.replaceAll("_", " ")} ·{" "}
                        {act.verification_status.replaceAll("_", " ")}
                      </p>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-3 text-xs text-slate-500">
                  Initial dataset: Kerala Police Act, 2011 (131 sections, unofficial
                  working transcription requiring legal verification).
                </p>
              )}
            </div>

            <div>
              <h2 className="text-base font-semibold text-slate-900">
                Privacy &amp; Legal Disclaimer
              </h2>
              <ul className="mt-2 space-y-2 text-sm leading-relaxed text-slate-600">
                <li>
                  • <strong>No account required:</strong> Use Praja AI without
                  registration or personal identifiers.
                </li>
                <li>
                  • <strong>No permanent chat logs:</strong> Questions are processed
                  to retrieve legal sections and are not stored permanently.
                </li>
                <li>
                  • <strong>Not legal advice:</strong> Always consult a qualified
                  advocate or Legal Services Authority for legal representation.
                </li>
              </ul>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200 bg-white py-4 text-center text-xs text-slate-500">
        PRAJA AI — Educational Indian Citizen Legal Information Platform
      </footer>
    </div>
  );
}
