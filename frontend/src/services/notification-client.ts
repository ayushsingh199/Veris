import { apiFetch } from "@/services/api-client";
import type { NotificationTestRequest, NotificationTestResponse } from "@/types/api";

/** Typed client for `/api/v1/notifications`. */
export const NotificationClient = {
  test: (request: NotificationTestRequest = {}) =>
    apiFetch<NotificationTestResponse>("/api/v1/notifications/test", {
      method: "POST",
      body: request,
    }),
};
