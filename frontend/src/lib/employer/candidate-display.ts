import type { EmployerApplication, EmployerJob } from "@/lib/api/employer";

export type EmployerCandidateDisplay = {
  name: string;
  professionalTitle: string;
  education: string;
  experience: string;
  resumeFilename: string;
  resumeAvailable: boolean;
  jobTitle: string;
};

export function employerCandidateDisplay(application: EmployerApplication, job?: EmployerJob | null): EmployerCandidateDisplay {
  const candidate = application.candidate;
  return {
    name: candidate?.name?.trim() || "Candidate name unavailable",
    professionalTitle: candidate?.professional_title?.trim() || "Professional title unavailable",
    education: candidate?.education?.trim() || "Education unavailable",
    experience: candidate?.experience?.trim() || "Experience unavailable",
    resumeFilename: candidate?.resume_filename?.trim() || "Resume filename unavailable",
    resumeAvailable: Boolean(candidate?.resume_available),
    jobTitle: job?.title?.trim() || "Position unavailable",
  };
}
