# Final Academic Demonstration Guide V2

Use fictional accounts and the isolated `cv_analyzer_test` database only.
Never demonstrate with real credentials, resumes or personal information.

## Sequence

1. Open the premium landing page and explain the evidence-led product story.
2. Create a fictional candidate account and sign in.
3. Upload `samples/phase13h-fictional-resume.txt` and run extraction.
4. Inspect normalized skills and evidence excerpts.
5. Select the fictional published job and run resume-to-job matching.
6. Generate candidate-private job recommendations.
7. Submit an application with explicit resume sharing consent.
8. Sign in as the fictional employer and open authorized applications.
9. Run the employer ranking workflow; explain review-required and unranked
   states.
10. Open the authorized CV integrity review; explain that observations are not
    proof of fraud.
11. Return to the candidate and run skill-gap analysis; show
    `prototype_only=true` and `qualified=false`.
12. Confirm a learning need and inspect the prerequisite-ordered roadmap.
13. Generate and download an authorized report.
14. Sign in as the administrator and show aggregate health, users, audit logs,
    operational reports and sanitized model transparency only.

## Commands

```powershell
cd C:\Users\chitr\cv-analyzer-ai\frontend
npm.cmd run build
npm.cmd run test:e2e
$env:PHASE14H2_EXPERIMENTAL = "1"
npx.cmd playwright test tests/phase14h2.spec.ts
```

The first browser command uses frontend port 13000, backend port 18000 and
the isolated database through the repository harness. Experimental flags must
only be used for the separate fictional preview. Do not describe any score as
a hiring probability, any integrity observation as a fraud verdict, or any
roadmap completion as verified competence.

