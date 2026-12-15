# Golf Handicap Tracker — Mobile App Requirements

Nov 19, 2026 · @Darin

## Overview

A free iOS and Android app you open after the round, not during it: a clean, searchable record of your scorecards, insights on what is costing you strokes, and crews that let friends compare rounds and track scramble play. Built with React Native + Expo and a FastAPI + PostgreSQL backend.

**Goals**

- Fast post-round scorecard entry, and a round history that is easy to browse, with nothing behind a paywall
- Accurate World Handicap System (WHS) math with unit tests
- Insights that show what is costing strokes, plus averages and trends
- Crews: friend groups with a round feed, emoji reactions, a leaderboard and a scramble handicap
- Secure accounts from day one: email + password, Google, and Apple sign-in
- A clean rebuild of v1 (React/Vite web app) with a design that is understood end to end
- Published on the App Store and Google Play, starting with TestFlight and Play testing tracks

**Audience:** friends and family first, then anyone who finds it. The main purpose is a portfolio piece.

**Out of scope:** in-round GPS or live scoring (18Birdies already does this), text chat or comments, side games and bets, ads, paid features, an official USGA Handicap Index.

**Constraints:** no Mac, so all iOS builds go through Expo's cloud build service (EAS). The app is free. Course data comes from GolfCourseAPI's free tier until the app is more polished, then a paid source.

**Done means:** by January 5, 2027, friends and family install the app from TestFlight or Google Play testing, sign up, enter a round in about a minute, find any past scorecard, and see an estimated handicap that matches a hand calculation. Crews and scramble rounds follow in January.

## Tech stack and architecture

The app talks only to our own API. The API alone holds the database, the GolfCourseAPI key and the token secrets.

*Diagram: The app talks only to our API; the API holds every secret (architecture · app, API, database and outside services)*

The app never touches Postgres or GolfCourseAPI directly; a Google or Apple token only counts once the API has verified it.

| Layer | Choice | Why |
| --- | --- | --- |
| Mobile app | React Native + Expo, TypeScript, Expo Router | One codebase for iOS and Android; iOS builds in the cloud, no Mac needed |
| UI components | React Native Paper (or Tamagui) | Ready-made inputs, buttons and cards so time goes into features |
| Charts | victory-native or react-native-gifted-charts | Handicap trend and stats on the dashboard |
| Token storage | expo-secure-store | Keychain on iOS, Keystore on Android; never AsyncStorage for tokens |
| Google sign-in | @react-native-google-signin/google-signin | Native Google sheet; needs an Expo development build, not Expo Go |
| Apple sign-in | expo-apple-authentication | Native Sign in with Apple on iOS |
| API | FastAPI, Pydantic, SQLAlchemy 2, Alembic | Known from v1; Alembic gives versioned schema migrations |
| Password hashing | Argon2id (argon2-cffi) | Current recommended password hash |
| Tokens | PyJWT: 15-minute access token + 30-day rotating refresh token | Short-lived access, revocable refresh |
| Database | PostgreSQL | Known from v1 |
| Hosting | Railway (as in v1) for API + Postgres | Already familiar |
| Builds and release | EAS Build, EAS Submit, TestFlight, Play testing tracks | Cloud iOS builds and store uploads from Windows |
| Tests | pytest (API, handicap engine), Jest (app logic) | WHS math must be proven, not eyeballed |

**Repo layout:** one monorepo with `/mobile` (Expo app) and `/api` (FastAPI), plus GitHub Actions running pytest on every push.

## Functional requirements

IDs let tests, issues and commits point at a requirement. MVP = ships by January 5; Phase 2 = January, once testers have the app; Later = after the store release.

### Accounts and authentication

| ID | Requirement | Priority |
| --- | --- | --- |
| AUTH-1 | Sign up with email, display name and password (min 8 characters, checked against a common-password list) | MVP |
| AUTH-2 | Log in with email + password; the server stores only an Argon2id hash, never the password | MVP |
| AUTH-3 | Sign in with Google: the app gets a Google ID token, the API verifies it with Google and issues our own tokens | MVP |
| AUTH-4 | Sign in with Apple on iOS, verified on the API the same way | MVP |
| AUTH-5 | A Google or Apple login with a verified email that matches an existing account links to that account instead of creating a duplicate | MVP |
| AUTH-6 | Access token (15 min) + refresh token (30 days, rotated on each use, stored hashed); the app refreshes silently | MVP |
| AUTH-7 | Log out revokes the refresh token on this device | MVP |
| AUTH-8 | Delete account inside the app: removes the user, rounds and tokens | MVP |
| AUTH-9 | Forgot password: emailed one-time reset link, expires in 30 minutes | Later |
| AUTH-10 | Email verification on sign-up | Later |

### Courses

| ID | Requirement | Priority |
| --- | --- | --- |
| CRS-1 | Search courses by name or city; the API calls GolfCourseAPI and caches results in Postgres | MVP |
| CRS-2 | Course detail shows each tee set with course rating, slope, par and per-hole par, yardage and stroke index | MVP |
| CRS-3 | Corrections layer: stored overrides apply on top of API data (first case: Kokopelli front and back 9 swapped) | MVP |
| CRS-4 | Recently played and favourite courses at the top of search | Later |
| CRS-5 | Swap the course data source behind one provider interface without an app update | Later |

### Rounds

| ID | Requirement | Priority |
| --- | --- | --- |
| RND-1 | Start a round: pick course, tee and date; 18 holes, or 9 (front or back) | MVP |
| RND-2 | Fast entry on one 18-hole grid: tap a score per hole and focus jumps to the next hole; putts, fairway hit and green in regulation are optional extra taps. Target: about 1 minute per round | MVP |
| RND-3 | Quick entry: total score only (counts for handicap, no per-hole stats) | MVP |
| RND-4 | Round history list, newest first, with edit and delete; the handicap recalculates after any change | MVP |
| RND-5 | Save a half-entered round as a draft and finish it later | MVP |
| RND-6 | Filter history by course and date range; sort by date or score | MVP |
| RND-7 | Full scorecard view of any past round, reachable within two taps from the dashboard | MVP |
| RND-8 | Hide a round from crews (it still counts for the handicap) | Phase 2 |
| RND-9 | Import rounds from a photo of a paper scorecard or from another app | Later |

### Handicap engine (WHS)

| ID | Requirement | Priority |
| --- | --- | --- |
| HCP-1 | Adjusted gross score: each hole capped at net double bogey (par + 2 + strokes received on that hole) | MVP |
| HCP-2 | Score differential per round, rounded to one decimal (formula below) | MVP |
| HCP-3 | Estimated handicap from the most recent 20 differentials, using the WHS table for fewer than 20 (from 3 rounds up) | MVP |
| HCP-4 | Course handicap shown when starting a round on a chosen tee | MVP |
| HCP-5 | Save a handicap snapshot after every change, for the trend chart | MVP |
| HCP-6 | 9-hole rounds count toward the handicap | Later |
| HCP-7 | Soft and hard caps against the 12-month low | Later |
| HCP-8 | Labelled "Estimated Handicap", never "Handicap Index" (USGA trademark) | MVP |

```latex
\text{Differential} = \frac{113}{\text{Slope}} \times (\text{AGS} - \text{Course Rating})
```

```latex
\text{Course Handicap} = \text{Handicap} \times \frac{\text{Slope}}{113} + (\text{Course Rating} - \text{Par})
```

The playing conditions adjustment (PCC) is set to 0, since only a handicap authority can compute it.

| Rounds on record | Differentials used | Adjustment |
| --- | --- | --- |
| 3 | Lowest 1 | −2.0 |
| 4 | Lowest 1 | −1.0 |
| 5 | Lowest 1 | 0 |
| 6 | Average of lowest 2 | −1.0 |
| 7–8 | Average of lowest 2 | 0 |
| 9–11 | Average of lowest 3 | 0 |
| 12–14 | Average of lowest 4 | 0 |
| 15–16 | Average of lowest 5 | 0 |
| 17–18 | Average of lowest 6 | 0 |
| 19 | Average of lowest 7 | 0 |
| 20 | Average of lowest 8 | 0 |

### Dashboard

| ID | Requirement | Priority |
| --- | --- | --- |
| DSH-1 | Current estimated handicap, with its change since the last round | MVP |
| DSH-2 | Handicap trend chart over time | MVP |
| DSH-3 | Last 5 rounds with score, course and differential | MVP |
| DSH-4 | Averages: score, putts per round, fairways hit %, greens in regulation % | MVP |
| DSH-5 | Per-hole stats for a course: average score against par on each hole | Later |

### Insights

All insights come from data the user already enters; no sensors or GPS.

| ID | Requirement | Priority |
| --- | --- | --- |
| INS-1 | Average score against par on par 3s, par 4s and par 5s | MVP |
| INS-2 | Putting: putts per round, three-putt rate, putts per green in regulation | MVP |
| INS-3 | "Biggest leak": one plain sentence naming the largest gap, for example "Par 5s cost you 1.4 strokes per round more than par 4s" | MVP |
| INS-4 | Average score on par 4s and 5s when the fairway is hit vs missed | Phase 2 |
| INS-5 | Front 9 vs back 9 average | Phase 2 |
| INS-6 | Best and worst holes at each course (after 3 rounds there) | Phase 2 |
| INS-7 | Trend of each stat over the last 10 rounds | Later |

### Crews

A crew is a friend group with no text posting: members see each other's rounds, react with emoji, and compare on a leaderboard.

| ID | Requirement | Priority |
| --- | --- | --- |
| CRW-1 | Create a crew with a name; the creator is its owner | Phase 2 |
| CRW-2 | Invite by link or 6-character code; the owner can remove members; anyone can leave | Phase 2 |
| CRW-3 | The user's crews show as cards on the dashboard; tapping one opens the crew | Phase 2 |
| CRW-4 | Crew feed: each member's most recent round (course, date, score, differential) and the crew's scramble rounds, newest first; tapping an item opens its scorecard | Phase 2 |
| CRW-5 | Emoji reactions on feed items from a fixed set; one reaction per member per item, changeable | Phase 2 |
| CRW-6 | Leaderboard: members ranked by estimated handicap, with their most recent score and a trend arrow | Phase 2 |
| CRW-7 | Crew stats panel: the crew's scramble ratings and scramble averages (SCR-3 to SCR-5) | Phase 2 |
| CRW-8 | Only crew members can see a crew's feed and leaderboard | Phase 2 |

### Scramble rounds

Scramble rounds belong to a crew and never count toward anyone's individual handicap.

| ID | Requirement | Priority |
| --- | --- | --- |
| SCR-1 | Enter a scramble round in a crew: pick 2–4 players from the crew, course, tee and date, then one team score per hole | Phase 2 |
| SCR-2 | Expected team handicap from each player's course handicap with the USGA scramble allowances, lowest to highest handicap: 2 players 35% / 15%; 3 players 30% / 20% / 10%; 4 players 25% / 20% / 15% / 10% | Phase 2 |
| SCR-3 | Team scramble rating: the same differential math applied to the team's scramble rounds (hole scores capped at net double bogey using the expected team handicap), shown once a lineup has 3 rounds | Phase 2 |
| SCR-4 | Ratings are kept per lineup (the exact set of players), since the same group won't always play together | Phase 2 |
| SCR-5 | Expected vs actual: "this team plays 2.1 strokes better than its handicaps predict" | Phase 2 |
| SCR-6 | Labelled unofficial; the WHS has no handicap for scramble teams | Phase 2 |

Allowances: [USGA Rules of Handicapping, Appendix C](https://www.usga.org/handicapping/roh/Content/rules/Appendix%20C%20Handicap%20Allowances.htm).

### Settings

| ID | Requirement | Priority |
| --- | --- | --- |
| SET-1 | Edit display name; see linked sign-in methods | MVP |
| SET-2 | Links to the privacy policy and support contact | MVP |
| SET-3 | Dark mode follows the phone's setting | Later |

## Non-functional requirements

Security and store rules are MVP requirements, because a store rejection or a leaked key blocks the release.

### Security

- **SEC-1** All traffic over HTTPS; the API rejects plain HTTP.
- **SEC-2** Secrets (DB URL, JWT signing key, GolfCourseAPI key, OAuth client secrets) live only in server environment variables, never in the app or the repo.
- **SEC-3** Login and sign-up are rate-limited per IP and per email (for example 5 failed logins per 15 minutes).
- **SEC-4** Login failures return one generic message, so nobody can test which emails have accounts.
- **SEC-5** Every API input is validated with Pydantic; all SQL goes through SQLAlchemy, with no string-built queries.
- **SEC-6** Every round and stat query is scoped to the logged-in user's ID.
- **SEC-7** Refresh tokens are stored hashed; reusing an old refresh token revokes the whole token family.

### Store and privacy compliance

- **STR-1** Sign in with Apple is offered on iOS alongside Google (App Store guideline 4.8).
- **STR-2** In-app account deletion (AUTH-8).
- **STR-3** A hosted privacy policy page, linked in both store listings and in Settings.
- **STR-4** Apple privacy labels and the Google Play Data safety form filled in honestly (email, name, golf scores).
- **STR-5** A demo login for App Review.
- **STR-6** Google Play's closed-testing requirement for new personal accounts is met with friends and family as testers (check the current tester count and length before starting).

Crews keep Apple's user-generated content rules (guideline 1.2) light by having no free-text posting: reactions come from a fixed emoji set. Crew names and display names are still typed, so the owner can rename or delete a crew, members can leave, and a support contact is listed in Settings. Adding comments or chat later would require filtering, reporting and blocking.

### Quality

- **QLT-1** Handicap engine unit tests cover every row of the WHS table and net double bogey, against hand-checked examples.
- **QLT-2** API tests cover the auth flows, including expired and reused tokens.
- **QLT-3** Main screens load in under 2 seconds on a mid-range Android phone.
- **QLT-4** Readable with large system font sizes; tap targets at least 44 points.
- **QLT-5** Crash and error reporting (Sentry free tier or similar).

## Database schema

Eighteen PostgreSQL tables in five groups: identity, course data, play, handicap history, and crews (Phase 2). Every table gets a UUID primary key `id` and a `created_at`, unless noted.

| Table | Key columns | Notes |
| --- | --- | --- |
| `users` | `email` (unique, case-insensitive), `display_name`, `password_hash` (nullable) | No password hash for Google- or Apple-only accounts. Usernames and emails are not hashed: they must be searchable and unique |
| `auth_identities` | `user_id` → users, `provider` (password, google, apple), `provider_subject` | Unique on (`provider`, `provider_subject`); one user can have several sign-in methods |
| `refresh_tokens` | `user_id`, `token_hash`, `family_id`, `expires_at`, `revoked_at` | Only the SHA-256 of the token is stored |
| `password_reset_tokens` | `user_id`, `token_hash`, `expires_at`, `used_at` | Later (AUTH-9) |
| `courses` | `external_id` (unique), `source`, `club_name`, `course_name`, `city`, `state`, `lat`, `lng`, `fetched_at`, `raw` (jsonb) | Cache of GolfCourseAPI data; `raw` keeps the original reply |
| `tees` | `course_id`, `name`, `gender`, `course_rating`, `slope`, `par`, `yards`, `holes` | One row per tee set |
| `tee_holes` | `tee_id`, `hole_number`, `par`, `yards`, `stroke_index` | Primary key (`tee_id`, `hole_number`) |
| `course_overrides` | `course_id`, `tee_id` (nullable), `patch` (jsonb), `reason`, `active` | Applied over cached data at read time; for example the Kokopelli front/back 9 swap |
| `rounds` | `user_id`, `tee_id`, `played_on`, `holes_played` (9 or 18), `nine` (front, back, null), `gross_score`, `adjusted_gross_score`, `differential`, `status` (in\_progress, complete) | Course rating, slope and par are copied in when the round is saved, so later data fixes don't silently rewrite history |
| `hole_scores` | `round_id`, `hole_number`, `strokes`, `putts`, `fairway_hit` (nullable), `gir` | Primary key (`round_id`, `hole_number`) |
| `handicap_snapshots` | `user_id`, `value`, `rounds_used`, `computed_at` | One row per recalculation; feeds the trend chart |
| `user_favorite_courses` | `user_id`, `course_id` | Later (CRS-4) |

**Crews and scramble (Phase 2)**

| Table | Key columns | Notes |
| --- | --- | --- |
| `crews` | `name`, `owner_id` → users, `invite_code` (unique) | Invite code can be regenerated by the owner |
| `crew_members` | `crew_id`, `user_id`, `role` (owner, member), `joined_at` | Primary key (`crew_id`, `user_id`) |
| `feed_reactions` | `crew_id`, `user_id`, `target_type` (round, scramble\_round), `target_id`, `emoji` | Unique on (`user_id`, `target_type`, `target_id`); `emoji` checked against the fixed set |
| `scramble_rounds` | `crew_id`, `tee_id`, `played_on`, `lineup_key`, `gross_score`, `adjusted_gross_score`, `differential`, `expected_team_handicap` | `lineup_key` = the sorted member IDs, so ratings group by lineup (SCR-4) |
| `scramble_round_players` | `scramble_round_id`, `user_id`, `course_handicap`, `allowance_pct` | Handicaps copied in at entry time, like `rounds` |
| `scramble_hole_scores` | `scramble_round_id`, `hole_number`, `strokes` | Primary key (`scramble_round_id`, `hole_number`) |

`rounds` also gains `hidden_from_crews` (boolean, default false) for RND-8.

Deleting a user cascades to identities, tokens, rounds, hole scores, snapshots, crew memberships and reactions. A crew they own passes to its longest-standing member, or is deleted if no one is left.

## API endpoints

A versioned REST API under `/v1`. Every endpoint except the sign-in ones requires `Authorization: Bearer <access token>`.

| Method | Path | Purpose | Req |
| --- | --- | --- | --- |
| POST | `/v1/auth/register` | Email + password sign-up; returns tokens | AUTH-1 |
| POST | `/v1/auth/login` | Email + password login | AUTH-2 |
| POST | `/v1/auth/google` | Exchange a Google ID token for our tokens | AUTH-3, AUTH-5 |
| POST | `/v1/auth/apple` | Exchange an Apple identity token for our tokens | AUTH-4, AUTH-5 |
| POST | `/v1/auth/refresh` | Rotate the refresh token, get a new access token | AUTH-6 |
| POST | `/v1/auth/logout` | Revoke this device's refresh token | AUTH-7 |
| GET | `/v1/me` | Current user and linked sign-in methods | SET-1 |
| PATCH | `/v1/me` | Update display name | SET-1 |
| DELETE | `/v1/me` | Delete the account and all its data | AUTH-8 |
| GET | `/v1/courses?q=` | Search courses (cache first, then GolfCourseAPI) | CRS-1 |
| GET | `/v1/courses/{id}` | Course with tees and holes, overrides applied | CRS-2, CRS-3 |
| GET | `/v1/rounds` | Paged round history, newest first | RND-4 |
| POST | `/v1/rounds` | Create a round (in progress or complete) | RND-1–3 |
| GET | `/v1/rounds/{id}` | Round with hole scores | RND-4 |
| PATCH | `/v1/rounds/{id}` | Update scores or complete the round; recalculates the handicap | RND-4, RND-5 |
| DELETE | `/v1/rounds/{id}` | Delete a round; recalculates the handicap | RND-4 |
| GET | `/v1/handicap` | Current estimated handicap and the differentials used | HCP-3 |
| GET | `/v1/handicap/history` | Snapshots for the trend chart | HCP-5, DSH-2 |
| GET | `/v1/handicap/course?tee_id=` | Course handicap for a tee | HCP-4 |
| GET | `/v1/stats/summary` | Dashboard averages | DSH-4 |

`GET /v1/rounds` takes `course_id`, `from`, `to` and `sort` query parameters for history filtering (RND-6).

**Insights, crews and scramble**

| Method | Path | Purpose | Req |
| --- | --- | --- | --- |
| GET | `/v1/insights` | Par-type averages, putting stats and the biggest-leak sentence | INS-1–3 |
| POST | `/v1/crews` | Create a crew | CRW-1 |
| GET | `/v1/crews` | Crews the user belongs to (dashboard cards) | CRW-3 |
| GET | `/v1/crews/{id}` | Crew detail and members | CRW-3 |
| POST | `/v1/crews/join` | Join with an invite code | CRW-2 |
| DELETE | `/v1/crews/{id}/members/{user_id}` | Leave, or owner removes a member | CRW-2 |
| GET | `/v1/crews/{id}/feed` | Latest round per member plus scramble rounds, with reactions | CRW-4 |
| PUT | `/v1/crews/{id}/reactions` | Set, change or clear the user's emoji on a feed item | CRW-5 |
| GET | `/v1/crews/{id}/leaderboard` | Members ranked by estimated handicap | CRW-6 |
| POST | `/v1/crews/{id}/scramble-rounds` | Enter a scramble round | SCR-1 |
| GET | `/v1/crews/{id}/scramble-ratings` | Rating per lineup with expected vs actual | SCR-2–5, CRW-7 |

Every `/v1/crews/{id}` endpoint first checks that the caller is a member (CRW-8).

Course overrides are added with a small admin script or SQL for now, not a public endpoint.

## Milestone plan

Work starts December 12 and puts the MVP in testers' hands by January 5, with crews and scramble rounds built in January. Each stage ends at a check that must pass before the next one starts.

*Diagram: Testers have the app by January 5; crews and scramble follow in January (milestone plan · setup, four build stages to January 5, then Phase 2 in January)*

Christmas falls in the middle, so the Dec 26 to Jan 1 stage is the one most likely to slip; if it does, ship INS-3 alone and move INS-1 and INS-2 to January rather than moving January 5. Public store review starts once Phase 2 is stable, since review times are outside our control.

## Open questions and future work

**Open questions**

- [ ] GolfCourseAPI free tier: what are the daily request limit and the terms on caching results? This decides how much CRS-1 caches.
- [ ] Apple sign-in on Android: Apple only on iOS for MVP (Android users use Google or email), or add Apple's web flow on Android too?
- [ ] Which UI library: React Native Paper or Tamagui?
- [ ] Can rounds be exported from 18Birdies or GHIN, so users can import their history (RND-9)?
- [ ] Which emoji go in the fixed reaction set (CRW-5)?
- [ ] Where to host the privacy policy page (GitHub Pages is free)?

**Future work (after the first store release)**

- Ads through AdMob. This brings the iOS tracking prompt and updated privacy labels on both stores.
- A paid course data source behind the same provider interface (CRS-5).
- Scorecard photo or app import (RND-9), stat trends (INS-7), 9-hole handicap rounds (HCP-6), soft and hard caps (HCP-7).
- Crew seasons: standings that reset each season, and crew-vs-crew scramble comparisons.
