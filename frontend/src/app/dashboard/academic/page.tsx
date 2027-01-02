"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { supabase } from "@/lib/supabase";
import {
  getAcademicCurricula,
  getAcademicGrades,
  getAcademicTracks,
  getAcademicSubjects,
  getMyAcademicProfile,
  saveMyAcademicProfile,
  type AcademicCurriculum,
  type AcademicGrade,
  type AcademicTrack,
  type AcademicSubject,
  type AcademicProfile,
} from "@/lib/api";

export default function AcademicPage() {
  const router = useRouter();

  const [token, setToken] = useState("");
  const [curricula, setCurricula] = useState<AcademicCurriculum[]>([]);
  const [grades, setGrades] = useState<AcademicGrade[]>([]);
  const [tracks, setTracks] = useState<AcademicTrack[]>([]);
  const [subjects, setSubjects] = useState<AcademicSubject[]>([]);
  const [profile, setProfile] = useState<AcademicProfile | null>(null);

  const [curriculumId, setCurriculumId] = useState("");
  const [gradeId, setGradeId] = useState("");
  const [trackId, setTrackId] = useState("");
  const [dateOfBirth, setDateOfBirth] = useState("");
  const [city, setCity] = useState("");
  const [selectedIds, setSelectedIds] = useState<string[]>([]);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const selectedGrade = grades.find((item) => item.id === gradeId);
  const selectedTrack = tracks.find((item) => item.id === trackId);
  const isGrade12 = selectedGrade?.code === "GRADE_12";

  const requiredSubjects = useMemo(
    () => subjects.filter((item) => item.exam_type === "required"),
    [subjects]
  );

  const choiceGroups = useMemo(() => {
    const groups = new Map<string, AcademicSubject[]>();

    subjects
      .filter((item) => item.exam_type === "choice" && item.exam_group_id)
      .forEach((item) => {
        const key = item.exam_group_id!;
        groups.set(key, [...(groups.get(key) ?? []), item]);
      });

    return [...groups.entries()];
  }, [subjects]);

  const commonSubjects = subjects.filter(
    (item) => !item.exam_type
  );

  const loadSubjects = useCallback(
    async (
      accessToken: string,
      selectedGradeId: string,
      selectedTrackId?: string,
      savedIds: string[] = []
    ) => {
      const result = await getAcademicSubjects(
        accessToken,
        selectedGradeId,
        selectedTrackId || undefined
      );

      setSubjects(result);

      const requiredIds = result
        .filter((item) => item.exam_type === "required")
        .map((item) => item.grade_subject_id);

      const validSaved = savedIds.filter((id) =>
        result.some((item) => item.grade_subject_id === id)
      );

      const next = new Set([...validSaved, ...requiredIds]);

      const groups = new Map<string, AcademicSubject[]>();
      result
        .filter((item) => item.exam_type === "choice" && item.exam_group_id)
        .forEach((item) => {
          const key = item.exam_group_id!;
          groups.set(key, [...(groups.get(key) ?? []), item]);
        });

      groups.forEach((items) => {
        const count = items[0]?.exam_group_selection_count ?? 1;
        const selected = items.filter((item) =>
          next.has(item.grade_subject_id)
        );

        if (selected.length > count) {
          selected.slice(count).forEach((item) =>
            next.delete(item.grade_subject_id)
          );
        }

        if (selected.length < count) {
          items
            .filter((item) => !next.has(item.grade_subject_id))
            .slice(0, count - selected.length)
            .forEach((item) => next.add(item.grade_subject_id));
        }
      });

      setSelectedIds([...next]);
    },
    []
  );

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

        const [curriculumData, savedProfile] = await Promise.all([
          getAcademicCurricula(accessToken, "JO"),
          getMyAcademicProfile(accessToken),
        ]);

        setCurricula(curriculumData);
        setProfile(savedProfile);

        if (savedProfile) {
          setDateOfBirth(savedProfile.date_of_birth ?? "");
          setCity(savedProfile.city ?? "");
          setCurriculumId(savedProfile.curriculum_id ?? "");
          setGradeId(savedProfile.grade_id ?? "");
          setTrackId(savedProfile.track_id ?? "");

          if (savedProfile.curriculum_id) {
            const gradeData = await getAcademicGrades(
              accessToken,
              savedProfile.curriculum_id
            );
            setGrades(gradeData);

            if (savedProfile.grade_id) {
              const trackData = await getAcademicTracks(
                accessToken,
                savedProfile.grade_id
              );
              setTracks(trackData);

              await loadSubjects(
                accessToken,
                savedProfile.grade_id,
                savedProfile.track_id ?? undefined,
                savedProfile.grade_subject_ids
              );
            }
          }
        }
      } catch (err) {
        setError(
          err instanceof Error ? err.message : "تعذر تحميل الملف الأكاديمي."
        );
      } finally {
        setLoading(false);
      }
    }

    initialize();
  }, [router, loadSubjects]);

  async function handleCurriculumChange(value: string) {
    setCurriculumId(value);
    setGradeId("");
    setTrackId("");
    setGrades([]);
    setTracks([]);
    setSubjects([]);
    setSelectedIds([]);
    setError("");
    setSuccess("");

    if (!value || !token) return;

    try {
      setGrades(await getAcademicGrades(token, value));
    } catch (err) {
      setError(err instanceof Error ? err.message : "تعذر تحميل الصفوف.");
    }
  }

  async function handleGradeChange(value: string) {
    setGradeId(value);
    setTrackId("");
    setTracks([]);
    setSubjects([]);
    setSelectedIds([]);
    setError("");
    setSuccess("");

    if (!value || !token) return;

    try {
      const result = await getAcademicTracks(token, value);
      setTracks(result);

      if (result.length === 1) {
        setTrackId(result[0].id);
        await loadSubjects(token, value, result[0].id);
      } else if (result.length === 0) {
        await loadSubjects(token, value);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "تعذر تحميل المسارات.");
    }
  }

  async function handleTrackChange(value: string) {
    setTrackId(value);
    setSubjects([]);
    setSelectedIds([]);
    setError("");
    setSuccess("");

    if (!value || !token || !gradeId) return;

    try {
      await loadSubjects(token, gradeId, value);
    } catch (err) {
      setError(err instanceof Error ? err.message : "تعذر تحميل المواد.");
    }
  }

  function toggleSubject(subject: AcademicSubject) {
    if (subject.exam_type === "required") return;

    const id = subject.grade_subject_id;

    setSelectedIds((current) => {
      const next = new Set(current);

      if (next.has(id)) {
        next.delete(id);
      } else if (subject.exam_type === "choice" && subject.exam_group_id) {
        const group = subjects.filter(
          (item) => item.exam_group_id === subject.exam_group_id
        );
        const limit = subject.exam_group_selection_count ?? 1;
        const selectedInGroup = group.filter((item) =>
          next.has(item.grade_subject_id)
        );

        if (selectedInGroup.length >= limit) {
          return current;
        }

        next.add(id);
      } else {
        next.add(id);
      }

      return [...next];
    });
  }

  async function handleSave() {
    setError("");
    setSuccess("");

    if (!curriculumId || !gradeId) {
      setError("يرجى اختيار المنهاج والصف.");
      return;
    }

    if (tracks.length > 0 && !trackId) {
      setError("يرجى اختيار المسار أو الحقل الأكاديمي.");
      return;
    }

    for (const [groupId, items] of choiceGroups) {
      const limit = items[0]?.exam_group_selection_count ?? 1;
      const count = items.filter((item) =>
        selectedIds.includes(item.grade_subject_id)
      ).length;

      if (count !== limit) {
        setError(`يرجى اختيار ${limit} من المواد الاختيارية في كل مجموعة.`);
        return;
      }
      void groupId;
    }

    const missingRequired = requiredSubjects.some(
      (item) => !selectedIds.includes(item.grade_subject_id)
    );

    if (missingRequired) {
      setError("المواد الإجبارية يجب أن تبقى محددة.");
      return;
    }

    try {
      setSaving(true);

      const saved = await saveMyAcademicProfile(token, {
        date_of_birth: dateOfBirth || null,
        country_code: "JO",
        city: city.trim() || null,
        curriculum_id: curriculumId,
        grade_id: gradeId,
        track_id: trackId || null,
        academic_year: "2027/2028",
        grade_subject_ids: selectedIds,
      });

      setProfile(saved);
      setSuccess("تم حفظ ملفك الأكاديمي بنجاح.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "تعذر حفظ الملف الأكاديمي.");
    } finally {
      setSaving(false);
    }
  }

  function subjectCard(subject: AcademicSubject, locked = false) {
    const checked = selectedIds.includes(subject.grade_subject_id);

    return (
      <label
        key={subject.grade_subject_id}
        className={`flex cursor-pointer items-center gap-3 rounded-xl border p-3 transition ${
          checked
            ? "border-[#35c9b8]/60 bg-[#35c9b8]/10"
            : "border-white/10 bg-white/[0.03] hover:border-white/20"
        } ${locked ? "cursor-not-allowed" : ""}`}
      >
        <input
          type="checkbox"
          checked={checked}
          disabled={locked}
          onChange={() => toggleSubject(subject)}
          className="h-4 w-4 accent-[#35c9b8]"
        />
        <span className="text-sm text-white">{subject.name_ar}</span>
        {locked && (
          <span className="mr-auto text-xs text-[#45d6c5]">إجباري</span>
        )}
      </label>
    );
  }

  if (loading) {
    return (
      <main
        dir="rtl"
        className="flex min-h-screen items-center justify-center bg-[#071426] text-[#45d6c5]"
      >
        جارٍ تحميل الملف الأكاديمي...
      </main>
    );
  }

  return (
    <main
      dir="rtl"
      className="min-h-screen bg-[#071426] px-4 py-8 text-white sm:px-8"
    >
      <div className="mx-auto max-w-5xl">
        <header className="mb-8 flex flex-wrap items-center justify-between gap-4">
          <div>
            <Link
              href="/dashboard"
              className="mb-3 inline-block text-sm text-[#45d6c5] transition hover:text-white"
            >
              ← العودة إلى لوحة التحكم
            </Link>
            <h1 className="text-3xl font-bold">الملف الأكاديمي</h1>
            <p className="mt-2 text-sm text-white/55">
              عرّفنا بمرحلتك الدراسية لنجهّز لك تجربة تعلم تناسب موادك.
            </p>
          </div>
          <div className="rounded-2xl border border-[#35c9b8]/20 bg-[#35c9b8]/10 px-5 py-3 text-sm text-[#45d6c5]">
            OYOON · 2027/2028
          </div>
        </header>

        {error && (
          <div className="mb-5 rounded-xl border border-red-400/30 bg-red-400/10 p-4 text-sm text-red-200">
            {error}
          </div>
        )}

        {success && (
          <div className="mb-5 rounded-xl border border-[#35c9b8]/30 bg-[#35c9b8]/10 p-4 text-sm text-[#45d6c5]">
            {success}
          </div>
        )}

        <section className="space-y-6 rounded-3xl border border-white/10 bg-[#0c1d32] p-5 shadow-2xl sm:p-8">
          <div>
            <h2 className="mb-4 text-lg font-semibold">المعلومات الشخصية</h2>
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="space-y-2 text-sm text-white/70">
                <span>تاريخ الميلاد</span>
                <input
                  type="date"
                  value={dateOfBirth}
                  onChange={(event) => setDateOfBirth(event.target.value)}
                  className="w-full rounded-xl border border-white/10 bg-[#071426] px-4 py-3 text-white outline-none transition focus:border-[#35c9b8]"
                />
              </label>
              <label className="space-y-2 text-sm text-white/70">
                <span>المدينة</span>
                <input
                  type="text"
                  value={city}
                  onChange={(event) => setCity(event.target.value)}
                  placeholder="مثال: عمّان"
                  className="w-full rounded-xl border border-white/10 bg-[#071426] px-4 py-3 text-white outline-none transition placeholder:text-white/25 focus:border-[#35c9b8]"
                />
              </label>
            </div>
          </div>

          <div className="border-t border-white/10 pt-6">
            <h2 className="mb-4 text-lg font-semibold">المرحلة الدراسية</h2>
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="space-y-2 text-sm text-white/70">
                <span>المنهاج</span>
                <select
                  value={curriculumId}
                  onChange={(event) => handleCurriculumChange(event.target.value)}
                  className="w-full rounded-xl border border-white/10 bg-[#071426] px-4 py-3 text-white outline-none focus:border-[#35c9b8]"
                >
                  <option value="">اختر المنهاج</option>
                  {curricula.map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.name_ar}
                    </option>
                  ))}
                </select>
              </label>

              <label className="space-y-2 text-sm text-white/70">
                <span>الصف الدراسي</span>
                <select
                  value={gradeId}
                  disabled={!curriculumId}
                  onChange={(event) => handleGradeChange(event.target.value)}
                  className="w-full rounded-xl border border-white/10 bg-[#071426] px-4 py-3 text-white outline-none focus:border-[#35c9b8] disabled:opacity-40"
                >
                  <option value="">اختر الصف</option>
                  {grades.map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.name_ar}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          </div>

          {tracks.length > 0 && (
            <div className="border-t border-white/10 pt-6">
              <h2 className="mb-4 text-lg font-semibold">
                {isGrade12 ? "الحقل الأكاديمي" : "المسار الدراسي"}
              </h2>
              <div className="grid gap-3 sm:grid-cols-2">
                {tracks.map((track) => (
                  <button
                    type="button"
                    key={track.id}
                    onClick={() => handleTrackChange(track.id)}
                    className={`rounded-xl border p-4 text-right transition ${
                      trackId === track.id
                        ? "border-[#35c9b8] bg-[#35c9b8]/10 text-[#45d6c5]"
                        : "border-white/10 bg-[#071426] text-white/80 hover:border-white/25"
                    }`}
                  >
                    <span className="font-medium">{track.name_ar}</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {subjects.length > 0 && (
            <div className="border-t border-white/10 pt-6">
              <div className="mb-4">
                <h2 className="text-lg font-semibold">المواد الدراسية</h2>
                <p className="mt-1 text-sm text-white/50">
                  حدّد المواد التي تدرسها. يمكنك تعديل اختياراتك لاحقاً.
                </p>
              </div>

              {requiredSubjects.length > 0 && (
                <div className="mb-6">
                  <h3 className="mb-3 text-sm font-semibold text-[#45d6c5]">
                    المواد الإجبارية للامتحان
                  </h3>
                  <div className="grid gap-2 sm:grid-cols-2">
                    {requiredSubjects.map((item) => subjectCard(item, true))}
                  </div>
                </div>
              )}

              {choiceGroups.map(([groupId, items]) => (
                <div key={groupId} className="mb-6">
                  <h3 className="mb-2 text-sm font-semibold text-[#45d6c5]">
                    المواد الاختيارية — اختر{" "}
                    {items[0]?.exam_group_selection_count ?? 1}
                  </h3>
                  <div className="grid gap-2 sm:grid-cols-2">
                    {items.map((item) => subjectCard(item))}
                  </div>
                </div>
              ))}

              {commonSubjects.length > 0 && (
                <div>
                  <h3 className="mb-3 text-sm font-semibold text-white/75">
                    المواد المشتركة والإضافية
                  </h3>
                  <div className="grid gap-2 sm:grid-cols-2">
                    {commonSubjects.map((item) => subjectCard(item))}
                  </div>
                </div>
              )}
            </div>
          )}

          <div className="border-t border-white/10 pt-6">
            <button
              type="button"
              onClick={handleSave}
              disabled={saving || !subjects.length}
              className="w-full rounded-xl bg-[#35c9b8] px-6 py-3.5 font-bold text-[#071426] transition hover:bg-[#45d6c5] disabled:cursor-not-allowed disabled:opacity-40 sm:w-auto"
            >
              {saving ? "جارٍ الحفظ..." : "حفظ الملف الأكاديمي"}
            </button>
            {profile?.updated_at && (
              <p className="mt-3 text-xs text-white/40">
                آخر تحديث:{" "}
                {new Date(profile.updated_at).toLocaleDateString("ar-JO")}
              </p>
            )}
          </div>
        </section>
      </div>
    </main>
  );
}