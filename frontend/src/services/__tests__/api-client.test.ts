import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { API_KEY_STORAGE_KEY } from "@/lib/constants";
import { ApiError, apiFetch } from "@/services/api-client";

describe("apiFetch", () => {
  beforeEach(() => {
    window.localStorage.clear();
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("sends no X-API-Key header when none is stored", async () => {
    vi.mocked(fetch).mockResolvedValue(
      new Response(JSON.stringify({ status: "ok" }), { status: 200 }),
    );

    await apiFetch("/api/v1/health");

    const [, init] = vi.mocked(fetch).mock.calls[0];
    expect((init?.headers as Record<string, string>)["X-API-Key"]).toBeUndefined();
  });

  it("attaches the stored API key as X-API-Key", async () => {
    window.localStorage.setItem(API_KEY_STORAGE_KEY, "secret-key");
    vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify({}), { status: 200 }));

    await apiFetch("/api/v1/config");

    const [, init] = vi.mocked(fetch).mock.calls[0];
    expect((init?.headers as Record<string, string>)["X-API-Key"]).toBe("secret-key");
  });

  it("serializes search params, omitting null/undefined/empty values", async () => {
    vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify([]), { status: 200 }));

    await apiFetch("/api/v1/runs", {
      searchParams: { task_name: "email_classification", limit: 10, offset: undefined, search: "" },
    });

    const [url] = vi.mocked(fetch).mock.calls[0];
    const parsed = new URL(url as string);
    expect(parsed.searchParams.get("task_name")).toBe("email_classification");
    expect(parsed.searchParams.get("limit")).toBe("10");
    expect(parsed.searchParams.has("offset")).toBe(false);
    expect(parsed.searchParams.has("search")).toBe(false);
  });

  it("throws an ApiError with the parsed error body on a non-2xx response", async () => {
    vi.mocked(fetch).mockResolvedValue(
      new Response(
        JSON.stringify({ error_code: "not_found", message: "no such run", details: {}, request_id: "req-1" }),
        { status: 404 },
      ),
    );

    await expect(apiFetch("/api/v1/runs/missing")).rejects.toMatchObject({
      status: 404,
      errorCode: "not_found",
      message: "no such run",
    });
  });

  it("throws an instance of ApiError", async () => {
    vi.mocked(fetch).mockResolvedValue(new Response(null, { status: 500 }));
    await expect(apiFetch("/api/v1/runs")).rejects.toBeInstanceOf(ApiError);
  });

  it("returns undefined for a 204 No Content response", async () => {
    vi.mocked(fetch).mockResolvedValue(new Response(null, { status: 204 }));
    await expect(apiFetch("/api/v1/runs/x")).resolves.toBeUndefined();
  });
});
