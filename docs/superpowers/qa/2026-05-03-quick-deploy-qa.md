# Quick Deploy — Manual QA Checklist

Run before tagging the release. Each row is a single observable behavior.

## Environment
- [ ] Hummingbot Backend API running on `localhost:8000`
- [ ] At least one connector with credentials configured
- [ ] `OPENAI_API_KEY` set in `.env`
- [ ] `QUICK_DEPLOY_ENABLED=true` (or unset)

## Smoke
- [ ] Nav: "Quick Deploy" link visible in sidebar with sparkles icon
- [ ] Route: opening `/quick-deploy` shows the page header and tab switcher
- [ ] Top bar: pair selector, exchange selector, capital input, mode toggle all interactive
- [ ] Switching tabs preserves market/capital/mode

## Market-first tab
- [ ] On page load, regime card populates within 5s
- [ ] Ranked controllers list shows up to 3 entries with score and reasoning
- [ ] Clicking a ranked controller fires a suggest call and fills the right rail
- [ ] Re-suggest button on the right rail invalidates cache and re-fetches

## Controller-first tab
- [ ] Search box filters controller grid in real time
- [ ] Clicking a controller fires a suggest call and fills the right rail
- [ ] All controller types reported by the server appear (no silent filtering)

## Form
- [ ] AI-set fields show ✨ marker
- [ ] Clamped fields show ⚠ ✨ (warning-colored sparkle) and the yellow risk badge
- [ ] All field types editable: number, boolean, string
- [ ] Reasoning text appears at top of the form

## Deploy
- [ ] First deploy on a server prompts the confirmation dialog
- [ ] Confirming the dialog deploys; subsequent deploys on same server skip the dialog
- [ ] Successful deploy: bot appears in Bots/Active tab within ~10s
- [ ] Failed deploy (e.g. invalid account_name): config is rolled back (check Configs tab — no orphan)

## Risk caps
- [ ] LLM-returned `total_amount_quote > max_capital` is clamped server-side
- [ ] LLM-returned `leverage > max_leverage` is clamped server-side
- [ ] Directional controllers always get `stop_loss >= 0.005`
- [ ] Audit log `condor/quick_deploy/audit.jsonl` records both events

## Regression
- [ ] Existing Bots flow (Controllers tab → New Config → Deploy) still works
- [ ] Telegram `/bots` command still lists the deployed bot
- [ ] Existing /trade page (Executors) still creates one-off executors
