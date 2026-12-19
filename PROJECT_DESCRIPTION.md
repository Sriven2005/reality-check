# Reality Check — Project Description

Teams make decisions in meetings, launch products, and then move on without preserving the reasoning and expectations that made the choice testable. Months later, a similar proposal can repeat the same assumption because the forecast, measured result, and lesson are scattered across documents or forgotten.

Reality Check creates a persistent decision record. It stores structured decisions and outcomes in SQLite, while Hindsight keeps contextual memories that can be recalled when a new proposal is assessed. The app separates what the stored history says from rule-based inferences and follow-up questions. If history is unavailable or unrelated, it says so instead of inventing precedent.

The demonstrable example is a synthetic product decision: a team predicted 30% adoption for an onboarding feature and recorded 8% adoption, inadequate onboarding visibility as the cause, and the lesson that availability alone does not drive adoption. A new 25% adoption proposal retrieves that memory through Hindsight and is challenged to show that the visibility problem has been addressed.

The MVP uses Streamlit, SQLite, Hindsight API/client 1.3.2, and transparent deterministic analysis. Groq is optional and not currently configured or live-verified. Band Desktop is a separate required hackathon workflow, not a claimed application integration; its use remains unverified.
