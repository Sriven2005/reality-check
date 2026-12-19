# Final Submission Checklist

This checklist follows the supplied 4.0 Problem Statement and Hackathon Content Guide. It distinguishes completed local preparation from required public actions. Nothing has been committed, posted, uploaded, or submitted.

## Product and technical proof

- [x] Reality Check has five Streamlit workflows: dashboard, decision capture, history, outcome capture, and Reality Check analysis.
- [x] The tested decision → outcome → Hindsight recall workflow preserves the original forecast and uses retrieved evidence in a later assessment.
- [x] Hindsight is used as contextual persistent memory; SQLite stores exact decision and outcome records.
- [x] Deterministic analysis is disclosed as deterministic; no Groq credential or live LLM response is claimed.
- [x] The signature scenario uses synthetic data and clearly identifies recorded explanations as unverified causal claims.
- [x] The test suite passed 27 tests in the audited isolated configuration; real Hindsight API workflows were exercised.
- [ ] Capture clean product screenshots and review for secrets, account details, and local paths.
- [ ] Rehearse the live demo, including the memory-retain and recall moments; keep Hindsight visible as the central component.

## Band AI Desktop

- [x] Band Desktop/CLI and daemon are installed and running.
- [x] Band account access is currently available.
- [x] The configured Reality Check Codex agent reports E:\My Projects\RealityCheck as its working directory.
- [ ] Resolve the configured runtime model error and complete the review task successfully. The request was dispatched, but Codex rejected model gpt-5.6-sol for the current ChatGPT account before returning findings. Details: BAND_VERIFICATION_REPORT.md.
- [ ] Save evidence of the completed review response. Installation/configuration alone does not establish successful use.

## GitHub

- [ ] Confirm the destination organization/account, repository name, visibility, and license with the owners.
- [ ] Follow GITHUB_PUBLICATION_CHECKLIST.md. The local repository has no commits or remote; no public URL is available.
- [ ] Review every file and staged diff; keep credentials, .env, virtual environment, databases, Hindsight data, logs, caches, and audit artifacts out of the public source.
- [ ] Obtain owner approval before staging, committing, pushing, creating a public repository, or changing visibility.
- [ ] After publication, verify the README and setup instructions from the public repository and insert the verified URL into the social post.

## Individual article — each team member

- [ ] Prepare one English article per team member, in an accurate first-person voice.
- [x] A technical article draft exists at TECHNICAL_ARTICLE_DRAFT.md. Its word count and structural constraints have been checked against the guide.
- [ ] Each author must personalize the draft with their real role and experience. Do not claim work or lessons the individual did not have.
- [ ] Include 2–4 real code snippets, a before/after example, one limitation/lesson, and screenshots.
- [ ] Include the Hindsight repository, Hindsight docs, and Vectorize agent-memory page links.
- [ ] Ensure title mentions Hindsight and the idea/result. Do not mention the hackathon anywhere in the article.
- [ ] Publish the article publicly/linkably only after approval; submit it as the required Reddit Link post in an appropriate suggested subreddit.
- [ ] Tag Code.in on LinkedIn and the article as the guide specifies. Confirm the correct account/page while publishing.

## Individual social post — each team member

- [x] A social post draft exists at LINKEDIN_POST_DRAFT.md.
- [ ] Replace the repository placeholder only with the verified public GitHub URL.
- [ ] Keep each post under 800 characters; bold hook; first two lines without links or hashtags; 3–7 concrete takeaways; 3–5 hashtags at the end.
- [ ] Put the published article URL in the first comment and the Hindsight GitHub URL in a separate comment.
- [ ] Tag Code.in on LinkedIn. Verify the correct account.
- [ ] Publish only after each author's review and owner approval.

## One team video

- [x] A 2–5 minute team video script is prepared at FINAL_DEMO_SCRIPT.md.
- [ ] Assign actual presenters; do not invent names or roles.
- [ ] Record in at least 1080p; include introduction, no-memory problem, live workflow with real Hindsight retain and recall, and wrap-up.
- [ ] Show that the memory result is actual retrieved evidence; call out synthetic data and deterministic analysis.
- [ ] Create the requested Nano Banana thumbnail; obtain consent if it includes a person's image.
- [ ] Review the final recording for accuracy, secrets, audio, and duration.
- [ ] Upload publicly to YouTube and add the verified URL only after explicit approval.

## Final submission

- [ ] Check the exact submission form, deadline, URL fields, and team member count with the organizers/owners. No form has been submitted.
- [ ] Include the public GitHub repository, project description, technical explanation of Hindsight, live-demo availability, and public video URL.
- [ ] Provide each required member's article and social URLs.
- [ ] Confirm Band use evidence and screenshots are ready.
- [ ] Verify every public claim against the final code and actual demo.
- [ ] Obtain final team approval before publication or submission.

For current blockers and proof, see FINAL_REQUIREMENTS_MATRIX.md, FINAL_QA_REPORT.md, BAND_VERIFICATION_REPORT.md, and GITHUB_PUBLICATION_CHECKLIST.md.