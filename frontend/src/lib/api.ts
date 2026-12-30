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
