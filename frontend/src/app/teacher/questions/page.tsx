"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { supabase } from "@/lib/supabase";
import {
  getEnabledLanguages,
  getOpenTeacherQuestions,
  getMyTeacherAnswers,
  submitTeacherAnswer,
  withdrawTeacherAnswer,
  type TeacherQuestion,
  type TeacherAnswer,
} from "@/lib/api";

type Language = {
  code: string;
  name: string;
};

const answerStatusLabels: Record<TeacherAnswer["status"], string> = {
  submitted: "قيد المراجعة",
  accepted: "مقبولة",
  rejected: "مرفوضة",
  withdrawn: "مسحوبة",
};

const answerStatusStyles: Record<TeacherAnswer["status"], string> = {
  submitted: "bg-amber-400/10 text-amber-300",
  accepted: "bg-emerald-400/10 text-emerald-300",
  rejected: "bg-red-400/10 text-red-300",
  withdrawn: "bg-white/10 text-white/50",
};

export default function TeacherQuestionsPage() {
  const router = useRouter();

  const [token, setToken] = useState("");
  const [questions, setQuestions] = useState<TeacherQuestion[]>([]);
  const [answers, setAnswers] = useState<TeacherAnswer[]>([]);
  const [languages, setLanguages] = useState<Language[]>([]);
  const [selectedQuestion, setSelectedQuestion] =
    useState<TeacherQuestion | null>(null);

  const [search, setSearch] = useState("");
  const [languageFilter, setLanguageFilter] = useState("");
  const [answerFilter, setAnswerFilter] = useState("all");

  const [answerBody, setAnswerBody] = useState("");
  const [videoUrl, setVideoUrl] = useState("");

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [withdrawingId, setWithdrawingId] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const loadData = useCallback(async (accessToken: string) => {
    const [questionData, answerData, languageData] = await Promise.all([
      getOpenTeacherQuestions(accessToken),
      getMyTeacherAnswers(accessToken),
      getEnabledLanguages(accessToken),
    ]);

    setQuestions(questionData);
    setAnswers(answerData);
    setLanguages(languageData);
  }, []);

  useEffect(() => {
    async function initialize() {
      try {
        const { data, error: sessionError } =
          await supabase.auth.getSession();

        if (sessionError) throw sessionError;

        if (!data.session) {
          router.replace("/login");
          return;
        }

        const accessToken = data.session.access_token;
        setToken(accessToken);
        await loadData(accessToken);
      } catch (err) {
        setError(
          err instanceof Error ? err.message : "تعذر تحميل بيانات الأسئلة."
        );
      } finally {
        setLoading(false);
      }
    }

    initialize();
  }, [router, loadData]);

  const filteredQuestions = useMemo(() => {
    return questions.filter((question) => {
      const matchesSearch =
        !search ||
        question.subject_label.toLowerCase().includes(search.toLowerCase()) ||
        question.body.toLowerCase().includes(search.toLowerCase());

      const matchesLanguage =
        !languageFilter || question.language_code === languageFilter;

      return matchesSearch && matchesLanguage;
    });
  }, [questions, search, languageFilter]);

  const filteredAnswers = useMemo(() => {
    if (answerFilter === "all") return answers;
    return answers.filter((answer) => answer.status === answerFilter);
  }, [answers, answerFilter]);

  async function handleSubmitAnswer(
    event: React.FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();
    if (!selectedQuestion) return;

    setError("");
    setSuccess("");

    if (answerBody.trim().length < 10) {
      setError("يجب أن تحتوي الإجابة على 10 أحرف على الأقل.");
      return;
    }

    if (videoUrl.trim() && !videoUrl.trim().startsWith("https://")) {
      setError("رابط الفيديو يجب أن يبدأ بـ https://");
      return;
    }

    setSaving(true);

    try {
      await submitTeacherAnswer(token, selectedQuestion.id, {
        body: answerBody.trim(),
        external_video_url: videoUrl.trim() || null,
      });

      await loadData(token);
      setSelectedQuestion(null);
      setAnswerBody("");
      setVideoUrl("");
      setSuccess("تم إرسال إجابتك بنجاح، وهي الآن بانتظار المراجعة.");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "تعذر إرسال الإجابة."
      );
    } finally {
      setSaving(false);
    }
  }

  async function handleWithdraw(answerId: string) {
    if (!window.confirm("هل تريد سحب هذه الإجابة؟")) return;

    setError("");
    setSuccess("");
    setWithdrawingId(answerId);

    try {
      await withdrawTeacherAnswer(token, answerId);
      await loadData(token);
      setSuccess("تم سحب الإجابة بنجاح.");
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "تعذر سحب الإجابة."
      );
    } finally {
      setWithdrawingId("");
    }
  }

  if (loading) {
    return (
      <main dir="rtl" className="min-h-screen bg-[#071426] p-8 text-white">
        <div className="mx-auto max-w-6xl animate-pulse">
          <div className="mb-5 h-9 w-56 rounded-lg bg-white/10" />
          <div className="h-64 rounded-3xl bg-white/5" />
        </div>
      </main>
    );
  }

  return (
    <main
      dir="rtl"
      className="min-h-screen bg-[#071426] px-4 py-8 text-white sm:px-6 lg:px-10"
    >
      <div className="mx-auto max-w-6xl">
        <header className="mb-8 flex flex-wrap items-center justify-between gap-4">
          <div>
            <Link
              href="/teacher/dashboard"
              className="mb-3 inline-flex text-sm text-[#45d6c5] transition hover:text-white"
            >
              ← العودة إلى لوحة المعلم
            </Link>
            <h1 className="text-3xl font-bold">أسئلة الطلاب</h1>
            <p className="mt-2 text-sm text-white/50">
              استعرض الأسئلة وشارك معرفتك من خلال إجابات مفيدة.
            </p>
          </div>

          <div className="rounded-2xl border border-[#35c9b8]/20 bg-[#35c9b8]/10 px-5 py-3">
            <p className="text-xs text-white/50">الأسئلة المتاحة</p>
            <p className="mt-1 text-2xl font-bold text-[#45d6c5]">
              {questions.length}
            </p>
          </div>
        </header>

        {error && (
          <div className="mb-5 rounded-xl border border-red-400/20 bg-red-400/10 p-4 text-sm text-red-300">
            {error}
          </div>
        )}

        {success && (
          <div className="mb-5 rounded-xl border border-emerald-400/20 bg-emerald-400/10 p-4 text-sm text-emerald-300">
            {success}
          </div>
        )}

        <section className="mb-8 rounded-3xl border border-white/10 bg-[#0b1d32]/80 p-5 sm:p-7">
          <div className="mb-6">
            <h2 className="text-xl font-bold">الأسئلة المفتوحة</h2>
            <p className="mt-1 text-sm text-white/45">
              اختر سؤالاً لقراءة تفاصيله وإرسال إجابتك.
            </p>
          </div>

          <div className="mb-6 grid gap-3 md:grid-cols-[1fr_220px]">
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="ابحث في المادة أو محتوى السؤال..."
              className="min-w-0 rounded-xl border border-white/10 bg-[#071426] px-4 py-3 text-sm outline-none transition focus:border-[#35c9b8]"
            />

            <select
              value={languageFilter}
              onChange={(event) => setLanguageFilter(event.target.value)}
              className="rounded-xl border border-white/10 bg-[#071426] px-4 py-3 text-sm outline-none focus:border-[#35c9b8]"
            >
              <option value="">كل اللغات</option>
              {languages.map((language) => (
                <option key={language.code} value={language.code}>
                  {language.name}
                </option>
              ))}
            </select>
          </div>

          {filteredQuestions.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-white/10 py-12 text-center">
              <p className="text-white/60">لا توجد أسئلة مطابقة حالياً.</p>
              <p className="mt-2 text-sm text-white/35">
                يمكنك تغيير البحث أو العودة لاحقاً.
              </p>
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {filteredQuestions.map((question) => (
                <button
                  key={question.id}
                  type="button"
                  onClick={() => {
                    setSelectedQuestion(question);
                    setAnswerBody("");
                    setVideoUrl("");
                    setError("");
                    setSuccess("");
                  }}
                  className={`rounded-2xl border p-5 text-right transition duration-200 hover:-translate-y-0.5 hover:border-[#35c9b8]/50 ${
                    selectedQuestion?.id === question.id
                      ? "border-[#35c9b8]/60 bg-[#35c9b8]/10"
                      : "border-white/10 bg-[#071426]/70"
                  }`}
                >
                  <div className="mb-3 flex items-center justify-between gap-3">
                    <span className="rounded-lg bg-[#35c9b8]/10 px-3 py-1 text-xs text-[#45d6c5]">
                      {question.subject_label}
                    </span>
                    <span className="text-xs text-white/35">
                      {question.language_code}
                    </span>
                  </div>

                  <p className="line-clamp-3 text-sm leading-7 text-white/75">
                    {question.body}
                  </p>

                  <div className="mt-4 flex items-center justify-between text-xs text-white/35">
                    <span>
                      {new Date(question.created_at).toLocaleDateString("ar")}
                    </span>
                    <span className="text-[#45d6c5]">عرض السؤال ←</span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </section>

        {selectedQuestion && (
          <section className="mb-8 rounded-3xl border border-[#35c9b8]/25 bg-[#0b1d32] p-5 sm:p-7">
            <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
              <div>
                <span className="text-xs text-[#45d6c5]">تفاصيل السؤال</span>
                <h2 className="mt-1 text-xl font-bold">
                  {selectedQuestion.subject_label}
                </h2>
              </div>

              <button
                type="button"
                onClick={() => setSelectedQuestion(null)}
                className="rounded-xl border border-white/10 px-4 py-2 text-sm text-white/60 transition hover:bg-white/5"
              >
                إغلاق التفاصيل
              </button>
            </div>

            <div className="mb-6 rounded-2xl bg-[#071426] p-5">
              <p className="whitespace-pre-wrap text-sm leading-8 text-white/80">
                {selectedQuestion.body}
              </p>
              <div className="mt-4 text-xs text-white/35">
                اللغة: {selectedQuestion.language_code} ·{" "}
                {new Date(selectedQuestion.created_at).toLocaleDateString("ar")}
              </div>
            </div>

            <form onSubmit={handleSubmitAnswer} className="space-y-5">
              <div>
                <label className="mb-2 block text-sm font-semibold">
                  إجابتك
                </label>
                <textarea
                  value={answerBody}
                  onChange={(event) => setAnswerBody(event.target.value)}
                  minLength={10}
                  maxLength={8000}
                  required
                  rows={7}
                  placeholder="اكتب إجابة واضحة ومفيدة للطالب..."
                  className="w-full resize-y rounded-2xl border border-white/10 bg-[#071426] p-4 text-sm leading-7 outline-none transition focus:border-[#35c9b8]"
                />
                <p className="mt-2 text-left text-xs text-white/35">
                  {answerBody.length} / 8000
                </p>
              </div>

              <div>
                <label className="mb-2 block text-sm font-semibold">
                  رابط فيديو توضيحي (اختياري)
                </label>
                <input
                  type="url"
                  value={videoUrl}
                  onChange={(event) => setVideoUrl(event.target.value)}
                  placeholder="https://..."
                  className="w-full rounded-xl border border-white/10 bg-[#071426] px-4 py-3 text-sm outline-none transition focus:border-[#35c9b8]"
                />
                <p className="mt-2 text-xs text-white/35">
                  يجب أن يبدأ الرابط بـ https://
                </p>
              </div>

              <button
                type="submit"
                disabled={saving || answerBody.trim().length < 10}
                className="rounded-xl bg-[#35c9b8] px-7 py-3 font-bold text-[#071426] transition hover:bg-[#55dfcf] disabled:cursor-not-allowed disabled:opacity-40"
              >
                {saving ? "جارٍ إرسال الإجابة..." : "إرسال الإجابة"}
              </button>
            </form>
          </section>
        )}

        <section className="rounded-3xl border border-white/10 bg-[#0b1d32]/80 p-5 sm:p-7">
          <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-xl font-bold">إجاباتي</h2>
              <p className="mt-1 text-sm text-white/45">
                تابع حالة الإجابات التي أرسلتها.
              </p>
            </div>

            <span className="rounded-xl bg-white/5 px-4 py-2 text-sm text-white/60">
              {answers.length} إجابة
            </span>
          </div>

          <div className="mb-5 flex flex-wrap gap-2">
            {[
              ["all", "الكل"],
              ["submitted", "قيد المراجعة"],
              ["accepted", "مقبولة"],
              ["rejected", "مرفوضة"],
              ["withdrawn", "مسحوبة"],
            ].map(([value, label]) => (
              <button
                key={value}
                type="button"
                onClick={() => setAnswerFilter(value)}
                className={`rounded-xl px-4 py-2 text-xs transition ${
                  answerFilter === value
                    ? "bg-[#35c9b8] font-bold text-[#071426]"
                    : "bg-white/5 text-white/55 hover:bg-white/10"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          {filteredAnswers.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-white/10 py-10 text-center text-sm text-white/40">
              لا توجد إجابات في هذه الفئة حتى الآن.
            </div>
          ) : (
            <div className="space-y-3">
              {filteredAnswers.map((answer) => (
                <article
                  key={answer.id}
                  className="rounded-2xl border border-white/10 bg-[#071426]/70 p-5"
                >
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
                    <span
                      className={`rounded-lg px-3 py-1 text-xs ${
                        answerStatusStyles[answer.status]
                      }`}
                    >
                      {answerStatusLabels[answer.status]}
                    </span>
                    <span className="text-xs text-white/35">
                      {new Date(answer.created_at).toLocaleDateString("ar")}
                    </span>
                  </div>

                  <p className="whitespace-pre-wrap text-sm leading-7 text-white/70">
                    {answer.body}
                  </p>

                  {answer.external_video_url && (
                    <a
                      href={answer.external_video_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="mt-3 inline-block text-xs text-[#45d6c5] underline"
                    >
                      مشاهدة الفيديو المرفق
                    </a>
                  )}

                  {answer.review_note && (
                    <div className="mt-4 rounded-xl bg-white/5 p-3 text-sm text-white/60">
                      ملاحظة المراجعة: {answer.review_note}
                    </div>
                  )}

                  {answer.status === "submitted" && (
                    <button
                      type="button"
                      disabled={withdrawingId === answer.id}
                      onClick={() => handleWithdraw(answer.id)}
                      className="mt-4 rounded-lg border border-red-400/20 px-4 py-2 text-xs text-red-300 transition hover:bg-red-400/10 disabled:opacity-40"
                    >
                      {withdrawingId === answer.id
                        ? "جارٍ السحب..."
                        : "سحب الإجابة"}
                    </button>
                  )}
                </article>
              ))}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
