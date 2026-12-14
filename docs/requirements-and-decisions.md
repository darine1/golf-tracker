# Golf Handicap Tracker — Mobile Rebuild: Decisions

Full requirements doc: https://claude.ai/artifact/KGwtgZeieBaKCJSJADCe53
Status, environment and next step: claude/project-memory.md

## Positioning (2026-12-10)
"The golf app you open after the round." Not used during play: a clean, free, searchable record of your scorecards, insights on what costs strokes, and crews of friends. It sits alongside 18Birdies, which is cluttered and puts old rounds behind a paywall.

## Decisions
- Rebuild v1 (React/Vite + FastAPI + Postgres web app) as a free iOS + Android app.
- Mobile: React Native + Expo (TypeScript, Expo Router). Chosen because there is no Mac; EAS Build handles iOS builds in the cloud.
- Backend: FastAPI + SQLAlchemy 2 + Alembic, PostgreSQL, hosted on Railway.
- Auth: email/password (Argon2id hashes, server side), Google sign-in, Sign in with Apple on iOS (App Store guideline 4.8). Short-lived JWT access tokens and rotating refresh tokens. In-app account deletion.
- Course data: GolfCourseAPI free tier, called only by the API and cached in Postgres, with a course_overrides table for fixes (for example, Kokopelli's front and back 9 are swapped). Switch to a paid source later.
- Handicap: WHS math, labelled "Estimated Handicap" (not "Handicap Index").
- Post-round entry: a fast 18-hole grid (aiming for about 1 minute per round), and history filters plus a scorecard view as MVP.
- Insights: average by par 3/4/5, putting stats, and a one-sentence "biggest leak" in the MVP; more in January.
- Crews (Phase 2): a group shown on the dashboard. Tapping it opens a feed with each member's most recent round and the crew's scramble rounds, plus emoji reactions from a fixed set (no text or chat), a leaderboard by handicap, and the crew's scramble ratings.
- Scramble (Phase 2): an expected team handicap from the USGA allowances (2 players 35/15, 3 players 30/20/10, 4 players 25/20/15/10), and an actual team rating from scramble rounds, stored per lineup. Unofficial; never counts toward an individual handicap.
- Out of scope: in-round GPS or live scoring, side games or bets, text chat.
- Schedule: setup by Dec 11; build Dec 12 – Jan 5 with the MVP in testers' hands via TestFlight and Play testing; crews and scramble in January, then public store release.
- Ways of working (2026-12-14): chats only, step by step, with code in chunks that Darin types or pastes. No Claude Code or agents. Claude says when to split into a new chat and updates claude/project-memory.md first.

## Open questions
- GolfCourseAPI free-tier limits and caching terms
- Apple sign-in on Android (MVP: iOS only)
- UI library: React Native Paper vs Tamagui
- Privacy policy hosting
- Can rounds be exported from 18Birdies or GHIN for import?
- Emoji set for reactions
