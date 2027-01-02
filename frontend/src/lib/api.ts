const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function getMyProfile(accessToken: string) {
  const response = await fetch(`${API_URL}/v1/me`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${accessToken}`,
      "Content-Type": "application/json",
    },
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Failed to load user profile: ${response.status}`);
  }

  return response.json();
}

export async function getMyPoints(accessToken: string) {
  const response = await fetch(`${API_URL}/v1/me/points`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${accessToken}`,
      "Content-Type": "application/json",
    },
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Failed to load points: ${response.status}`);
  }

  return response.json();
}
export async function getEnabledLanguages(accessToken: string) {
  const response = await fetch(`${API_URL}/v1/languages`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${accessToken}`,
      "Content-Type": "application/json",
    },
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Failed to load languages: ${response.status}`);
  }

  return response.json() as Promise<
    { code: string; name: string }[]
  >;
}

export async function getMyQuestions(accessToken: string) {
  const response = await fetch(`${API_URL}/v1/teacher-questions`, {
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Failed to load questions: ${response.status}`);
  }

  return response.json();
}

export async function createStudentQuestion(
  accessToken: string,
  data: {
    subject_label: string;
    language_code: string;
    body: string;
  }
) {
  const response = await fetch(`${API_URL}/v1/teacher-questions`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    throw new Error(`Failed to create question: ${response.status}`);
  }

  return response.json();
}
export async function getMyQuestion(
  accessToken: string,
  questionId: string
) {
  const response = await fetch(
    `${API_URL}/v1/teacher-questions/${questionId}`,
    {
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      cache: "no-store",
    }
  );

  if (!response.ok) {
    throw new Error(`Failed to load question: ${response.status}`);
  }

  return response.json();
}

export async function rateTeacherAnswer(
  accessToken: string,
  answerId: string,
  rating: number,
  comment?: string
) {
  const response = await fetch(
    `${API_URL}/v1/teacher-answers/${answerId}/rating`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${accessToken}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ rating, comment }),
    }
  );

  if (!response.ok) {
    throw new Error(`Failed to rate answer: ${response.status}`);
  }

  return response.json();
}

export async function closeStudentQuestion(
  accessToken: string,
  questionId: string
) {
  const response = await fetch(
    `${API_URL}/v1/teacher-questions/${questionId}/close`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error(`Failed to close question: ${response.status}`);
  }

  return response.json();
}
export interface AcademicCurriculum {
  id: string;
  country_code: string;
  code: string;
  name_ar: string;
  name_en: string;
  description: string | null;
  is_active: boolean;
}

export interface AcademicGrade {
  id: string;
  curriculum_id: string;
  code: string;
  name_ar: string;
  name_en: string;
  stage: string;
  sort_order: number;
}

export interface AcademicTrack {
  id: string;
  grade_id: string;
  code: string;
  name_ar: string;
  name_en: string;
  track_type: string;
  btec_level: number | null;
}

export interface AcademicSubject {
  grade_subject_id: string;
  subject_id: string;
  code: string;
  name_ar: string;
  name_en: string;
  exam_type?: "required" | "choice" | null;
  exam_group_id?: string | null;
  exam_group_code?: string | null;
  exam_group_name_ar?: string | null;
  exam_group_name_en?: string | null;
  exam_group_selection_count?: number | null;
}

export interface AcademicProfile {
  date_of_birth: string | null;
  country_code: string | null;
  city: string | null;
  curriculum_id: string | null;
  grade_id: string | null;
  track_id: string | null;
  academic_year: string | null;
  grade_subject_ids: string[];
  created_at: string | null;
  updated_at: string | null;
}

export async function getAcademicCurricula(
  accessToken: string,
  countryCode = "JO"
): Promise<AcademicCurriculum[]> {
  const response = await fetch(
    `${API_URL}/v1/academic/curricula?country_code=${countryCode}`,
    {
      headers: { Authorization: `Bearer ${accessToken}` },
      cache: "no-store",
    }
  );

  if (!response.ok) {
    throw new Error(`Failed to load curricula: ${response.status}`);
  }

  return response.json();
}

export async function getAcademicGrades(
  accessToken: string,
  curriculumId: string
): Promise<AcademicGrade[]> {
  const response = await fetch(
    `${API_URL}/v1/academic/curricula/${curriculumId}/grades`,
    {
      headers: { Authorization: `Bearer ${accessToken}` },
      cache: "no-store",
    }
  );

  if (!response.ok) {
    throw new Error(`Failed to load grades: ${response.status}`);
  }

  return response.json();
}

export async function getAcademicTracks(
  accessToken: string,
  gradeId: string
): Promise<AcademicTrack[]> {
  const response = await fetch(
    `${API_URL}/v1/academic/grades/${gradeId}/tracks`,
    {
      headers: { Authorization: `Bearer ${accessToken}` },
      cache: "no-store",
    }
  );

  if (!response.ok) {
    throw new Error(`Failed to load tracks: ${response.status}`);
  }

  return response.json();
}

export async function getAcademicSubjects(
  accessToken: string,
  gradeId: string,
  trackId?: string
): Promise<AcademicSubject[]> {
  const params = trackId
    ? `?track_id=${encodeURIComponent(trackId)}`
    : "";

  const response = await fetch(
    `${API_URL}/v1/academic/grades/${gradeId}/subjects${params}`,
    {
      headers: { Authorization: `Bearer ${accessToken}` },
      cache: "no-store",
    }
  );

  if (!response.ok) {
    throw new Error(`Failed to load academic subjects: ${response.status}`);
  }

  return response.json();
}

export async function getMyAcademicProfile(
  accessToken: string
): Promise<AcademicProfile | null> {
  const response = await fetch(`${API_URL}/v1/academic/profile`, {
    headers: { Authorization: `Bearer ${accessToken}` },
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(`Failed to load academic profile: ${response.status}`);
  }

  return response.json();
}

export async function saveMyAcademicProfile(
  accessToken: string,
  data: {
    date_of_birth: string | null;
    country_code: string;
    city: string | null;
    curriculum_id: string;
    grade_id: string;
    track_id: string | null;
    academic_year: string;
    grade_subject_ids: string[];
  }
): Promise<AcademicProfile> {
  const response = await fetch(`${API_URL}/v1/academic/profile`, {
    method: "PUT",
    headers: {
      Authorization: `Bearer ${accessToken}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(
      error?.detail || `Failed to save academic profile: ${response.status}`
    );
  }

  return response.json();
}
