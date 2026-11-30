# Life Builds test site — plugin migration audit

Read-only WordPress active plugin inventory. These are implementation dispositions, not a claim of runtime equivalence. The new build is not verified until its deploy is live and public functionality is tested. No plugin source, private settings, user data or secrets were copied.

| Plugin | Version | Disposition |
|---|---|---|
| Akismet Anti-spam: Spam Protection | 5.7.2 | Deferred: requires a comment/form backend |
| CoBlocks | 3.1.17 | Rendered block styles only |
| Gravatar Enhanced | 0.15.0 | Rendered public avatars only; no account services |
| Gutenberg | 24.4.2 | Not ported: repository-based editing |
| Jetpack | 16.5-a.5 | Partial replacement: static SEO and CDN; original Jetpack services not migrated |
| Layout Grid | 1.8.5 | Rendered CSS only |
| LifeBuild 30 Day Prayer Series | 1.1.3 | Public pages and link preservation; coverage from report |
| LifeBuild About Layout | 1.0.0 | Rendered public CSS |
| LifeBuild A Layout | 1.0.0 | Rendered public HTML/CSS; safe navigation controls |
| LifeBuild Daily Verse | 1.0.2 | Public content snapshot, not daily scheduler |
| Life Build English Edition | 1.2.35 | Discover linked public English routes; not full verified edition |
| Life Build English Prayer | 1.0.2 | Optional device-local AI replacement, not original provider |
| LifeBuild Faith Assessments | 1.3.3 | Deferred: original quiz questions, scoring and scripts unavailable |
| LifeBuild Growth Journey | 1.0.3 | Independent local-only journal with export; not original data |
| Life Build Home English Entry | 1.0.1 | Retain copied links and layout |
| LifeBuild Library Menu | 2.2.0 | Copy public library pages and links |
| LifeBuild Playlists | 1.0.2 | Native audio/video and direct audio links; original playlist logic not ported |
| LifeBuild Prayer Collections | 1.0.0 | Rendered content and styles |
| LifeBuild Prayer Directory and Share | 1.2.1 | Independent page sharing; original plugin logic not ported |
| LifeBuild Prayer Directory Colors | 1.0.0 | Rendered styles |
| LifeBuild Prayer Hub 40 | 1.0.1 | Public prayer hub and discovered pages |
| LifeBuild Prayer Topic Expansion | 1.0.1 | Public prayer links; report coverage |
| LifeBuild Search and Traditional Chinese | 1.0.0 | Compressed copied-text search index and discover language routes; no automatic translation |
| LifeBuild Shared Navigation | 1.0.0 | Rendered navigation; local aria-controls toggles |
| LifeBuild Site Images | 1.0.0 | Public assets within build limits, original URLs otherwise |
| LifeBuild Topic Prayer Publisher | 1.0.1 | Not ported: original publisher not run; build snapshot only |
| Life Build 本机中文祷告 | 1.1.3 | Optional device-local AI replacement; no Groq credentials or calls |
| Page Optimize | 0.6.4 | Static build optimizations, not original plugin |
| WordPress Agent | 7.9.24 | Not ported: GitHub + ChatGPT replaces some management workflows |

No new paid services or cloud AI API calls. The browser-local AI feature depends on browser/device and language support. Forms, login, comments and WordPress server scripts remain disabled. Test pages remain noindex. The build report provides actual page and asset counts.
