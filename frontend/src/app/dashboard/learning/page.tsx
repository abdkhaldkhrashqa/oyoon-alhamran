"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { supabase } from "@/lib/supabase";
import {
  getEnabledLanguages,
  getMyQuestions,
  createStudentQuestion,
  getMyQuestion,
  rateTeacherAnswer,
  closeStudentQuestion,
} from "@/lib/api";

type Language = {
  code: string;
  name: string;
};

type Question = {
  id: string;
  subject_label: string;
  language_code: string;
  body: string;
  status: "open" | "answered" | "closed";
  created_at: string;
};
type TeacherAnswer = {
  id: string;
  body: string;
  external_video_url?: string | null;
  created_at: string;
  rating_average: number | null;
  rating_count: number;
  teacher: {
    full_name: string;
  };
};

type QuestionDetail = {
  id: string;
  subject_label: string;
  language_code: string;
  body: string;
  status: "open" | "answered" | "closed";
  created_at: string;
  answers: TeacherAnswer[];
};
export default function LearningPage() {
  const router = useRouter();

  const [token, setToken] = useState("");
  const [languages, setLanguages] = useState<Language[]>([]);
  const [questions, setQuestions] = useState<Question[]>([]);
   const [selectedQuestion, setSelectedQuestion] =
      useState<QuestionDetail | null>(null);

   const [selectedRating, setSelectedRating] = useState(5);
   const [ratingComment, setRatingComment] = useState("");
   const [actionLoading, setActionLoading] = useState(false);
  const [subject, setSubject] = useState("");
  const [language, setLanguage] = useState("");
  const [body, setBody] = useState("");

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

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

        const [languageData, questionData] = await Promise.all([
          getEnabledLanguages(accessToken),
          getMyQuestions(accessToken),
        ]);

        setLanguages(languageData);
        setQuestions(questionData);
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "تعذر تحميل مساحة التعلّم."
        );
      } finally {
        setLoading(false);
      }
    }

    initialize();
  }, [router]);

  async function handleCreateQuestion(
    event: React.FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();
    setError("");
    setSuccess("");
    setSaving(true);

    try {
      await createStudentQuestion(token, {
        subject_label: subject,
        language_code: language,
        body,
      });

      const updatedQuestions = await getMyQuestions(token);
      setQuestions(updatedQuestions);

      setSubject("");
      setLanguage("");
      setBody("");
      setSuccess("تم إرسال سؤالك بنجاح.");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "تعذر إرسال السؤال."
      );
    } finally {
      setSaving(false);
    }
  }
async function handleOpenQuestion(questionId: string) {
  setError("");
  setSuccess("");
  setActionLoading(true);

  try {
    const detail = await getMyQuestion(token, questionId);
    setSelectedQuestion(detail);
  } catch (err) {
    setError(
      err instanceof Error ? err.message : "تعذر تحميل تفاصيل السؤال."
    );
  } finally {
    setActionLoading(false);
  }
}

async function handleRateAnswer(answerId: string) {
  setError("");
  setSuccess("");
  setActionLoading(true);

  try {
    await rateTeacherAnswer(
      token,
      answerId,
      selectedRating,
      ratingComment || undefined
    );

    setSuccess("تم إرسال تقييمك بنجاح.");
    setRatingComment("");

    if (selectedQuestion) {
      const detail = await getMyQuestion(token, selectedQuestion.id);
      setSelectedQuestion(detail);
    }
  } catch (err) {
    setError(
      err instanceof Error ? err.message : "تعذر إرسال التقييم."
    );
  } finally {
    setActionLoading(false);
  }
}

async function handleCloseQuestion() {
  if (!selectedQuestion) return;

  setError("");
  setSuccess("");
  setActionLoading(true);

  try {
    await closeStudentQuestion(token, selectedQuestion.id);

    const detail = await getMyQuestion(token, selectedQuestion.id);
    setSelectedQuestion(detail);

    const updatedQuestions = await getMyQuestions(token);
    setQuestions(updatedQuestions);

    setSuccess("تم إغلاق السؤال بنجاح.");
  } catch (err) {
    setError(
      err instanceof Error ? err.message : "تعذر إغلاق السؤال."
    );
  } finally {
    setActionLoading(false);
  }
}
  const statusLabels: Record<Question["status"], string> = {
    open: "بانتظار إجابة",
    answered: "تمت الإجابة",
    closed: "مغلق",
  };

  if (loading) {
    return (
      <main
        className="flex min-h-screen items-center justify-center bg-[#071426] text-[#45d6c5]"
        dir="rtl"
      >
        جارٍ تحميل مساحة التعلّم...
      </main>
    );
  }

  return (
    <main
      className="min-h-screen bg-[#071426] text-[#f5f1e8]"
      dir="rtl"
    >
      <header className="border-b border-white/10 bg-[#091a2e]/90">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-5">
          <Link
            href="/dashboard"
            className="text-2xl font-bold tracking-[0.16em] text-[#45d6c5]"
          >
            OYOON
          </Link>

          <Link
            href="/dashboard"
            className="rounded-xl border border-white/10 px-4 py-2 text-sm text-white/70 hover:text-[#45d6c5]"
          >
            العودة للوحة التحكم
          </Link>
        </div>
      </header>

      <div className="mx-auto max-w-7xl space-y-8 px-6 py-10">
        <section className="rounded-3xl border border-white/10 bg-gradient-to-l from-[#103b4b] via-[#102c42] to-[#0b1d32] p-8">
          <p className="mb-3 text-sm font-medium text-[#45d6c5]">
            OYOON LEARNING SPACE
          </p>

          <h1 className="text-3xl font-bold">
            مساحة التعلّم
          </h1>

          <p className="mt-3 max-w-2xl leading-8 text-white/60">
            اطرح أسئلتك التعليمية، تابع إجابات المعلمين،
            وطوّر معرفتك خطوة بخطوة.
          </p>
        </section>

        {error && (
          <div className="rounded-xl border border-red-400/20 bg-red-400/10 p-4 text-sm text-red-300">
            {error}
          </div>
        )}

        {success && (
          <div className="rounded-xl border border-[#35c9b8]/20 bg-[#35c9b8]/10 p-4 text-sm text-[#45d6c5]">
            {success}
          </div>
        )}

        <section className="grid gap-8 lg:grid-cols-[1fr_1fr]">
          <div className="rounded-3xl border border-white/10 bg-white/[0.035] p-7">
            <h2 className="mb-6 text-xl font-bold">
              اطرح سؤالًا جديدًا
            </h2>

            <form
              onSubmit={handleCreateQuestion}
              className="space-y-5"
            >
              <div>
                <label className="mb-2 block text-sm text-white/60">
                  موضوع السؤال
                </label>

                <input
                  required
                  maxLength={200}
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  placeholder="مثال: قواعد اللغة الإنجليزية"
                  className="w-full rounded-xl border border-white/10 bg-[#0b1d32] px-4 py-3 outline-none focus:border-[#35c9b8]"
                />
              </div>

              <div>
                <label className="mb-2 block text-sm text-white/60">
                  لغة السؤال
                </label>

                <select
                  required
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                  className="w-full rounded-xl border border-white/10 bg-[#0b1d32] px-4 py-3 outline-none focus:border-[#35c9b8]"
                >
                  <option value="">اختر اللغة</option>

                  {languages.map((item) => (
                    <option key={item.code} value={item.code}>
                      {item.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-2 block text-sm text-white/60">
                  تفاصيل السؤال
                </label>

                <textarea
                  required
                  minLength={10}
                  maxLength={4000}
                  rows={6}
                  value={body}
                  onChange={(e) => setBody(e.target.value)}
                  placeholder="اكتب سؤالك بالتفصيل..."
                  className="w-full resize-y rounded-xl border border-white/10 bg-[#0b1d32] px-4 py-3 outline-none focus:border-[#35c9b8]"
                />
              </div>

              <button
                type="submit"
                disabled={saving || !languages.length}
                className="w-full rounded-xl bg-[#35c9b8] px-6 py-3 font-bold text-[#071426] transition hover:bg-[#45d6c5] disabled:cursor-not-allowed disabled:opacity-50"
              >
                {saving ? "جارٍ إرسال السؤال..." : "إرسال السؤال"}
              </button>
            </form>
          </div>

          <div className="rounded-3xl border border-white/10 bg-white/[0.035] p-7">
            <div className="mb-6 flex items-center justify-between">
              <h2 className="text-xl font-bold">
                أسئلتي التعليمية
              </h2>

              <span className="rounded-lg bg-[#35c9b8]/10 px-3 py-2 text-sm text-[#45d6c5]">
                {questions.length} سؤال
              </span>
            </div>

            {questions.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-white/15 p-8 text-center">
                <p className="text-white/50">
                  لم تطرح أي سؤال حتى الآن.
                </p>
                <p className="mt-2 text-sm text-white/35">
                  ابدأ بطرح سؤالك الأول!
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                {questions.map((question) => (
                  <button
                    key={question.id}
                    type="button"
                    onClick={() => handleOpenQuestion(question.id)}
                    className="w-full rounded-2xl border border-white/10 bg-[#0b1d32]/70 p-5 text-right transition hover:border-[#35c9b8]/50"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <h3 className="font-bold text-[#45d6c5]">
                        {question.subject_label}
                      </h3>

                      <span className="rounded-lg bg-white/5 px-3 py-1 text-xs text-white/65">
                        {statusLabels[question.status]}
                      </span>
                    </div>

                    <p className="mt-3 text-sm leading-7 text-white/60">
                      {question.body}
                    </p>

                    <div className="mt-4 flex items-center justify-between text-xs text-white/35">
                      <span>
                        اللغة: {question.language_code}
                      </span>

                      <span>
                        {new Date(question.created_at).toLocaleDateString("ar")}
                      </span>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>
        </section>
{selectedQuestion && (
  <section className="rounded-3xl border border-[#35c9b8]/20 bg-[#0b1d32] p-7">
    <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
      <h2 className="text-2xl font-bold text-[#45d6c5]">
        {selectedQuestion.subject_label}
      </h2>

      <button
        type="button"
        onClick={() => setSelectedQuestion(null)}
        className="rounded-xl border border-white/10 px-4 py-2 text-sm text-white/60 hover:text-white"
      >
        إغلاق التفاصيل
      </button>
    </div>

    <p className="mb-6 leading-8 text-white/70">
      {selectedQuestion.body}
    </p>

    <h3 className="mb-4 text-xl font-bold">
      إجابات المعلمين
    </h3>

    {selectedQuestion.answers.length === 0 ? (
      <p className="rounded-xl bg-white/5 p-5 text-white/50">
        لم تصل إجابات من المعلمين حتى الآن.
      </p>
    ) : (
      <div className="space-y-5">
        {selectedQuestion.answers.map((answer) => (
          <div
            key={answer.id}
            className="rounded-2xl border border-white/10 bg-white/[0.035] p-5"
          >
            <p className="mb-3 font-bold text-[#45d6c5]">
              {answer.teacher?.full_name || "المعلم"}
            </p>

            <p className="leading-8 text-white/75">
              {answer.body}
            </p>

            {answer.external_video_url && (
              <a
                href={answer.external_video_url}
                target="_blank"
                rel="noopener noreferrer"
                className="mt-4 inline-block text-sm text-[#45d6c5] underline"
              >
                مشاهدة الفيديو المرفق
              </a>
            )}

            <p className="mt-4 text-sm text-white/50">
              التقييم الحالي: {answer.rating_average ?? 0} ⭐
              ({answer.rating_count} تقييم)
            </p>

            <div className="mt-5 border-t border-white/10 pt-5">
              <p className="mb-3 text-sm font-bold">
                قيّم إجابة المعلم
              </p>

              <div className="mb-4 flex gap-2" dir="ltr">
                {[1, 2, 3, 4, 5].map((star) => (
                  <button
                    key={star}
                    type="button"
                    onClick={() => setSelectedRating(star)}
                    className={`text-3xl ${
                      star <= selectedRating
                        ? "text-yellow-400"
                        : "text-white/20"
                    }`}
                  >
                    ★
                  </button>
                ))}
              </div>

              <textarea
                value={ratingComment}
                onChange={(e) => setRatingComment(e.target.value)}
                placeholder="اكتب تعليقك (اختياري)..."
                rows={3}
                className="w-full rounded-xl border border-white/10 bg-[#071426] p-3 text-white outline-none focus:border-[#35c9b8]"
              />

              <button
                type="button"
                disabled={actionLoading}
                onClick={() => handleRateAnswer(answer.id)}
                className="mt-3 rounded-xl bg-[#35c9b8] px-5 py-2 font-bold text-[#071426] disabled:opacity-50"
              >
                إرسال التقييم
              </button>
            </div>
          </div>
        ))}
      </div>
    )}

    {selectedQuestion.status !== "closed" && (
      <button
        type="button"
        disabled={actionLoading}
        onClick={handleCloseQuestion}
        className="mt-6 rounded-xl border border-red-400/30 px-5 py-3 text-sm text-red-300 hover:bg-red-400/10 disabled:opacity-50"
      >
        إغلاق السؤال
      </button>
    )}
  </section>
)}
      </div>
    </main>
  );
}