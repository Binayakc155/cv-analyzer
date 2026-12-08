export class ApiError extends Error {
  constructor(public readonly status: number, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

export function messageForStatus(status: number) {
  if (status === 401) return "Your session needs to be renewed.";
  if (status === 403) return "You do not have permission to view this resource.";
  if (status === 404) return "The requested resource is not available.";
  if (status === 409) return "This result is stale or no longer available.";
  if (status === 422) return "The request could not be processed or needs review.";
  return "The backend could not complete the request.";
}
