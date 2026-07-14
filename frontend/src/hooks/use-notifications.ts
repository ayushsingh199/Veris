import { useMutation } from "@tanstack/react-query";

import { NotificationClient } from "@/services/notification-client";
import type { NotificationTestRequest } from "@/types/api";

export function useSendTestNotification() {
  return useMutation({
    mutationFn: (request: NotificationTestRequest = {}) => NotificationClient.test(request),
  });
}
