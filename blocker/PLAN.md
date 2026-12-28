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

## What pulls him in (interview, 2026-12-28)
- The feed opens immediately. Checking views and comments leads back to it. Looking for ideas leads back to it. "I don't even realize that I just scrolled for 20 minutes."
- So every job needs a way to get done without the feed: posting = Send to TikTok; views and comments = to solve (check whether the TikTok Studio app covers it); ideas = Trend Brief.

- Worst times: end of his work shift and late at night. TikTok average: "probably like a few hours" a day (his guess).
- Posting one video with the product link takes **about a minute**. No LIVE. Samples are quick.
- He checks views daily to double down on winners, and answers as many comments as he can. He's moving that to his laptop.
- Ideas = really good hooks, products, unique angles, and viral formats he can move to another product. Not sounds. Checks @dealswithkeelz and @iamsk8bordb.
- If TikTok locked he'd go to Instagram and YouTube, but his **Brick** covers those.
- **Why Brick fails for this:** he can just tap it, and once the timer ends it stays open for the rest of the day. He wants it to open to post, then lock again.
- Key holder: girlfriend, or family. Real emergencies: a violation, or answering a brand. Rare.
- Would pay once or monthly "if it actually worked", meaning it cut his time.

## Built (v0.3, in `PostPass/`)
- **No daily cap.** Every new video earns 2 minutes, so a big posting day never locks him out. The app shows minutes used today.
- **One new video = one pass.** Refused: reused (even trimmed or re-exported), older than 7 days, saved from TikTok with a watermark, still image, sideways, under 6 s. New words in the same spot still count as new. Gap: someone else's video with no watermark and no date.
- **Send to TikTok:** hands the video over through the share sheet, to skip the feed.
- **Leave TikTok and it locks:** a "Lock TikTok now" action that an iPhone automation runs when TikTok closes. One "Not done? Go back" per pass, with no extra time.
- **Seal:** 7, 30 or 90 days. Nothing gets looser until it ends. It can be made longer, never shorter.
- **2 emergency unlocks**, 10 min each. A used one comes back after 30 days.
- **Key holder** (optional), only at setup, so you can't hand yourself a key later.
- Trend Brief: 5 real videos from 2026-12-28, max 10. No links, because links open the feed. Not automatic yet.
- **Not yet run on a real iPhone.** Needs the paid Apple account, which he doesn't want yet.
- Free lock for now: LOCK-TODAY.md.

## Next: know the moment he's done posting
- TikTok's official share kit for iPhone apps (free, needs a TikTok developer sign-up) reports back to the app that sent the video after sharing finishes. Post Pass could lock right then.
- To check: whether it reports back if he stays in TikTok, and whether Shop product links can still be added in that flow.

## Check on his iPhone
- [ ] TikTok re-locks on time with Post Pass closed, and after a restart.
- [ ] tiktok.com is blocked in Safari (developers report that filter can miss Safari; if so, also pick the website in the app picker).
- [ ] Send to TikTok opens the post screen, not the feed, and product links can be added there.
- [ ] Deleting Post Pass while locked.
- [ ] Turning off Post Pass under Settings > Screen Time. **Known hole:** developers report iPhone doesn't ask for the Screen Time passcode here. Backstop: Apple's own daily TikTok limit, passcode held by the same person.

## Before other people can use it
- Paid Apple developer account, plus Apple's approval for Family Controls distribution (needed for TestFlight too). Developers report anywhere from 24 hours to months, and extensions can lag. Apply first.

## Open
- He thinks Shop links can only be added in the main TikTok app (not confirmed). Post Pass works either way.
- iPhone only, or Android later?
