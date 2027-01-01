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
