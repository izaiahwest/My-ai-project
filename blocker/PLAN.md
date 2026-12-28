# Scroll blocker for TikTok Shop creators: plan (approved 2026-12-28, building)

**Problem (Izaiah):** creators work on the same app they doomscroll on. He needs to post and keep up with trends without hours of scrolling, with a block he can't just bypass.

## What exists already (web search 2026-12-28, mostly vendor pages, none tested)
- Whole-app blockers: Opal, Brick (physical tag), Unpluq, ScreenZen. They block TikTok entirely.
- Feed hiders: ScrollGuard, minulo, Fluid Friction, FeedOff. At least some open TikTok's website in their own browser. None confirmed that posting or product tagging works.
- Not found in this search: a blocker built around a creator's posting job. That is the gap. Search deeper before spending money.

## Hard limits
- iPhone apps can lock TikTok as a whole, not the feed inside it. So we control when and how long it opens.
- A self-installed blocker can be switched off in iPhone Settings (Apple forum reports). The block is only strong if somebody or something else holds the key.
- TikTok's posting API: nothing found on tagging Shop products. Assume tagging happens by hand in TikTok's apps until shown otherwise.

## Proposed product
1. TikTok is locked by default.
2. **Post Pass:** opens TikTok for a few minutes per finished video. No video ready, no pass. Daily cap.
3. **Trend Brief:** a short, finite daily list of top videos, hooks and products, with an end. Reuses the swipe file.
4. **Outside key:** early unlock needs another person, or a long delay. Never one tap.

## Steps
0. Skipped (his call): 7-day Screen Time test. We go straight to building.
1. iPhone app for him only: lock, Post Pass, daily cap. Needs Xcode on his Mac.
2. Trend Brief and outside key.
3. About 10 affiliates test it. Then price it. App Store release needs a paid Apple developer account and Apple's approval for its Screen Time tools.

## Built (v0.1, in `PostPass/`)
- Locked by default. One finished video = one pass (4 min, 15 a day; both adjustable). A video file works once.
- Stricter limits start now, looser ones wait 24 hours. Key held by someone else opens 15 min; no key = 24-hour wait.
- Trend Brief screen, max 10 items. Empty until we feed it real videos.
- Rules engine has tests. **Not yet run on a real iPhone.**

## Check on his iPhone
- [ ] TikTok re-locks on time with Post Pass closed, and after a restart.
- [ ] tiktok.com is blocked in Safari (developers report that filter can miss Safari; if so, also pick the website in the app picker).
- [ ] Deleting Post Pass while locked.
- [ ] Turning off Post Pass under Settings > Screen Time. **Known hole:** developers report iPhone doesn't ask for the Screen Time passcode here. Backstop: Apple's own daily TikTok limit, passcode held by the same person.

## Before other people can use it
- Paid Apple developer account, plus Apple's approval for Family Controls distribution (needed for TestFlight too). Developers report anywhere from 24 hours to months, and extensions can lag. Apply first.

## Open
- Who holds the key?
- He thinks Shop links can only be added in the main TikTok app (not confirmed). Post Pass works either way.
- iPhone only, or Android later?
